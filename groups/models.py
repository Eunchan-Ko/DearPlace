from django.db import models
from django.conf import settings

class Group(models.Model):
    name = models.CharField(max_length=100)
    type = models.CharField(max_length=50) # e.g. couple, friends, family
    status = models.CharField(max_length=50, blank=True, default='active')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class GroupMember(models.Model):
    STATUS_PENDING = 'pending'    # 그룹 초대를 받았으나 아직 수락하지 않은 상태
    STATUS_ACCEPTED = 'accepted'  # 그룹 구성원으로 참여 중
    STATUS_CHOICES = [
        (STATUS_PENDING, '초대됨'),
        (STATUS_ACCEPTED, '참여중'),
    ]

    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='members')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='group_memberships')
    role = models.CharField(max_length=50, default='member') # leader, member
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_ACCEPTED)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('group', 'user')

    def __str__(self):
        return f"{self.user.username} in {self.group.name} ({self.status})"
