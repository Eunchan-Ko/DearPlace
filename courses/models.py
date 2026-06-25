from django.db import models
from django.conf import settings
from pgvector.django import VectorField, HnswIndex

class Course(models.Model):
    creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_courses')
    saved_by = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name='saved_courses')
    group = models.ForeignKey('groups.Group', on_delete=models.SET_NULL, null=True, blank=True, related_name='courses')
    theme = models.ForeignKey('places.Theme', on_delete=models.SET_NULL, null=True, blank=True, related_name='courses')
    llm_title = models.CharField(max_length=200)
    llm_description = models.TextField(blank=True)
    is_public = models.BooleanField(default=False)
    # 마이페이지 '내가 만든 코스'에서만 숨김(per-user soft delete). 인기/추천/저장 목록엔 그대로 노출.
    is_hidden = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    # 추천용 임베딩 벡터(text-embedding-3-small, 1536차원). null=아직 미생성
    embedding = VectorField(dimensions=1536, null=True, blank=True)

    class Meta:
        indexes = [
            HnswIndex(
                name='course_embedding_hnsw',
                fields=['embedding'],
                m=16,
                ef_construction=64,
                opclasses=['vector_cosine_ops'],
            ),
        ]

    def __str__(self):
        return self.llm_title


class CourseDetail(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='details')
    place = models.ForeignKey('places.Place', on_delete=models.CASCADE, related_name='course_details')
    visit_order = models.IntegerField()
    travel_time_from_prev = models.IntegerField(default=0) # in minutes

    class Meta:
        ordering = ['visit_order']

    def __str__(self):
        return f"{self.course.llm_title} - Step {self.visit_order}: {self.place.name}"


class Review(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='course_reviews')
    is_anonymous = models.BooleanField(default=False)
    rating = models.IntegerField()
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Review for {self.course.llm_title} by {self.user.username}"


class LLMLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    group = models.ForeignKey('groups.Group', on_delete=models.SET_NULL, null=True, blank=True)
    region = models.CharField(max_length=100, blank=True, null=True)
    categories = models.JSONField(blank=True, null=True)
    places_data = models.JSONField(blank=True, null=True)
    prompt = models.TextField()
    response_text = models.TextField(blank=True, null=True)
    success = models.BooleanField(default=False)
    error_message = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"LLMLog {self.id} - {'Success' if self.success else 'Fail'} ({self.created_at})"


class CourseView(models.Model):
    """사용자가 '구경한(둘러본)' 코스 기록. 추천 신호로 사용한다.
    (user, course)당 한 행이며, 다시 볼 때마다 viewed_at이 갱신된다."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='course_views')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='views')
    viewed_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'course')

    def __str__(self):
        return f"{self.user.username} viewed {self.course.llm_title}"

