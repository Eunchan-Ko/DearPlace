
from urllib.parse import urlencode

import logging
from pathlib import Path

import requests
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.core import signing
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import IntegrityError
from django.urls import reverse
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.shortcuts import redirect, render, get_object_or_404
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view

from groups.models import Group, GroupMember
from places.models import Heart
from places.serializers import PlaceSerializer
from places.utils import get_current_user
from .models import Friend

logger = logging.getLogger(__name__)

PROFILE_IMAGE_EXTENSIONS = ['jpg', 'jpeg', 'png', 'gif', 'webp']


def _profile_image_url(user):
    media_root = Path(settings.MEDIA_ROOT)
    for ext in PROFILE_IMAGE_EXTENSIONS:
        path = media_root / 'profile_images' / f'user_{user.id}.{ext}'
        if path.exists():
            return f'{settings.MEDIA_URL}profile_images/user_{user.id}.{ext}'
    return ''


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


def _nickname_exists(nickname, exclude_user=None):
    qs = get_user_model().objects.filter(nickname__iexact=nickname)
    if exclude_user:
        qs = qs.exclude(id=exclude_user.id)
    return qs.exists()


def _needs_nickname(user):
    nickname = (getattr(user, 'nickname', '') or '').strip()
    if not nickname:
        return True
    if user.username.startswith(('kakao_', 'google_')) and nickname == user.username:
        return True
    generic_names = {
        'Kakao 사용자', 'Google 사용자',
        'Kakao ?ъ슜??', 'Google ?ъ슜??',
    }
    return user.username.startswith(('kakao_', 'google_')) and (
        nickname in generic_names or nickname == (user.status or '').strip()
    )


@api_view(['GET'])
def check_nickname(request):
    nickname = (request.GET.get('nickname') or '').strip()
    if not nickname:
        return Response({"error": "닉네임을 입력해주세요."}, status=status.HTTP_400_BAD_REQUEST)

    user = get_current_user(request)
    exists = _nickname_exists(nickname, exclude_user=user)
    return Response({
        "nickname": nickname,
        "available": not exists,
        "message": "이미 사용 중인 닉네임입니다." if exists else "사용 가능한 닉네임입니다."
    })


@api_view(['POST'])
def set_nickname(request):
    user = get_current_user(request)
    if not user:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)

    nickname = (request.data.get('nickname') or '').strip()
    if not nickname:
        return Response({"error": "닉네임을 입력해주세요."}, status=status.HTTP_400_BAD_REQUEST)
    if _nickname_exists(nickname, exclude_user=user):
        return Response({"error": "이미 사용 중인 닉네임입니다."}, status=status.HTTP_400_BAD_REQUEST)

    user.nickname = nickname
    try:
        user.save(update_fields=['nickname'])
    except IntegrityError:
        return Response({"error": "이미 사용 중인 닉네임입니다."}, status=status.HTTP_400_BAD_REQUEST)

    request.session.pop('needs_nickname', None)
    return Response({
        "message": "닉네임이 설정되었습니다.",
        "user": serialize_user(user),
        "csrf_token": get_token(request)
    })


@api_view(['POST'])
def set_status(request):
    user = get_current_user(request)
    if not user:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)

    status_message = (request.data.get('status') or '').strip()
    if len(status_message) > 100:
        return Response({"error": "상태 메시지는 100자 이하로 입력해주세요."}, status=status.HTTP_400_BAD_REQUEST)

    user.status = status_message
    user.save(update_fields=['status'])
    return Response({
        "message": "상태 메시지가 변경되었습니다.",
        "user": serialize_user(user),
    })


@api_view(['POST'])
def set_profile_image(request):
    user = get_current_user(request)
    if not user:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)

    image = request.FILES.get('profile_image')
    if not image:
        return Response({"error": "프로필 사진을 선택해주세요."}, status=status.HTTP_400_BAD_REQUEST)
    if image.size > 5 * 1024 * 1024:
        return Response({"error": "프로필 사진은 5MB 이하만 업로드할 수 있습니다."}, status=status.HTTP_400_BAD_REQUEST)

    validator = FileExtensionValidator(allowed_extensions=PROFILE_IMAGE_EXTENSIONS)
    try:
        validator(image)
    except ValidationError:
        return Response({"error": "jpg, png, gif, webp 이미지만 업로드할 수 있습니다."}, status=status.HTTP_400_BAD_REQUEST)

    ext = image.name.rsplit('.', 1)[-1].lower()
    upload_dir = Path(settings.MEDIA_ROOT) / 'profile_images'
    upload_dir.mkdir(parents=True, exist_ok=True)
    for old_ext in PROFILE_IMAGE_EXTENSIONS:
        old_path = upload_dir / f'user_{user.id}.{old_ext}'
        if old_path.exists():
            old_path.unlink()

    target_path = upload_dir / f'user_{user.id}.{ext}'
    with target_path.open('wb+') as destination:
        for chunk in image.chunks():
            destination.write(chunk)

    return Response({
        "message": "프로필 사진이 변경되었습니다.",
        "user": serialize_user(user),
    })


@api_view(['POST'])
def signup_view(request):
    username = (request.data.get('username') or '').strip()
    nickname = (request.data.get('nickname') or '').strip()
    password = request.data.get('password')
    password_confirm = request.data.get('password_confirm')
    email = request.data.get('email', '')
    status_msg = request.data.get('status', '새로운 사용자')
    last_name = request.data.get('last_name', '')
    first_name = request.data.get('first_name', '')

    if not username or not nickname or not password or not password_confirm:
        return Response({"error": "아이디, 닉네임, 비밀번호, 비밀번호 확인은 모두 필수입니다."}, status=status.HTTP_400_BAD_REQUEST)

    if password != password_confirm:
        return Response({"error": "비밀번호가 일치하지 않습니다."}, status=status.HTTP_400_BAD_REQUEST)

    User = get_user_model()
    if User.objects.filter(username=username).exists():
        return Response({"error": "이미 존재하는 아이디입니다."}, status=status.HTTP_400_BAD_REQUEST)

    if _nickname_exists(nickname):
        return Response({"error": "이미 사용 중인 닉네임입니다."}, status=status.HTTP_400_BAD_REQUEST)

    try:
        user = User.objects.create_user(
            username=username,
            nickname=nickname,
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
    except IntegrityError:
        return Response({"error": "이미 사용 중인 닉네임입니다."}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@ensure_csrf_cookie
@api_view(['GET'])
def current_user(request):
    # SPA가 첫 부팅 시 이 엔드포인트를 호출하므로, 여기서 csrftoken 쿠키를 확실히 내려준다.
    # (이후 쓰기 요청에서 클라이언트가 쿠키를 읽어 X-CSRFToken 헤더로 전송)
    user = get_current_user(request)
    active_group_id = request.session.get('active_group_id')
    solo_mode = bool(request.session.get('solo_mode'))
    active_group = None

    if not user:
        return Response({
            "user": None,
            "active_group": None,
            "solo": False,
            "needs_nickname": False,
            "authenticated": False
        })

    if active_group_id:
        try:
            active_group = Group.objects.get(id=active_group_id)
        except Group.DoesNotExist:
            pass

    if not active_group and not solo_mode:
        # '혼자 가기' 모드가 아닐 때만 첫 참여중 그룹으로 자동 폴백
        member = GroupMember.objects.filter(user=user, status=GroupMember.STATUS_ACCEPTED).first()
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
        "solo": solo_mode and not active_group,
        "needs_nickname": _needs_nickname(user) or bool(request.session.get('needs_nickname')),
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

    member = GroupMember.objects.filter(user=user, status=GroupMember.STATUS_ACCEPTED).first()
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


# =====================================================================
# MyPage & Friends
# =====================================================================

def mypage_page(request, username):
    """domain.com/<username> 마이페이지 렌더링"""
    User = get_user_model()
    target = get_object_or_404(User, username=username)
    kakao_js_key = getattr(settings, 'KAKAO_JS_KEY', '')
    return render(request, 'accounts/mypage.html', {
        'profile_username': target.username,
        'KAKAO_MAP_JS_KEY': kakao_js_key,
    })


def _accepted_group_ids(user):
    """user가 참여중(accepted)인 그룹 id 집합"""
    return set(
        GroupMember.objects.filter(
            user=user, status=GroupMember.STATUS_ACCEPTED
        ).values_list('group_id', flat=True)
    )


def shares_accepted_group(viewer, target):
    """두 유저가 같은 그룹에 함께 참여(accepted)하고 있는지 여부"""
    if viewer is None or target is None:
        return False
    if viewer.id == target.id:
        return True
    return bool(_accepted_group_ids(viewer) & _accepted_group_ids(target))


def _friend_state(viewer, target):
    """viewer 입장에서 target과의 친구 관계 상태"""
    if viewer is None:
        return "anonymous"
    if viewer.id == target.id:
        return "self"
    return "friend" if Friend.is_friend(viewer, target) else "none"


def _get_user_by_nickname_or_username(identifier):
    User = get_user_model()
    identifier = (identifier or '').strip()
    try:
        return User.objects.get(nickname__iexact=identifier)
    except User.DoesNotExist:
        return get_object_or_404(User, username=identifier)


@api_view(['GET'])
def user_profile(request, username):
    """대상 유저의 프로필 + 현재 로그인 유저와의 관계 정보"""
    User = get_user_model()
    target = get_object_or_404(User, username=username)
    viewer = get_current_user(request)

    state = _friend_state(viewer, target)
    # 좋아요 장소는 같은 그룹에 함께 속한 경우에만 공개 (친구 추가만으로는 불가)
    can_view_hearts = (state == "self") or shares_accepted_group(viewer, target)

    return Response({
        "user": serialize_user(target),
        "relationship": {"state": state},
        "is_friend": state == "friend",
        "can_view_hearts": can_view_hearts,
        "shares_group": shares_accepted_group(viewer, target) and state != "self",
    })


@api_view(['GET'])
def user_liked_places(request, username):
    """대상 유저가 좋아요(Heart)한 장소 목록.
    본인 또는 같은 그룹에 함께 속한 구성원만 조회 가능."""
    User = get_user_model()
    target = get_object_or_404(User, username=username)
    viewer = get_current_user(request)

    is_self = viewer is not None and viewer.id == target.id
    if not is_self and not shares_accepted_group(viewer, target):
        return Response(
            {"error": "같은 그룹에 속한 구성원만 좋아요한 장소를 볼 수 있습니다."},
            status=status.HTTP_403_FORBIDDEN
        )

    # 마이페이지 목록에서만 숨긴 장소(is_hidden)는 제외한다.
    hearts = Heart.objects.filter(user=target, is_hidden=False).select_related('place').order_by('-created_at')
    # 동일 장소 중복 제거 (그룹별로 여러 Heart가 있을 수 있음)
    seen = set()
    places = []
    for h in hearts:
        if h.place_id in seen:
            continue
        seen.add(h.place_id)
        places.append(PlaceSerializer(h.place).data)

    return Response(places)


@api_view(['GET'])
def user_search(request):
    """아이디(username)로 유저 검색. 친구 추가 대상을 찾기 위함.
    각 결과에 현재 로그인 유저와의 친구 관계 상태를 함께 반환한다."""
    viewer = get_current_user(request)
    if not viewer:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)

    query = (request.GET.get('q') or '').strip()
    if not query:
        return Response([])

    User = get_user_model()
    matches = User.objects.filter(
        nickname__icontains=query
    ).exclude(id=viewer.id).order_by('nickname', 'username')[:10]

    results = []
    for target in matches:
        results.append({
            "user": serialize_user(target),
            "relationship": {"state": _friend_state(viewer, target)},
            "is_friend": Friend.is_friend(viewer, target),
        })
    return Response(results)


@api_view(['GET'])
def my_friends(request):
    """현재 로그인 유저의 친구 목록"""
    viewer = get_current_user(request)
    if not viewer:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)

    friends = Friend.objects.filter(owner=viewer).select_related('friend').order_by('friend__username')
    return Response({
        "friends": [serialize_user(f.friend) for f in friends],
    })


@api_view(['POST'])
def friend_add(request):
    """친구 추가 (상대 수락 불필요). body: {username}"""
    viewer = get_current_user(request)
    if not viewer:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)

    identifier = request.data.get('nickname') or request.data.get('username')
    if not identifier:
        return Response({"error": "username이 필요합니다."}, status=status.HTTP_400_BAD_REQUEST)

    target = _get_user_by_nickname_or_username(identifier)

    if target.id == viewer.id:
        return Response({"error": "자기 자신은 친구로 추가할 수 없습니다."}, status=status.HTTP_400_BAD_REQUEST)

    _, created = Friend.objects.get_or_create(owner=viewer, friend=target)
    if not created:
        return Response({"message": "이미 친구로 추가된 유저입니다."})
    return Response({"message": "친구로 추가했습니다."}, status=status.HTTP_201_CREATED)


@api_view(['POST'])
def friend_remove(request):
    """친구 삭제. body: {username}"""
    viewer = get_current_user(request)
    if not viewer:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)

    identifier = request.data.get('nickname') or request.data.get('username')
    if not identifier:
        return Response({"error": "username이 필요합니다."}, status=status.HTTP_400_BAD_REQUEST)

    target = _get_user_by_nickname_or_username(identifier)

    Friend.objects.filter(owner=viewer, friend=target).delete()
    return Response({"message": "친구를 삭제했습니다."})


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
    nickname = user.nickname or ''
    display_name = nickname or user.first_name or user.username
    return {
        "id": user.id,
        "username": user.username,
        "nickname": nickname,
        "display_name": display_name,
        "status": user.status,
        "total_points": user.total_points,
        "profile_image_url": _profile_image_url(user)
    }


def finish_social_login(request, provider, social_id, email='', nickname=''):
    User = get_user_model()
    username = f"{provider}_{social_id}"
    user, created = User.objects.get_or_create(
        username=username,
        defaults={
            'email': email,
            'nickname': None,
            'status': f'{provider.capitalize()} 사용자'
        }
    )
    if created:
        user.set_unusable_password()
        user.save(update_fields=['password'])

    login(request, user)
    if _needs_nickname(user):
        request.session['needs_nickname'] = True

    member = GroupMember.objects.filter(user=user, status=GroupMember.STATUS_ACCEPTED).first()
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
