from django.urls import path
from . import views

app_name = 'groups'

urlpatterns = [
    path('api/groups/', views.user_groups, name='user_groups'),
    path('api/groups/switch/', views.switch_group, name='switch_group'),
    path('api/groups/solo/', views.enter_solo_mode, name='enter_solo_mode'),
    path('api/groups/invitations/', views.my_invitations, name='my_invitations'),
    path('api/groups/invitations/<int:membership_id>/respond/', views.respond_invitation, name='respond_invitation'),
    path('api/groups/<int:group_id>/', views.delete_group, name='delete_group'),
    path('api/groups/<int:group_id>/members/', views.group_members, name='group_members'),
    path('api/groups/<int:group_id>/invite/', views.invite_to_group, name='invite_to_group'),
]
