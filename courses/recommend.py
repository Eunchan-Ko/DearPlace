"""콘텐츠 기반 코스 추천.

사용자의 취향 벡터(좋아요한 장소 + 생성/저장/조회한 코스 임베딩의 가중 평균)를 만들고,
pgvector 코사인 거리로 공개 코스를 정렬한 뒤 '좋아요한 장소 겹침' 가점으로 재랭킹한다.
신호가 없으면(콜드스타트) 인기 코스로 폴백한다.
"""
import math

from django.db.models import Count
from pgvector.django import CosineDistance

from .models import Course, CourseView
from .serializers import CourseSerializer
from places.models import Heart

EMBED_DIM = 1536

# 신호별 가중치
W_CREATED = 1.0       # 내가 만든 코스
W_SAVED = 1.0         # 내가 저장(좋아요)한 코스
W_VIEWED = 0.6        # 내가 구경한 코스
W_LIKED_PLACE = 0.5   # 내가 좋아요한 장소
OVERLAP_BETA = 0.15   # '좋아요한 장소 겹침' 재랭킹 가점 계수


def _normalize(vec):
    norm = math.sqrt(sum(float(x) * float(x) for x in vec))
    if norm == 0:
        return None
    return [float(x) / norm for x in vec]


def _accumulate(acc, vec, weight):
    """벡터를 단위벡터로 정규화한 뒤 가중치를 곱해 누적한다."""
    n = _normalize(vec)
    if n is None:
        return
    for i, x in enumerate(n):
        acc[i] += x * weight


def build_user_vector(user):
    """사용자 신호로부터 정규화된 취향 벡터(list[float]) 또는 None을 만든다."""
    acc = [0.0] * EMBED_DIM
    used = False

    for c in Course.objects.filter(creator=user, embedding__isnull=False).only('id', 'embedding'):
        _accumulate(acc, c.embedding, W_CREATED); used = True
    for c in Course.objects.filter(saved_by=user, embedding__isnull=False).only('id', 'embedding'):
        _accumulate(acc, c.embedding, W_SAVED); used = True

    viewed_ids = list(CourseView.objects.filter(user=user).values_list('course_id', flat=True))
    if viewed_ids:
        for c in Course.objects.filter(id__in=viewed_ids, embedding__isnull=False).only('id', 'embedding'):
            _accumulate(acc, c.embedding, W_VIEWED); used = True

    liked = Heart.objects.filter(
        user=user, active_group__isnull=True, place__embedding__isnull=False
    ).select_related('place')
    for h in liked:
        _accumulate(acc, h.place.embedding, W_LIKED_PLACE); used = True

    if not used:
        return None
    return _normalize(acc)


def _popular_fallback(user, limit):
    courses = Course.objects.filter(is_public=True).annotate(
        like_total=Count('saved_by')
    ).order_by('-like_total', '-id')[:limit]
    return CourseSerializer(courses, many=True, context={'user': user}).data


def recommend_courses(user, limit=6):
    """사용자 맞춤 추천 코스 목록(직렬화된 dict 리스트)을 반환한다."""
    if not user:
        return _popular_fallback(user, limit)

    vec = build_user_vector(user)
    if vec is None:
        return _popular_fallback(user, limit)

    liked_place_ids = set(
        Heart.objects.filter(user=user, active_group__isnull=True).values_list('place_id', flat=True)
    )

    # 후보 풀: 코사인 거리 상위 limit*3 (내가 만들거나 저장한 코스는 제외)
    pool = list(
        Course.objects.filter(is_public=True, embedding__isnull=False)
        .exclude(creator=user)
        .exclude(saved_by=user)
        .annotate(dist=CosineDistance('embedding', vec))
        .order_by('dist')[: max(limit * 3, limit)]
        .prefetch_related('details', 'reviews')
    )
    if not pool:
        return _popular_fallback(user, limit)

    def overlap_ratio(course):
        if not liked_place_ids:
            return 0.0
        place_ids = {d.place_id for d in course.details.all()}
        if not place_ids:
            return 0.0
        return len(place_ids & liked_place_ids) / len(place_ids)

    scored = []
    for c in pool:
        sim = 1.0 - float(c.dist)  # 코사인 거리 -> 유사도
        score = sim + OVERLAP_BETA * overlap_ratio(c)
        scored.append((score, c))
    scored.sort(key=lambda t: t[0], reverse=True)
    top = [c for _, c in scored[:limit]]
    return CourseSerializer(top, many=True, context={'user': user}).data
