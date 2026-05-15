from django.urls import path, include
from . import views

app_name = 'places'

urlpatterns = [
    path('api/create/', views.createPlace, name='create_place'),
]