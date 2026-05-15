# API 문서
바로가기
- [📌 장소 검색 및 생성 API (Create Place)](#-장소-검색-및-생성-api-create-place)
- [📌 장소 리스트 조회](#-장소-리스트-조회)

## 📌 장소 검색 및 생성 API (Create Place)

SK Tmap OpenAPI를 활용하여 입력한 키워드로 장소를 검색한 후, 중복되지 않은 장소 데이터를 데이터베이스에 자동으로 저장하는 API입니다.

- **URL:** `http://localhost:8000/places/api/create/`
- **Method:** `POST`
- **Headers:** - `Content-Type: application/json`

---

### 1. Request Body

| 필드명 | 타입 | 필수 여부 | 설명 |
| :--- | :--- | :--- | :--- |
| `searchKeyword` | String | **Required** | 검색하고자 하는 장소 또는 지역의 키워드 (예: "스타벅스 강남") |

**Request Payload 예시:**
```json
{
  "searchKeyword": "스타벅스 강남"
}
```
**Return Value 예시:**
### 1. 성공 (201 Created)
```json
{
  "message": "총 2개의 장소가 성공적으로 저장되었습니다.",
  "saved_count": 2,
  "saved_data": [
    {
      "name": "스타벅스 강남R점",
      "category": "커피전문점",
      "address": "서울특별시 강남구 강남대로 390",
      "lattitude": "37.497942",
      "longtitude": "127.027621",
      "t_place_url": "",
      "rating_avg": 0.0
    },
    {
      "name": "스타벅스 강남역신분당선역사점",
      "category": "커피전문점",
      "address": "서울특별시 강남구 강남대로 396",
      "lattitude": "37.496732",
      "longtitude": "127.028213",
      "t_place_url": "",
      "rating_avg": 0.0
    }
  ],
  "failed_errors": [
    {
      "poi_name": "스타벅스 강남R점",
      "error_details": {
        "non_field_errors": [
          "이미 해당 주소(서울특별시 강남구 강남대로 390)에 동일한 카테고리(커피전문점)가 존재하여 저장을 생략합니다."
        ]
      }
    }
  ]
}
```
### 실패
### 2. 필수 파라미터 누락 (400 Bad Request)
```json
{
  "error": "searchKeyword 필드는 필수입니다."
}
```
### 3. SK OpenAPI 요청 실패 (500 Internal Server Error)
```json
{
  "error": "SK openAPI 요청 실패"
}
```
### 4. 기타 서버 에러 (500 Internal Server Error)
```json
{
  "error": "에러 메시지 내용"
}
```
## 📌 장소 리스트 조회
- **URL:** `http://localhost:8000/places/api/get/`
- **Method:** `GET`
- **Headers:** - `Content-Type: application/json`
### 1. 성공 (200 OK)
```json
[
  {
    "id": 1,
    "name": "스타벅스 강남R점",
    "category": "커피전문점",
    "address": "서울특별시 강남구 강남대로 390",
    "lattitude": "37.497942",
    "longtitude": "127.027621",
    "t_place_url": "",
    "rating_avg": 0.0
  },
  {
    "id": 2,
    "name": "스타벅스 강남역신분당선역사점",
    "category": "커피전문점",
    "address": "서울특별시 강남구 강남대로 396",
    "lattitude": "37.496732",
    "longtitude": "127.028213",
    "t_place_url": "",
    "rating_avg": 0.0
  }
]
```### 2. 서버 에러 (500 Internal Server Error)
```json
{
  "error": "에러 메시지 내용"
}
```