from django.urls import path
from . import views

app_name = 'groups'

urlpatterns = [
    path('api/groups/', views.user_groups, name='user_groups'),
    path('api/groups/switch/', views.switch_group, name='switch_group'),
]
