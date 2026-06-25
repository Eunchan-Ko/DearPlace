from django.urls import path
from . import views

app_name = 'places'

urlpatterns = [
    # Pages
    path('', views.landing_page, name='landing'),
    path('search/', views.search_page, name='search'),
    
    # APIs
    path('api/places/', views.getPlaces, name='get_places'),
    path('api/places/create/', views.createPlace, name='create_place'),
    path('api/places/heart/', views.toggle_heart, name='toggle_heart'),
    path('api/places/heart/hide/', views.hide_heart, name='hide_heart'),
    path('api/places/hearts/', views.get_user_hearts, name='get_user_hearts'),
    path('api/places/group-hearts/', views.get_group_hearts, name='get_group_hearts'),
    path('api/places/rating/', views.get_or_create_place_rating, name='get_or_create_place_rating'),
]