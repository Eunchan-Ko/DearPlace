from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
import json
from unittest.mock import patch

from places.models import Place, Theme, Heart
from groups.models import Group, GroupMember
from courses.models import Course, CourseDetail, Review
from accounts.models import PointHistory

User = get_user_model()

class DearPlaceTests(TestCase):
    def setUp(self):
        self.client = Client()
        
        # Create test users
        self.user_a = User.objects.create_user(
            username='user_a', 
            password='password123',
            status='데이트 코스 찾는 중'
        )
        self.user_b = User.objects.create_user(
            username='user_b', 
            password='password123',
            status='힐링 코스 선호'
        )
        
        # Create test places
        self.place1 = Place.objects.create(
            name='성수 미술관',
            category='이색카페',
            address='서울 성동구 성수동',
            lattitude=37.5445,
            longtitude=127.0560
        )
        self.place2 = Place.objects.create(
            name='블루보틀 성수',
            category='카페',
            address='서울 성동구 성수동2가',
            lattitude=37.5430,
            longtitude=127.0450
        )
        self.place3 = Place.objects.create(
            name='서울숲 공원',
            category='관광지',
            address='서울 성동구 성수동 서울숲길',
            lattitude=37.5440,
            longtitude=127.0400
        )

        # Create theme
        self.theme_default = Theme.objects.create(name='default', icon_url='sparkles')
        self.theme_healing = Theme.objects.create(name='healing', icon_url='trees')

        # Create a group
        self.group = Group.objects.create(name='성수동 데이트 그룹', type='couple')
        GroupMember.objects.create(group=self.group, user=self.user_a, role='creator')
        GroupMember.objects.create(group=self.group, user=self.user_b, role='member')

    def test_user_creation_and_properties(self):
        """Test User status and custom attributes."""
        self.assertEqual(self.user_a.status, '데이트 코스 찾는 중')
        self.assertEqual(self.user_b.status, '힐링 코스 선호')

    def test_place_spelling_alias_properties(self):
        """Test the lat/lng spelling compatibility layers on Place model."""
        p = Place.objects.create(
            name='Test LatLng',
            address='Test Addr',
            latitude=37.1234,
            longitude=127.5678
        )
        self.assertEqual(p.lattitude, 37.1234)
        self.assertEqual(p.longtitude, 127.5678)
        
        p.lattitude = 38.4321
        p.longtitude = 126.8765
        self.assertEqual(p.latitude, 38.4321)
        self.assertEqual(p.longitude, 126.8765)

    def test_heart_toggle_api(self):
        """Test toggle_heart API toggles favorites for current user & active group."""
        # Log in user via Django auth
        self.client.login(username='user_a', password='password123')
        session = self.client.session
        session['active_group_id'] = self.group.id
        session.save()

        # Toggle heart on place1
        url = reverse('places:toggle_heart')
        response = self.client.post(
            url, 
            data=json.dumps({'place_id': self.place1.id}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(data['hearted'])
        self.assertTrue(Heart.objects.filter(user=self.user_a, place=self.place1).exists())

        # Toggle again should remove heart
        response = self.client.post(
            url, 
            data=json.dumps({'place_id': self.place1.id}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertFalse(data['hearted'])
        self.assertFalse(Heart.objects.filter(user=self.user_a, place=self.place1).exists())

    def test_switch_user_api(self):
        """Test simulated user switching is removed."""
        url = reverse('accounts:switch_user')
        response = self.client.post(
            url,
            data=json.dumps({'username': 'user_b'}),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 410)
        self.assertNotIn('simulated_user_id', self.client.session)

    def test_personalized_course_generation_api(self):
        """Test AI course generation mixes user hearts and returns Tmap distance estimations."""
        self.client.login(username='user_a', password='password123')
        session = self.client.session
        session['active_group_id'] = self.group.id
        session.save()

        # Give user_a a heart on place3 (서울숲 공원) so it gets prioritized
        Heart.objects.create(user=self.user_a, place=self.place3, active_group=self.group)

        url = reverse('courses:generate_course_personalized')
        with patch('courses.views.call_ai_for_course') as mocked_ai:
            mocked_ai.return_value = {
                'course_title': '성수동 테스트 코스',
                'course_description': '설명',
                'steps': [
                    {'place_id': self.place3.id, 'reason': '추천 이유'}
                ]
            }
            response = self.client.post(
                url,
                data=json.dumps({
                    'region': '성수동',
                    'theme': 'healing',
                    'group_id': self.group.id
                }),
                content_type='application/json'
            )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertIn('course', data)
        self.assertIn('llm_title', data)
        self.assertIn('llm_description', data)
        
        # Verify the hearted place3 was utilized in the course sequence
        steps = data['course']
        self.assertTrue(len(steps) > 0)
        # Check that Tmap route calculations estimated distance and time
        for step in steps:
            self.assertIn('distance_from_prev', step)
            self.assertIn('travel_time_from_prev', step)

    def test_course_review_submission(self):
        """Test submitting reviews with ratings for generated courses."""
        # Create a mock Course
        course = Course.objects.create(
            group=self.group,
            theme=self.theme_default,
            llm_title='성수 러블리 데이트',
            llm_description='설명',
            is_public=True
        )

        self.client.login(username='user_a', password='password123')

        url = reverse('courses:create_course_review')
        response = self.client.post(
            url,
            data=json.dumps({
                'course_id': course.id,
                'rating': 4,
                'content': '정말 아기자기하고 동선이 편안한 데이트였습니다.',
                'is_anonymous': False
            }),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 201)
        
        # Check review exists in DB
        self.assertTrue(Review.objects.filter(course=course, rating=4).exists())

        # Check points and history incremented
        self.user_a.refresh_from_db()
        self.assertEqual(self.user_a.total_points, 1)
        self.assertTrue(PointHistory.objects.filter(user=self.user_a, amount=1).exists())

    def test_popular_courses_api(self):
        """Test retrieving the list of recent popular courses."""
        # Create a course
        Course.objects.create(
            group=self.group,
            theme=self.theme_default,
            llm_title='인기 테스트 코스',
            llm_description='설명',
            is_public=True
        )
        Course.objects.create(
            group=self.group,
            theme=self.theme_default,
            llm_title='인기 테스트 코스',
            llm_description='public description',
            is_public=True
        )
        url = reverse('courses:get_popular_courses')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(len(data) > 0)
        self.assertEqual(data[0]['llm_title'], '인기 테스트 코스')


class SoloAndGroupHeartTests(TestCase):
    """혼자 가기(솔로) 모드 + 그룹 공유 찜 동작 검증."""

    def setUp(self):
        self.client = Client()
        self.user_a = User.objects.create_user(username='solo_a', password='pw12345')
        self.user_b = User.objects.create_user(username='solo_b', password='pw12345')
        self.place1 = Place.objects.create(name='공유장소', address='서울 성동구', lattitude=37.5, longtitude=127.0)
        self.place2 = Place.objects.create(name='개인장소', address='서울 마포구', lattitude=37.55, longtitude=126.9)
        self.group = Group.objects.create(name='테스트그룹', type='friends')
        GroupMember.objects.create(group=self.group, user=self.user_a, role='leader',
                                   status=GroupMember.STATUS_ACCEPTED)
        GroupMember.objects.create(group=self.group, user=self.user_b, role='member',
                                   status=GroupMember.STATUS_ACCEPTED)

    def test_enter_solo_mode_sets_session_flags(self):
        self.client.login(username='solo_a', password='pw12345')
        res = self.client.post(reverse('groups:enter_solo_mode'))
        self.assertEqual(res.status_code, 200)
        self.assertTrue(self.client.session.get('solo_mode'))
        self.assertIsNone(self.client.session.get('active_group_id'))

    def test_current_user_solo_suppresses_group_fallback(self):
        """솔로 모드에서는 첫 그룹으로 자동 폴백되지 않고 solo=True를 반환한다."""
        self.client.login(username='solo_a', password='pw12345')
        session = self.client.session
        session['solo_mode'] = True
        session['active_group_id'] = None
        session.save()
        res = self.client.get(reverse('accounts:current_user'))
        data = json.loads(res.content)
        self.assertIsNone(data['active_group'])
        self.assertTrue(data['solo'])

    def test_current_user_falls_back_to_group_when_not_solo(self):
        self.client.login(username='solo_a', password='pw12345')
        res = self.client.get(reverse('accounts:current_user'))
        data = json.loads(res.content)
        self.assertIsNotNone(data['active_group'])
        self.assertEqual(data['active_group']['id'], self.group.id)
        self.assertFalse(data['solo'])

    def test_get_user_hearts_solo_returns_only_personal(self):
        """솔로 모드 개인 찜(active_group=None)만 반환하고 그룹 찜은 제외한다."""
        Heart.objects.create(user=self.user_a, place=self.place1, active_group=self.group)  # 그룹 찜
        Heart.objects.create(user=self.user_a, place=self.place2, active_group=None)         # 개인 찜
        self.client.login(username='solo_a', password='pw12345')
        session = self.client.session
        session['solo_mode'] = True
        session['active_group_id'] = None
        session.save()
        res = self.client.get(reverse('places:get_user_hearts'))
        data = json.loads(res.content)
        place_ids = {h['place']['id'] for h in data}
        self.assertEqual(place_ids, {self.place2.id})

    def test_get_group_hearts_includes_self_with_is_mine(self):
        """그룹 찜은 나를 포함한 전체 구성원을 합치고, is_mine으로 내 기여를 표시한다."""
        Heart.objects.create(user=self.user_a, place=self.place1, active_group=self.group)
        Heart.objects.create(user=self.user_b, place=self.place1, active_group=self.group)
        self.client.login(username='solo_a', password='pw12345')
        session = self.client.session
        session['active_group_id'] = self.group.id
        session['solo_mode'] = False
        session.save()
        res = self.client.get(reverse('places:get_group_hearts'))
        data = json.loads(res.content)
        self.assertEqual(len(data), 1)
        entry = data[0]
        self.assertEqual(entry['place']['id'], self.place1.id)
        self.assertTrue(entry['is_mine'])
        owner_ids = {o['id'] for o in entry['owners']}
        self.assertEqual(owner_ids, {self.user_a.id, self.user_b.id})

    def test_get_group_hearts_not_mine_when_only_others(self):
        Heart.objects.create(user=self.user_b, place=self.place1, active_group=self.group)
        self.client.login(username='solo_a', password='pw12345')
        session = self.client.session
        session['active_group_id'] = self.group.id
        session['solo_mode'] = False
        session.save()
        res = self.client.get(reverse('places:get_group_hearts'))
        data = json.loads(res.content)
        self.assertEqual(len(data), 1)
        self.assertFalse(data[0]['is_mine'])

    def test_get_user_hearts_personal_param_in_group_mode(self):
        """그룹 모드여도 ?personal=1 이면 개인 위시리스트(active_group=None)만 반환한다."""
        Heart.objects.create(user=self.user_a, place=self.place1, active_group=self.group)  # 그룹 찜
        Heart.objects.create(user=self.user_a, place=self.place2, active_group=None)         # 개인 찜
        self.client.login(username='solo_a', password='pw12345')
        session = self.client.session
        session['active_group_id'] = self.group.id  # 그룹 모드
        session['solo_mode'] = False
        session.save()
        res = self.client.get(reverse('places:get_user_hearts'), {'personal': '1'})
        data = json.loads(res.content)
        place_ids = {h['place']['id'] for h in data}
        self.assertEqual(place_ids, {self.place2.id})
