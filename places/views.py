from django.shortcuts import render
from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view

from .models import Place
from .serializers import PlaceSerializer

import os
import requests
from dotenv import load_dotenv
env_path = settings.BASE_DIR / '.env'
load_dotenv(env_path)
sk_openAPI_key = os.getenv('SK-openAPI-key')

# Create your views here.
@api_view(['POST'])
def createPlace(request):
    search_keyword = request.data.get('searchKeyword')
    if not search_keyword:
        return Response({"error": "searchKeyword가 필요합니다."}, status=status.HTTP_400_BAD_REQUEST)
    # SK openAPI를 사용하여 장소 검색
    url = "https://apis.openapi.sk.com/tmap/pois"
    # 통합 검색(all)으로 구현할 경우 (지역코드 불필요)
    params = {
        "version": 1,
        "searchKeyword": search_keyword,
        "searchType": "all",             # 통합 검색으로 변경
        "searchtypCd": "A",              # 정확도순
        "resCoordType": "WGS84GEO",        # 결과 좌표계
        "appKey": sk_openAPI_key,
        "areaLLCode": "11",              # 서울특별시 지역코드
        "count": 30,
    }
    try:
        response = requests.get(url, params=params)
        # Tmap 응답 실패 처리
        if response.status_code != 200:
            return Response({
                "error": "SK openAPI 요청 실패",
                "status_code": response.status_code,
                "detail": response.text
            }, status=status.HTTP_400_BAD_REQUEST)
        place_data = response.json()
        poi_list = place_data.get('searchPoiInfo', {}).get('pois', {}).get('poi', [])
        if not poi_list:
            return Response({"message": "검색 결과가 없습니다."}, status=status.HTTP_404_NOT_FOUND)
        
        saved_places = []
        errors = []

        # 3. 반복문을 돌며 검색된 모든 POI 결과 저장
        for poi in poi_list:
            # 도로명 주소 추출 후 없으면 지번 주소 조합
            new_address_list = poi.get('newAddressList', {}).get('newAddress', [])
            if new_address_list:
                full_address = new_address_list[0].get('fullAddressRoad', '')
            else:
                full_address = f"{poi.get('upperAddrName', '')} {poi.get('middleAddrName', '')} {poi.get('lowerAddrName', '')} {poi.get('firstNo', '')}-{poi.get('secondNo', '')}".strip()
            category = poi.get('lowerBizName', '')
            if Place.objects.filter(address=full_address, category=category).exists():
                errors.append({
                    "poi_name": poi.get('name'),
                    "error_details": {"non_field_errors": [f"이미 해당 주소({full_address})에 동일한 카테고리({category})가 존재하여 저장을 생략합니다."]}
                })
                continue  # 조건에 걸리면 중복으로 판단하고 다음 데이터로 패스
            # 모델 구조에 맞게 데이터 가공
            place_data = {
                "name": poi.get('name'),
                "category": category,
                "address": full_address,
                "lattitude": poi.get('noorLat'),
                "longtitude": poi.get('noorLon'),
                "t_place_url": "", 
                "rating_avg": 0.0,
            }

            # 시리얼라이저 인스턴스 생성 및 검증
            serializer = PlaceSerializer(data=place_data)
            if serializer.is_valid():
                serializer.save()
                saved_places.append(serializer.data)  # 성공 데이터 적재
            else:
                # 에러가 난 데이터가 있더라도 중단되지 않고 기록하도록 처리
                errors.append({"poi_name": poi.get('name'), "error_details": serializer.errors})

        # 4. 최종 결과 반환
        return Response({
            "message": f"총 {len(saved_places)}개의 장소가 성공적으로 저장되었습니다.",
            "saved_count": len(saved_places),
            "saved_data": saved_places,
            "failed_errors": errors
        }, status=status.HTTP_201_CREATED)
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
def getPlaces(request):
    places = Place.objects.all()
    serializer = PlaceSerializer(places, many=True)
    return Response(serializer.data)