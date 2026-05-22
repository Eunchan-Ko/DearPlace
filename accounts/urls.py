from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('api/users/current/', views.current_user, name='current_user'),
    path('api/users/switch/', views.switch_user, name='switch_user'),
]