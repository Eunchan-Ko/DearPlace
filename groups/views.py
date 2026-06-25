from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404

from .models import Group, GroupMember
from .serializers import GroupSerializer
from accounts.models import Friend
from places.utils import get_current_user


def _serialize_member_user(user):
    return {
        "id": user.id,
        "username": user.username,
        "nickname": user.nickname,
        "display_name": user.nickname or user.first_name or user.username,
        "status": user.status
    }


def _serialize_group_for_user(group, user, membership=None):
    data = GroupSerializer(group).data
    if membership is None:
        membership = GroupMember.objects.filter(group=group, user=user).first()
    data['role'] = membership.role if membership else ''
    data['can_delete'] = bool(membership and membership.role == 'leader')
    return data


@api_view(['GET', 'POST'])
def user_groups(request):
    user = get_current_user(request)
    if not user:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)

    if request.method == 'GET':
        # 참여중(accepted)인 그룹만 반환
        memberships = GroupMember.objects.filter(
            user=user, status=GroupMember.STATUS_ACCEPTED
        ).select_related('group')
        groups = [_serialize_group_for_user(m.group, user, m) for m in memberships]
        return Response(groups)

    elif request.method == 'POST':
        name = request.data.get('name')
        group_type = request.data.get('type', 'couple')
        invitee_usernames = request.data.get('invitee_usernames', []) or []
        if not name:
            return Response({"error": "그룹명이 필요합니다."}, status=status.HTTP_400_BAD_REQUEST)

        group = Group.objects.create(name=name, type=group_type)
        GroupMember.objects.create(
            group=group, user=user, role='leader', status=GroupMember.STATUS_ACCEPTED
        )
        request.session['active_group_id'] = group.id
        request.session['solo_mode'] = False

        # 친구로 등록된 유저만 초대 가능 (pending 상태로 생성)
        User = get_user_model()
        invited = []
        for uname in invitee_usernames:
            target = User.objects.filter(username=uname).first()
            if not target or target.id == user.id:
                continue
            if not Friend.is_friend(user, target):
                continue
            _, created = GroupMember.objects.get_or_create(
                group=group, user=target,
                defaults={'role': 'member', 'status': GroupMember.STATUS_PENDING}
            )
            if created:
                invited.append(target.username)

        data = GroupSerializer(group).data
        data['invited'] = invited
        data['role'] = 'leader'
        data['can_delete'] = True
        return Response(data, status=status.HTTP_201_CREATED)


@api_view(['DELETE'])
def delete_group(request, group_id):
    user = get_current_user(request)
    if not user:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)

    group = get_object_or_404(Group, id=group_id)
    membership = GroupMember.objects.filter(
        group=group, user=user, status=GroupMember.STATUS_ACCEPTED
    ).first()
    if not membership or membership.role != 'leader':
        return Response({"error": "그룹장만 그룹을 삭제할 수 있습니다."}, status=status.HTTP_403_FORBIDDEN)

    if request.session.get('active_group_id') == group.id:
        request.session['active_group_id'] = None
        request.session['solo_mode'] = True

    group.delete()
    return Response({"message": "그룹이 삭제되었습니다."})


@api_view(['POST'])
def switch_group(request):
    user = get_current_user(request)
    if not user:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)

    group_id = request.data.get('group_id')
    if group_id is None:
        return Response({"error": "group_id가 제공되지 않았습니다."}, status=status.HTTP_400_BAD_REQUEST)

    # 참여중인 그룹으로만 전환 가능
    if not GroupMember.objects.filter(
        group_id=group_id, user=user, status=GroupMember.STATUS_ACCEPTED
    ).exists():
        return Response({"error": "참여중인 그룹이 아닙니다."}, status=status.HTTP_403_FORBIDDEN)

    request.session['active_group_id'] = group_id
    request.session['solo_mode'] = False
    return Response({"message": "Successfully switched active group."})


@api_view(['POST'])
def enter_solo_mode(request):
    """그룹 없이 '혼자 가기' 모드로 진입한다. 활성 그룹을 해제하고 솔로 플래그를 세션에 기록.
    이 플래그가 있으면 current_user의 첫 그룹 자동 폴백이 비활성화된다."""
    user = get_current_user(request)
    if not user:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)

    request.session['active_group_id'] = None
    request.session['solo_mode'] = True
    return Response({"message": "혼자 가기 모드로 전환되었습니다."})


@api_view(['GET'])
def group_members(request, group_id):
    """그룹 구성원 목록 (참여중 + 초대중). 해당 그룹의 참여중 구성원만 조회 가능."""
    user = get_current_user(request)
    if not user:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)

    group = get_object_or_404(Group, id=group_id)
    if not GroupMember.objects.filter(
        group=group, user=user, status=GroupMember.STATUS_ACCEPTED
    ).exists():
        return Response({"error": "권한이 없습니다."}, status=status.HTTP_403_FORBIDDEN)

    members = GroupMember.objects.filter(group=group).select_related('user')
    accepted = [_serialize_member_user(m.user) for m in members if m.status == GroupMember.STATUS_ACCEPTED]
    pending = [_serialize_member_user(m.user) for m in members if m.status == GroupMember.STATUS_PENDING]
    return Response({
        "group": GroupSerializer(group).data,
        "members": accepted,
        "pending_members": pending,
    })


@api_view(['POST'])
def invite_to_group(request, group_id):
    """기존 그룹에 친구를 초대한다 (pending 생성). body: {invitee_usernames: [...]}
    해당 그룹의 참여중 구성원만 초대할 수 있고, 본인의 친구만 초대 가능."""
    user = get_current_user(request)
    if not user:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)

    group = get_object_or_404(Group, id=group_id)
    if not GroupMember.objects.filter(
        group=group, user=user, status=GroupMember.STATUS_ACCEPTED
    ).exists():
        return Response({"error": "그룹 구성원만 초대할 수 있습니다."}, status=status.HTTP_403_FORBIDDEN)

    invitee_usernames = request.data.get('invitee_usernames', []) or []
    User = get_user_model()
    invited, skipped = [], []
    for uname in invitee_usernames:
        target = User.objects.filter(username=uname).first()
        if not target or target.id == user.id:
            continue
        if not Friend.is_friend(user, target):
            skipped.append(uname)
            continue
        _, created = GroupMember.objects.get_or_create(
            group=group, user=target,
            defaults={'role': 'member', 'status': GroupMember.STATUS_PENDING}
        )
        if created:
            invited.append(uname)
        else:
            skipped.append(uname)

    return Response({"message": f"{len(invited)}명을 초대했습니다.", "invited": invited, "skipped": skipped})


@api_view(['GET'])
def my_invitations(request):
    """현재 유저가 받은 그룹 초대(pending) 목록"""
    user = get_current_user(request)
    if not user:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)

    pending = GroupMember.objects.filter(
        user=user, status=GroupMember.STATUS_PENDING
    ).select_related('group')
    invitations = []
    for m in pending:
        leader = GroupMember.objects.filter(
            group=m.group, role='leader', status=GroupMember.STATUS_ACCEPTED
        ).select_related('user').first()
        invitations.append({
            "membership_id": m.id,
            "group": GroupSerializer(m.group).data,
            "invited_by": _serialize_member_user(leader.user) if leader else None,
        })
    return Response({"invitations": invitations})


@api_view(['POST'])
def respond_invitation(request, membership_id):
    """그룹 초대 응답. body: {action: 'accept'|'reject'}"""
    user = get_current_user(request)
    if not user:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)

    membership = get_object_or_404(GroupMember, id=membership_id)
    if membership.user_id != user.id:
        return Response({"error": "권한이 없습니다."}, status=status.HTTP_403_FORBIDDEN)
    if membership.status != GroupMember.STATUS_PENDING:
        return Response({"error": "이미 처리된 초대입니다."}, status=status.HTTP_400_BAD_REQUEST)

    action = request.data.get('action')
    if action == 'reject':
        membership.delete()
        return Response({"message": "초대를 거절했습니다."})
    if action == 'accept':
        membership.status = GroupMember.STATUS_ACCEPTED
        membership.save(update_fields=['status'])
        return Response({"message": "그룹에 참여했습니다.", "group_id": membership.group_id})

    return Response({"error": "action은 accept 또는 reject여야 합니다."}, status=status.HTTP_400_BAD_REQUEST)
