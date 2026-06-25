import json

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from unittest.mock import patch

class AccountsAuthTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username='testuser', password='password123', status='테스트 유저')

    def test_login_with_valid_credentials(self):
        response = self.client.post(
            reverse('accounts:login'),
            data=json.dumps({
                'username': 'testuser',
                'password': 'password123'
            }),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json().get('message'), '로그인에 성공했습니다.')
        self.assertTrue('_auth_user_id' in self.client.session)

    def test_login_with_invalid_credentials(self):
        response = self.client.post(
            reverse('accounts:login'),
            data=json.dumps({
                'username': 'testuser',
                'password': 'wrongpassword'
            }),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json().get('error'), '아이디 또는 비밀번호가 올바르지 않습니다.')

    def test_logout_clears_session(self):
        self.client.login(username='testuser', password='password123')
        response = self.client.post(reverse('accounts:logout'), content_type='application/json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json().get('message'), '로그아웃되었습니다.')
        self.assertFalse('_auth_user_id' in self.client.session)

    def test_current_user_returns_authenticated_user(self):
        self.client.login(username='testuser', password='password123')
        response = self.client.get(reverse('accounts:current_user'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json().get('user', {}).get('username'), 'testuser')
        self.assertTrue(response.json().get('authenticated'))

    def test_google_username_nickname_still_requires_setup(self):
        User = get_user_model()
        user = User.objects.create_user(
            username='google_10934234',
            password='password123',
            nickname='google_10934234'
        )
        self.client.force_login(user)

        response = self.client.get(reverse('accounts:current_user'))

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json().get('needs_nickname'))

    def test_duplicate_nickname_is_rejected(self):
        User = get_user_model()
        User.objects.create_user(username='nickowner', password='password123', nickname='같은닉네임')

        response = self.client.post(
            reverse('accounts:signup'),
            data=json.dumps({
                'username': 'newuser',
                'nickname': '같은닉네임',
                'password': 'password123',
                'password_confirm': 'password123'
            }),
            content_type='application/json'
        )

        self.assertEqual(response.status_code, 400)

    def test_friend_can_be_added_by_nickname(self):
        User = get_user_model()
        owner = User.objects.create_user(username='owner', password='password123', nickname='오너')
        User.objects.create_user(username='frienduser', password='password123', nickname='친구닉')
        self.client.force_login(owner)

        response = self.client.post(
            reverse('accounts:friend_add'),
            data=json.dumps({'nickname': '친구닉'}),
            content_type='application/json'
        )

        self.assertEqual(response.status_code, 201)

    @patch('accounts.views.load_signed_state', return_value={'provider': 'google', 'next': '/'})
    @patch('accounts.views.requests.get')
    @patch('accounts.views.requests.post')
    @override_settings(
        GOOGLE_CLIENT_ID='google-client-id',
        GOOGLE_CLIENT_SECRET='google-client-secret',
        GOOGLE_REDIRECT_URI='http://testserver/api/users/social-login/google/'
    )
    def test_social_login_requires_nickname_setup(self, mock_post, mock_get, mock_state):
        mock_post.return_value.raise_for_status.return_value = None
        mock_post.return_value.json.return_value = {'access_token': 'token'}
        mock_get.return_value.raise_for_status.return_value = None
        mock_get.return_value.json.return_value = {
            'id': 'social-id',
            'email': 'social@example.com',
            'name': 'Provider Name'
        }

        response = self.client.get(reverse('accounts:social_login', kwargs={'provider': 'google'}), {'code': 'abc', 'state': 'signed'})
        self.assertEqual(response.status_code, 302)

        current = self.client.get(reverse('accounts:current_user'))
        self.assertTrue(current.json().get('needs_nickname'))

    def test_signup_response_token_can_logout_with_csrf_checks(self):
        client = Client(enforce_csrf_checks=True)
        client.get(reverse('places:landing'))
        csrf_token = client.cookies['csrftoken'].value

        signup_response = client.post(
            reverse('accounts:signup'),
            data=json.dumps({
                'username': 'csrfuser',
                'nickname': 'CSRF 닉네임',
                'password': 'password123',
                'password_confirm': 'password123'
            }),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=csrf_token
        )

        self.assertEqual(signup_response.status_code, 201)
        next_csrf_token = signup_response.json().get('csrf_token')
        self.assertTrue(next_csrf_token)

        logout_response = client.post(
            reverse('accounts:logout'),
            content_type='application/json',
            HTTP_X_CSRFTOKEN=next_csrf_token
        )

        self.assertEqual(logout_response.status_code, 200)

    @override_settings(GOOGLE_CLIENT_ID='', GOOGLE_CLIENT_SECRET='')
    def test_google_login_without_config_does_not_create_demo_user(self):
        response = self.client.get(reverse('accounts:social_login', kwargs={'provider': 'google'}))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], '/?social_error=google_config')
        User = get_user_model()
        self.assertFalse(User.objects.filter(username__startswith='google_').exists())

    @override_settings(KAKAO_REST_API_KEY='')
    def test_kakao_login_without_config_does_not_create_demo_user(self):
        response = self.client.get(reverse('accounts:social_login', kwargs={'provider': 'kakao'}))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], '/?social_error=kakao_config')
        User = get_user_model()
        self.assertFalse(User.objects.filter(username__startswith='kakao_').exists())

    @override_settings(
        GOOGLE_CLIENT_ID='google-client-id',
        GOOGLE_CLIENT_SECRET='google-client-secret',
        GOOGLE_REDIRECT_URI='http://testserver/api/users/social-login/google/'
    )
    def test_google_login_redirects_to_google_authorize(self):
        response = self.client.get(reverse('accounts:social_login', kwargs={'provider': 'google'}))

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response['Location'].startswith('https://accounts.google.com/o/oauth2/v2/auth?'))
        self.assertIn('client_id=google-client-id', response['Location'])

    @override_settings(
        KAKAO_REST_API_KEY='kakao-rest-api-key',
        KAKAO_REDIRECT_URI='http://testserver/api/users/social-login/kakao/'
    )
    def test_kakao_login_redirects_to_kakao_authorize(self):
        response = self.client.get(reverse('accounts:social_login', kwargs={'provider': 'kakao'}))

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response['Location'].startswith('https://kauth.kakao.com/oauth/authorize?'))
        self.assertIn('client_id=kakao-rest-api-key', response['Location'])
