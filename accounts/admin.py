from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, PointHistory

class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        (None, {'fields': ('status', 'total_points')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (None, {'fields': ('status', 'total_points')}),
    )

admin.site.register(User, CustomUserAdmin)
admin.site.register(PointHistory)
