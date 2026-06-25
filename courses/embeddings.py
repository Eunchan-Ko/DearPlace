"""코스/장소 임베딩 생성 모듈.

GMS(OpenAI 호환) 프록시의 /embeddings 엔드포인트(text-embedding-3-small, 1536차원)로
코스/장소의 텍스트 표현을 벡터로 만들어 pgvector 컬럼에 저장한다.
모든 호출은 실패 시 None/무시로 처리되어 앱 흐름을 깨지 않는다(추천은 인기 코스로 폴백).
"""
import logging
from concurrent.futures import ThreadPoolExecutor

import requests
from django.conf import settings
from django.db import close_old_connections

logger = logging.getLogger(__name__)

EMBED_URL = "https://gms.ssafy.io/gmsapi/api.openai.com/v1/embeddings"
EMBED_MODEL = "text-embedding-3-small"
EMBED_DIM = 1536

# 백그라운드 임베딩 생성용 (평점 스크래퍼와 동일한 ThreadPoolExecutor 패턴)
embedding_executor = ThreadPoolExecutor(max_workers=2)


def embed_text(text):
    """텍스트 -> 1536차원 임베딩(list[float]). 실패 시 None."""
    text = (text or "").strip()
    if not text:
        return None
    key = settings.GMS_API_KEY
    if not key:
        logger.warning("GMS_API_KEY 미설정 — 임베딩을 건너뜁니다.")
        return None
    try:
        resp = requests.post(
            EMBED_URL,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={"model": EMBED_MODEL, "input": text},
            timeout=20,
        )
        resp.raise_for_status()
        emb = resp.json()["data"][0]["embedding"]
        if len(emb) != EMBED_DIM:
            logger.warning(f"예상치 못한 임베딩 차원: {len(emb)}")
            return None
        return emb
    except Exception as e:
        logger.warning(f"embed_text 실패: {e}")
        return None


def _region_from_address(address):
    parts = (address or "").split()
    return " ".join(parts[:2]) if parts else ""


def course_text(course):
    """코스를 임베딩용 텍스트로 변환: 제목/설명/테마/장소 흐름."""
    theme = course.theme.name if (course.theme_id and course.theme) else ""
    steps = " → ".join(
        f"{d.place.name}({d.place.category})" for d in course.details.all()
    )
    return f"{course.llm_title}. {course.llm_description}. 테마:{theme}. 코스: {steps}"


def place_text(place):
    """장소를 임베딩용 텍스트로 변환: 이름/카테고리/지역."""
    return f"{place.name} {place.category} {_region_from_address(place.address)}".strip()


def embed_course(course_id):
    """코스 임베딩을 생성/갱신한다(백그라운드 실행 가정)."""
    from .models import Course
    try:
        course = Course.objects.filter(id=course_id).first()
        if not course:
            return
        vec = embed_text(course_text(course))
        if vec is not None:
            Course.objects.filter(id=course_id).update(embedding=vec)
            logger.info(f"코스 {course_id} 임베딩 저장")
    except Exception as e:
        logger.error(f"embed_course({course_id}) 실패: {e}")
    finally:
        close_old_connections()


def embed_place(place_id):
    """장소 임베딩을 생성/갱신한다(백그라운드 실행 가정)."""
    from places.models import Place
    try:
        place = Place.objects.filter(id=place_id).first()
        if not place:
            return
        vec = embed_text(place_text(place))
        if vec is not None:
            Place.objects.filter(id=place_id).update(embedding=vec)
            logger.info(f"장소 {place_id} 임베딩 저장")
    except Exception as e:
        logger.error(f"embed_place({place_id}) 실패: {e}")
    finally:
        close_old_connections()


def queue_course_embedding(course_id):
    """코스 임베딩 생성을 백그라운드 큐에 넣는다(요청 응답을 막지 않음)."""
    embedding_executor.submit(embed_course, course_id)


def queue_place_embedding(place_id):
    """장소 임베딩 생성을 백그라운드 큐에 넣는다."""
    embedding_executor.submit(embed_place, place_id)
