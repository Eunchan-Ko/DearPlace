from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('signup/', views.signup_page, name='signup_page'),
    path('api/users/current/', views.current_user, name='current_user'),
    path('api/users/login/', views.login_view, name='login'),
    path('api/users/logout/', views.logout_view, name='logout'),
    path('api/users/switch/', views.switch_user, name='switch_user'),
    path('api/users/signup/', views.signup_view, name='signup'),
    path('api/users/check-username/', views.check_username, name='check_username'),
    path('api/users/social-login/<str:provider>/', views.social_login_view, name='social_login'),
]
