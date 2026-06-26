"""데모 후기(리뷰) 시드.

시연용으로 공개 코스에 데모 유저들의 후기를 채워, 코스 상세의 '후기' 탭이
실제 커뮤니티처럼 보이도록 한다. 합성/조작이 아니라 데모 데이터임을 코드로 명시하며,
--reset 으로 데모 후기를 깔끔히 지웠다가 다시 시드할 수 있다.

- 작성자는 seed_demo 가 만든 데모 유저(user7~user100) 중에서 선택(코스 작성자는 제외)
- 별점은 4~5 위주(가끔 3), 일부는 익명
- 후기 본문은 코스의 실제 장소명을 끼워 자연스럽게 생성

사용 예:
    python manage.py seed_demo_reviews --course-id 83          # 특정 코스에 시드
    python manage.py seed_demo_reviews --course-id 83 --per-course 8
    python manage.py seed_demo_reviews                         # 공개 코스 전체에 시드(부족분만 보충)
    python manage.py seed_demo_reviews --course-id 83 --reset  # 해당 코스의 데모 후기 삭제 후 재시드
"""
import random

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from courses.models import Course, Review

User = get_user_model()

# seed_demo 와 동일한 데모 유저 범위 — 이 범위의 유저 후기를 '데모 후기'로 간주(reset 대상)
DEMO_USER_START = 7
DEMO_USER_END = 100

# 별점 분포(4~5 위주, 가끔 3)
RATING_POOL = [5, 5, 5, 5, 4, 4, 4, 3]
ANON_RATE = 0.15  # 익명 비율

# {first}=첫 장소, {names}=화살표 동선 문자열
TEMPLATES = [
    "주말 오후에 다녀왔어요. 골목골목이 예뻐서 사진 찍기 좋았습니다! 동선도 도보로 부담 없네요.",
    "{first} 분위기 진짜 좋았어요... 다음에 또 갈 예정입니다. 데이트 코스로 강추!",
    "동선이 짧아서 천천히 걷기 딱 좋네요. 다만 주차가 좀 빡세서 대중교통 추천드려요.",
    "데이트로 다녀왔는데 세 곳 다 분위기 좋아서 대화하기 좋았어요 ㅎㅎ 만족합니다.",
    "{names} 순서로 돌았는데 흐름이 자연스러웠어요. 처음 가보는 분들도 헤맬 일 없을 듯!",
    "평일 저녁에 조용히 걷기 좋아요. 골목 감성 좋아하시는 분들께 추천합니다.",
    "{first} 강추합니다! 맛이랑 분위기 둘 다 잡았어요. 인생샷도 건졌네요 📸",
    "친구랑 가볍게 나들이 다녀왔어요. 코스가 알차서 반나절 코스로 딱이에요.",
    "기념일에 다녀왔는데 분위기 좋아서 특별한 느낌 났어요. 또 오고 싶네요!",
    "사람 너무 많지도 않고 적당해서 여유롭게 즐겼습니다. 추천 코스 등록!",
    "전체적으로 만족! 중간에 카페 한 곳쯤 더 있었으면 완벽했을 것 같아요.",
    "골목 산책하는 재미가 쏠쏠하네요. 날 좋을 때 가시면 더 좋을 듯합니다.",
    "혼자 산책 삼아 걸어도 좋고, 둘이 와도 좋을 코스예요. 분위기 합격!",
    "{first}부터 시작하는 동선이 마음에 들었어요. 사진 명소가 많네요.",
    "재방문 의사 100%입니다. 시간 가는 줄 모르고 걸었어요.",
    "생각보다 알찬 코스였어요. 멀리서 왔는데 안 아까웠습니다!",
]


class Command(BaseCommand):
    help = "데모용 후기를 공개 코스에 시드한다(시연용). --reset 으로 데모 후기 초기화."

    def add_arguments(self, parser):
        parser.add_argument('--course-id', type=int, default=None,
                            help='특정 코스 ID에만 시드(미지정 시 공개 코스 전체)')
        parser.add_argument('--per-course', type=int, default=7,
                            help='코스당 목표 후기 수(부족분만 보충)')
        parser.add_argument('--reset', action='store_true',
                            help='대상 코스의 데모 후기(데모 유저 작성분) 삭제 후 재시드')

    def _demo_actors(self):
        usernames = [f"user{n}" for n in range(DEMO_USER_START, DEMO_USER_END + 1)]
        return list(User.objects.filter(username__in=usernames))

    def _names(self, course):
        return [d.place.name for d in course.details.order_by('visit_order')]

    def _make_content(self, names, template):
        first = names[0] if names else "첫 장소"
        flow = " → ".join(names) if names else ""
        return template.format(first=first, names=flow)

    def handle(self, *args, **opts):
        random.seed(20260626)

        if opts['course_id'] is not None:
            courses = list(Course.objects.filter(id=opts['course_id']))
            if not courses:
                self.stdout.write(self.style.ERROR(f"코스 {opts['course_id']} 를 찾을 수 없습니다."))
                return
        else:
            courses = list(Course.objects.filter(is_public=True))

        actors = self._demo_actors()
        if not actors:
            self.stdout.write(self.style.ERROR(
                "데모 유저(user7~user100)가 없습니다. 먼저 `python manage.py seed_demo` 를 실행하세요."))
            return

        demo_actor_ids = {u.id for u in actors}
        target = opts['per_course']
        total_made = total_removed = 0

        for course in courses:
            if not course.is_public:
                self.stdout.write(f"  [코스 {course.id}] 비공개 — 건너뜀(공개 코스에만 후기 가능)")
                continue

            if opts['reset']:
                removed = Review.objects.filter(course=course, user_id__in=demo_actor_ids).delete()[0]
                total_removed += removed

            existing = Review.objects.filter(course=course).count()
            deficit = max(0, target - existing)
            if deficit == 0:
                continue

            # 작성자 제외하고, 중복 작성자 없이 무작위 선정
            candidates = [u for u in actors if u.id != course.creator_id]
            random.shuffle(candidates)
            picks = candidates[:deficit]
            templates = random.sample(TEMPLATES, min(deficit, len(TEMPLATES)))

            names = self._names(course)
            made = 0
            for i, user in enumerate(picks):
                template = templates[i % len(templates)]
                Review.objects.create(
                    course=course,
                    user=user,
                    is_anonymous=random.random() < ANON_RATE,
                    rating=random.choice(RATING_POOL),
                    content=self._make_content(names, template),
                )
                made += 1
            total_made += made
            self.stdout.write(f"  [코스 {course.id}] '{course.llm_title}' 후기 +{made} (기존 {existing}, 목표 {target})")

        msg = f"완료: 후기 +{total_made}건"
        if opts['reset']:
            msg += f" / 데모 후기 {total_removed}건 삭제"
        self.stdout.write(self.style.SUCCESS(msg))
