import json

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse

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

    def test_signup_response_token_can_logout_with_csrf_checks(self):
        client = Client(enforce_csrf_checks=True)
        client.get(reverse('places:landing'))
        csrf_token = client.cookies['csrftoken'].value

        signup_response = client.post(
            reverse('accounts:signup'),
            data=json.dumps({
                'username': 'csrfuser',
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
