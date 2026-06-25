from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Group, GroupMember


class GroupInvitationTests(TestCase):
    def test_my_invitations_include_inviter_context(self):
        User = get_user_model()
        leader = User.objects.create_user(username='leader', password='pw12345!', nickname='리더')
        invitee = User.objects.create_user(username='invitee', password='pw12345!', nickname='초대받은사람')
        group = Group.objects.create(name='주말 데이트', type='couple')
        GroupMember.objects.create(
            group=group,
            user=leader,
            role='leader',
            status=GroupMember.STATUS_ACCEPTED,
        )
        membership = GroupMember.objects.create(
            group=group,
            user=invitee,
            role='member',
            status=GroupMember.STATUS_PENDING,
        )
        self.client.force_login(invitee)

        response = self.client.get(reverse('groups:my_invitations'))

        self.assertEqual(response.status_code, 200)
        invitations = response.json()['invitations']
        self.assertEqual(invitations[0]['membership_id'], membership.id)
        self.assertEqual(invitations[0]['group']['name'], '주말 데이트')
        self.assertEqual(invitations[0]['invited_by']['display_name'], '리더')

    def test_leader_can_delete_group_and_clear_active_session(self):
        User = get_user_model()
        leader = User.objects.create_user(username='leader2', password='pw12345!', nickname='리더2')
        group = Group.objects.create(name='삭제할 그룹', type='friends')
        GroupMember.objects.create(
            group=group,
            user=leader,
            role='leader',
            status=GroupMember.STATUS_ACCEPTED,
        )
        self.client.force_login(leader)
        session = self.client.session
        session['active_group_id'] = group.id
        session['solo_mode'] = False
        session.save()

        response = self.client.delete(reverse('groups:delete_group', args=[group.id]))

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Group.objects.filter(id=group.id).exists())
        self.assertIsNone(self.client.session.get('active_group_id'))
        self.assertTrue(self.client.session.get('solo_mode'))

    def test_non_leader_cannot_delete_group(self):
        User = get_user_model()
        leader = User.objects.create_user(username='leader3', password='pw12345!', nickname='리더3')
        member = User.objects.create_user(username='member3', password='pw12345!', nickname='멤버3')
        group = Group.objects.create(name='남의 그룹', type='friends')
        GroupMember.objects.create(
            group=group,
            user=leader,
            role='leader',
            status=GroupMember.STATUS_ACCEPTED,
        )
        GroupMember.objects.create(
            group=group,
            user=member,
            role='member',
            status=GroupMember.STATUS_ACCEPTED,
        )
        self.client.force_login(member)

        response = self.client.delete(reverse('groups:delete_group', args=[group.id]))

        self.assertEqual(response.status_code, 403)
        self.assertTrue(Group.objects.filter(id=group.id).exists())
