# 📍 DearPlace (여행 & 데이트 코스 추천 서비스)

**DearPlace**는 사용자가 선호하는 장소를 기반으로 맞춤형 여행 및 데이트 코스를 제안하고, 이를 다른 사용자와 공유할 수 있는 커뮤니티형 코스 플래닝 플랫폼입니다.

---

## 프로젝트 열기 (Opening the Project)
1. 프로젝트 폴더에 접속해 `venv` 가상환경을 생성합니다.
   ```bash
   python -m venv venv
   ```
2. 가상환경을 활성화합니다.
    - Windows
      ```bash
      venv\Scripts\activate
      ```
    - MacOS/Linux
      ```bash
      source venv/bin/activate
      ```
3. 프로젝트에 필요한 패키지를 설치합니다.
    ```bash
    pip install -r requirements.txt
    ```
4. Django 서버를 실행합니다.
    ```bash
    python manage.py runserver
    ```
5. NODE.js가 설치되어 있다면 필요한 패키지를 설치합니다.
    ```bash
    npm install
    ```
6. 프론트엔드 개발 서버를 실행합니다.
    ```bash
    npm run dev
    ```
---

## ✨ 주요 기능 (Key Features)

### 1. 장소 탐색 및 좋아요
- **검색 및 카테고리 필터링**: 식당, 카페, 전시, 액티비티, 문화생활 등 다양한 카테고리별 장소 탐색.
- **관심 장소 저장 (Place Like)**: 마음에 드는 장소를 '좋아요'하여 나만의 장소 리스트 구성.

### 2. 코스 추천 및 확정
- **맞춤형 경로 추천**: 사용자가 '좋아요'한 장소들을 기반으로 최적의 코스(경로) 자동 생성.
- **코스 확정 및 내보내기**: 마음에 드는 코스를 확정하고, 외부 지도 서비스(네이버 지도 등)와 연동하여 실제 이동 경로로 사용.

### 3. 커뮤니티 및 소셜 기능
- **코스 리뷰 및 평점**: 완주한 코스에 대해 사진과 함께 생생한 리뷰 작성 (포인트 적립).
- **포스팅 & 피드**: 프로필에 여행/데이트 기록을 포스팅하고 공유.
- **팔로우 & 소통**: 취향이 맞는 다른 사용자를 팔로우하여 여행 정보 공유.

### 4. 게미피케이션 (배지 & 포인트)
- 특정 조건(팔로워 수, 리뷰 수, 코스 리뷰 수 등) 달성 시 프로필에 **배지(Badge)** 자동 부여.
- 적극적인 서비스 활동(텍스트/사진 리뷰 등)에 따른 **포인트** 적립 시스템.

---

## 🛠 기술 스택 & 프로젝트 구조 (Tech Stack & Structure)

- **Backend Framework**: Django, Django REST Framework
- **Frontend**: HTML5, Vanilla CSS, Vanilla JavaScript
- **Database**: SQLite (Development)

### 📁 디렉토리 구조
```text
DearPlace/
├── dearplace/      # Django 프로젝트 메인 환경설정 (settings.py, urls.py)
├── accounts/       # 사용자 계정, 인증, 프로필 관련 앱
├── places/         # 장소 검색, 카테고리, 좋아요 기능 관련 앱
├── courses/        # 코스 추천 로직, 생성, 리뷰 등 코스 관리 앱
├── groups/         # 사용자 간의 모임 및 커뮤니티 기능 앱
├── api/            # 외부 클라이언트 통신을 위한 통합 REST API 앱
├── document/       # 도메인 모델, 작업 로그 등 문서 디렉토리
└── static/         # 공통 스타일시트(CSS) 및 이미지 리소스
```

---

## 📅 프로젝트 기한
- 2026.05.04 ~ 2026.06.23