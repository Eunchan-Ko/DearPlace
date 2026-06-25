from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from places.models import Place, Heart
from courses.models import Course, CourseDetail
from courses.views import (
    _doc_is_visitable, _text_is_visitable, _is_blocked_theme_cafe, THEME_CAFE_TYPES,
    _coarse_category, _rebuild_course_details,
)

User = get_user_model()


class VisitableFilterTests(TestCase):
    """배달/포장 전문 업소가 코스 후보에서 걸러지는지 검증."""

    def test_delivery_docs_are_filtered(self):
        self.assertFalse(_doc_is_visitable({'place_name': '교촌치킨 배달전문점', 'category_name': '음식점 > 치킨'}))
        self.assertFalse(_doc_is_visitable({'place_name': '행복주방', 'category_name': '음식점 > 공유주방'}))
        self.assertFalse(_text_is_visitable('맘스터치 배달전문 카페'))

    def test_normal_places_pass(self):
        self.assertTrue(_doc_is_visitable({'place_name': '스타벅스 성수점', 'category_name': '음식점 > 카페'}))
        self.assertTrue(_doc_is_visitable({'place_name': '포장마차 성수', 'category_name': '음식점 > 한식'}))  # '포장전문' 아님
        self.assertTrue(_text_is_visitable('서울숲 전망대'))


class ThemeCafeFilterTests(TestCase):
    """사주/애견/고양이 등 테마·이색 카페가 선택하지 않으면 코스 후보에서 제외되는지 검증."""

    def setUp(self):
        self.user = User.objects.create_user(username='cafetester', password='pw12345!')
        self.client.force_login(self.user)
        self.url = reverse('courses:generate_course_personalized')

    def test_blocked_theme_cafe_unit(self):
        # 아무 유형도 허용하지 않으면 테마/이색 카페는 차단된다.
        self.assertTrue(_is_blocked_theme_cafe('성수 사주카페', set()))
        self.assertTrue(_is_blocked_theme_cafe('멍멍 애견카페', set()))
        self.assertTrue(_is_blocked_theme_cafe('야옹 고양이카페', set()))
        # 일반 카페는 통과한다.
        self.assertFalse(_is_blocked_theme_cafe('블루보틀 성수 카페', set()))
        # 사용자가 해당 유형을 선택하면(키워드 허용) 통과한다.
        allowed = set(THEME_CAFE_TYPES['사주/타로']['keywords'])
        self.assertFalse(_is_blocked_theme_cafe('성수 사주카페', allowed))

    def _heart_place(self, name, category):
        p = Place.objects.create(name=name, category=category, address='서울 성수동 1가',
                                 lattitude=37.5446, longtitude=127.0559)
        Heart.objects.create(user=self.user, place=p)
        return p

    @mock.patch('courses.views.trigger_rescrape_async')
    @mock.patch('courses.views.search_kakao_keyword', return_value=[])
    @mock.patch('courses.views.call_ai_for_course')
    def test_theme_cafe_excluded_when_not_selected(self, mock_ai, mock_kakao, mock_rescrape):
        normal = self._heart_place('블루보틀 성수', '카페')
        saju = self._heart_place('성수 사주카페', '카페')
        captured = {}

        def fake_ai(region, required_slots, places_data, **kw):
            captured['ids'] = {p['id'] for p in places_data}
            return {'course_title': 't', 'course_description': 'd',
                    'steps': [{'place_id': normal.id, 'reason': 'r'}]}
        mock_ai.side_effect = fake_ai

        resp = self.client.post(self.url, data={'region': '성수동', 'categories': ['카페']},
                                content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(normal.id, captured['ids'])
        self.assertNotIn(saju.id, captured['ids'])  # 테마카페 미선택 → 사주카페 후보 제외

    @mock.patch('courses.views.trigger_rescrape_async')
    @mock.patch('courses.views.search_kakao_keyword', return_value=[])
    @mock.patch('courses.views.call_ai_for_course')
    def test_theme_cafe_included_when_selected(self, mock_ai, mock_kakao, mock_rescrape):
        normal = self._heart_place('블루보틀 성수', '카페')
        saju = self._heart_place('성수 사주카페', '카페')
        captured = {}

        def fake_ai(region, required_slots, places_data, **kw):
            captured['ids'] = {p['id'] for p in places_data}
            captured['theme_cafes'] = kw.get('theme_cafes')
            return {'course_title': 't', 'course_description': 'd',
                    'steps': [{'place_id': saju.id, 'reason': 'r'}]}
        mock_ai.side_effect = fake_ai

        resp = self.client.post(
            self.url,
            data={'region': '성수동', 'categories': ['카페', '테마카페'], 'theme_cafes': ['사주/타로']},
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn(saju.id, captured['ids'])       # 사주/타로 선택 → 사주카페 포함
        self.assertEqual(captured['theme_cafes'], ['사주/타로'])


class RebuildDetailsRobustnessTests(TestCase):
    """동선 재구성이 좌표 없는 장소가 섞여도 크래시하지 않고 도보 시간을 채우는지 검증."""

    def test_rebuild_handles_missing_coords_without_crash(self):
        p1 = Place.objects.create(name='좌표있음1', address='서울 성수동 1가', lattitude=37.5446, longtitude=127.0559)
        p2 = Place.objects.create(name='좌표있음2', address='서울 성수동 2가', lattitude=37.5470, longtitude=127.0600)
        p3 = Place.objects.create(name='좌표없음', address='서울 성수동 3가', lattitude=None, longtitude=None)
        course = Course.objects.create(llm_title='t', llm_description='')

        _rebuild_course_details(course, [p1.id, p2.id, p3.id])  # 예전엔 float(None)로 크래시

        details = list(course.details.order_by('visit_order').values_list('visit_order', 'travel_time_from_prev'))
        self.assertEqual(len(details), 3)            # 3개 모두 생성(크래시 없음)
        self.assertEqual(details[0][1], 0)           # 첫 장소
        self.assertGreaterEqual(details[1][1], 3)    # 좌표 있는 연속 구간은 도보시간 계산(최소 3분)
        self.assertEqual(details[2][1], 0)           # 좌표 없는 장소로의 구간은 0(미상)


class RecommendNextDiversityTests(TestCase):
    """'다음 장소 추천'이 음식점만 반복하지 않고 다양한 카테고리를 검색하는지 검증."""

    def setUp(self):
        self.user = User.objects.create_user(username='nexttester', password='pw12345!')
        self.client.force_login(self.user)
        self.url = reverse('courses:recommend_next_place')

    def test_coarse_category_unit(self):
        self.assertEqual(_coarse_category('블루보틀 음식점 > 카페'), '카페')   # 카페 우선
        self.assertEqual(_coarse_category('성수 한식 음식점'), '맛집')
        self.assertEqual(_coarse_category('성수 갤러리 전시'), '전시')
        self.assertIsNone(_coarse_category('정체불명 장소'))

    @mock.patch('courses.views.trigger_rescrape_async')
    @mock.patch('courses.views.call_ai_for_next_place', return_value=None)
    @mock.patch('courses.views.search_kakao_keyword', return_value=[])
    def test_no_category_searches_diverse_not_only_restaurants(self, mock_kakao, mock_ai, mock_re):
        # 현재 동선이 음식점 위주일 때
        self.client.post(self.url, data={
            'region': '성수동',
            'places': [{'name': '성수 한식당', 'category': '음식점 > 한식',
                        'address': '서울 성수동 1가', 'lattitude': 37.5, 'longtitude': 127.0}],
        }, content_type='application/json')
        queries = [c.args[0] for c in mock_kakao.call_args_list]
        self.assertTrue(queries, '카카오 검색이 호출되어야 한다')
        # '맛집' 단독 고정이 아니라 카페·명소 등 다양한 카테고리를 검색한다
        self.assertTrue(any('카페' in q for q in queries))
        self.assertTrue(any('명소' in q for q in queries))
        self.assertFalse(all(q.endswith('맛집') for q in queries))

    @mock.patch('courses.views.trigger_rescrape_async')
    @mock.patch('courses.views.call_ai_for_next_place', return_value=None)
    @mock.patch('courses.views.search_kakao_keyword', return_value=[])
    def test_explicit_category_is_respected(self, mock_kakao, mock_ai, mock_re):
        self.client.post(self.url, data={
            'region': '성수동', 'category': '카페',
            'places': [{'name': '성수 한식당', 'category': '음식점 > 한식',
                        'address': '서울 성수동 1가', 'lattitude': 37.5, 'longtitude': 127.0}],
        }, content_type='application/json')
        queries = [c.args[0] for c in mock_kakao.call_args_list]
        self.assertTrue(queries)
        self.assertTrue(all('카페' in q for q in queries))  # 지정한 카테고리만 검색


class GenerateCoursePersonalizedTests(TestCase):
    """`generate_course_personalized`가 절대 후보 밖의 place_id를 쓰지 않는지 검증."""

    def setUp(self):
        self.user = User.objects.create_user(username='tester', password='pw12345!')
        self.client.force_login(self.user)
        self.url = reverse('courses:generate_course_personalized')

    def _make_candidate(self, name, category, lat, lng):
        place = Place.objects.create(
            name=name, category=category, address='서울 성수동 1가',
            lattitude=lat, longtitude=lng,
        )
        Heart.objects.create(user=self.user, place=place)
        return place

    @mock.patch('courses.views.trigger_rescrape_async')
    @mock.patch('courses.views.search_kakao_keyword', return_value=[])
    @mock.patch('courses.views.call_ai_for_course')
    def test_hallucinated_place_ids_are_never_used(self, mock_ai, mock_kakao, mock_rescrape):
        # 후보(사용자 좋아요 + 지역 일치)는 DB에서 공급한다.
        c1 = self._make_candidate('성수 맛집', '맛집', 37.5446, 127.0559)
        c2 = self._make_candidate('성수 카페', '카페', 37.5448, 127.0561)
        candidate_ids = {c1.id, c2.id}

        # LLM이 후보에 없는 place_id(99999)를 환각으로 뱉는 상황을 모사한다.
        mock_ai.return_value = {
            'course_title': '환각 코스',
            'course_description': '존재하지 않는 장소',
            'steps': [
                {'place_id': 99999, 'reason': 'fake'},
                {'place_id': 88888, 'reason': 'fake'},
            ],
        }

        resp = self.client.post(
            self.url,
            data={'region': '성수동', 'meals': ['점심'], 'categories': ['카페']},
            content_type='application/json',
        )

        self.assertEqual(resp.status_code, 200)
        course_id = resp.json()['course_id']
        used_place_ids = set(
            CourseDetail.objects.filter(course_id=course_id).values_list('place_id', flat=True)
        )
        # 결정론적 폴백이 실제 후보로 코스를 구성했고, 환각 id는 전혀 없다.
        self.assertTrue(used_place_ids)
        self.assertTrue(used_place_ids.issubset(candidate_ids))
        self.assertNotIn(99999, used_place_ids)
        self.assertNotIn(88888, used_place_ids)

    @mock.patch('courses.views.trigger_rescrape_async')
    @mock.patch('courses.views.search_kakao_keyword', return_value=[])
    @mock.patch('courses.views.call_ai_for_course', return_value=None)
    def test_low_rated_places_are_excluded(self, mock_ai, mock_kakao, mock_rescrape):
        # 평점이 조회된 곳: 4.5(유지) / 2.5(<3.5 제외), 미조회 None(유지)
        good = self._make_candidate('성수 좋은카페', '카페', 37.5446, 127.0559)
        good.rating_avg = 4.5
        good.save(update_fields=['rating_avg'])
        bad = self._make_candidate('성수 별로카페', '카페', 37.5448, 127.0561)
        bad.rating_avg = 2.5
        bad.save(update_fields=['rating_avg'])

        resp = self.client.post(
            self.url,
            data={'region': '성수동', 'categories': ['카페']},
            content_type='application/json',
        )

        self.assertEqual(resp.status_code, 200)
        used = set(CourseDetail.objects.filter(course_id=resp.json()['course_id'])
                   .values_list('place_id', flat=True))
        self.assertIn(good.id, used)
        self.assertNotIn(bad.id, used)  # 2.5점 장소는 절대 코스에 들어가지 않는다

    @mock.patch('courses.views.search_kakao_keyword', return_value=[])
    @mock.patch('courses.views.call_ai_for_course')
    def test_no_candidates_returns_error_and_creates_no_course(self, mock_ai, mock_kakao):
        # 카카오 결과도 없고 DB 좋아요도 없으면 LLM을 부르지 않고 에러를 반환해야 한다.
        resp = self.client.post(
            self.url,
            data={'region': '존재하지않는동네', 'categories': ['카페']},
            content_type='application/json',
        )

        self.assertEqual(resp.status_code, 404)
        self.assertEqual(Course.objects.count(), 0)
        self.assertEqual(CourseDetail.objects.count(), 0)
        mock_ai.assert_not_called()  # 후보 0개면 LLM 호출 자체가 없어야 한다
class CourseVisibilityTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='owner', password='pw12345!')
        self.other = User.objects.create_user(username='other', password='pw12345!')
        self.course = Course.objects.create(
            creator=self.owner,
            llm_title='private test course',
            llm_description='private description',
            is_public=False,
        )
        self.course.saved_by.add(self.owner)
        self.url = reverse('courses:get_course_detail', kwargs={'course_id': self.course.id})

    def test_private_course_detail_is_owner_only(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

        self.client.force_login(self.other)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

        self.client.force_login(self.owner)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)


class CourseLikeTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username='owner2', password='pw12345!')
        self.other = User.objects.create_user(username='other2', password='pw12345!')
        self.course = Course.objects.create(
            creator=self.owner,
            llm_title='public course',
            llm_description='public description',
            is_public=True,
        )
        self.like_url = reverse('courses:toggle_course_like', kwargs={'course_id': self.course.id})

    def test_like_toggle_updates_count_and_saved_list(self):
        self.client.force_login(self.other)

        response = self.client.post(self.like_url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['is_liked'])
        self.assertEqual(response.json()['like_count'], 1)
        self.assertTrue(self.course.saved_by.filter(id=self.other.id).exists())

        saved_response = self.client.get(reverse('courses:get_saved_courses'))
        self.assertEqual(saved_response.status_code, 200)
        self.assertEqual([course['id'] for course in saved_response.json()], [self.course.id])

        response = self.client.post(self.like_url)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()['is_liked'])
        self.assertEqual(response.json()['like_count'], 0)

    def test_created_courses_are_separate_from_liked_courses(self):
        self.course.saved_by.add(self.owner)
        self.client.force_login(self.owner)

        created_response = self.client.get(reverse('courses:get_created_courses'))
        liked_response = self.client.get(reverse('courses:get_saved_courses'))

        self.assertEqual(created_response.status_code, 200)
        self.assertEqual(liked_response.status_code, 200)
        self.assertEqual([course['id'] for course in created_response.json()], [self.course.id])
        self.assertEqual(liked_response.json(), [])

    def test_popular_courses_are_sorted_by_like_count_and_limited(self):
        users = [
            User.objects.create_user(username=f'fan{i}', password='pw12345!')
            for i in range(6)
        ]
        courses = []
        for i in range(6):
            course = Course.objects.create(
                creator=self.owner,
                llm_title=f'course {i}',
                llm_description='description',
                is_public=True,
            )
            for fan in users[:i]:
                course.saved_by.add(fan)
            courses.append(course)

        response = self.client.get(reverse('courses:get_popular_courses'))

        self.assertEqual(response.status_code, 200)
        ids = [course['id'] for course in response.json()]
        self.assertEqual(len(ids), 5)
        self.assertEqual(ids[0], courses[5].id)
        self.assertEqual(ids[1], courses[4].id)
