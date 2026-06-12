import os
import random
import json          # JSON 직렬화/역직렬화를 위해 필요
import requests      # 외부 API(Google Maps 등) 호출을 위해 필요
from django.shortcuts import render
from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view
from dotenv import load_dotenv

# OpenAI 라이브러리 추가
# from openai import OpenAI 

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

load_dotenv()

GMS_KEY = os.getenv("GMS_API_KEY")
GMS_URL = "https://gms.ssafy.io/gmsapi/api.openai.com/v1"
MODE = os.getenv("MODE", "GMS")

headers = {
    "Authorization": f"Bearer {GMS_KEY}",
    "Accept": "application/json",
}

gms_headers = {
    "Authorization": f"Bearer {GMS_KEY}",
    "Content-Type": "application/json",
    "Accept": "application/json",
}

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


# 1. 이동 시간 확인 함수 (Google Distance Matrix API)
def get_travel_time_seconds(origin, destination):
    api_key = settings.GOOGLE_MAPS_API_KEY
    url = "https://maps.googleapis.com/maps/api/distancematrix/json"
    params = {
        'origins': f"{origin.latitude},{origin.longitude}",
        'destinations': f"{destination.latitude},{destination.longitude}",
        'mode': 'walking',
        'key': api_key
    }
    try:
        response = requests.get(url, params=params).json()
        return response['rows'][0]['elements'][0]['duration']['value'] # 초 단위
    except:
        return 99999 # 에러 시 큰 값 반환

# 2. AI 호출 함수 (GPT-4o-mini)
def call_ai_for_course(region, categories, places_data, user=None, group=None):
    from .models import LLMLog
    
    gms_key = getattr(settings, 'GMS_API_KEY', '')
    gms_url = "https://gms.ssafy.io/gmsapi/api.openai.com/v1"

    headers = {
        "Authorization": f"Bearer {gms_key}",
        "Accept": "application/json",
    }
    # client = OpenAI(api_key=settings.GMS_API_KEY)
    prompt = f"""
    당신은 전문 데이트 코스 플래너입니다.
    지역: {region}
    카테고리 구성: {', '.join(categories)}
    
    [가용 장소 리스트]
    {json.dumps(places_data, ensure_ascii=False)}
    
    위 장소들을 사용하여 {', '.join(categories)} 순서로 3단계 데이트 코스를 구성하세요.
    - 각 장소 간 도보 이동 시간은 30분(1800초) 이내여야 합니다.
    - 가장 효율적인 동선을 짜주세요.
    
    응답은 아래 JSON 형식으로만 반환하세요:
    {{
        "course_title": "코스 이름",
        "course_description": "코스 설명",
        "steps": [
            {{"place_id": 1, "reason": "추천 이유"}},
            {{"place_id": 2, "reason": "추천 이유"}},
            {{"place_id": 3, "reason": "추천 이유"}}
        ]
    }}
    """
    params = {
        "model":"gpt-4o-mini",
        "messages":[{"role": "system", "content": "너는 장소 추천 전문가야."},
                  {"role": "user", "content": prompt}],
        "response_format": {"type": "json_object"}
    }

    response_text = None
    success = False
    error_message = None

    try:    
        response = requests.post(f"{gms_url}/chat/completions", headers=headers, json=params)
        response_text = response.text
        response.raise_for_status()
        
        result_json = response.json()
        result_content = result_json['choices'][0]['message']['content']
        parsed_result = json.loads(result_content)
        success = True
        return parsed_result
    except Exception as e:
        error_message = str(e)
        print(f"AI 호출 에러: {e}")
        return None
    finally:
        try:
            LLMLog.objects.create(
                user=user,
                group=group,
                region=region,
                categories=categories,
                places_data=places_data,
                prompt=prompt,
                response_text=response_text,
                success=success,
                error_message=error_message
            )
        except Exception as log_err:
            print(f"Failed to save LLM Log: {log_err}")

# 3. 메인 API 함수
@api_view(['POST'])
def generate_course_personalized(request):
    user = get_current_user(request)
    region = request.data.get('region')
    categories = request.data.get('categories', ['명소', '카페', '맛집'])
    group_id = request.data.get('group_id')

    if not region:
        return Response({"error": "지역 정보가 필요합니다."}, status=status.HTTP_400_BAD_REQUEST)

    # 그룹 정보 조회 및 멤버들의 좋아요 수집
    group = None
    if group_id:
        try:
            group = Group.objects.get(id=group_id)
        except (Group.DoesNotExist, ValueError, TypeError):
            pass

    if group:
        member_user_ids = group.members.values_list('user_id', flat=True)
        candidate_places = Place.objects.filter(
            hearts__user_id__in=member_user_ids,
            address__icontains=region
        ).distinct()
    elif user:
        # Fallback if no group context: use current user's hearts or search by address
        candidate_places = Place.objects.filter(
            hearts__user_id=user.id,
            address__icontains=region
        ).distinct()
        if not candidate_places.exists():
            candidate_places = Place.objects.filter(address__icontains=region)
    else:
        candidate_places = Place.objects.filter(address__icontains=region)

    # AI 전달용 데이터 직렬화
    places_data = [
        {"id": p.id, "name": p.name, "category": p.category, "address": p.address}
        for p in candidate_places
    ]
    # AI를 통해 코스 생성
    try:
        ai_result = call_ai_for_course(region, categories, places_data, user=user, group=group)
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    if not ai_result:
        return Response({"error": "AI 코스 생성에 실패했습니다. (외부 API 응답 오류)"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    # DB 저장 로직
    course = Course.objects.create(
        group=group,
        llm_title=ai_result['course_title'],
        llm_description=ai_result['course_description']
    )
    
    course_list = []
    prev_place = None
    for i, step in enumerate(ai_result['steps']):
        try:
            place = Place.objects.get(id=step['place_id'])
        except Place.DoesNotExist:
            place = candidate_places.first()
            if not place:
                continue
        
        travel_time = 0
        distance = 0
        if prev_place:
            travel_time, distance = get_route_distance_duration(prev_place, place)
            
        CourseDetail.objects.create(
            course=course,
            place=place,
            visit_order=i + 1,
            travel_time_from_prev=travel_time
        )
        
        course_list.append({
            "step": i + 1,
            "place": PlaceSerializer(place).data,
            "travel_time_from_prev": travel_time,
            "distance_from_prev": distance,
            "description": step.get('reason', '')
        })
        
        prev_place = place

    return Response({
        "course_id": course.id,
        "llm_title": course.llm_title,
        "llm_description": course.llm_description,
        "course": course_list,
        "result": ai_result
    }, status=status.HTTP_200_OK)



# 5. Review submission API
@api_view(['POST'])
def create_course_review(request):
    user = get_current_user(request)
    if not user:
        return Response({"error": "로그인이 필요합니다."}, status=status.HTTP_401_UNAUTHORIZED)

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
