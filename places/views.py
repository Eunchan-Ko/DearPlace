import os
import requests
import logging
from concurrent.futures import ThreadPoolExecutor
from django.shortcuts import render
from django.conf import settings
from django.db import close_old_connections
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view

from .models import Place, Theme, Heart
from .serializers import PlaceSerializer, ThemeSerializer, HeartSerializer
from groups.models import Group
from .utils import get_current_user, seed_database
from .user_func import search_rating
from courses.embeddings import queue_place_embedding

logger = logging.getLogger(__name__)

# Executor for background rating updates. Each worker thread keeps a reused
# headless Chrome driver (see user_func._get_driver), so worker count == max
# concurrent browsers. 3 balances throughput against memory.
rating_update_executor = ThreadPoolExecutor(max_workers=3)

def update_rating_in_background(place_id, place_name, place_url=None):
    try:
        logger.info(f"Starting background rating update for Place {place_id} ({place_name})")
        rating = search_rating(name=place_name, place_url=place_url)
        if rating is not None:
            Place.objects.filter(id=place_id).update(rating_avg=rating)
            logger.info(f"Successfully updated rating for Place {place_id} ({place_name}) to {rating}")
        else:
            # 평점을 찾지 못한 경우 rating_avg를 None(미조회)으로 유지한다
            logger.info(f"No rating found for Place {place_id} ({place_name}); leaving rating_avg as is")
    except Exception as e:
        logger.error(f"Failed to update rating for Place {place_id} ({place_name}): {e}")
    finally:
        close_old_connections()

# 1. HTML Page Renderers
def landing_page(request):
    seed_database()
    kakao_js_key = getattr(settings, 'KAKAO_JS_KEY', '')
    return render(request, 'places/landing.html', {'KAKAO_MAP_JS_KEY': kakao_js_key})


def search_page(request):
    seed_database()
    kakao_js_key = getattr(settings, 'KAKAO_JS_KEY', '')
    return render(request, 'places/search.html', {'KAKAO_MAP_JS_KEY': kakao_js_key})


# 2. Place search API
@api_view(['POST'])
def createPlace(request):
    search_keyword = request.data.get('searchKeyword')
    if not search_keyword:
        return Response({"error": "searchKeyword가 필요합니다."}, status=status.HTTP_400_BAD_REQUEST)
        
    sk_key = getattr(settings, 'SK_OPENAPI_KEY', '')
    url = "https://apis.openapi.sk.com/tmap/pois"
    params = {
        "version": 1,
        "searchKeyword": search_keyword,
        "searchType": "all",
        "searchtypCd": "A",
        "resCoordType": "WGS84GEO",
        "appKey": sk_key,
        "count": 30,
    }
    try:
        response = requests.get(url, params=params)
        if response.status_code != 200:
            return Response({
                "error": "SK openAPI 요청 실패",
                "status_code": response.status_code,
                "detail": response.text
            }, status=status.HTTP_400_BAD_REQUEST)
            
        place_data = response.json()
        poi_list = place_data.get('searchPoiInfo', {}).get('pois', {}).get('poi', [])
        if not poi_list:
            return Response({"message": "검색 결과가 없습니다."}, status=status.HTTP_404_NOT_FOUND)
        
        saved_places = []
        errors = []

        for poi in poi_list:
            # T-map의 대/중/소분류 데이터 추출
            upper_biz = poi.get('upperBizName', '')   # 예: 의료편의, 음식점
            middle_biz = poi.get('middleBizName', '') # 예: 의료시설, 한식, 카페/디저트
            lower_biz = poi.get('lowerBizName', '')   # 예: 종합병원, 커피전문점

            # 1차 필터링: 코스 장소와 무관한 대분류는 무조건 패스 (블랙리스트)
            BANNED_UPPER = {'의료편의', '공공기관', '교통시설', '금융기관', '교육기관', '기업업종'}
            if upper_biz in BANNED_UPPER:
                continue

            # 2차 필터링: 살아남은 대분류 중, 코스용 중분류만 정밀 타기팅 (화이트리스트)
            is_valid_date_spot = False
            
            if upper_biz == '음식점':
                # 음식점 대분류는 '패스트푸드' 같은 별도 제외 대상을 빼고는 대부분 코스로 적합
                if middle_biz not in {'패스트푸드기타'}: 
                    is_valid_date_spot = True
                    
            elif upper_biz == '생활편의':
                # 생활편의 중에서는 '카페/디저트'나 '쇼핑' 중 일부만 허용
                if middle_biz in {'카페', '음식점료품점', '제과/떡/한과'}:
                    is_valid_date_spot = True
                    
            elif upper_biz in {'문화오락', '관광여가'}:
                # 극장, 미술관, 공원, 유적지 등은 모두 좋은 코스 장소
                is_valid_date_spot = True

            # 코스 장소 조건에 맞지 않으면 저장하지 않고 스킵
            if not is_valid_date_spot:
                continue

            new_address_list = poi.get('newAddressList', {}).get('newAddress', [])
            if new_address_list:
                full_address = new_address_list[0].get('fullAddressRoad', '')
            else:
                full_address = f"{poi.get('upperAddrName', '')} {poi.get('middleAddrName', '')} {poi.get('lowerAddrName', '')} {poi.get('firstNo', '')}-{poi.get('secondNo', '')}".strip()
            category = poi.get('lowerBizName', '')
            
            if Place.objects.filter(address=full_address, category=category).exists():
                errors.append({
                    "poi_name": poi.get('name'),
                    "error_details": {"non_field_errors": ["이미 해당 주소와 동일한 카테고리가 존재합니다."]}
                })
                continue
                
            place_dict = {
                "name": poi.get('name'),
                "category": category,
                "address": full_address,
                "lattitude": poi.get('noorLat'),
                "longtitude": poi.get('noorLon'),
                "rating_avg": None,  # 비동기 평점 조회 전까지 None
            }

            serializer = PlaceSerializer(data=place_dict)
            if serializer.is_valid():
                place = serializer.save()
                rating_update_executor.submit(update_rating_in_background, place.id, poi.get('name'))
                queue_place_embedding(place.id)
                saved_places.append(serializer.data)
            else:
                errors.append({"poi_name": poi.get('name'), "error_details": serializer.errors})

        return Response({
            "message": f"총 {len(saved_places)}개의 장소가 성공적으로 저장되었습니다.",
            "saved_count": len(saved_places),
            "saved_data": saved_places,
            "failed_errors": errors
        }, status=status.HTTP_201_CREATED)
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def getPlaces(request):
    places = Place.objects.all()
    serializer = PlaceSerializer(places, many=True)
    return Response(serializer.data)


# 3. Heart favorites API
@api_view(['POST'])
def toggle_heart(request):
    user = get_current_user(request)
    if not user:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)

    place_id = request.data.get('place_id')
    place_data = request.data.get('place_data')
    active_group_id = request.session.get('active_group_id')
    
    active_group = None
    if active_group_id:
        try:
            active_group = Group.objects.get(id=active_group_id)
        except Group.DoesNotExist:
            pass
            
    place = None
    if place_id:
        try:
            place = Place.objects.get(id=place_id)
        except Place.DoesNotExist:
            pass
            
    if not place and place_data:
        name = place_data.get('name')
        address = place_data.get('address')
        place = Place.objects.filter(name=name, address=address).first()
        if not place:
            place = Place.objects.create(
                name=name,
                category=place_data.get('category', ''),
                address=address,
                lattitude=place_data.get('lattitude'),
                longtitude=place_data.get('longtitude'),
                kakao_place_url=place_data.get('naver_place_url', ''),
                # rating_avg는 비동기 평점 조회 전까지 None
            )
            rating_update_executor.submit(update_rating_in_background, place.id, name, place.kakao_place_url)
            queue_place_embedding(place.id)
            
    if not place:
        return Response({"error": "장소 정보가 없습니다."}, status=status.HTTP_400_BAD_REQUEST)
        
    heart = Heart.objects.filter(user=user, place=place, active_group=active_group).first()
    if heart:
        heart.delete()
        hearted = False
        message = "좋아요(Heart) 취소되었습니다."
    else:
        Heart.objects.create(user=user, place=place, active_group=active_group)
        hearted = True
        message = "좋아요(Heart) 등록되었습니다."
        
    return Response({
        "message": message,
        "hearted": hearted,
        "place": PlaceSerializer(place).data
    })


@api_view(['POST'])
def hide_heart(request):
    """좋아요한 장소를 마이페이지에서만 숨긴다(per-user soft delete).
    그룹 공유 지도/코스 생성 후보에는 그대로 남는다(Heart 행은 보존)."""
    user = get_current_user(request)
    if not user:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)
    place_id = request.data.get('place_id')
    if not place_id:
        return Response({"error": "장소 정보가 없습니다."}, status=status.HTTP_400_BAD_REQUEST)
    # 같은 장소에 그룹별로 여러 Heart가 있을 수 있으므로 모두 숨김 처리
    updated = Heart.objects.filter(user=user, place_id=place_id).update(is_hidden=True)
    if not updated:
        return Response({"error": "좋아요한 장소를 찾을 수 없습니다."}, status=status.HTTP_404_NOT_FOUND)
    return Response({"message": "마이페이지에서 숨겼습니다."})


@api_view(['GET'])
def get_user_hearts(request):
    user = get_current_user(request)
    if not user:
        return Response([], status=status.HTTP_200_OK)

    active_group_id = request.session.get('active_group_id')
    active_group = None
    if active_group_id:
        try:
            active_group = Group.objects.get(id=active_group_id)
        except Group.DoesNotExist:
            pass
            
    # ?personal=1 이면 활성 그룹과 무관하게 항상 개인 찜(active_group=None)만 반환한다.
    # (그룹 모드에서도 '내가 찜한 곳' 탭으로 개인 위시리스트를 보기 위함)
    personal_only = request.GET.get('personal') in ('1', 'true', 'True')

    hearts = Heart.objects.filter(user=user)
    if active_group and not personal_only:
        hearts = hearts.filter(active_group=active_group)
    else:
        # 솔로(혼자 가기) 모드 또는 personal 요청: 그룹과 공유되지 않는 개인 찜만 반환
        hearts = hearts.filter(active_group__isnull=True)

    serializer = HeartSerializer(hearts, many=True)
    return Response(serializer.data)


@api_view(['GET'])
def get_group_hearts(request):
    """현재 활성 그룹이 찜한 장소 목록(= 나를 포함한 참여중 구성원 전원의 그룹 찜을 합친 것).
    같은 그룹에 함께 속한 경우에만 조회 가능하며, 각 장소에 찜한 구성원(owners)과
    내가 찜했는지 여부(is_mine)를 함께 반환한다."""
    user = get_current_user(request)
    if not user:
        return Response([], status=status.HTTP_200_OK)

    active_group_id = request.session.get('active_group_id')
    if not active_group_id:
        return Response([], status=status.HTTP_200_OK)

    from groups.models import GroupMember
    # 본인이 해당 그룹의 참여중 구성원인지 확인
    if not GroupMember.objects.filter(
        group_id=active_group_id, user=user, status=GroupMember.STATUS_ACCEPTED
    ).exists():
        return Response([], status=status.HTTP_200_OK)

    member_ids = GroupMember.objects.filter(
        group_id=active_group_id, status=GroupMember.STATUS_ACCEPTED
    ).values_list('user_id', flat=True)
    if not member_ids:
        return Response([], status=status.HTTP_200_OK)

    # 해당 그룹 컨텍스트에서 구성원들(본인 포함)이 좋아요한 장소
    hearts = Heart.objects.filter(
        active_group_id=active_group_id, user_id__in=list(member_ids)
    ).select_related('place', 'user')

    # 같은 장소를 여러 구성원이 좋아요했을 수 있으므로 장소 단위로 합치고 owner를 모은다
    by_place = {}
    for h in hearts:
        entry = by_place.get(h.place_id)
        if entry is None:
            entry = {"place": PlaceSerializer(h.place).data, "owners": [], "is_mine": False}
            by_place[h.place_id] = entry
        entry["owners"].append({
            "id": h.user_id,
            "username": h.user.username,
            "nickname": h.user.nickname or "",
            "display_name": h.user.nickname or h.user.first_name or h.user.username,
        })
        if h.user_id == user.id:
            entry["is_mine"] = True

    return Response(list(by_place.values()))


@api_view(['POST'])
def get_or_create_place_rating(request):
    name = request.data.get('name')
    address = request.data.get('address')
    
    if not name or not address:
        return Response({"error": "name and address are required"}, status=status.HTTP_400_BAD_REQUEST)
        
    place = Place.objects.filter(name=name, address=address).first()
    if place:
        # 아직 평점이 조회되지 않은(None) 장소는 백그라운드 조회를 다시 시도한다
        if place.rating_avg is None:
            place_url = place.kakao_place_url or request.data.get('kakao_place_url', '')
            rating_update_executor.submit(update_rating_in_background, place.id, name, place_url)
        return Response({
            "exists": True,
            "rating_avg": place.rating_avg,
            "kakao_place_url": place.kakao_place_url
        })
    else:
        place = Place.objects.create(
            name=name,
            category=request.data.get('category', ''),
            address=address,
            lattitude=request.data.get('lattitude'),
            longtitude=request.data.get('longtitude'),
            kakao_place_url=request.data.get('kakao_place_url', ''),
            # rating_avg는 비동기 평점 조회 전까지 None
        )
        rating_update_executor.submit(update_rating_in_background, place.id, name, place.kakao_place_url)

        return Response({
            "exists": False,
            "rating_avg": place.rating_avg,  # None: 아직 평점 조회 전
            "kakao_place_url": place.kakao_place_url
        })
