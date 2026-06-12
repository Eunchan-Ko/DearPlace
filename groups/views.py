from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view

from .models import Group, GroupMember
from .serializers import GroupSerializer
from places.utils import get_current_user

@api_view(['GET', 'POST'])
def user_groups(request):
    user = get_current_user(request)
    if not user:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)

    if request.method == 'GET':
        memberships = GroupMember.objects.filter(user=user)
        groups = [m.group for m in memberships]
        serializer = GroupSerializer(groups, many=True)
        return Response(serializer.data)
        
    elif request.method == 'POST':
        name = request.data.get('name')
        group_type = request.data.get('type', 'couple')
        if not name:
            return Response({"error": "그룹명이 필요합니다."}, status=status.HTTP_400_BAD_REQUEST)
            
        group = Group.objects.create(name=name, type=group_type)
        GroupMember.objects.create(group=group, user=user, role='leader')
        request.session['active_group_id'] = group.id
        return Response(GroupSerializer(group).data, status=status.HTTP_201_CREATED)


@api_view(['POST'])
def switch_group(request):
    group_id = request.data.get('group_id')
    if group_id is not None:
        request.session['active_group_id'] = group_id
        return Response({"message": "Successfully switched active group."})
    return Response({"error": "group_id가 제공되지 않았습니다."}, status=status.HTTP_400_BAD_REQUEST)
