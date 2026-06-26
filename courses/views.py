import os
import random
import json          # JSON 직렬화/역직렬화를 위해 필요
import requests      # 외부 API(Google Maps 등) 호출을 위해 필요
from collections import Counter
from django.shortcuts import render
from django.conf import settings
from django.db.models import Count
from django.core.paginator import Paginator
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view
from dotenv import load_dotenv

# OpenAI 라이브러리 추가
# from openai import OpenAI 

from .models import Course, CourseDetail, Review, CourseView
from .serializers import CourseSerializer, CourseCardSerializer, ReviewSerializer
from .embeddings import queue_course_embedding
from .recommend import recommend_courses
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


def popular_courses_page(request):
    return render(request, 'courses/popular_courses.html')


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


def _popular_context(user, courses):
    """카드 직렬화 컨텍스트. 내가 저장한 코스 id를 한 번의 쿼리로 모아
    is_liked 계산의 코스별 N+1(.exists())을 제거한다."""
    liked_ids = set()
    if user and courses:
        liked_ids = set(
            Course.objects.filter(
                id__in=[c.id for c in courses], saved_by=user
            ).values_list('id', flat=True)
        )
    return {'user': user, 'liked_ids': liked_ids}


# 2.5 Get Popular Courses API [NEW]
@api_view(['GET'])
def get_popular_courses(request):
    """공개 코스를 좋아요 많은 순으로 반환.

    - ``?page=N`` 이 있으면 페이지네이션 응답({results, count, has_next, ...}) — 전체보기 페이지용.
    - 없으면 기존처럼 ``?limit=`` 기반 배열 — 홈 strip 하위호환.

    어느 경로든 details/creator는 prefetch/select_related로, like_count는 annotate로,
    is_liked는 단일 쿼리 집합으로 계산해 코스 수에 비례하던 N+1을 없앤다.
    카드에 불필요한 reviews는 경량 CourseCardSerializer에서 아예 제외한다."""
    user = get_current_user(request)

    base_qs = (
        Course.objects.filter(is_public=True)
        .annotate(like_total=Count('saved_by'))
        .select_related('creator')
        .prefetch_related('details__place')
        .order_by('-like_total', '-id')
    )

    page_param = request.GET.get('page')
    if page_param is not None:
        try:
            page_num = max(1, int(page_param))
        except (TypeError, ValueError):
            page_num = 1
        try:
            page_size = int(request.GET.get('page_size', '12'))
        except (TypeError, ValueError):
            page_size = 12
        page_size = max(1, min(page_size, 48))

        paginator = Paginator(base_qs, page_size)
        page_obj = paginator.get_page(page_num)
        courses = list(page_obj.object_list)
        serializer = CourseCardSerializer(
            courses, many=True, context=_popular_context(user, courses)
        )
        return Response({
            'results': serializer.data,
            'count': paginator.count,
            'page': page_obj.number,
            'page_size': page_size,
            'num_pages': paginator.num_pages,
            'has_next': page_obj.has_next(),
            'has_previous': page_obj.has_previous(),
        })

    try:
        limit = int(request.GET.get('limit', '5'))
    except (TypeError, ValueError):
        limit = 5
    courses = list(base_qs[:limit] if limit > 0 else base_qs)
    serializer = CourseCardSerializer(
        courses, many=True, context=_popular_context(user, courses)
    )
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
    courses = Course.objects.filter(creator=user, is_hidden=False).order_by('-created_at')
    serializer = CourseSerializer(courses, many=True, context={'user': user})
    return Response(serializer.data)


@api_view(['POST'])
def hide_course(request, course_id):
    """내가 만든 코스를 마이페이지 '내가 만든 코스'에서만 숨긴다(per-user soft delete).
    인기/추천/남이 저장한 목록에는 그대로 노출된다(Course 행 보존)."""
    user = get_current_user(request)
    if not user:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)
    try:
        course = Course.objects.get(id=course_id)
    except Course.DoesNotExist:
        return Response({"error": "코스를 찾을 수 없습니다."}, status=status.HTTP_404_NOT_FOUND)
    if course.creator_id != user.id:
        return Response({"error": "본인이 만든 코스만 삭제할 수 있습니다."}, status=status.HTTP_403_FORBIDDEN)
    course.is_hidden = True
    course.save(update_fields=['is_hidden'])
    return Response({"message": "마이페이지에서 숨겼습니다."})


@api_view(['GET'])
def recommended_courses(request):
    """'나를 위한 추천 코스' — 사용자 취향 벡터 기반 추천(신호 없으면 인기 코스로 폴백)."""
    user = get_current_user(request)
    try:
        limit = int(request.GET.get('limit', '6'))
    except (TypeError, ValueError):
        limit = 6
    limit = max(1, min(limit, 20))
    return Response(recommend_courses(user, limit=limit))


@api_view(['POST'])
def track_course_view(request, course_id):
    """코스 상세를 '구경'했음을 기록한다(추천 신호). 비로그인은 조용히 무시."""
    user = get_current_user(request)
    if not user:
        return Response({"ok": False})
    try:
        course = Course.objects.get(id=course_id)
    except Course.DoesNotExist:
        return Response({"error": "코스를 찾을 수 없습니다."}, status=status.HTTP_404_NOT_FOUND)
    CourseView.objects.update_or_create(user=user, course=course)
    return Response({"ok": True})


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
            travel_time, _ = _route_or_default(prev_place, detail.place)
        CourseDetail.objects.create(
            course=new_course,
            place=detail.place,
            visit_order=idx,
            travel_time_from_prev=travel_time
        )
        prev_place = detail.place
    queue_course_embedding(new_course.id)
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

    # 기존 detail을 지우고, 새 순서로 detail을 재구성하며 이동 시간을 다시 계산한다.
    _rebuild_course_details(course, places_ids)

    if 'is_public' in request.data:
        course.is_public = _as_bool(request.data.get('is_public'))
    course.save()
    # 장소 구성/제목이 바뀌었으니 임베딩을 다시 생성한다.
    queue_course_embedding(course.id)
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
    '카페': 15, '디저트': 15.5, '테마카페': 15.5, '쇼핑': 16, '문화생활': 16.5,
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


# '테마/이색 카페' 유형 — 일반 '카페' 코스에는 넣지 않고, 사용자가 명시적으로
# 테마카페를 선택한 경우에만 해당 유형을 검색해 후보로 포함한다.
# term: 카카오 검색어 / keywords: 이름·카테고리에 포함되면 해당 유형으로 판단(검색/제외 공용).
THEME_CAFE_TYPES = {
    '사주/타로':  {'term': '사주카페',    'keywords': ('사주', '타로', '운세', '점집')},
    '애견':      {'term': '애견카페',    'keywords': ('애견', '강아지', '반려견', '반려동물', '댕댕')},
    '고양이':    {'term': '고양이카페',  'keywords': ('고양이', '냥이', '고냥')},
    '이색동물':  {'term': '동물카페',    'keywords': ('라쿤', '미어캣', '파충류', '앵무', '동물카페')},
    '보드게임':  {'term': '보드게임카페', 'keywords': ('보드게임', '보드 게임')},
    '방탈출':    {'term': '방탈출카페',  'keywords': ('방탈출',)},
    '만화':      {'term': '만화카페',    'keywords': ('만화카페', '만화방')},
    '키즈':      {'term': '키즈카페',    'keywords': ('키즈카페', '키즈',)},
    '룸/멀티방': {'term': '룸카페',      'keywords': ('룸카페', '멀티방')},
}
# 전체 테마카페 키워드(제외 판단용)
THEME_CAFE_KEYWORDS = tuple(kw for info in THEME_CAFE_TYPES.values() for kw in info['keywords'])


def _is_blocked_theme_cafe(text, allowed_keywords):
    """text가 사용자가 '선택하지 않은' 테마/이색 카페를 가리키면 True (코스에서 제외 대상)."""
    text = text or ''
    return any(kw in text for kw in THEME_CAFE_KEYWORDS if kw not in allowed_keywords)


# '다음 장소' 추천 시 동선 흐름상 자연스러운 카테고리(선호 순).
# 음식점만 반복 추천되지 않도록, 현재 코스에 아직 없는 카테고리를 우선 검색하는 데 쓴다.
NEXT_FLOW_CATEGORIES = ['카페', '명소', '전시', '디저트', '공원', '맛집', '바/술집']

# 장소 이름+카테고리 문자열을 코스 흐름상 거친 카테고리로 분류(다양성 판단용).
# 카카오 카페 카테고리는 "음식점 > 카페 …"라 '음식점'을 포함하므로 카페를 먼저 검사한다.
_COARSE_CATEGORY_BUCKETS = (
    ('카페',   ('카페', '커피', '디저트', '베이커리', '브런치', '빙수')),
    ('맛집',   ('음식점', '맛집', '한식', '중식', '일식', '양식', '분식', '레스토랑', '고기', '국밥', '회', '뷔페')),
    ('바/술집', ('술집', '바', '포차', '주점', '와인', '맥주', '칵테일', 'pub', 'bar')),
    ('전시',   ('전시', '갤러리', '미술', '박물')),
    ('명소',   ('명소', '관광', '공원', '전망', '문화', '랜드마크', '하천', '거리')),
)


def _coarse_category(text):
    """장소 이름+카테고리를 코스 흐름상 거친 카테고리로 분류(매칭 없으면 None)."""
    text = (text or '').lower()
    for bucket, kws in _COARSE_CATEGORY_BUCKETS:
        if any(kw.lower() in text for kw in kws):
            return bucket
    return None


# 사용자가 '다음 장소' 종류를 카페/식당 계열로 고른 경우, 카카오가 카페를
# "음식점 > 카페"로 분류해 '맛집' 검색·찜 후보에 섞여 들어오는 것을 막기 위한 매핑.
# _coarse_category는 '카페'를 '맛집'보다 먼저 검사하므로 카페↔식당 구분은 신뢰할 수 있다.
# 반면 바/술집은 "음식점 > 술집"이라 '맛집'으로 잡히는 한계가 있어 엄격 필터 대상에서 제외한다.
STRICT_NEXT_CATEGORY_COARSE = {
    '맛집': '맛집', '음식점': '맛집', '식당': '맛집',
    '카페': '카페', '디저트': '카페',
}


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


# 요청 슬롯을 _coarse_category가 내는 거친 분류로 매핑(카테고리별 중복 상한 계산용).
# 식사 슬롯은 모두 '맛집'으로 본다. 매핑에 없으면 None → 상한 미적용(보수적).
_SLOT_COARSE_MAP = {
    '카페': '카페', '디저트': '카페', '테마카페': '카페',
    '맛집': '맛집',
    '바/술집': '바/술집',
    '전시': '전시',
    '명소': '명소', '공원': '명소', '산책': '명소', '전망': '명소',
}


def _slot_to_coarse(slot):
    if slot in MEAL_DEFS:
        return '맛집'
    return _SLOT_COARSE_MAP.get(slot)


# 술집/주점 등 음주 업소 — 코스에서 '저녁' 시간대로 배치해 낮술 동선을 막는다.
# 카카오 카테고리가 "음식점 > 술집 > ..."이라 _coarse_category가 '맛집'으로 잡는 한계를 보완한다.
# 오탐을 줄이려 '바'·'와인'·'맥주' 같은 모호한 단어는 빼고 구체적 키워드만 쓴다(이름+카테고리 검사).
_BAR_KEYWORDS = ('술집', '주점', '호프', '포차', '포장마차', '이자카야', '와인바', '칵테일바', '펍')


def _is_bar_place(place):
    if not place:
        return False
    text = f"{getattr(place, 'name', '') or ''} {getattr(place, 'category', '') or ''}"
    return any(kw in text for kw in _BAR_KEYWORDS)


def _slot_score(labels):
    """장소가 채우는 슬롯들 중 가장 이른 시간대를 정렬 키로 사용."""
    scores = []
    for label in labels:
        if label in MEAL_DEFS:
            scores.append(MEAL_DEFS[label]['hour'])
        elif label in CATEGORY_DAYPART:
            scores.append(CATEGORY_DAYPART[label])
    return min(scores) if scores else DEFAULT_DAYPART


def _build_course_places(pref_ids, candidates_by_id, candidate_slots, required_slots, selected_place_ids=None):
    """
    LLM이 제안한 순서(pref_ids, 이미 유효성 검증됨)를 우선 사용하되,
    요청된 모든 슬롯이 빠짐없이 채워지도록 후보에서 보강한다.
    연속 장소는 가능하면 도보 20분 이내로 유지한다.
    사용자가 직접 고른 '오늘의 픽'(selected_place_ids)은 거리 제약과 무관하게 반드시 포함한다.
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

    # 0) 사용자가 직접 고른 '오늘의 픽'은 무조건 코스에 포함한다(거리 제약 무시).
    for pid in (selected_place_ids or []):
        p = candidates_by_id.get(pid)
        if p and pid not in chosen_ids:
            chosen.append(p)
            chosen_ids.add(pid)
            covered |= candidate_slots.get(pid, set())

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

    # 4) 하루 시간 흐름대로 정렬 (술집/주점은 슬롯과 무관하게 저녁 이후로 — 낮술 방지)
    def _daypart(p):
        base = _slot_score(candidate_slots.get(p.id, set()))
        return max(base, CATEGORY_DAYPART['바/술집']) if _is_bar_place(p) else base
    chosen.sort(key=_daypart)
    return chosen


# 2. AI 호출 함수 (GPT-4o-mini)
def call_ai_for_course(region, required_slots, places_data, people_type='', meeting_time='', user=None, group=None, theme_cafes=None):
    from .models import LLMLog

    gms_key = getattr(settings, 'GMS_API_KEY', '')
    gms_url = "https://gms.ssafy.io/gmsapi/api.openai.com/v1"

    headers = {
        "Authorization": f"Bearer {gms_key}",
        "Accept": "application/json",
    }

    theme_cafes = theme_cafes or []
    if theme_cafes:
        theme_rule = (
            "'카페'에는 분위기 좋은 일반 카페만 넣고, 사주·타로·애견·고양이·방탈출 등 이색/테마 카페는 넣지 마세요. "
            f"단, 사용자가 요청한 테마카페({', '.join(theme_cafes)})는 '테마카페' 구성요소로 반드시 포함하세요."
        )
    else:
        theme_rule = (
            "'카페'에는 분위기 좋은 일반 카페만 넣고, 사주·타로·애견·고양이·방탈출·보드게임·만화·키즈 같은 "
            "이색/테마 카페는 절대 넣지 마세요."
        )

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
- "is_pick"가 true인 장소는 사용자가 직접 고른 '오늘의 픽'입니다. 오늘의 픽은 반드시 코스에 포함하세요(여러 개면 가능한 한 모두, 최소 한 곳은 꼭). 오늘의 픽은 같은 카테고리 중복 제한보다 우선합니다.
- 각 장소의 "slots"는 그 장소가 채울 수 있는 구성요소 목록입니다. 장소는 반드시 자신의 "slots" 안에 있는 구성요소로만 쓰고, "slots"에 없는 구성요소 자리에는 절대 넣지 마세요. (예: "slots"가 ["카페"]뿐인 장소를 '맛집'이나 '공원' 자리에 쓰지 마세요.)
- "포함해야 할 구성요소"를 각각 정확히 한 곳씩만 채우세요. 같은 구성요소나 같은 종류의 장소를 두 곳 이상 넣지 마세요. 특히 카페(카카오 분류 "음식점 > 카페")는 코스 전체에서 '카페' 한 곳만 허용되며, 카페를 두 곳 넣는 것은 금지입니다.
- 한 장소는 하나의 구성요소만 담당합니다. 식사 구성요소가 여러 개면(예: 점심·저녁) 서로 다른 식당을 각각 배치하세요.
- 어떤 구성요소에 맞는 장소가 목록에 없으면 그 구성요소는 생략하세요. 다른 종류의 장소로 대체하거나 같은 카테고리를 중복해서 채우지 마세요.
- 배달/포장 전문점 등 직접 방문해 머물 수 없는 장소는 제외하세요.
- {theme_rule}
- rating(평점) 값이 있으면 가능한 한 평점이 높은 장소를 우선 선택하세요.
- 연속한 장소는 서로 도보 20분(약 1.3km) 이내가 되도록 가까운 장소끼리 묶으세요.
- 만남 시간과 식사 시간대를 고려해 자연스러운 시간 순서로 배치하세요.
- steps의 장소 수는 실제로 채운 구성요소 수와 같아야 하며, 같은 카테고리를 중복하지 않습니다.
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


def _resolve_place_item(place_item):
    """place id(int) 또는 클라이언트 dict를 Place 객체로 해석한다. 실패 시 None."""
    if isinstance(place_item, dict):
        return get_or_create_place_from_client_data(place_item)
    try:
        return Place.objects.get(id=place_item)
    except (Place.DoesNotExist, ValueError, TypeError):
        return None


def _rebuild_course_details(course, place_items):
    """
    course의 기존 detail을 모두 지우고 place_items(순서대로) 기준으로 재구성한다.
    place_items는 place id 또는 클라이언트 dict의 리스트이며, 연속 장소 간 도보 이동시간을 재계산한다.
    """
    course.details.all().delete()
    prev_place = None
    order = 0
    for place_item in place_items:
        place = _resolve_place_item(place_item)
        if not place:
            continue
        travel_time = 0
        if prev_place:
            # 좌표가 없는 장소가 섞여도 안전하게 처리(없으면 0). 직접 호출 시 float(None)로 크래시했음.
            travel_time, _ = _route_or_default(prev_place, place)
        order += 1
        CourseDetail.objects.create(
            course=course,
            place=place,
            visit_order=order,
            travel_time_from_prev=travel_time
        )
        prev_place = place


@api_view(['POST'])
def create_draft_course(request):
    """직접(수동) 코스 생성용 빈 초안 코스를 만든다. 오늘의 픽(pins)을 시드로 받을 수 있다."""
    user = get_current_user(request)
    if not user:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)

    group = None
    group_id = request.data.get('group_id')
    if group_id:
        try:
            group = Group.objects.get(id=group_id)
        except (Group.DoesNotExist, ValueError, TypeError):
            group = None

    course = Course.objects.create(
        creator=user,
        group=group,
        llm_title='직접 만든 코스',
        llm_description='',
        is_public=False,
    )
    course.saved_by.add(user)

    seed_places = request.data.get('places') or []
    if isinstance(seed_places, list) and seed_places:
        _rebuild_course_details(course, seed_places)
        queue_course_embedding(course.id)

    return Response({"course_id": course.id}, status=status.HTTP_201_CREATED)


def call_ai_for_next_place(region, current_names, last_name, desired_category, places_data, user=None, group=None, present_categories=None):
    """현재 동선의 '다음 장소' 후보를 LLM으로 순위화한다. (LLMLog 기록은 finally에서 보장)"""
    from .models import LLMLog
    present_categories = present_categories or []

    gms_key = getattr(settings, 'GMS_API_KEY', '')
    gms_url = "https://gms.ssafy.io/gmsapi/api.openai.com/v1"

    ai_headers = {
        "Authorization": f"Bearer {gms_key}",
        "Accept": "application/json",
    }

    prompt = f"""
당신은 전문 코스 플래너입니다. 진행 중인 코스에 추가하기 좋은 '다음 장소'를 추천하세요.
지역: {region}
현재까지 동선: {' → '.join(current_names) or '없음'}
마지막 방문 장소: {last_name or '없음'}
이미 코스에 포함된 카테고리: {', '.join(present_categories) or '없음'}
원하는 다음 카테고리: {desired_category or '제한 없음(다양성 우선)'}

[선택 가능한 후보] — 아래 목록의 place_id 중에서만 선택하세요. dist_min은 마지막 장소로부터의 도보 시간(분)입니다.
{json.dumps(places_data, ensure_ascii=False)}

규칙:
- 반드시 위 목록에 존재하는 place_id만 사용하세요. 목록에 없는 id는 절대 생성하지 마세요.
- 이미 동선에 포함된 장소는 추천하지 마세요.
- '원하는 다음 카테고리'가 지정되면 그 종류를 우선하세요.
- 지정이 없으면 이미 코스에 있는 카테고리(특히 음식점/맛집)는 피하고, 아직 없는 종류(카페·명소·전시·산책 등)로 다양하게 추천해 같은 카테고리가 반복되지 않게 하세요.
- dist_min이 작은(도보로 가까운) 장소를 우선하되, 위의 다양성 규칙을 더 우선하세요.
- rating(평점)이 있으면 가능한 한 높은 장소를 우선하세요.
- 좋은 순서대로 최대 5개를 추천하세요.

응답은 아래 JSON 형식으로만 반환하세요:
{{
    "candidates": [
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
        response = requests.post(f"{gms_url}/chat/completions", headers=ai_headers, json=params)
        response_text = response.text
        response.raise_for_status()
        result_content = response.json()['choices'][0]['message']['content']
        parsed_result = json.loads(result_content)
        success = True
        return parsed_result
    except Exception as e:
        error_message = str(e)
        print(f"AI 다음 장소 추천 에러: {e}")
        return None
    finally:
        try:
            LLMLog.objects.create(
                user=user,
                group=group,
                region=region,
                categories=[desired_category or '추천'],
                places_data=places_data,
                prompt=prompt,
                response_text=response_text,
                success=success,
                error_message=error_message
            )
        except Exception as log_err:
            print(f"Failed to save LLM Log: {log_err}")


@api_view(['POST'])
def recommend_next_place(request):
    """진행 중인 코스의 '다음 장소' 후보 목록을 AI로 추천한다 (오늘의 픽/그룹·개인 찜 + 카카오 검색 기반)."""
    user = get_current_user(request)
    raw_places = request.data.get('places')
    if not isinstance(raw_places, list):
        return Response({"error": "places는 장소 목록이어야 합니다."}, status=status.HTTP_400_BAD_REQUEST)

    region = (request.data.get('region') or '').strip()
    desired_category = (request.data.get('category') or '').strip()

    # 1) 현재 동선 해석 — 이미 포함된 장소는 후보에서 제외, 마지막 장소는 근접 정렬 기준
    current_places = []
    exclude_ids = set()
    for item in raw_places:
        place = _resolve_place_item(item)
        if place and place.id not in exclude_ids:
            current_places.append(place)
            exclude_ids.add(place.id)
    last_place = current_places[-1] if current_places else None

    # 2) 지역 추론
    if not region and last_place:
        parts = (last_place.address or '').split()
        region = ' '.join(parts[:2]) if parts else last_place.name
    if not region:
        return Response({"error": "지역 정보가 필요합니다."}, status=status.HTTP_400_BAD_REQUEST)

    # 3) 그룹 컨텍스트
    group = None
    group_id = request.data.get('group_id')
    if group_id:
        try:
            group = Group.objects.get(id=group_id)
        except (Group.DoesNotExist, ValueError, TypeError):
            group = None

    candidates_by_id = {}

    def add_candidate(place):
        if place and place.id not in exclude_ids:
            candidates_by_id[place.id] = place

    # 4) 2순위 후보: 그룹 찜 또는 개인 솔로 찜 (지역 일치)
    if group:
        member_ids = group.members.values_list('user_id', flat=True)
        db_qs = Place.objects.filter(
            hearts__user_id__in=member_ids, hearts__active_group_id=group.id,
            address__icontains=region
        ).distinct()
    elif user:
        db_qs = Place.objects.filter(
            hearts__user_id=user.id, hearts__active_group__isnull=True,
            address__icontains=region
        ).distinct()
    else:
        db_qs = Place.objects.none()
    for place in db_qs[:20]:
        if _text_is_visitable(f"{place.name} {place.category}"):
            add_candidate(place)

    # 5) 카카오 검색으로 후보 보강 — 음식점만 반복되지 않도록 다양한 카테고리를 검색한다.
    present_cats = {c for p in current_places
                    for c in [_coarse_category(f"{p.name} {p.category}")] if c}
    if desired_category:
        # 사용자가 종류를 직접 고른 경우 그 카테고리로만 검색
        search_terms = [desired_category]
    else:
        # 현재 코스에 아직 없는 흐름 카테고리를 우선 검색(전부 있으면 기본 다양화 세트)
        missing = [c for c in NEXT_FLOW_CATEGORIES if c not in present_cats]
        search_terms = (missing or ['카페', '명소', '전시'])[:4]
    for term in dict.fromkeys(search_terms):  # 순서 유지 + 중복 제거
        for doc in search_kakao_keyword(f"{region} {term}", size=8):
            if _doc_is_visitable(doc):
                add_candidate(get_or_create_place_from_kakao(doc))

    # 5.5) 사용자가 카페/식당 계열 종류를 지정했다면, 실제 분류가 충돌하는 후보를 제거한다.
    #      카카오가 카페를 "음식점 > 카페"로 분류해 '맛집' 후보(검색·찜)에 섞이는 탓에
    #      카페가 식당으로(또는 식당이 카페로) 추천되던 문제를 차단한다.
    #      분류 불명(None)·바/술집·명소 등은 보존하고, 카페↔식당 충돌만 엄격히 제거한다.
    expected_coarse = STRICT_NEXT_CATEGORY_COARSE.get(desired_category)
    if expected_coarse:
        for pid in list(candidates_by_id.keys()):
            p = candidates_by_id[pid]
            # 카페↔식당 구분은 권위 있는 카카오 카테고리(예: '카페'/'음식점')로만 판단한다.
            # 상호명(예: '○○브런치', '팥빙수 맛집')에 섞인 카페 토큰 때문에 정상 식당이
            # 잘못 제외되지 않도록 이름은 분류에 넣지 않는다.
            coarse = _coarse_category(p.category)
            if coarse in ('카페', '맛집') and coarse != expected_coarse:
                candidates_by_id.pop(pid)

    # 6) 평점 필터(미조회 None은 유지)
    for pid in list(candidates_by_id.keys()):
        rating = candidates_by_id[pid].rating_avg
        if rating is not None and rating < MIN_RATING:
            candidates_by_id.pop(pid)

    if not candidates_by_id:
        return Response({"error": "추천할 장소를 찾지 못했어요."}, status=status.HTTP_404_NOT_FOUND)

    if any(p.rating_avg is None for p in candidates_by_id.values()):
        trigger_rescrape_async()

    # 7) LLM 전달용 데이터 (마지막 장소로부터 도보 시간 포함)
    def dist_from_last(p):
        if not last_place:
            return None
        m = _walk_minutes(last_place, p)
        return m
    places_data = []
    for pid, p in candidates_by_id.items():
        places_data.append({
            "id": pid,
            "name": p.name,
            "category": p.category,
            "address": p.address,
            "rating": p.rating_avg,
            "dist_min": dist_from_last(p),
        })

    current_names = [p.name for p in current_places]
    last_name = last_place.name if last_place else ''

    try:
        ai_result = call_ai_for_next_place(
            region, current_names, last_name, desired_category, places_data,
            user=user, group=group, present_categories=sorted(present_cats)
        )
    except Exception:
        ai_result = None

    # 8) LLM 결과 검증 (후보에 없는 id 폐기)
    ordered_ids = []
    reasons = {}
    cands = ai_result.get('candidates') if isinstance(ai_result, dict) else None
    if isinstance(cands, list):
        for c in cands:
            try:
                pid = int(c.get('place_id'))
            except (TypeError, ValueError):
                continue
            if pid in candidates_by_id and pid not in ordered_ids:
                ordered_ids.append(pid)
                reasons[pid] = c.get('reason', '')

    # 9) 폴백/보강: 코스에 없는 카테고리 우선 → 도보 가까운 순 → 평점 높은 순
    def sort_key(p):
        cat = _coarse_category(f"{p.name} {p.category}")
        already = 1 if (cat and cat in present_cats) else 0  # 이미 있는 카테고리는 후순위
        d = dist_from_last(p)
        return (already, d if d is not None else 9999, -(p.rating_avg or 0))
    if not ordered_ids:
        ordered_ids = [p.id for p in sorted(candidates_by_id.values(), key=sort_key)]

    ordered_ids = ordered_ids[:5]
    result = []
    for pid in ordered_ids:
        place = candidates_by_id[pid]
        result.append({
            "place": PlaceSerializer(place).data,
            "reason": reasons.get(pid, '')
        })

    return Response({"candidates": result}, status=status.HTTP_200_OK)


@api_view(['POST'])
def generate_course_personalized(request):
    user = get_current_user(request)
    region = (request.data.get('region') or '').strip()
    categories = request.data.get('categories') or []
    meals = request.data.get('meals') or []
    people_type = request.data.get('people_type', '') or ''
    meeting_time = request.data.get('meeting_time', '') or ''
    group_id = request.data.get('group_id')
    # 사용자가 '테마카페'를 선택한 경우 고른 유형들(없으면 빈 리스트 → 모든 테마카페 제외)
    theme_cafes = [t for t in (request.data.get('theme_cafes') or []) if t in THEME_CAFE_TYPES]
    allowed_theme_kw = set()
    for t in theme_cafes:
        allowed_theme_kw.update(THEME_CAFE_TYPES[t]['keywords'])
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
        # '테마카페'는 일반 키워드 검색 대신 선택한 유형별로 따로 검색한다(아래 처리).
        if not c or c == '테마카페' or c in required_slots:
            continue
        required_slots.append(c)
    # 테마카페 유형을 선택했으면 LLM이 반드시 포함하도록 전용 슬롯을 추가
    if theme_cafes and '테마카페' not in required_slots:
        required_slots.append('테마카페')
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

    # 사용자가 직접 고른 '오늘의 픽'은 최우선 후보로 유지하며, 아래(_build_course_places)에서
    # 코스에 반드시 포함된다. 실제 분류에 맞는 슬롯에 태깅한다(맞는 슬롯이 없으면 첫 슬롯).
    for place in selected_places:
        # 술집/주점 픽은 '바/술집' 슬롯으로 태깅 — 식사 슬롯을 차지하지 않게 하고 저녁 동선으로 보낸다.
        if _is_bar_place(place):
            add_candidate(place, '바/술집')
            continue
        coarse = _coarse_category(place.category)
        slot = next((s for s in required_slots if _slot_to_coarse(s) == coarse), required_slots[0])
        add_candidate(place, slot)

    # 1) 카카오 키워드 검색으로 실제 장소 확보 (배달/포장 전문 업소는 제외).
    #    동일 검색어(예: 여러 식사 → '맛집')는 한 번만 호출하고 결과를 해당 슬롯들에 공유한다.
    query_to_slots = {}
    for slot in required_slots:
        if slot == '테마카페':
            continue  # 테마카페는 아래에서 선택한 유형별로 검색
        term = MEAL_DEFS[slot]['term'] if slot in MEAL_DEFS else slot
        query_to_slots.setdefault(f"{region} {term}", []).append(slot)

    for query, slots in query_to_slots.items():
        for doc in search_kakao_keyword(query, size=15):
            if not _doc_is_visitable(doc):
                continue
            # 선택하지 않은 사주/애견/고양이 등 테마·이색 카페는 일반 코스에서 제외
            if _is_blocked_theme_cafe(f"{doc.get('place_name', '')} {doc.get('category_name', '')}", allowed_theme_kw):
                continue
            place = get_or_create_place_from_kakao(doc)
            for slot in slots:
                add_candidate(place, slot)

    # 1.5) 테마카페: 사용자가 고른 유형만 전용 검색해 후보로 포함한다.
    for t in theme_cafes:
        term = THEME_CAFE_TYPES[t]['term']
        for doc in search_kakao_keyword(f"{region} {term}", size=10):
            if not _doc_is_visitable(doc):
                continue
            place = get_or_create_place_from_kakao(doc)
            add_candidate(place, '테마카페')

    # 2) DB에 있는 장소(그룹/사용자 좋아요, 지역 일치)를 후보로 병합
    db_qs = None
    if group:
        # 그룹 모드: 해당 그룹 컨텍스트에서 구성원들이 찜한 장소(그룹 공유 찜)
        member_ids = group.members.values_list('user_id', flat=True)
        db_qs = Place.objects.filter(
            hearts__user_id__in=member_ids, hearts__active_group_id=group.id,
            address__icontains=region
        ).distinct()
    elif user:
        # 솔로 모드: 그룹과 공유되지 않는 본인 개인 찜만
        db_qs = Place.objects.filter(
            hearts__user_id=user.id, hearts__active_group__isnull=True,
            address__icontains=region
        ).distinct()
    if db_qs is not None:
        for place in db_qs[:20]:
            if not _text_is_visitable(f"{place.name} {place.category}"):
                continue
            if _is_blocked_theme_cafe(f"{place.name} {place.category}", allowed_theme_kw):
                continue
            matched = [s for s in required_slots if s not in MEAL_DEFS and s in (place.category or '')]
            add_candidate(place, matched[0] if matched else required_slots[0])

    # 2.4) 카페↔식당 슬롯 정정 — 카카오가 카페를 "음식점 > 카페"로 분류하는 탓에 '맛집'
    #      검색 결과에 카페가 섞여, 카페가 식사(맛집) 슬롯을 채워 식당처럼 추천되던 문제를 막는다.
    #      권위 있는 카카오 카테고리(p.category)로만 판단하고 충돌하는 슬롯 라벨만 제거한다.
    #      (상호명은 노이즈가 많아 분류에 쓰지 않는다. 사용자가 직접 고른 장소는 정정 제외.)
    meal_slots = {s for s, d in MEAL_DEFS.items() if d['term'] == '맛집'} | {'맛집'}
    selected_ids = {p.id for p in selected_places if p}
    for pid in list(candidates_by_id.keys()):
        if pid in selected_ids:
            continue
        coarse = _coarse_category(candidates_by_id[pid].category)
        labels = candidate_slots.get(pid, set())
        if coarse == '카페':
            labels = labels - meal_slots        # 카페가 식사(맛집) 슬롯을 채우지 못하게
        elif coarse == '맛집':
            labels = labels - {'카페'}           # 식당이 카페 슬롯을 채우지 못하게
        if labels:
            candidate_slots[pid] = labels
        else:
            candidates_by_id.pop(pid)
            candidate_slots.pop(pid, None)

    # 2.5) 평점 필터: 이미 조회된 평점이 MIN_RATING 미만이면 제외 (미조회 None은 유지).
    #      단, 사용자가 직접 고른 '오늘의 픽'은 평점과 무관하게 항상 유지한다.
    for pid in list(candidates_by_id.keys()):
        if pid in selected_ids:
            continue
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
            "is_pick": pid in selected_ids,
        })

    # 5) LLM 호출 (실패해도 결정론적 폴백으로 진행)
    try:
        ai_result = call_ai_for_course(
            region, required_slots, places_data,
            people_type=people_type, meeting_time=meeting_time,
            user=user, group=group, theme_cafes=theme_cafes
        )
    except Exception:
        ai_result = None

    # 6) LLM이 돌려준 place_id 검증 — 후보에 없는 id는 전부 폐기.
    #    같은 거친 카테고리(coarse)가 '요청된 슬롯 수'보다 많이 들어가지 않도록 상한을 둔다.
    #    (예: '카페' 슬롯 1개인데 LLM이 카페 2곳을 넣으면 두 번째 카페는 제외 — 음식점>카페 중복 차단.
    #     점심·저녁처럼 식사가 2개면 '맛집' 상한도 2라 서로 다른 식당 2곳은 그대로 허용된다.)
    coarse_budget = Counter(c for c in (_slot_to_coarse(s) for s in required_slots) if c)
    coarse_used = Counter()
    selected_ids = {p.id for p in selected_places if p}
    pref_ids = []
    reasons = {}
    steps = ai_result.get('steps') if isinstance(ai_result, dict) else None
    if isinstance(steps, list):
        for step in steps:
            try:
                pid = int(step.get('place_id'))
            except (TypeError, ValueError):
                continue
            if pid not in candidates_by_id or pid in pref_ids:
                continue
            coarse = _coarse_category(candidates_by_id[pid].category)
            over_budget = (
                coarse is not None
                and coarse in coarse_budget
                and coarse_used[coarse] >= coarse_budget[coarse]
            )
            # 사용자가 직접 고른 장소는 상한과 무관하게 유지한다.
            if over_budget and pid not in selected_ids:
                continue
            pref_ids.append(pid)
            reasons.setdefault(pid, step.get('reason', ''))
            if coarse is not None:
                coarse_used[coarse] += 1

    # 7) 최종 코스 구성 (오늘의 픽 강제 포함 + LLM 선호 + 결정론적 슬롯 보강/동선)
    final_places = _build_course_places(
        pref_ids, candidates_by_id, candidate_slots, required_slots,
        selected_place_ids=[p.id for p in selected_places],
    )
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

    queue_course_embedding(course.id)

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

    if not course.is_public:
        return Response({"error": "공개된 인기 코스에만 후기를 남길 수 있습니다."}, status=status.HTTP_403_FORBIDDEN)
        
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
