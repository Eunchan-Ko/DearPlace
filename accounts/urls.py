from django.urls import path
from dearplace.views import spa_view
from . import views

app_name = 'accounts'

urlpatterns = [
    # SPA로 이식 완료 → Django는 SPA 셸을 서빙 (기존 signup_page 템플릿 은퇴)
    path('signup/', spa_view, name='signup_page'),
    path('api/users/current/', views.current_user, name='current_user'),
    path('api/users/login/', views.login_view, name='login'),
    path('api/users/logout/', views.logout_view, name='logout'),
    path('api/users/switch/', views.switch_user, name='switch_user'),
    path('api/users/signup/', views.signup_view, name='signup'),
    path('api/users/check-username/', views.check_username, name='check_username'),
    path('api/users/check-nickname/', views.check_nickname, name='check_nickname'),
    path('api/users/nickname/', views.set_nickname, name='set_nickname'),
    path('api/users/status/', views.set_status, name='set_status'),
    path('api/users/profile-image/', views.set_profile_image, name='set_profile_image'),
    path('api/users/social-login/<str:provider>/', views.social_login_view, name='social_login'),
    # 마이페이지 & 친구 API
    path('api/users/search/', views.user_search, name='user_search'),
    path('api/users/<str:username>/profile/', views.user_profile, name='user_profile'),
    path('api/users/<str:username>/hearts/', views.user_liked_places, name='user_liked_places'),
    path('api/friends/', views.my_friends, name='my_friends'),
    path('api/friends/add/', views.friend_add, name='friend_add'),
    path('api/friends/remove/', views.friend_remove, name='friend_remove'),
]
