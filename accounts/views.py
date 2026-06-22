
from urllib.parse import urlencode

import logging

import requests
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.core import signing
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.middleware.csrf import get_token
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view

from groups.models import Group, GroupMember
from places.utils import get_current_user

logger = logging.getLogger(__name__)


def signup_page(request):
    return render(request, 'accounts/signup.html')


@api_view(['GET'])
def check_username(request):
    username = (request.GET.get('username') or '').strip()
    if not username:
        return Response({"error": "아이디를 입력해주세요."}, status=status.HTTP_400_BAD_REQUEST)

    User = get_user_model()
    exists = User.objects.filter(username=username).exists()
    return Response({
        "username": username,
        "available": not exists,
        "message": "이미 존재하는 아이디입니다." if exists else "사용 가능한 아이디입니다."
    })


@api_view(['POST'])
def signup_view(request):
    username = request.data.get('username')
    password = request.data.get('password')
    password_confirm = request.data.get('password_confirm')
    email = request.data.get('email', '')
    status_msg = request.data.get('status', '새로운 사용자')
    last_name = request.data.get('last_name', '')
    first_name = request.data.get('first_name', '')

    if not username or not password or not password_confirm:
        return Response({"error": "아이디, 비밀번호, 비밀번호 확인이 모두 필요합니다."}, status=status.HTTP_400_BAD_REQUEST)

    if password != password_confirm:
        return Response({"error": "비밀번호가 일치하지 않습니다."}, status=status.HTTP_400_BAD_REQUEST)

    User = get_user_model()
    if User.objects.filter(username=username).exists():
        return Response({"error": "이미 존재하는 아이디입니다."}, status=status.HTTP_400_BAD_REQUEST)

    try:
        user = User.objects.create_user(
            username=username,
            password=password,
            email=email,
            status=status_msg,
            last_name=last_name,
            first_name=first_name
        )
        login(request, user)
        
        return Response({
            "message": "회원가입에 성공했습니다.",
            "user": serialize_user(user),
            "csrf_token": get_token(request)
        }, status=status.HTTP_201_CREATED)
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
def current_user(request):
    user = get_current_user(request)
    active_group_id = request.session.get('active_group_id')
    active_group = None

    if not user:
        return Response({
            "user": None,
            "active_group": None,
            "authenticated": False
        })

    if active_group_id:
        try:
            active_group = Group.objects.get(id=active_group_id)
        except Group.DoesNotExist:
            pass
            
    if not active_group:
        # Fallback to user's first group member group
        member = GroupMember.objects.filter(user=user).first()
        if member:
            active_group = member.group
            request.session['active_group_id'] = active_group.id
            
    return Response({
        "user": serialize_user(user),
        "active_group": {
            "id": active_group.id,
            "name": active_group.name,
            "type": active_group.type
        } if active_group else None,
        "authenticated": request.user.is_authenticated
    })


@api_view(['POST'])
def login_view(request):
    username = request.data.get('username')
    password = request.data.get('password')
    if not username or not password:
        return Response({"error": "username와 password가 필요합니다."}, status=status.HTTP_400_BAD_REQUEST)

    user = authenticate(request, username=username, password=password)
    if user is None:
        return Response({"error": "아이디 또는 비밀번호가 올바르지 않습니다."}, status=status.HTTP_401_UNAUTHORIZED)

    login(request, user)

    member = GroupMember.objects.filter(user=user).first()
    if member and not request.session.get('active_group_id'):
        request.session['active_group_id'] = member.group.id

    return Response({
        "message": "로그인에 성공했습니다.",
        "user": serialize_user(user),
        "csrf_token": get_token(request)
    })


@api_view(['POST'])
def logout_view(request):
    logout(request)
    request.session.pop('active_group_id', None)
    return Response({"message": "로그아웃되었습니다."})


@api_view(['POST'])
def switch_user(request):
    return Response({"error": "사용자 전환 기능은 제거되었습니다. 로그인으로 사용자를 변경하세요."}, status=status.HTTP_410_GONE)


def social_login_view(request, provider):
    provider = provider.lower()
    next_url = request.GET.get('next') or '/'

    if provider == 'kakao':
        return kakao_login(request, next_url)
    if provider == 'google':
        return google_login(request, next_url)

    return JsonResponse({"error": "지원하지 않는 소셜 로그인입니다."}, status=400)


def social_error_redirect(provider, detail=''):
    query = {"social_error": provider}
    if detail:
        query["social_error_detail"] = detail[:200]
    return redirect(f"/?{urlencode(query)}")


def serialize_user(user):
    return {
        "id": user.id,
        "username": user.username,
        "status": user.status,
        "total_points": user.total_points
    }


def finish_social_login(request, provider, social_id, email='', nickname=''):
    User = get_user_model()
    username = f"{provider}_{social_id}"
    user, created = User.objects.get_or_create(
        username=username,
        defaults={
            'email': email,
            'status': nickname or f'{provider.capitalize()} 사용자'
        }
    )
    if created:
        user.set_unusable_password()
        user.save(update_fields=['password'])

    login(request, user)

    member = GroupMember.objects.filter(user=user).first()
    if member and not request.session.get('active_group_id'):
        request.session['active_group_id'] = member.group.id

    return user


def signed_state(provider, next_url):
    return signing.dumps({"provider": provider, "next": next_url}, salt="social-login")


def load_signed_state(state, provider):
    data = signing.loads(state, salt="social-login", max_age=600)
    if data.get("provider") != provider:
        raise signing.BadSignature("provider mismatch")
    return data


def get_social_redirect_uri(request, provider):
    configured_uri = getattr(settings, f'{provider.upper()}_REDIRECT_URI', '')
    if configured_uri:
        return configured_uri
    return request.build_absolute_uri(reverse('accounts:social_login', kwargs={'provider': provider}))


def kakao_login(request, next_url):
    rest_key = getattr(settings, 'KAKAO_REST_API_KEY', '')
    client_secret = getattr(settings, 'KAKAO_CLIENT_SECRET', '')
    redirect_uri = get_social_redirect_uri(request, 'kakao')

    if not rest_key:
        return redirect("/?social_error=kakao_config")

    if request.GET.get('error'):
        detail = request.GET.get('error_description') or request.GET.get('error')
        return social_error_redirect('kakao', detail)

    code = request.GET.get('code')
    state = request.GET.get('state')
    if not code:
        auth_params = {
            "client_id": rest_key,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "state": signed_state('kakao', next_url),
        }
        return redirect(f"https://kauth.kakao.com/oauth/authorize?{urlencode(auth_params)}")

    try:
        state_data = load_signed_state(state, 'kakao')
        token_payload = {
            "grant_type": "authorization_code",
            "client_id": rest_key,
            "redirect_uri": redirect_uri,
            "code": code,
        }
        if client_secret:
            token_payload["client_secret"] = client_secret

        token_res = requests.post("https://kauth.kakao.com/oauth/token", data=token_payload, timeout=10)
        token_res.raise_for_status()
        access_token = token_res.json()["access_token"]

        profile_res = requests.get(
            "https://kapi.kakao.com/v2/user/me",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10
        )
        profile_res.raise_for_status()
        profile = profile_res.json()
        kakao_account = profile.get("kakao_account", {})
        kakao_profile = kakao_account.get("profile", {})
        properties = profile.get("properties", {})
        finish_social_login(
            request,
            'kakao',
            str(profile["id"]),
            email=kakao_account.get("email", ""),
            nickname=kakao_profile.get("nickname") or properties.get("nickname", "")
        )
        return redirect(state_data.get("next") or "/")
    except requests.HTTPError as exc:
        detail = exc.response.text if exc.response is not None else str(exc)
        logger.warning("Kakao login HTTP error: %s", detail)
        return social_error_redirect('kakao', detail)
    except Exception as exc:
        logger.exception("Kakao login failed")
        return social_error_redirect('kakao', str(exc))


def google_login(request, next_url):
    client_id = getattr(settings, 'GOOGLE_CLIENT_ID', '')
    client_secret = getattr(settings, 'GOOGLE_CLIENT_SECRET', '')
    redirect_uri = get_social_redirect_uri(request, 'google')

    if not client_id or not client_secret:
        return redirect("/?social_error=google_config")

    if request.GET.get('error'):
        detail = request.GET.get('error_description') or request.GET.get('error')
        return social_error_redirect('google', detail)

    code = request.GET.get('code')
    state = request.GET.get('state')
    if not code:
        auth_params = {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": signed_state('google', next_url),
            "prompt": "select_account",
        }
        return redirect(f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(auth_params)}")

    try:
        state_data = load_signed_state(state, 'google')
        token_res = requests.post("https://oauth2.googleapis.com/token", data={
            "grant_type": "authorization_code",
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri,
            "code": code,
        }, timeout=10)
        token_res.raise_for_status()
        access_token = token_res.json()["access_token"]

        profile_res = requests.get(
            "https://www.googleapis.com/oauth2/v2/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10
        )
        profile_res.raise_for_status()
        profile = profile_res.json()
        finish_social_login(
            request,
            'google',
            profile["id"],
            email=profile.get("email", ""),
            nickname=profile.get("name", "")
        )
        return redirect(state_data.get("next") or "/")
    except requests.HTTPError as exc:
        detail = exc.response.text if exc.response is not None else str(exc)
        logger.warning("Google login HTTP error: %s", detail)
        return social_error_redirect('google', detail)
    except Exception as exc:
        logger.exception("Google login failed")
        return social_error_redirect('google', str(exc))
