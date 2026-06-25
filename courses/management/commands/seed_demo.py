"""데모 데이터 시드.

- user7~user100 생성(비밀번호 1234)
- 카카오 키워드 검색으로 '실제' 장소를 가져와(합성 데이터 X) 지역별 공개 코스 생성
- 핫플(홍대·성수·해방촌)에 코스와 좋아요/저장을 집중시켜 인기/추천 상단에 노출
- 새로 생긴 장소·코스는 모두 임베딩(벡터) 처리

사용 예:
    python manage.py seed_demo                 # 시드(이미 있으면 목표치까지만 보충)
    python manage.py seed_demo --reset         # 데모 코스/유저 삭제 후 새로 시드
    python manage.py seed_demo --no-embed       # 임베딩 단계 건너뛰기(테스트용)
"""
import concurrent.futures
import random

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from courses.embeddings import embed_course, embed_place
from courses.models import Course, CourseDetail
from places.models import Heart, Place
from places.utils import (
    get_or_create_place_from_kakao,
    get_route_distance_duration,
    search_kakao_keyword,
)

User = get_user_model()

DEMO_USER_START = 7
DEMO_USER_END = 100
DEMO_PASSWORD = "1234"

# 닉네임은 unique 제약이 있으므로 이름+번호로 충돌을 피한다.
NAME_POOL = [
    "민준", "서연", "도윤", "하은", "지호", "수아", "예준", "지유", "주원", "서윤",
    "건우", "다은", "현우", "유나", "지훈", "채원", "준서", "soyul", "민재", "예린",
    "성민", "지아", "재윤", "하린", "우진", "예나", "도현", "시우", "은우", "가은",
]

# 지역(label) -> 카카오 검색 쿼리들, 목표 공개 코스 수, 핫플 여부
AREAS = {
    "홍대": {
        "queries": ["홍대 카페", "홍대 맛집", "홍대 술집", "연남동 카페", "홍대 디저트",
                     "합정 맛집", "연트럴파크 카페", "홍대 브런치", "상수동 카페"],
        "target": 30, "hot": True,
    },
    "성수": {
        "queries": ["성수동 카페", "성수동 맛집", "성수 디저트", "서울숲 카페", "성수동 술집",
                     "성수 베이커리", "성수 브런치", "성수동 양식"],
        "target": 30, "hot": True,
    },
    "해방촌": {
        "queries": ["해방촌 카페", "해방촌 맛집", "경리단길 카페", "해방촌 술집",
                     "해방촌 베이커리", "경리단길 맛집", "이태원 카페", "신흥로 맛집"],
        "target": 30, "hot": True,
    },
    "종로": {
        "queries": ["익선동 카페", "종로 맛집", "북촌 카페", "서촌 맛집", "종로 술집"],
        "target": 10, "hot": False,
    },
    "강남": {
        "queries": ["강남 카페", "강남 맛집", "신사동 가로수길 카페", "압구정 맛집"],
        "target": 10, "hot": False,
    },
    "잠실": {
        "queries": ["잠실 카페", "잠실 맛집", "송리단길 카페", "석촌호수 맛집"],
        "target": 10, "hot": False,
    },
}

VIBES = ["감성 데이트", "맛집 투어", "카페 호핑", "골목 산책", "야경 데이트",
         "주말 나들이", "힐링", "핫플 탐방", "브런치 데이트", "기념일"]


def _cat_rank(place):
    """코스 동선 순서: 명소(0) -> 식사(1) -> 카페/디저트(2) -> 술집(3)."""
    c = place.category or ""
    if any(k in c for k in ["관광", "명소", "문화", "공원", "전시"]):
        return 0
    if any(k in c for k in ["술집", "주점", "바", "펍", "호프", "포차"]):
        return 3
    if any(k in c for k in ["카페", "디저트", "베이커리", "제과"]):
        return 2
    return 1  # 음식점/기타


def _has_coords(p):
    return p.lattitude is not None and p.longtitude is not None


class Command(BaseCommand):
    help = "데모용 유저/공개코스/장소를 시드하고 핫플(홍대·성수·해방촌)을 띄운다."

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true', help='기존 데모 코스/유저 삭제 후 재시드')
        parser.add_argument('--no-embed', action='store_true', help='임베딩 단계 건너뜀')

    # ----- 단계별 -----
    def _reset(self):
        area_labels = list(AREAS.keys())
        demo_usernames = [f"user{n}" for n in range(DEMO_USER_START, DEMO_USER_END + 1)]
        from django.db.models import Q
        q = Q()
        for label in area_labels:
            q |= Q(llm_title__startswith=label)
        n_courses = Course.objects.filter(q).delete()[0]
        n_users = User.objects.filter(username__in=demo_usernames).delete()[0]
        self.stdout.write(f"  reset: 코스/관련행 {n_courses}건, 데모유저/관련행 {n_users}건 삭제")

    def _ensure_users(self):
        created = 0
        users = []
        for n in range(DEMO_USER_START, DEMO_USER_END + 1):
            uname = f"user{n}"
            u = User.objects.filter(username=uname).first()
            if not u:
                nickname = f"{random.choice(NAME_POOL)}{n}"
                u = User(username=uname, nickname=nickname)
                u.set_password(DEMO_PASSWORD)
                u.save()
                created += 1
            users.append(u)
        self.stdout.write(f"  유저: 신규 {created}명 / 데모유저 총 {len(users)}명 (비번 {DEMO_PASSWORD})")
        return users

    def _collect_places(self, area):
        """카카오 검색으로 해당 지역 장소 풀을 만든다(실제 데이터)."""
        pool = {}
        for q in area["queries"]:
            for doc in search_kakao_keyword(q, size=15):
                p = get_or_create_place_from_kakao(doc)
                if p and _has_coords(p):
                    pool[p.id] = p
        return list(pool.values())

    def _make_course(self, label, vibe, idx, places, creator):
        ordered = sorted(places, key=lambda p: (_cat_rank(p), random.random()))
        names = ", ".join(p.name for p in ordered)
        course = Course.objects.create(
            creator=creator,
            llm_title=f"{label} {vibe} 코스 {idx}",
            llm_description=f"{label}에서 즐기는 {vibe}. {ordered[0].name} 등 {len(ordered)}곳을 잇는 동선이에요.",
            is_public=True,
        )
        prev = None
        for i, p in enumerate(ordered, start=1):
            tt = 0
            if prev and _has_coords(prev) and _has_coords(p):
                try:
                    tt, _ = get_route_distance_duration(prev, p)
                except Exception:
                    tt = 0
            CourseDetail.objects.create(course=course, place=p, visit_order=i, travel_time_from_prev=tt)
            prev = p
        return course

    def handle(self, *args, **opts):
        random.seed(20260625)
        if opts['reset']:
            self._reset()

        self.stdout.write("== 유저 생성 ==")
        self._ensure_users()
        actors = list(User.objects.filter(is_staff=False))

        self.stdout.write("== 지역별 장소 수집 + 공개 코스 생성 ==")
        hot_courses, hot_places = [], []
        all_new_courses = 0
        for label, area in AREAS.items():
            pool = self._collect_places(area)
            if len(pool) < 3:
                self.stdout.write(f"  [{label}] 장소 부족({len(pool)}) — 건너뜀")
                continue
            existing = Course.objects.filter(is_public=True, llm_title__startswith=label).count()
            deficit = max(0, area["target"] - existing)
            made = []
            for k in range(deficit):
                n_steps = random.choice([3, 3, 4])
                picks = random.sample(pool, min(n_steps, len(pool)))
                course = self._make_course(label, random.choice(VIBES), existing + k + 1, picks, random.choice(actors))
                made.append(course)
            all_new_courses += len(made)
            self.stdout.write(f"  [{label}] 장소 {len(pool)}곳, 공개코스 +{len(made)} (기존 {existing}, 목표 {area['target']})")
            if area["hot"]:
                hot_courses += list(Course.objects.filter(is_public=True, llm_title__startswith=label))
                hot_places += pool

        self.stdout.write("== 핫플 좋아요/저장 집중 ==")
        hot_place_ids = list({p.id for p in hot_places})
        hot_course_ids = list({c.id for c in hot_courses})
        hearts = saves = 0
        for u in actors:
            # 핫플 장소 다수 찜
            for pid in random.sample(hot_place_ids, min(random.randint(5, 9), len(hot_place_ids))):
                _, c = Heart.objects.get_or_create(user=u, place_id=pid, active_group=None)
                hearts += int(c)
            # 핫플 공개코스 다수 저장(자기 코스는 제외)
            for cid in random.sample(hot_course_ids, min(random.randint(3, 6), len(hot_course_ids))):
                course = Course.objects.get(id=cid)
                if course.creator_id != u.id:
                    if not course.saved_by.filter(id=u.id).exists():
                        course.saved_by.add(u)
                        saves += 1
        self.stdout.write(f"  찜 +{hearts}, 코스저장 +{saves}")

        if not opts['no_embed']:
            self.stdout.write("== 임베딩(벡터) 생성 ==")
            pids = list(Place.objects.filter(embedding__isnull=True).values_list('id', flat=True))
            cids = list(Course.objects.filter(embedding__isnull=True).values_list('id', flat=True))
            self.stdout.write(f"  대상 장소 {len(pids)}개 / 코스 {len(cids)}개")
            with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
                list(ex.map(embed_place, pids))
                list(ex.map(embed_course, cids))

        self.stdout.write(self.style.SUCCESS(
            f"완료: 신규 공개코스 {all_new_courses}개 / 전체 유저 {User.objects.count()}명 / "
            f"장소 {Place.objects.count()}개(임베딩 {Place.objects.exclude(embedding__isnull=True).count()}) / "
            f"공개코스 {Course.objects.filter(is_public=True).count()}개"
        ))
