from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings

class User(AbstractUser):
    nickname = models.CharField(max_length=50, unique=True, null=True, blank=True)
    status = models.CharField(max_length=100, blank=True)
    total_points = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nickname or self.username


class Friend(models.Model):
    """
    친구 추가 관계. 상대방의 수락이 필요 없는 단방향 저장이다.
    (owner가 friend를 자신의 친구 목록에 추가한 것)
    친구 추가 자체로는 서로의 좋아요 장소를 볼 수 없으며,
    같은 그룹에 함께 속해야(그룹 초대 수락) 좋아요 장소를 공유할 수 있다.
    친구 목록은 그룹에 초대할 대상을 고르는 용도로 사용된다.
    """
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='friends'
    )
    friend = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='friend_of'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('owner', 'friend')

    def __str__(self):
        return f"{self.owner.username} -> {self.friend.username}"

    @classmethod
    def is_friend(cls, owner, target):
        return cls.objects.filter(owner=owner, friend=target).exists()


class PointHistory(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='point_histories')
    amount = models.IntegerField()
    reason = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} earned {self.amount}p: {self.reason}"
