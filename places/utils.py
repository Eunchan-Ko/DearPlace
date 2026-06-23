import os
import sys
import random
import subprocess
import threading
import requests
from math import radians, cos, sin, asin, sqrt

from django.shortcuts import render
from django.conf import settings
from django.contrib.auth import get_user_model
from places.models import Place, Theme, RouteCache
from groups.models import Group, GroupMember

sk_openAPI_key = getattr(settings, 'SK_OPENAPI_KEY', '')

# rescrape_ratings.py 비동기 실행 디바운스용 상태
_rescrape_lock = threading.Lock()
_rescrape_proc = None


def trigger_rescrape_async(limit=30, delay=0.5):
    """
    평점 미조회(None/0.0) 장소를 rescrape_ratings.py로 다시 스크래핑한다.
    detached 자식 프로세스로 1회 실행하며, 요청을 블로킹하지 않는다.
    이미 실행 중인 작업이 있으면 새로 띄우지 않는다(중복 크롬 방지).
    """
    global _rescrape_proc
    with _rescrape_lock:
        if _rescrape_proc is not None and _rescrape_proc.poll() is None:
            return False  # 아직 이전 작업이 돌고 있음
        script = os.path.join(settings.BASE_DIR, 'rescrape_ratings.py')
        if not os.path.exists(script):
            return False
        try:
            _rescrape_proc = subprocess.Popen(
                [sys.executable, script, '--limit', str(limit), '--delay', str(delay)],
                cwd=str(settings.BASE_DIR),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
        except Exception:
            return False

# Helper to seed shared reference data.
def seed_database():
    themes_data = [
        {"name": "설렘 가득 (기본)", "icon_url": "sparkles", "ai_prompt_weight": 1.0},
        {"name": "여유 & 힐링", "icon_url": "trees", "ai_prompt_weight": 1.2},
        {"name": "액티비티", "icon_url": "target", "ai_prompt_weight": 1.5},
        {"name": "예술 & 문화", "icon_url": "palette", "ai_prompt_weight": 1.3},
    ]
    for td in themes_data:
        Theme.objects.get_or_create(name=td["name"], defaults={
            "icon_url": td["icon_url"],
            "ai_prompt_weight": td["ai_prompt_weight"]
        })


# Helper to fetch the currently authenticated user.
def get_current_user(request):
    if request.user.is_authenticated:
        return request.user
    return None


# Haversine distance calculator
def haversine(lon1, lat1, lon2, lat2):
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a))
    r = 6371000  # Earth radius in meters
    return c * r


# Route caching helper
def get_route_distance_duration(p1, p2):
    cache = RouteCache.objects.filter(start_place=p1, end_place=p2).first()
    if cache:
        return cache.duration, cache.distance
        
    lat1, lon1 = float(p1.lattitude), float(p1.longtitude)
    lat2, lon2 = float(p2.lattitude), float(p2.longtitude)
    
    distance = haversine(lon1, lat1, lon2, lat2)
    # Walking speed 4 km/h = 1.11 m/s. Return duration in minutes.
    duration = int(distance / 1.11 / 60)
    if duration < 3:
        duration = 3
        
    try:
        RouteCache.objects.create(
            start_place=p1,
            end_place=p2,
            distance=distance,
            duration=duration
        )
    except Exception:
        pass
    return duration, distance


# Custom Title & Description Templates
def get_personalized_title(region, theme, heart_count):
    emoji = "✨" if theme == 'default' else "🌿" if theme == 'healing' else "🏃" if theme == 'activity' else "🎨"
    theme_kor = "기본추천" if theme == 'default' else "여유힐링" if theme == 'healing' else "액티비티" if theme == 'activity' else "감성문화"
    if heart_count > 0:
        return f"{region} {theme_kor} 맞춤 코스! 나의 찜 장소 {heart_count}곳 반영 {emoji}"
    return f"{region} {theme_kor} 추천 코스 {emoji}"


def get_personalized_description(region, theme, places_in_order):
    heart_places = [p[0].name for p in places_in_order if p[2] == "Heart"]
    theme_desc = "부담 없이 둘러보기 좋은" if theme == 'default' else "지친 일상에서 힐링할 수 있는" if theme == 'healing' else "신나고 활동적인 재미가 가득한" if theme == 'activity' else "지적이고 예술적인 취향을 가득 담은"
    if heart_places:
        return f"이용자님이 좋아한 장소인 '{', '.join(heart_places)}'를 포함하여 구성한 초개인화 코스입니다. {theme_desc} 동선으로 설계되었습니다."
    return f"{region} 지역의 인기 명소들을 연결하여 구성한 {theme_desc} AI 추천 코스입니다."


def get_custom_step_description(type_name, name, source):
    if source == "Heart":
        return f"이용자님이 직접 찜한 장소 '{name}' 입니다. 소중한 취향이 반영되었습니다."
    if type_name == "명소":
        return f"코스의 활력을 더해줄 인기 명소 '{name}' 입니다."
    elif type_name == "카페":
        return f"함께 여유로운 티타임을 가질 수 있는 카페 '{name}' 입니다."
    return f"기분 좋은 식사를 함께 할 맛집 '{name}' 입니다."


# Tmap keyword search helper
def search_tmap_keyword(keyword, api_key):
    url = "https://apis.openapi.sk.com/tmap/pois"
    params = {
        "version": 1,
        "searchKeyword": keyword,
        "searchType": "all",
        "searchtypCd": "A",
        "resCoordType": "WGS84GEO",
        "appKey": api_key,
        "count": 15,
    }
    try:
        response = requests.get(url, params=params)
        if response.status_code == 200:
            data = response.json()
            return data.get('searchPoiInfo', {}).get('pois', {}).get('poi', [])
    except Exception:
        pass
    return []


# Kakao Local keyword search helper
def search_kakao_keyword(query, size=15):
    """
    카카오 로컬 키워드 검색 API로 장소를 조회한다.
    실패 시 빈 리스트를 반환한다(예외를 밖으로 던지지 않음).
    각 document: id, place_name, category_name, category_group_name,
    address_name, road_address_name, x(경도), y(위도), place_url
    """
    # 로컬(키워드 검색)은 로그인용 키와 앱이 다를 수 있어 전용 키를 사용한다.
    api_key = getattr(settings, 'KAKAO_LOCAL_API_KEY', '') or getattr(settings, 'KAKAO_REST_API_KEY', '')
    if not api_key or not query:
        return []
    url = "https://dapi.kakao.com/v2/local/search/keyword.json"
    headers = {"Authorization": f"KakaoAK {api_key}"}
    params = {"query": query, "size": size}
    try:
        response = requests.get(url, headers=headers, params=params, timeout=5)
        if response.status_code == 200:
            return response.json().get('documents', [])
    except Exception:
        pass
    return []


# 카카오 document -> Place 변환/생성 (name+address 기준 dedup)
def get_or_create_place_from_kakao(doc):
    if not doc:
        return None
    name = doc.get('place_name')
    if not name:
        return None
    address = doc.get('road_address_name') or doc.get('address_name') or ''

    # category_group_name이 비어있으면 category_name의 마지막 세그먼트를 사용
    category = doc.get('category_group_name') or ''
    if not category:
        category_name = doc.get('category_name', '')
        if category_name:
            category = category_name.split('>')[-1].strip()

    place = Place.objects.filter(name=name, address=address).first()
    if not place:
        try:
            place = Place.objects.create(
                name=name,
                category=category,
                address=address,
                lattitude=doc.get('y'),   # 위도
                longtitude=doc.get('x'),  # 경도
                kakao_place_url=doc.get('place_url', ''),
                # rating_avg는 비동기 평점 조회 전까지 None으로 둔다
            )
        except Exception:
            place = Place.objects.filter(name=name, address=address).first()
    return place


# POI convert helper
def get_or_create_place_obj_from_poi(poi):
    if not poi:
        return None
    new_address_list = poi.get('newAddressList', {}).get('newAddress', [])
    if new_address_list:
        full_address = new_address_list[0].get('fullAddressRoad', '')
    else:
        full_address = f"{poi.get('upperAddrName', '')} {poi.get('middleAddrName', '')} {poi.get('lowerAddrName', '')} {poi.get('firstNo', '')}-{poi.get('secondNo', '')}".strip()
    
    category = poi.get('lowerBizName', '')
    name = poi.get('name')
    
    place = Place.objects.filter(name=name, address=full_address).first()
    if not place:
        try:
            place = Place.objects.create(
                name=name,
                category=category,
                address=full_address,
                lattitude=poi.get('noorLat'),
                longtitude=poi.get('noorLon'),
                # rating_avg는 비동기 평점 조회 전까지 None으로 둔다
            )
        except Exception:
            pass
    return place
