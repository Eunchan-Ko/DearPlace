import os
import random
import json          # JSON 직렬화/역직렬화를 위해 필요
import requests      # 외부 API(Google Maps 등) 호출을 위해 필요
from django.shortcuts import render
from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view
from dotenv import load_dotenv

# OpenAI 라이브러리 추가
# from openai import OpenAI 

from .models import Course, CourseDetail, Review
from .serializers import CourseSerializer, ReviewSerializer
from places.models import Place, Theme, Heart
from places.serializers import PlaceSerializer
from groups.models import Group
from accounts.models import PointHistory
from places.utils import (
    get_current_user,
    get_route_distance_duration,
    get_personalized_title,
    get_personalized_description,
    get_custom_step_description,
    search_tmap_keyword,
    get_or_create_place_obj_from_poi,
    search_kakao_keyword,
    get_or_create_place_from_kakao,
    trigger_rescrape_async,
)

load_dotenv()

GMS_KEY = os.getenv("GMS_API_KEY")
GMS_URL = "https://gms.ssafy.io/gmsapi/api.openai.com/v1"
MODE = os.getenv("MODE", "GMS")

headers = {
    "Authorization": f"Bearer {GMS_KEY}",
    "Accept": "application/json",
}

gms_headers = {
    "Authorization": f"Bearer {GMS_KEY}",
    "Content-Type": "application/json",
    "Accept": "application/json",
}


def _as_bool(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in ('1', 'true', 'yes', 'on')
    return bool(value)


def _can_view_course(course, user):
    if course.is_public:
        return True
    if not user:
        return False
    return course.creator_id == user.id or course.saved_by.filter(id=user.id).exists()

# 1. HTML Page Renderer
def course_detail_page(request, course_id):
    kakao_js_key = getattr(settings, 'KAKAO_JS_KEY', '')
    return render(request, 'courses/course.html', {
        'course_id': course_id,
        'KAKAO_MAP_JS_KEY': kakao_js_key
    })


# 2. Get Course Detail API
@api_view(['GET'])
def get_course_detail(request, course_id):
    try:
        course = Course.objects.get(id=course_id)
    except Course.DoesNotExist:
        return Response({"error": "존재하지 않는 코스입니다."}, status=status.HTTP_404_NOT_FOUND)
    user = get_current_user(request)
    if not _can_view_course(course, user):
        return Response({"error": "비공개 코스는 저장한 본인만 확인할 수 있습니다."}, status=status.HTTP_403_FORBIDDEN)
    serializer = CourseSerializer(course, context={'user': user})
    data = serializer.data
    data["can_edit"] = bool(user and course.creator_id == user.id)
    data["is_saved"] = bool(user and course.saved_by.filter(id=user.id).exists())
    return Response(data)


# 2.5 Get Popular Courses API [NEW]
@api_view(['GET'])
def get_popular_courses(request):
    user = get_current_user(request)
    courses = Course.objects.filter(is_public=True).order_by('-id')[:12]
    serializer = CourseSerializer(courses, many=True, context={'user': user})
    return Response(serializer.data)


@api_view(['GET'])
def get_saved_courses(request):
    user = get_current_user(request)
    if not user:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)
    courses = Course.objects.filter(saved_by=user).exclude(creator=user).order_by('-created_at')
    serializer = CourseSerializer(courses, many=True, context={'user': user})
    return Response(serializer.data)


@api_view(['GET'])
def get_created_courses(request):
    user = get_current_user(request)
    if not user:
        return Response({"error": "濡쒓렇?몄씠 ?꾩슂?⑸땲??"}, status=status.HTTP_401_UNAUTHORIZED)
    courses = Course.objects.filter(creator=user).order_by('-created_at')
    serializer = CourseSerializer(courses, many=True, context={'user': user})
    return Response(serializer.data)


@api_view(['POST'])
def toggle_course_like(request, course_id):
    user = get_current_user(request)
    if not user:
        return Response({"error": "濡쒓렇?몄씠 ?꾩슂?⑸땲??"}, status=status.HTTP_401_UNAUTHORIZED)
    try:
        course = Course.objects.get(id=course_id)
    except Course.DoesNotExist:
        return Response({"error": "肄붿뒪瑜?李얠쓣 ???놁뒿?덈떎."}, status=status.HTTP_404_NOT_FOUND)
    if not _can_view_course(course, user):
        return Response({"error": "??肄붿뒪瑜?醫뗭븘???좏븷 沅뚰븳???놁뒿?덈떎."}, status=status.HTTP_403_FORBIDDEN)

    if course.saved_by.filter(id=user.id).exists():
        course.saved_by.remove(user)
        is_liked = False
    else:
        course.saved_by.add(user)
        is_liked = True

    return Response({
        "is_liked": is_liked,
        "like_count": course.saved_by.count()
    })


def clone_course_for_user(source_course, user):
    title = source_course.llm_title
    if not title.startswith('[내 저장] '):
        title = f"[내 저장] {title}"
    new_course = Course.objects.create(
        creator=user,
        group=None,
        theme=source_course.theme,
        llm_title=title,
        llm_description=source_course.llm_description,
        is_public=False,
    )
    prev_place = None
    for idx, detail in enumerate(source_course.details.all(), start=1):
        travel_time = 0
        if prev_place:
            travel_time, _ = get_route_distance_duration(prev_place, detail.place)
        CourseDetail.objects.create(
            course=new_course,
            place=detail.place,
            visit_order=idx,
            travel_time_from_prev=travel_time
        )
        prev_place = detail.place
    return new_course


@api_view(['POST'])
def clone_course(request, course_id):
    user = get_current_user(request)
    if not user:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)
    try:
        source_course = Course.objects.get(id=course_id)
    except Course.DoesNotExist:
        return Response({"error": "코스를 찾을 수 없습니다."}, status=status.HTTP_404_NOT_FOUND)
    can_copy = (
        source_course.is_public
        or source_course.creator_id == user.id
        or source_course.saved_by.filter(id=user.id).exists()
    )
    if not can_copy:
        return Response({"error": "이 코스를 저장할 권한이 없습니다."}, status=status.HTTP_403_FORBIDDEN)
    new_course = clone_course_for_user(source_course, user)
    return Response(CourseSerializer(new_course, context={'user': user}).data, status=status.HTTP_201_CREATED)


# 3. Update Course Steps and Recalculate Route API
@api_view(['POST'])
def update_course(request, course_id):
    user = get_current_user(request)
    try:
        course = Course.objects.get(id=course_id)
    except Course.DoesNotExist:
        return Response({"error": "존재하지 않는 코스입니다."}, status=status.HTTP_404_NOT_FOUND)
    if course.creator_id and (not user or course.creator_id != user.id):
        return Response({"error": "이 코스를 수정할 권한이 없습니다."}, status=status.HTTP_403_FORBIDDEN)

    if user and not course.creator_id:
        course.creator = user

    places_ids = request.data.get('places', []) # list of place ids in new order
    if not isinstance(places_ids, list):
        return Response({"error": "places는 장소 ID 목록이어야 합니다."}, status=status.HTTP_400_BAD_REQUEST)
        
    # Delete old details
    course.details.all().delete()
    
    # Rebuild details and recalculate route durations
    prev_place = None
    
    for idx, place_item in enumerate(places_ids):
        place = None
        if isinstance(place_item, dict):
            place = get_or_create_place_from_client_data(place_item)
        else:
            try:
                place = Place.objects.get(id=place_item)
            except (Place.DoesNotExist, ValueError, TypeError):
                place = None

        if not place:
            continue
            
        travel_time = 0
        if prev_place:
            travel_time, _ = get_route_distance_duration(prev_place, place)
            
        CourseDetail.objects.create(
            course=course,
            place=place,
            visit_order=idx + 1,
            travel_time_from_prev=travel_time
        )
        prev_place = place
        
    if 'is_public' in request.data:
        course.is_public = _as_bool(request.data.get('is_public'))
    course.save()
    # Refresh course details serializer
    serializer = CourseSerializer(course, context={'user': user})
    return Response({
        "message": "코스가 성공적으로 수정되었습니다.",
        "course": serializer.data
    }, status=status.HTTP_200_OK)


# 1. 이동 시간 확인 함수 (Google Distance Matrix API)
def get_travel_time_seconds(origin, destination):
    api_key = settings.GOOGLE_MAPS_API_KEY
    url = "https://maps.googleapis.com/maps/api/distancematrix/json"
    params = {
        'origins': f"{origin.latitude},{origin.longitude}",
        'destinations': f"{destination.latitude},{destination.longitude}",
        'mode': 'walking',
        'key': api_key
    }
    try:
        response = requests.get(url, params=params).json()
        return response['rows'][0]['elements'][0]['duration']['value'] # 초 단위
    except:
        return 99999 # 에러 시 큰 값 반환

# ── 코스 생성 설정/헬퍼 ──────────────────────────────────────────────
# 도보 20분(약 1.3km) 이내를 "가까운 장소"로 본다.
WALK_LIMIT_MIN = 20

# 평점 필터: 이미 조회된 평점이 이 값 미만이면 후보에서 제외한다.
# (rating_avg=None은 '미조회'이므로 필터하지 않고, 생성 후 rescrape를 비동기로 돌려 채운다)
MIN_RATING = 3.5

# 식사 슬롯: 카카오 검색어와 하루 중 시간(정렬용)을 정의한다.
# 검색어에 '아침/점심/저녁' 같은 시간 단어를 넣으면 그 단어가 상호명(예: "아침점심저녁")에
# 매칭돼 엉뚱한 지역 식당이 끌려오므로, 식사는 일반 '맛집'으로 검색하고 시간은 정렬에만 쓴다.
MEAL_DEFS = {
    '아침':  {'term': '맛집',     'hour': 8},
    '브런치': {'term': '브런치',   'hour': 11},
    '점심':  {'term': '맛집',     'hour': 12.5},
    '저녁':  {'term': '맛집',     'hour': 18.5},
    '야식':  {'term': '맛집',     'hour': 22},
}

# 비-식사 카테고리의 기본 시간대(정렬용). 목록에 없으면 DEFAULT를 쓴다.
CATEGORY_DAYPART = {
    '액티비티': 13.5, '명소': 14, '공원': 14, '산책': 14, '전시': 14.5,
    '카페': 15, '디저트': 15.5, '쇼핑': 16, '문화생활': 16.5,
    '전망': 20, '바/술집': 21,
}
DEFAULT_DAYPART = 14.5

# 코스에 부적합한 '배달/포장 전문' 등 방문 불가 업소를 거르는 키워드.
# (이름/카테고리 문자열에 포함되면 후보에서 제외 → LLM에도 전달되지 않음)
NON_VISITABLE_KEYWORDS = (
    '배달전문', '배달 전문', '배달만', '포장전문', '포장 전문',
    '공유주방', '고스트키친', '딜리버리', '배민', '요기요', '배달대행',
)


def _text_is_visitable(text):
    text = text or ''
    return not any(kw in text for kw in NON_VISITABLE_KEYWORDS)


def _doc_is_visitable(doc):
    """카카오 document가 방문 가능한 장소인지(배달/포장 전문이 아닌지) 판단."""
    return _text_is_visitable(f"{doc.get('place_name', '')} {doc.get('category_name', '')}")


def _has_coords(p):
    return p is not None and p.lattitude is not None and p.longtitude is not None


def _walk_minutes(p1, p2):
    """좌표가 모두 있을 때만 도보 시간(분)을 계산. 없으면 None(=알 수 없음)."""
    if not (_has_coords(p1) and _has_coords(p2)):
        return None
    try:
        duration, _ = get_route_distance_duration(p1, p2)
        return duration
    except Exception:
        return None


def _route_or_default(p1, p2):
    if _has_coords(p1) and _has_coords(p2):
        try:
            return get_route_distance_duration(p1, p2)
        except Exception:
            return 0, 0
    return 0, 0


def _slot_score(labels):
    """장소가 채우는 슬롯들 중 가장 이른 시간대를 정렬 키로 사용."""
    scores = []
    for label in labels:
        if label in MEAL_DEFS:
            scores.append(MEAL_DEFS[label]['hour'])
        elif label in CATEGORY_DAYPART:
            scores.append(CATEGORY_DAYPART[label])
    return min(scores) if scores else DEFAULT_DAYPART


def _build_course_places(pref_ids, candidates_by_id, candidate_slots, required_slots):
    """
    LLM이 제안한 순서(pref_ids, 이미 유효성 검증됨)를 우선 사용하되,
    요청된 모든 슬롯이 빠짐없이 채워지도록 후보에서 보강한다.
    연속 장소는 가능하면 도보 20분 이내로 유지한다.
    반환: 시간대 순으로 정렬된 Place 리스트. (절대 후보 밖의 장소를 만들지 않음)
    """
    chosen = []
    chosen_ids = set()
    covered = set()

    def can_walk(prev, p):
        if prev is None:
            return True
        m = _walk_minutes(prev, p)
        return m is None or m <= WALK_LIMIT_MIN

    # 1) LLM 선호 순서로 시드
    for pid in pref_ids:
        p = candidates_by_id.get(pid)
        if not p or pid in chosen_ids:
            continue
        prev = chosen[-1] if chosen else None
        if can_walk(prev, p):
            chosen.append(p)
            chosen_ids.add(pid)
            covered |= candidate_slots.get(pid, set())

    # 2) 누락된 슬롯 보강 (직전 장소에서 도보로 가까운 후보 우선)
    for slot in required_slots:
        if slot in covered:
            continue
        cands = [candidates_by_id[i] for i, labels in candidate_slots.items()
                 if slot in labels and i not in chosen_ids]
        if not cands:
            continue
        prev = chosen[-1] if chosen else None
        reachable = [c for c in cands if can_walk(prev, c)]
        pool = reachable or cands
        # 도보 거리 우선, 같으면 평점 높은 순으로 보강 후보를 고른다.
        pool.sort(key=lambda c: (
            (_walk_minutes(prev, c) if (prev is not None and _walk_minutes(prev, c) is not None) else 0),
            -(c.rating_avg or 0),
        ))
        pick = pool[0]
        chosen.append(pick)
        chosen_ids.add(pick.id)
        covered |= candidate_slots.get(pick.id, set())

    # 3) 그래도 비어있으면 아무 후보라도 하나
    if not chosen:
        any_p = next(iter(candidates_by_id.values()), None)
        if any_p:
            chosen.append(any_p)

    # 4) 하루 시간 흐름대로 정렬
    chosen.sort(key=lambda p: _slot_score(candidate_slots.get(p.id, set())))
    return chosen


# 2. AI 호출 함수 (GPT-4o-mini)
def call_ai_for_course(region, required_slots, places_data, people_type='', meeting_time='', user=None, group=None):
    from .models import LLMLog

    gms_key = getattr(settings, 'GMS_API_KEY', '')
    gms_url = "https://gms.ssafy.io/gmsapi/api.openai.com/v1"

    headers = {
        "Authorization": f"Bearer {gms_key}",
        "Accept": "application/json",
    }

    prompt = f"""
당신은 전문 코스 플래너입니다.
지역: {region}
만남 시간: {meeting_time or '미정'}
동행: {people_type or '미정'}
포함해야 할 구성요소: {', '.join(required_slots)}

[선택 가능한 장소 목록] — 아래 목록의 place_id 중에서만 선택하세요.
{json.dumps(places_data, ensure_ascii=False)}

규칙:
- 반드시 위 목록에 존재하는 place_id만 사용하세요. 목록에 없는 id는 절대 생성하지 마세요.
- 각 구성요소(식사/카테고리)를 최소 한 곳 이상 포함하세요.
- 배달/포장 전문점 등 직접 방문해 머물 수 없는 장소는 제외하세요.
- rating(평점) 값이 있으면 가능한 한 평점이 높은 장소를 우선 선택하세요.
- 연속한 장소는 서로 도보 20분(약 1.3km) 이내가 되도록 가까운 장소끼리 묶으세요.
- 만남 시간과 식사 시간대를 고려해 자연스러운 시간 순서로 배치하세요.
- 장소 개수는 구성요소 수에 맞춰 구성하세요.
- 동행({people_type or '함께'})에 어울리는 톤으로 제목과 설명을 작성하세요.

응답은 아래 JSON 형식으로만 반환하세요:
{{
    "course_title": "코스 이름",
    "course_description": "코스 설명",
    "steps": [
        {{"place_id": 0, "reason": "추천 이유"}}
    ]
}}
"""
    params = {
        "model": "gpt-4o-mini",
        "messages": [{"role": "system", "content": "너는 장소 추천 전문가야."},
                     {"role": "user", "content": prompt}],
        "response_format": {"type": "json_object"}
    }

    response_text = None
    success = False
    error_message = None

    try:
        response = requests.post(f"{gms_url}/chat/completions", headers=headers, json=params)
        response_text = response.text
        response.raise_for_status()

        result_json = response.json()
        result_content = result_json['choices'][0]['message']['content']
        parsed_result = json.loads(result_content)
        success = True
        return parsed_result
    except Exception as e:
        error_message = str(e)
        print(f"AI 호출 에러: {e}")
        return None
    finally:
        try:
            LLMLog.objects.create(
                user=user,
                group=group,
                region=region,
                categories=required_slots,
                places_data=places_data,
                prompt=prompt,
                response_text=response_text,
                success=success,
                error_message=error_message
            )
        except Exception as log_err:
            print(f"Failed to save LLM Log: {log_err}")


# 3. 메인 API 함수
def get_or_create_place_from_client_data(place_data):
    if not isinstance(place_data, dict):
        return None

    place_id = place_data.get('id')
    if place_id and not str(place_id).startswith('kakao_'):
        try:
            return Place.objects.get(id=place_id)
        except (Place.DoesNotExist, ValueError, TypeError):
            pass

    name = (place_data.get('name') or '').strip()
    address = (place_data.get('address') or '').strip()
    if not name or not address:
        return None

    place, _ = Place.objects.get_or_create(
        name=name,
        address=address,
        defaults={
            'category': (place_data.get('category') or '')[:50],
            'lattitude': place_data.get('lattitude'),
            'longtitude': place_data.get('longtitude'),
            'kakao_place_url': place_data.get('url') or place_data.get('kakao_place_url') or '',
        }
    )
    return place


@api_view(['POST'])
def generate_course_personalized(request):
    user = get_current_user(request)
    region = (request.data.get('region') or '').strip()
    categories = request.data.get('categories') or []
    meals = request.data.get('meals') or []
    people_type = request.data.get('people_type', '') or ''
    meeting_time = request.data.get('meeting_time', '') or ''
    group_id = request.data.get('group_id')
    selected_place_payloads = request.data.get('liked_places') or []
    selected_places = []

    if isinstance(selected_place_payloads, list):
        for place_data in selected_place_payloads:
            place = get_or_create_place_from_client_data(place_data)
            if place and place.id not in [p.id for p in selected_places]:
                selected_places.append(place)

    if not region and selected_places:
        address_parts = (selected_places[0].address or '').split()
        region = ' '.join(address_parts[:2]) if address_parts else selected_places[0].name

    if not region:
        return Response({"error": "지역 정보가 필요합니다."}, status=status.HTTP_400_BAD_REQUEST)

    # 요청된 구성요소(슬롯): 식사(시간 순) + 카테고리(사용자 순), 중복 제거
    required_slots = []
    for m in meals:
        if m in MEAL_DEFS and m not in required_slots:
            required_slots.append(m)
    for c in categories:
        if c and c not in required_slots:
            required_slots.append(c)
    if not required_slots:
        required_slots = ['맛집', '카페', '명소']

    # 그룹 정보 조회
    group = None
    if group_id:
        try:
            group = Group.objects.get(id=group_id)
        except (Group.DoesNotExist, ValueError, TypeError):
            group = None

    candidates_by_id = {}      # id -> Place
    candidate_slots = {}       # id -> set(슬롯 라벨)

    def add_candidate(place, label):
        if not place:
            return
        candidates_by_id[place.id] = place
        candidate_slots.setdefault(place.id, set()).add(label)

    # 지도에서 사용자가 직접 선택한 장소는 최우선 후보로 유지한다.
    for place in selected_places:
        add_candidate(place, required_slots[0])

    # 1) 카카오 키워드 검색으로 실제 장소 확보 (배달/포장 전문 업소는 제외).
    #    동일 검색어(예: 여러 식사 → '맛집')는 한 번만 호출하고 결과를 해당 슬롯들에 공유한다.
    query_to_slots = {}
    for slot in required_slots:
        term = MEAL_DEFS[slot]['term'] if slot in MEAL_DEFS else slot
        query_to_slots.setdefault(f"{region} {term}", []).append(slot)

    for query, slots in query_to_slots.items():
        for doc in search_kakao_keyword(query, size=15):
            if not _doc_is_visitable(doc):
                continue
            place = get_or_create_place_from_kakao(doc)
            for slot in slots:
                add_candidate(place, slot)

    # 2) DB에 있는 장소(그룹/사용자 좋아요, 지역 일치)를 후보로 병합
    db_qs = None
    if group:
        member_ids = group.members.values_list('user_id', flat=True)
        db_qs = Place.objects.filter(hearts__user_id__in=member_ids, address__icontains=region).distinct()
    elif user:
        db_qs = Place.objects.filter(hearts__user_id=user.id, address__icontains=region).distinct()
    if db_qs is not None:
        for place in db_qs[:20]:
            if not _text_is_visitable(f"{place.name} {place.category}"):
                continue
            matched = [s for s in required_slots if s not in MEAL_DEFS and s in (place.category or '')]
            add_candidate(place, matched[0] if matched else required_slots[0])

    # 2.5) 평점 필터: 이미 조회된 평점이 MIN_RATING 미만이면 제외 (미조회 None은 유지)
    for pid in list(candidates_by_id.keys()):
        rating = candidates_by_id[pid].rating_avg
        if rating is not None and rating < MIN_RATING:
            candidates_by_id.pop(pid)
            candidate_slots.pop(pid, None)

    # 3) 후보가 하나도 없으면 LLM을 호출하지 않는다 (place_id 환각 원천 차단)
    if not candidates_by_id:
        return Response(
            {"error": "해당 지역/카테고리의 장소를 찾지 못했어요. 다른 지역이나 카테고리로 다시 시도해 주세요."},
            status=status.HTTP_404_NOT_FOUND
        )

    # 미조회 평점이 있으면 rescrape_ratings.py를 비동기로 1회 실행해 다음 생성부터 평점 필터가 작동하게 한다.
    if any(p.rating_avg is None for p in candidates_by_id.values()):
        trigger_rescrape_async()

    # 4) LLM 전달용 데이터(좌표 포함)
    places_data = []
    for pid, p in candidates_by_id.items():
        places_data.append({
            "id": pid,
            "name": p.name,
            "category": p.category,
            "address": p.address,
            "lat": float(p.lattitude) if p.lattitude is not None else None,
            "lng": float(p.longtitude) if p.longtitude is not None else None,
            "rating": p.rating_avg,
            "slots": sorted(candidate_slots.get(pid, [])),
        })

    # 5) LLM 호출 (실패해도 결정론적 폴백으로 진행)
    try:
        ai_result = call_ai_for_course(
            region, required_slots, places_data,
            people_type=people_type, meeting_time=meeting_time,
            user=user, group=group
        )
    except Exception:
        ai_result = None

    # 6) LLM이 돌려준 place_id 검증 — 후보에 없는 id는 전부 폐기
    pref_ids = []
    reasons = {}
    steps = ai_result.get('steps') if isinstance(ai_result, dict) else None
    if isinstance(steps, list):
        for step in steps:
            try:
                pid = int(step.get('place_id'))
            except (TypeError, ValueError):
                continue
            if pid in candidates_by_id:
                if pid not in pref_ids:
                    pref_ids.append(pid)
                reasons.setdefault(pid, step.get('reason', ''))

    # 7) 최종 코스 구성 (LLM 선호 + 결정론적 슬롯 보강/동선)
    final_places = _build_course_places(pref_ids, candidates_by_id, candidate_slots, required_slots)
    if not final_places:
        return Response({"error": "코스를 구성하지 못했습니다."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    # 8) 제목/설명
    if isinstance(ai_result, dict) and ai_result.get('course_title'):
        title = ai_result['course_title']
        description = ai_result.get('course_description', '')
    else:
        title = f"{region} 맞춤 코스"
        description = f"{region}에서 {people_type or '함께'} 즐기는 추천 코스입니다."

    course = Course.objects.create(
        creator=user,
        group=group,
        llm_title=title,
        llm_description=description,
        is_public=_as_bool(request.data.get('is_public', False))
    )
    course_list = []
    prev_place = None
    for i, place in enumerate(final_places):
        travel_time, distance = _route_or_default(prev_place, place) if prev_place else (0, 0)
        CourseDetail.objects.create(
            course=course,
            place=place,
            visit_order=i + 1,
            travel_time_from_prev=travel_time
        )
        course_list.append({
            "step": i + 1,
            "place": PlaceSerializer(place).data,
            "travel_time_from_prev": travel_time,
            "distance_from_prev": distance,
            "description": reasons.get(place.id, '')
        })
        prev_place = place

    return Response({
        "course_id": course.id,
        "llm_title": course.llm_title,
        "llm_description": course.llm_description,
        "course": course_list,
        "result": ai_result
    }, status=status.HTTP_200_OK)



# 5. Review submission API
@api_view(['POST'])
def create_course_review(request):
    user = get_current_user(request)
    if not user:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)

    course_id = request.data.get('course_id')
    rating = request.data.get('rating')
    content = request.data.get('content')
    is_anonymous = request.data.get('is_anonymous', False)
    
    if not course_id or rating is None or not content:
        return Response({"error": "course_id, rating, content는 필수 입력 항목입니다."}, status=status.HTTP_400_BAD_REQUEST)
        
    try:
        course = Course.objects.get(id=course_id)
    except Course.DoesNotExist:
        return Response({"error": "존재하지 않는 코스입니다."}, status=status.HTTP_404_NOT_FOUND)
        
    review = Review.objects.create(
        course=course,
        user=user,
        is_anonymous=is_anonymous,
        rating=int(rating),
        content=content
    )

    # Record 1 Point for Text Review
    PointHistory.objects.create(
        user=user,
        amount=1,
        reason=f"코스 '{course.llm_title}' 후기 작성 보상"
    )
    user.total_points += 1
    user.save(update_fields=['total_points'])

    return Response(ReviewSerializer(review).data, status=status.HTTP_201_CREATED)


# 6. Legacy Course generator (standard/public)
@api_view(['POST'])
def generate_course(request):
    region = request.data.get('region')
    theme = request.data.get('theme')
    
    if not region:
        return Response({"error": "지역(region) 입력은 필수입니다."}, status=status.HTTP_400_BAD_REQUEST)
        
    # Get Places in the region
    region_places = Place.objects.filter(address__icontains=region)
    if not region_places.exists():
        return Response({"error": "해당 지역의 장소 데이터가 없습니다."}, status=status.HTTP_404_NOT_FOUND)
        
    # Filter by category
    cafes = region_places.filter(category__icontains="카페")
    restaurants = region_places.filter(category__icontains="식당")
    attractions = region_places.exclude(category__icontains="카페").exclude(category__icontains="식당")
    
    selected_attraction = attractions.first() if attractions.exists() else region_places.first()
    selected_cafe = cafes.first() if cafes.exists() else None
    selected_restaurant = restaurants.first() if restaurants.exists() else None
    
    course_list = []
    idx = 1
    
    if selected_attraction:
        course_list.append({
            "step": idx,
            "type": "명소",
            "time": "14:00",
            "place": PlaceSerializer(selected_attraction).data,
            "travel_time_from_prev": 0,
            "distance_from_prev": 0,
            "description": f"인기 명소 {selected_attraction.name}을 방문합니다."
        })
        idx += 1
        
    if selected_cafe:
        travel_time = 0
        if selected_attraction:
            travel_time, _ = get_route_distance_duration(selected_attraction, selected_cafe)
        course_list.append({
            "step": idx,
            "type": "카페",
            "time": "16:30",
            "place": PlaceSerializer(selected_cafe).data,
            "travel_time_from_prev": travel_time,
            "distance_from_prev": 0,
            "description": f"아늑한 카페 {selected_cafe.name}에서 티타임을 가집니다."
        })
        idx += 1
        
    if selected_restaurant:
        travel_time = 0
        prev_place = selected_cafe if selected_cafe else selected_attraction
        if prev_place:
            travel_time, _ = get_route_distance_duration(prev_place, selected_restaurant)
        course_list.append({
            "step": idx,
            "type": "맛집",
            "time": "19:00",
            "place": PlaceSerializer(selected_restaurant).data,
            "travel_time_from_prev": travel_time,
            "distance_from_prev": 0,
            "description": f"맛있는 식사 장소 {selected_restaurant.name}에서 저녁 식사를 합니다."
        })
        
    theme_obj = Theme.objects.filter(name__icontains=theme).first() if theme else None
    user = get_current_user(request)
    course_instance = Course.objects.create(
        creator=user,
        group=None,
        theme=theme_obj,
        llm_title=f"{region} 일반 추천 코스",
        llm_description="일반적으로 추천하는 코스입니다.",
        is_public=_as_bool(request.data.get('is_public', False))
    )
    for c_step in course_list:
        CourseDetail.objects.create(
            course=course_instance,
            place=Place.objects.get(id=c_step["place"]["id"]),
            visit_order=c_step["step"],
            travel_time_from_prev=c_step["travel_time_from_prev"]
        )
        
    return Response({
        "course_id": course_instance.id,
        "llm_title": course_instance.llm_title,
        "llm_description": course_instance.llm_description,
        "region": region,
        "theme": theme,
        "course": course_list
    })
