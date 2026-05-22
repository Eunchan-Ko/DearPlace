import os
import random
import requests
from math import radians, cos, sin, asin, sqrt

from django.shortcuts import render
from django.conf import settings
from django.contrib.auth import get_user_model
from places.models import Place, Theme, RouteCache
from groups.models import Group, GroupMember

sk_openAPI_key = getattr(settings, 'SK_OPENAPI_KEY', '')

# Helper to seed database with initial test users, themes, and couples group
def seed_database():
    User = get_user_model()
    
    # 1. Seed users
    u1, _ = User.objects.get_or_create(username='cheolsu', defaults={
        'email': 'cheolsu@example.com',
        'status': '활기찬 철수'
    })
    if _:
        u1.set_password('password')
        u1.save()
        
    u2, _ = User.objects.get_or_create(username='minji', defaults={
        'email': 'minji@example.com',
        'status': '행복한 민지'
    })
    if _:
        u2.set_password('password')
        u2.save()
        
    # 2. Seed themes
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
        
    # 3. Seed a group for Cheolsu & Minji
    g, created = Group.objects.get_or_create(name="철수와 민지의 성수동 데이트 💖", defaults={"type": "couple"})
    if created:
        GroupMember.objects.get_or_create(group=g, user=u1, defaults={"role": "leader"})
        GroupMember.objects.get_or_create(group=g, user=u2, defaults={"role": "member"})


# Helper to fetch or switch simulated user in local test mode
def get_current_user(request):
    User = get_user_model()
    user_id = request.session.get('simulated_user_id')
    if user_id:
        try:
            return User.objects.get(id=user_id)
        except User.DoesNotExist:
            pass
            
    user = User.objects.first()
    if not user:
        seed_database()
        user = User.objects.first()
        
    if user:
        request.session['simulated_user_id'] = user.id
    return user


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
    emoji = "💖" if theme == 'default' else "🌿" if theme == 'healing' else "🏃" if theme == 'activity' else "🎨"
    theme_kor = "달콤설렘" if theme == 'default' else "여유힐링" if theme == 'healing' else "액티비티" if theme == 'activity' else "감성문화"
    if heart_count > 0:
        return f"{region} {theme_kor} 맞춤 코스! 나의 찜 장소 {heart_count}곳 반영 {emoji}"
    return f"{region} {theme_kor} 추천 데이트 코스 {emoji}"


def get_personalized_description(region, theme, places_in_order):
    heart_places = [p[0].name for p in places_in_order if p[2] == "Heart"]
    theme_desc = "로맨틱한 분위기가 느껴지는" if theme == 'default' else "지친 일상에서 힐링할 수 있는" if theme == 'healing' else "신나고 활동적인 재미가 가득한" if theme == 'activity' else "지적이고 예술적인 취향을 가득 담은"
    if heart_places:
        return f"이용자님이 좋아한 장소인 '{', '.join(heart_places)}'를 포함하여 구성한 초개인화 데이트 코스입니다. {theme_desc} 동선으로 설계되었습니다."
    return f"{region} 지역의 인기 명소들을 연결하여 구성한 {theme_desc} AI 추천 데이트 코스입니다."


def get_custom_step_description(type_name, name, source):
    if source == "Heart":
        return f"이용자님이 직접 찜한 장소 '{name}' 입니다. 소중한 취향이 반영되었습니다."
    if type_name == "명소":
        return f"데이트의 활력을 더해줄 인기 명소 '{name}' 입니다."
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
                rating_avg=0.0
            )
        except Exception:
            pass
    return place
