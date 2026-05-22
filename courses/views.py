import os
import random
from django.shortcuts import render
from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view

from .models import Course, CourseDetail, Review
from .serializers import CourseSerializer, ReviewSerializer
from places.models import Place, Theme, Heart
from places.serializers import PlaceSerializer
from groups.models import Group
from accounts.models import PointHistory
from places.utils import (
    get_current_user,
    get_route_distance_duration,
    get_personalized_title,
    get_personalized_description,
    get_custom_step_description,
    search_tmap_keyword,
    get_or_create_place_obj_from_poi
)

# 1. HTML Page Renderer
def course_detail_page(request, course_id):
    kakao_js_key = getattr(settings, 'KAKAO_JS_KEY', '')
    return render(request, 'courses/course.html', {
        'course_id': course_id,
        'KAKAO_MAP_JS_KEY': kakao_js_key
    })


# 2. Get Course Detail API
@api_view(['GET'])
def get_course_detail(request, course_id):
    try:
        course = Course.objects.get(id=course_id)
    except Course.DoesNotExist:
        return Response({"error": "존재하지 않는 코스입니다."}, status=status.HTTP_404_NOT_FOUND)
    serializer = CourseSerializer(course)
    return Response(serializer.data)


# 2.5 Get Popular Courses API [NEW]
@api_view(['GET'])
def get_popular_courses(request):
    courses = Course.objects.all().order_by('-id')[:6]
    serializer = CourseSerializer(courses, many=True)
    return Response(serializer.data)


# 3. Update Course Steps and Recalculate Route API
@api_view(['POST'])
def update_course(request, course_id):
    try:
        course = Course.objects.get(id=course_id)
    except Course.DoesNotExist:
        return Response({"error": "존재하지 않는 코스입니다."}, status=status.HTTP_404_NOT_FOUND)
        
    places_ids = request.data.get('places', []) # list of place ids in new order
    if not isinstance(places_ids, list):
        return Response({"error": "places는 장소 ID 목록이어야 합니다."}, status=status.HTTP_400_BAD_REQUEST)
        
    # Delete old details
    course.details.all().delete()
    
    # Rebuild details and recalculate route durations
    prev_place = None
    
    for idx, place_id in enumerate(places_ids):
        try:
            place = Place.objects.get(id=place_id)
        except Place.DoesNotExist:
            continue
            
        travel_time = 0
        if prev_place:
            travel_time, _ = get_route_distance_duration(prev_place, place)
            
        CourseDetail.objects.create(
            course=course,
            place=place,
            visit_order=idx + 1,
            travel_time_from_prev=travel_time
        )
        prev_place = place
        
    # Refresh course details serializer
    serializer = CourseSerializer(course)
    return Response({
        "message": "코스가 성공적으로 수정되었습니다.",
        "course": serializer.data
    }, status=status.HTTP_200_OK)


# 4. Personalized course generation API
@api_view(['POST'])
def generate_course_personalized(request):
    user = get_current_user(request)
    region = request.data.get('region')
    theme = request.data.get('theme', 'default')
    group_id = request.data.get('group_id')
    
    if not region:
        return Response({"error": "지역(region) 입력은 필수입니다."}, status=status.HTTP_400_BAD_REQUEST)
        
    if group_id:
        request.session['active_group_id'] = group_id
    active_group_id = request.session.get('active_group_id')
    active_group = None
    if active_group_id:
        try:
            active_group = Group.objects.get(id=active_group_id)
        except Group.DoesNotExist:
            pass

    # 1. Fetch user's hearted places in this region
    user_hearts = Heart.objects.filter(user=user)
    if active_group:
        user_hearts = user_hearts.filter(active_group=active_group)
        
    matching_hearts = []
    for heart in user_hearts:
        p = heart.place
        if region.lower() in p.address.lower() or region.lower() in p.name.lower():
            matching_hearts.append(p)
            
    # Categorize hearts
    hearted_attractions = []
    hearted_cafes = []
    hearted_restaurants = []
    
    for place in matching_hearts:
        cat = place.category.lower() if place.category else ""
        if "카페" in cat or "커피" in cat or "디저트" in cat or "빵" in cat:
            hearted_cafes.append(place)
        elif "식당" in cat or "음식점" in cat or "한식" in cat or "일식" in cat or "중식" in cat or "양식" in cat or "푸드" in cat:
            hearted_restaurants.append(place)
        else:
            hearted_attractions.append(place)
            
    sk_key = getattr(settings, 'SK_OPENAPI_KEY', '')
    
    # 2. Build 3-step course with personalized heart anchors and fallback to Tmap
    selected_attraction = None
    attraction_source = "Heart"
    if hearted_attractions:
        selected_attraction = random.choice(hearted_attractions)
    else:
        attraction_source = "AI 추천"
        keyword = f"{region} 가볼만한곳"
        if theme == 'healing':
            keyword = f"{region} 공원"
        elif theme == 'activity':
            keyword = f"{region} 놀거리"
        elif theme == 'culture':
            keyword = f"{region} 미술관"
        pois = search_tmap_keyword(keyword, sk_key)
        if not pois:
            pois = search_tmap_keyword(f"{region} 명소", sk_key)
        if pois:
            selected_attraction = get_or_create_place_obj_from_poi(random.choice(pois[:5]))
            
    selected_cafe = None
    cafe_source = "Heart"
    if hearted_cafes:
        selected_cafe = random.choice(hearted_cafes)
    else:
        cafe_source = "AI 추천"
        pois = search_tmap_keyword(f"{region} 카페", sk_key)
        if pois:
            selected_cafe = get_or_create_place_obj_from_poi(random.choice(pois[:5]))
            
    selected_restaurant = None
    restaurant_source = "Heart"
    if hearted_restaurants:
        selected_restaurant = random.choice(hearted_restaurants)
    else:
        restaurant_source = "AI 추천"
        pois = search_tmap_keyword(f"{region} 맛집", sk_key)
        if pois:
            selected_restaurant = get_or_create_place_obj_from_poi(random.choice(pois[:5]))
            
    places_in_order = []
    if selected_attraction:
        places_in_order.append((selected_attraction, "명소", attraction_source, "14:00"))
    if selected_cafe:
        places_in_order.append((selected_cafe, "카페", cafe_source, "16:30"))
    if selected_restaurant:
        places_in_order.append((selected_restaurant, "맛집", restaurant_source, "19:00"))
        
    if not places_in_order:
        return Response({"error": "코스를 구성할 장소를 찾지 못했습니다."}, status=status.HTTP_404_NOT_FOUND)
        
    # Calculate route cache and format course list response
    course_list = []
    for idx, (place, type_name, source, time_val) in enumerate(places_in_order):
        step_num = idx + 1
        travel_time = 0
        distance_val = 0
        
        if idx > 0:
            prev_place = places_in_order[idx - 1][0]
            travel_time, distance_val = get_route_distance_duration(prev_place, place)
            
        course_list.append({
            "step": step_num,
            "type": type_name,
            "time": time_val,
            "source": source,
            "place": PlaceSerializer(place).data,
            "travel_time_from_prev": travel_time,
            "distance_from_prev": int(distance_val),
            "description": get_custom_step_description(type_name, place.name, source)
        })
        
    # 3. Create and Save Course
    theme_obj = Theme.objects.filter(name__icontains=theme).first()
    if not theme_obj:
        theme_obj = Theme.objects.first()
        
    heart_count = sum(1 for p in places_in_order if p[2] == "Heart")
    title = get_personalized_title(region, theme, heart_count)
    desc = get_personalized_description(region, theme, places_in_order)
    
    course_instance = Course.objects.create(
        group=active_group,
        theme=theme_obj,
        llm_title=title,
        llm_description=desc
    )
    
    for idx, (place, _, _, _) in enumerate(places_in_order):
        travel_time = course_list[idx]["travel_time_from_prev"]
        CourseDetail.objects.create(
            course=course_instance,
            place=place,
            visit_order=idx + 1,
            travel_time_from_prev=travel_time
        )
        
    return Response({
        "course_id": course_instance.id,
        "llm_title": course_instance.llm_title,
        "llm_description": course_instance.llm_description,
        "region": region,
        "theme": theme,
        "course": course_list
    }, status=status.HTTP_200_OK)


# 5. Review submission API
@api_view(['POST'])
def create_course_review(request):
    user = get_current_user(request)
    course_id = request.data.get('course_id')
    rating = request.data.get('rating')
    content = request.data.get('content')
    is_anonymous = request.data.get('is_anonymous', False)
    
    if not course_id or rating is None or not content:
        return Response({"error": "course_id, rating, content는 필수 입력 항목입니다."}, status=status.HTTP_400_BAD_REQUEST)
        
    try:
        course = Course.objects.get(id=course_id)
    except Course.DoesNotExist:
        return Response({"error": "존재하지 않는 코스입니다."}, status=status.HTTP_404_NOT_FOUND)
        
    review = Review.objects.create(
        course=course,
        user=user,
        is_anonymous=is_anonymous,
        rating=int(rating),
        content=content
    )

    # Record 1 Point for Text Review
    PointHistory.objects.create(
        user=user,
        amount=1,
        reason=f"코스 '{course.llm_title}' 후기 작성 보상"
    )
    user.total_points += 1
    user.save(update_fields=['total_points'])

    return Response(ReviewSerializer(review).data, status=status.HTTP_201_CREATED)


# 6. Legacy Course generator (standard/public)
@api_view(['POST'])
def generate_course(request):
    region = request.data.get('region')
    theme = request.data.get('theme')
    
    if not region:
        return Response({"error": "지역(region) 입력은 필수입니다."}, status=status.HTTP_400_BAD_REQUEST)
        
    # Get Places in the region
    region_places = Place.objects.filter(address__icontains=region)
    if not region_places.exists():
        return Response({"error": "해당 지역의 장소 데이터가 없습니다."}, status=status.HTTP_404_NOT_FOUND)
        
    # Filter by category
    cafes = region_places.filter(category__icontains="카페")
    restaurants = region_places.filter(category__icontains="식당")
    attractions = region_places.exclude(category__icontains="카페").exclude(category__icontains="식당")
    
    selected_attraction = attractions.first() if attractions.exists() else region_places.first()
    selected_cafe = cafes.first() if cafes.exists() else None
    selected_restaurant = restaurants.first() if restaurants.exists() else None
    
    course_list = []
    idx = 1
    
    if selected_attraction:
        course_list.append({
            "step": idx,
            "type": "명소",
            "time": "14:00",
            "place": PlaceSerializer(selected_attraction).data,
            "travel_time_from_prev": 0,
            "distance_from_prev": 0,
            "description": f"인기 명소 {selected_attraction.name}을 방문합니다."
        })
        idx += 1
        
    if selected_cafe:
        travel_time = 0
        if selected_attraction:
            travel_time, _ = get_route_distance_duration(selected_attraction, selected_cafe)
        course_list.append({
            "step": idx,
            "type": "카페",
            "time": "16:30",
            "place": PlaceSerializer(selected_cafe).data,
            "travel_time_from_prev": travel_time,
            "distance_from_prev": 0,
            "description": f"아늑한 카페 {selected_cafe.name}에서 티타임을 가집니다."
        })
        idx += 1
        
    if selected_restaurant:
        travel_time = 0
        prev_place = selected_cafe if selected_cafe else selected_attraction
        if prev_place:
            travel_time, _ = get_route_distance_duration(prev_place, selected_restaurant)
        course_list.append({
            "step": idx,
            "type": "맛집",
            "time": "19:00",
            "place": PlaceSerializer(selected_restaurant).data,
            "travel_time_from_prev": travel_time,
            "distance_from_prev": 0,
            "description": f"맛있는 식사 장소 {selected_restaurant.name}에서 저녁 식사를 합니다."
        })
        
    theme_obj = Theme.objects.filter(name__icontains=theme).first() if theme else None
    course_instance = Course.objects.create(
        group=None,
        theme=theme_obj,
        llm_title=f"{region} 일반 추천 데이트 코스",
        llm_description="일반적으로 추천하는 데이트 코스입니다."
    )
    
    for c_step in course_list:
        CourseDetail.objects.create(
            course=course_instance,
            place=Place.objects.get(id=c_step["place"]["id"]),
            visit_order=c_step["step"],
            travel_time_from_prev=c_step["travel_time_from_prev"]
        )
        
    return Response({
        "course_id": course_instance.id,
        "llm_title": course_instance.llm_title,
        "llm_description": course_instance.llm_description,
        "region": region,
        "theme": theme,
        "course": course_list
    })
