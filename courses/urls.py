from django.urls import path
from dearplace.views import spa_view
from . import views

app_name = 'courses'

# (SPA 이식: popular-courses, course detail 모두 spa_view 서빙)
urlpatterns = [
    # SPA로 이식 완료 → Django는 빌드된 SPA 셸을 서빙 (기존 popular_courses_page 템플릿 은퇴)
    path('popular-courses/', spa_view, name='popular_courses_page'),
    # SPA로 이식 완료 → SPA 셸 서빙 (course_detail_page 템플릿 은퇴)
    path('courses/<int:course_id>/', spa_view, name='course_detail_page'),
    
    # API endpoints
    path('api/courses/popular/', views.get_popular_courses, name='get_popular_courses'),
    path('api/courses/recommended/', views.recommended_courses, name='recommended_courses'),
    path('api/courses/saved/', views.get_saved_courses, name='get_saved_courses'),
    path('api/courses/created/', views.get_created_courses, name='get_created_courses'),
    path('api/courses/<int:course_id>/', views.get_course_detail, name='get_course_detail'),
    path('api/courses/<int:course_id>/like/', views.toggle_course_like, name='toggle_course_like'),
    path('api/courses/<int:course_id>/track-view/', views.track_course_view, name='track_course_view'),
    path('api/courses/<int:course_id>/update/', views.update_course, name='update_course'),
    path('api/courses/<int:course_id>/hide/', views.hide_course, name='hide_course'),
    path('api/courses/<int:course_id>/clone/', views.clone_course, name='clone_course'),
    path('api/courses/review/', views.create_course_review, name='create_course_review'),
    path('api/courses/draft/', views.create_draft_course, name='create_draft_course'),
    path('api/courses/recommend-next/', views.recommend_next_place, name='recommend_next_place'),
    path('api/generate-course-personalized/', views.generate_course_personalized, name='generate_course_personalized'),
    path('api/generate-course/', views.generate_course, name='generate_course'),
]
