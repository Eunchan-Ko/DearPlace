from django.contrib import admin
from .models import Course, CourseDetail, Review, LLMLog

admin.site.register(Course)
admin.site.register(CourseDetail)
admin.site.register(Review)

@admin.register(LLMLog)
class LLMLogAdmin(admin.ModelAdmin):
    list_display = ('id', 'created_at', 'success', 'error_message_short')
    list_filter = ('success', 'created_at')
    search_fields = ('prompt', 'response_text', 'error_message')
    readonly_fields = ('created_at',)

    def error_message_short(self, obj):
        if obj.error_message and len(obj.error_message) > 50:
            return obj.error_message[:50] + "..."
        return obj.error_message
    error_message_short.short_description = "Error Message"

