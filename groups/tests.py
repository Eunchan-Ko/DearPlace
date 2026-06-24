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
