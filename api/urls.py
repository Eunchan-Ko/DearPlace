from django.urls import include, path

app_name = 'api'
urlpatterns = [
    path('places/', include('places.urls')),
    path('accounts/', include('accounts.urls')),
]