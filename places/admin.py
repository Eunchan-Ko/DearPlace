from django.contrib import admin
from .models import Place, Theme, Heart, RouteCache

admin.site.register(Place)
admin.site.register(Theme)
admin.site.register(Heart)
admin.site.register(RouteCache)
