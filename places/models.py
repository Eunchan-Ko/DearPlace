from django.db import models
from django.conf import settings
from pgvector.django import VectorField, HnswIndex

class Place(models.Model):
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=50, blank=True)
    address = models.CharField(max_length=255)

    # We keep lattitude/longtitude for frontend backward compatibility
    lattitude = models.DecimalField(max_digits=12, decimal_places=8, null=True)
    longtitude = models.DecimalField(max_digits=12, decimal_places=8, null=True)

    t_place_url = models.URLField(blank=True)
    kakao_place_url = models.URLField(blank=True) # Added for ERD compatibility
    # null = 아직 평점을 가져오지 않은 상태 (실제 0.0점과 구분하기 위함)
    rating_avg = models.FloatField(null=True, blank=True, default=None)

    # 추천용 임베딩 벡터(text-embedding-3-small, 1536차원). null=아직 미생성
    embedding = VectorField(dimensions=1536, null=True, blank=True)

    class Meta:
        indexes = [
            HnswIndex(
                name='place_embedding_hnsw',
                fields=['embedding'],
                m=16,
                ef_construction=64,
                opclasses=['vector_cosine_ops'],
            ),
        ]

    # Property mappings for latitude/longitude
    @property
    def latitude(self):
        return self.lattitude

    @latitude.setter
    def latitude(self, value):
        self.lattitude = value

    @property
    def longitude(self):
        return self.longtitude

    @longitude.setter
    def longitude(self, value):
        self.longtitude = value

    def __str__(self):
        return self.name


class Theme(models.Model):
    name = models.CharField(max_length=100)
    icon_url = models.CharField(max_length=255, blank=True)
    ai_prompt_weight = models.FloatField(default=1.0)

    def __str__(self):
        return self.name


class Heart(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='hearts')
    place = models.ForeignKey(Place, on_delete=models.CASCADE, related_name='hearts')
    active_group = models.ForeignKey('groups.Group', on_delete=models.SET_NULL, null=True, blank=True, related_name='hearts')
    created_at = models.DateTimeField(auto_now_add=True)
    # 마이페이지에서만 숨김(per-user soft delete). 그룹 공유/코스 생성 후보에는 그대로 반영된다.
    is_hidden = models.BooleanField(default=False)

    class Meta:
        unique_together = ('user', 'place', 'active_group')

    def __str__(self):
        return f"{self.user.username} liked {self.place.name}"


class RouteCache(models.Model):
    start_place = models.ForeignKey(Place, on_delete=models.CASCADE, related_name='route_starts')
    end_place = models.ForeignKey(Place, on_delete=models.CASCADE, related_name='route_ends')
    duration = models.IntegerField() # duration in seconds/minutes (we will use minutes)
    distance = models.FloatField() # distance in meters
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('start_place', 'end_place')

    def __str__(self):
        return f"Route from {self.start_place.name} to {self.end_place.name}"