from django.shortcuts import render
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view

from groups.models import Group, GroupMember
from places.utils import get_current_user

@api_view(['GET'])
def current_user(request):
    user = get_current_user(request)
    active_group_id = request.session.get('active_group_id')
    active_group = None
    if active_group_id:
        try:
            active_group = Group.objects.get(id=active_group_id)
        except Group.DoesNotExist:
            pass
            
    if not active_group:
        # Fallback to user's first group member group
        member = GroupMember.objects.filter(user=user).first()
        if member:
            active_group = member.group
            request.session['active_group_id'] = active_group.id
            
    # Fetch all test users for simulated switches
    User = get_user_model()
    users_list = [{"id": u.id, "username": u.username, "status": u.status} for u in User.objects.all()]
            
    return Response({
        "user": {
            "id": user.id,
            "username": user.username,
            "status": user.status,
            "total_points": user.total_points
        },
        "active_group": {
            "id": active_group.id,
            "name": active_group.name,
            "type": active_group.type
        } if active_group else None,
        "users_list": users_list
    })


@api_view(['POST'])
def switch_user(request):
    username = request.data.get('username')
    User = get_user_model()
    try:
        user = User.objects.get(username=username)
        request.session['simulated_user_id'] = user.id
        
        member = GroupMember.objects.filter(user=user).first()
        if member:
            request.session['active_group_id'] = member.group.id
        else:
            request.session['active_group_id'] = None
            
        return Response({"message": f"Successfully switched user to {username}."})
    except User.DoesNotExist:
        return Response({"error": "User not found."}, status=status.HTTP_404_NOT_FOUND)
