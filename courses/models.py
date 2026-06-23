from django.db import models
from django.conf import settings

class Course(models.Model):
    creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_courses')
    saved_by = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name='saved_courses')
    group = models.ForeignKey('groups.Group', on_delete=models.SET_NULL, null=True, blank=True, related_name='courses')
    theme = models.ForeignKey('places.Theme', on_delete=models.SET_NULL, null=True, blank=True, related_name='courses')
    llm_title = models.CharField(max_length=200)
    llm_description = models.TextField(blank=True)
    is_public = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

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

