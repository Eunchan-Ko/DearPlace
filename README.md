# 📍 DearPlace

> **"오늘 뭐하고 놀지?"** — 검색은 줄이고, 선택은 쉽게.
>
> DearPlace는 사용자가 찜한 장소와 취향을 바탕으로 **하루 동선(코스)** 을 AI가 자동으로 짜주고,
> 친구·그룹과 찜을 공유하며, 다른 사람이 공개한 코스를 둘러볼 수 있는 **코스 플래닝 플랫폼**입니다.

<p align="center">
  <img src="document/screenshots/home.png" width="780" alt="DearPlace 홈 화면" />
</p>

<p align="center">
  <em>로그인하면 취향 기반 <strong>추천 코스</strong>와 <strong>공개 인기 코스</strong>가 미니맵 카드로 노출됩니다.</em>
</p>

---

## 목차

1. [프로젝트 시작 방법](#1-프로젝트-시작-방법)
2. [기술 스택](#2-기술-스택)
3. [프로젝트 구조 & DB 설계](#3-프로젝트-구조--db-설계)
4. [AI · 웹 스크래핑 적용점](#4-ai--웹-스크래핑-적용점)
5. [AI 호출부의 프롬프트 구조](#5-ai-호출부의-프롬프트-구조)
6. [개발 중 트러블슈팅](#6-개발-중-트러블슈팅)
7. [AI 에이전틱 코딩 원칙](#7-ai-에이전틱-코딩-원칙)

---

## 1. 프로젝트 시작 방법

DearPlace는 **Django(:8000) 단일 진입점**으로 동작합니다. 프론트엔드는 Vue 3 SPA(Vite)이며,
개발 모드에서는 Django가 Vite dev 서버(:5173)의 에셋을 셸에 끼워 넣어 **HMR(핫리로드)** 을 제공하고,
빌드 모드에서는 `static/spa/`의 빌드 결과를 그대로 서빙합니다. (동일 출처라 세션/CSRF/OAuth가 그대로 동작합니다.)

### 1-0. 사전 준비 — 환경변수(`.env`)

루트에 `.env` 파일을 두고 외부 서비스 키와 DB 접속 정보를 채웁니다. (키는 하이픈/언더스코어 두 표기를 모두 인식합니다.)

```dotenv
# Kakao (지도 JS · OAuth · 로컬 키워드 검색)
KAKAO-js-key=...
KAKAO-restAPI-key=...
KAKAO_CLIENT_SECRET=...
KAKAO_REDIRECT_URI=http://localhost:8000/api/users/kakao/callback/

# Google OAuth
GOOGLE_CLIENT_ID=...
GOOGLE_CLIENT_SECRET=...
GOOGLE_REDIRECT_URI=http://localhost:8000/api/users/google/callback/

# SK Open API (Tmap POI 검색)
SK-openAPI-key=...

# GMS (SSAFY가 제공하는 OpenAI 호환 LLM/임베딩 프록시)
gms-api-key=...

# Supabase (PostgreSQL + pgvector)
SUPABASE_DB_HOST=aws-1-ap-northeast-2.pooler.supabase.com
SUPABASE_DB_PORT=5432
SUPABASE_DB_NAME=postgres
SUPABASE_DB_USER=postgres.<project-ref>
DATABASE_PASSWORD=...
```

### 1-1. 백엔드 (Django)

```bash
# 1) 가상환경 생성 & 활성화
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2) 의존성 설치
pip install -r requirements.txt

# 3) DB 마이그레이션 (Supabase에 vector 확장이 활성화되어 있어야 합니다)
python manage.py migrate

# 4) (선택) 데모 데이터 시드 — 홍대·성수·해방촌 핫플 + 데모 유저(user7~user100 / 1234)
python manage.py seed_demo
python manage.py embed_places         # 장소 임베딩 백필
python manage.py embed_courses        # 코스 임베딩 백필

# 5) 개발 서버 실행 (DEBUG=True 이면 USE_VITE_DEV 기본값 True)
python manage.py runserver
```

### 1-2. 프론트엔드 (Vue 3 SPA)

```bash
cd frontend
npm install

# (A) 개발 — HMR. 별도 터미널에서 띄워두면 :8000 접속 시 핫리로드가 됩니다.
npm run dev

# (B) 빌드 — 단일 서버로 검증할 때. 결과는 static/spa/ 로 출력됩니다.
npm run build
```

### 1-3. 접속

| 모드 | 실행 | 접속 |
|---|---|---|
| **개발(HMR)** | `runserver` + `npm run dev` | http://localhost:8000 |
| **빌드 단일서버** | `npm run build` 후 `USE_VITE_DEV=false python manage.py runserver` | http://localhost:8000 |

> ⚠️ 카카오 지도/OAuth는 **도메인이 등록된 호스트**에서만 동작합니다. `localhost:8000`을 Kakao 개발자 콘솔에 등록해 두세요.

---

## 2. 기술 스택

| 영역 | 사용 기술 |
|---|---|
| **Backend** | Python 3.10+, Django 5.2, Django REST Framework |
| **Frontend** | Vue 3 (Composition API, SFC), Vite 6, Vue Router, Pinia, `django-vite` 방식의 동일 출처 SPA |
| **Database** | Supabase **PostgreSQL** + **pgvector**(HNSW 코사인 인덱스, 1536차원) |
| **인증** | Django 세션 인증, Kakao / Google **소셜 로그인(OAuth)** |
| **AI / LLM** | SSAFY **GMS 프록시**(OpenAI 호환) — `gpt-4o-mini`(코스 생성/추천), `text-embedding-3-small`(임베딩) |
| **지도 / 장소** | Kakao Maps JS SDK, Kakao Local 키워드 검색, **Tmap POI 검색**(SK Open API) |
| **웹 스크래핑** | **Selenium** + Headless Chrome (카카오 장소 평점 수집) |
| **비동기 처리** | `ThreadPoolExecutor` 기반 백그라운드 워커(평점 스크래핑 · 임베딩 생성) |

> 초기에는 **SQLite + Django 템플릿 + CDN Vue(sprinkles)** 구조였으나, 개발이 진행되며
> **Supabase(PostgreSQL/pgvector)** 와 **Vite + Vue 3 SPA** 로 점진적으로 이관했습니다. (자세한 내용은 [6. 트러블슈팅](#6-개발-중-트러블슈팅) 참고)

---

## 3. 프로젝트 구조 & DB 설계

### 3-1. 디렉토리 구조

```text
dearplace_throughpjt/
├── dearplace/        # 프로젝트 설정(settings·urls) + SPA 셸을 내려주는 spa_view
├── accounts/         # 사용자/인증/소셜로그인/친구/마이페이지
├── places/           # 장소·찜(Heart)·경로 캐시·평점 스크래핑·Kakao/Tmap 검색
├── courses/          # 코스·코스 상세(동선)·리뷰·AI 코스 생성·임베딩·추천
├── groups/           # 그룹·그룹원(초대/수락)·그룹 공유 컨텍스트
├── api/              # places/accounts urlconf 을 api/ 하위로 모으는 얇은 집약 앱
├── frontend/         # Vue 3 SPA (Vite) — views/components/stores/api/composables
│   └── src/
│       ├── views/        # HomeView · SearchView · CourseDetailView · MyPageView · ...
│       ├── components/    # ai · course · group · place · common · layout · auth
│       ├── stores/        # Pinia: auth · groups · ui
│       ├── api/           # CSRF 자동 첨부 client + 엔드포인트 모듈
│       └── composables/   # useKakaoMap (지도 로직 단일화)
├── document/         # ERD·도메인 모델·working_log·서비스 스크린샷
└── static/spa/       # 프론트엔드 빌드 산출물 (운영/빌드 검증 서빙용)
```

### 3-2. 앱별 책임

- **accounts** — 커스텀 `User`(`nickname`, `status`, `total_points`), 단방향 `Friend`(승인 없음), `PointHistory`. 세션 로그인/회원가입, Kakao·Google OAuth, 친구·마이페이지 API.
- **places** — `Place`, `Theme`, `Heart`(찜), `RouteCache`. Kakao/Tmap 검색, 찜 토글, **그룹 공유 찜**, 평점 스크래핑.
- **courses** — `Course`, `CourseDetail`(순서가 있는 동선 스텝), `Review`, `LLMLog`, `CourseView`. AI 코스 생성·다음 장소 추천·임베딩·콘텐츠 기반 추천.
- **groups** — `Group`, `GroupMember`(`pending`/`accepted`). 친구 초대 기반 그룹 생성·초대 수락/거절.

### 3-3. ERD

<p align="center">
  <img src="document/ERD.png" width="820" alt="DearPlace ERD" />
</p>



### 3-4. 공유 모델(중요 · 비직관적)

> **친구만으로는 아무것도 공유되지 않습니다.** `Friend`는 승인이 필요 없는 단방향 "추가"이며,
> 오직 **그룹에 초대할 사람을 고르는 용도**로만 쓰입니다.
> 찜(`Heart`)은 **같은 그룹(`accepted`)에 함께 속한 사용자끼리만** 서로 볼 수 있습니다.
> (그 외 접근은 403으로 차단 — `places.views.get_group_hearts`, `accounts.views.shares_accepted_group`)

### 3-5. 라우팅 주의 — catch-all

`dearplace/urls.py`의 마지막은 `path('<str:username>/', spa_view)`(마이페이지)입니다.
**새 최상위 라우트는 반드시 이 catch-all 앞**(먼저 `include`되는 앱 urlconf)에 등록해야 마이페이지로 흡수되지 않습니다.

---

## 4. AI · 웹 스크래핑 적용점

DearPlace에서 **AI**와 **웹 스크래핑**이 실제로 작동하는 지점은 다음과 같습니다.

```
                ┌──────────────────────── 후보 수집 단계 ────────────────────────┐
  사용자 설문 →  │  ① Kakao Local 키워드 검색 + ② DB 찜(Heart) + ③ Tmap POI 검색  │
                └───────────────────────────────┬──────────────────────────────┘
                                                 │  (배달/포장·테마카페·저평점 필터링)
                              ┌──────────────────▼──────────────────┐
                              │  ④ LLM (gpt-4o-mini, JSON 모드)       │  ← 후보 목록 내 place_id만 선택
                              │     코스 제목/설명/순서 생성          │     (place_id 환각 차단)
                              └──────────────────┬──────────────────┘
                                                 │  부족분은 ⑤ 결정론적 빌더가 보강(도보 동선)
                                                 ▼
                                      🗺️  완성된 하루 코스(동선)
```

### 4-1. ✨ AI 맞춤 코스 생성 — `courses.views.generate_course_personalized`

5단계 설문(지역 → 만남 시간 → 식사 → 카테고리/테마카페 → 동행)을 받아,
**Kakao 검색 + DB 찜**으로 슬롯별 후보를 모은 뒤 LLM이 동선을 구성합니다.

<p align="center">
  <img src="document/screenshots/ai_survey.png" width="640" alt="AI 코스 생성 설문" />
</p>

핵심은 **환각 방지**입니다.
- 후보가 **0개면 LLM을 호출하지 않고 404**를 반환해 place_id 환각을 원천 차단합니다.
- LLM이 돌려준 `place_id`는 **후보 집합에 있는 것만** 채택합니다(`Place.objects.get(id=...)` 직접 조회 제거).
- 부족분은 **결정론적 빌더**가 슬롯 커버리지와 도보 20분 동선을 보강합니다.
- **배달/포장 전문점**, **선택하지 않은 이색/테마 카페**, **평점 3.5 미만**은 후보 수집 단계에서 제외합니다.

### 4-2. ✨ AI 다음 장소 추천 — `courses.views.recommend_next_place`

코스 편집 화면에서 현재 동선·마지막 장소의 도보거리와 **그룹/개인 찜 + Kakao 검색** 후보를 모아,
LLM이 **아직 코스에 없는 카테고리** 위주로 다음 장소 후보(최대 5개)를 이유와 함께 순위화합니다.
(LLM 실패 시 "도보 가까운 순 → 평점 순" 결정론 폴백)

### 4-3. 🧭 콘텐츠 기반 추천 (pgvector) — `courses.recommend`

`text-embedding-3-small`(1536차원)로 **장소/코스를 임베딩**해 pgvector에 저장하고,
사용자의 취향 벡터(찜한 장소 + 생성/저장/조회한 코스 임베딩의 **가중 평균**)와
공개 코스의 **코사인 거리**로 정렬한 뒤 "좋아요한 장소 겹침" 가점으로 재랭킹합니다.
신호가 없으면(콜드스타트) 인기 코스로 폴백합니다. → 홈의 **"나를 위한 추천 코스"** 섹션.

```python
W_CREATED = 1.0     # 내가 만든 코스
W_SAVED   = 1.0     # 내가 저장(좋아요)한 코스
W_VIEWED  = 0.6     # 내가 구경한 코스
W_LIKED_PLACE = 0.5 # 내가 좋아요한 장소
OVERLAP_BETA  = 0.15 # '좋아요한 장소 겹침' 재랭킹 가점
```

### 4-4. 🔎 웹 스크래핑 — 카카오 장소 평점 (`places.user_func`)

장소 평점은 공식 API로 제공되지 않아, **Selenium + Headless Chrome**으로 카카오 장소 상세 페이지
(`https://place.map.kakao.com/{id}`)의 `<span class="num_star">` 값을 직접 수집합니다.
요청마다 브라우저를 새로 띄우면 느리므로, **워커 스레드별 드라이버 재사용** + `page_load_strategy='eager'` +
이미지 로드 차단으로 **호출당 ≈3.7초 → 0.6~1.5초**로 단축했습니다.
평점 조회는 `ThreadPoolExecutor`(3 워커) **백그라운드**로 돌고, `rating_avg=None`("아직 미조회")은 실제 `0.0`과 구분합니다.

> 지도/장소 검색에는 **Kakao Local 키워드 검색**과 **Tmap POI 검색(SK Open API)** 을 함께 사용합니다.

<p align="center">
  <img src="document/screenshots/search_map.png" width="780" alt="지도 탐색 화면" />
</p>
<p align="center">
  <em>지도 탐색 — 검색 결과/찜/그룹 공유 찜을 인원수별 색·우선순위로 마커 표시.</em>
</p>

<p align="center">
  <img src="document/screenshots/course_detail.png" width="780" alt="코스 상세 동선" />
</p>
<p align="center">
  <em>완성된 코스 — 순서가 있는 동선과 구간별 도보 시간, 지도 위 경로.</em>
</p>

---

## 5. AI 호출부의 프롬프트 구조

모든 LLM 호출은 **OpenAI 공식 SDK가 아니라** SSAFY **GMS 프록시**(`.../v1/chat/completions`)에
`requests`로 직접 POST하며, `response_format: {"type": "json_object"}`(JSON 모드)로 응답을 강제합니다.
또한 **모든 호출은 성공/실패와 무관하게 `finally` 블록에서 `LLMLog`로 기록**됩니다(프롬프트·후보·응답·에러).

### 5-1. 코스 생성 프롬프트 — `call_ai_for_course`

```python
params = {
    "model": "gpt-4o-mini",
    "messages": [
        {"role": "system", "content": "너는 장소 추천 전문가야."},
        {"role": "user",   "content": prompt},
    ],
    "response_format": {"type": "json_object"},
}
```

`prompt`(user 메시지)의 구조 — **① 컨텍스트 → ② 후보 목록 → ③ 규칙(제약) → ④ 출력 스키마**:

```text
당신은 전문 코스 플래너입니다.
지역: {region}
만남 시간: {meeting_time}
동행: {people_type}
포함해야 할 구성요소: {required_slots}            # 식사/카테고리 슬롯

[선택 가능한 장소 목록] — 아래 목록의 place_id 중에서만 선택하세요.
{places_data(JSON)}                                # id·이름·카테고리·좌표·평점

규칙:
- 반드시 위 목록에 존재하는 place_id만 사용하세요. 목록에 없는 id는 절대 생성하지 마세요.   # ★ 환각 방지
- 각 구성요소(식사/카테고리)를 최소 한 곳 이상 포함하세요.
- 배달/포장 전문점 등 직접 방문해 머물 수 없는 장소는 제외하세요.
- {theme_rule}                                     # 테마카페 동적 포함/제외 규칙
- rating(평점)이 있으면 평점이 높은 장소를 우선하세요.
- 연속한 장소는 서로 도보 20분(약 1.3km) 이내가 되도록 묶으세요.
- 만남 시간과 식사 시간대를 고려해 자연스러운 시간 순서로 배치하세요.
- 동행({people_type})에 어울리는 톤으로 제목과 설명을 작성하세요.

응답은 아래 JSON 형식으로만 반환하세요:
{ "course_title": "...", "course_description": "...",
  "steps": [ {"place_id": 0, "reason": "추천 이유"} ] }
```

**설계 의도**
- **후보 목록을 프롬프트에 직접 주입**하고 "목록의 place_id만 사용"을 강제 → 존재하지 않는 장소를 만들어내는 환각을 차단.
- `theme_rule`은 사용자의 테마카페 선택에 따라 **런타임에 동적으로 주입**(미선택 시 "이색/테마 카페 절대 제외", 선택 시 "요청한 테마만 포함").
- 후보 수집 단계에서 이미 **배달/저평점/비선택 테마카페를 필터링**하므로, 프롬프트 규칙은 **2차 안전장치**입니다.
- 평점·좌표를 컨텍스트로 함께 넘겨 **품질(평점)** 과 **동선(도보거리)** 을 동시에 고려하게 합니다.

### 5-2. 다음 장소 추천 프롬프트 — `call_ai_for_next_place`

```text
당신은 전문 코스 플래너입니다. 진행 중인 코스에 추가하기 좋은 '다음 장소'를 추천하세요.
지역: {region}
현재까지 동선: {current_names}
마지막 방문 장소: {last_name}
이미 코스에 포함된 카테고리: {present_categories}
원하는 다음 카테고리: {desired_category or '제한 없음(다양성 우선)'}

[선택 가능한 후보] — 목록의 place_id 중에서만 선택하세요. dist_min은 마지막 장소로부터의 도보 시간(분)입니다.
{places_data(JSON)}

규칙:
- 반드시 목록에 존재하는 place_id만 사용하세요.
- 이미 동선에 포함된 장소는 추천하지 마세요.
- 지정이 없으면 이미 있는 카테고리(특히 음식점/맛집)는 피하고 아직 없는 종류로 다양하게 추천하세요.  # ★ 다양성
- dist_min이 작은(가까운) 장소를 우선하되, 다양성 규칙을 더 우선하세요.
- rating이 있으면 높은 장소를 우선하세요. 좋은 순서대로 최대 5개를 추천하세요.

응답: { "candidates": [ {"place_id": 0, "reason": "추천 이유"} ] }
```

**설계 의도** — "이미 있는 카테고리를 피하라"는 **다양성 규칙**으로 *음식점만 반복 추천되던 문제*를 해결하고,
`dist_min`(도보 시간)을 후보마다 미리 계산해 넘겨 **자연스러운 동선**을 유지합니다.

### 5-3. 임베딩 호출 — `courses.embeddings`

```python
POST https://gms.ssafy.io/gmsapi/api.openai.com/v1/embeddings
{ "model": "text-embedding-3-small", "input": "<코스/장소 텍스트>" }
```

코스는 *제목·설명·테마·장소 흐름*, 장소는 *이름·카테고리·지역*을 텍스트로 만들어 임베딩하며,
실패 시 `None`으로 우아하게 폴백(추천은 인기 코스로 대체)합니다.

---

## 6. 개발 중 트러블슈팅

개발 과정에서 마주친 대표적인 문제와 해결입니다. (전체 내역은 [`document/working_log.html`](document/working_log.html) 참고)

| # | 문제 | 원인 | 해결 |
|---|---|---|---|
| 1 | **카카오 지도가 안 뜨고** `Cannot read properties of null (reading 'b')` 반복 | Vue가 Kakao `Map` 인스턴스를 `ref()`로 감싸 **reactive 프록시**가 되며 SDK 내부 식별자 조회가 깨짐 | 인스턴스를 `shallowRef(null)`(raw 보관)로 변경 — 바인딩 반응성은 유지하되 객체는 프록시화하지 않음 |
| 2 | **AI가 존재하지 않는 장소(place_id)** 를 코스에 넣음 | LLM이 후보 밖 id를 생성 | 후보 0개면 LLM 미호출(404), 반환 id는 **후보 집합에 있는 것만** 채택, 회귀 테스트 추가 |
| 3 | 카카오 **키워드 검색 403** | 로그인용 REST 키와 **로컬/지도 활성 앱 키가 서로 다름** | 로컬 전용 `KAKAO_LOCAL_API_KEY`를 분리해 키워드 검색에 사용 |
| 4 | 평점 스크래핑이 **너무 느림**(요청당 ≈3.7s) | 호출마다 헤드리스 크롬 콜드스타트 | **스레드별 드라이버 재사용** + `eager` 로드 + 이미지 차단 → 0.6~1.5s |
| 5 | `'카페'` 선택 시 **사주/애견/방탈출** 등 이색 카페가 섞임 | 키워드 검색이 테마카페까지 끌어옴 | `THEME_CAFE_*` 필터로 비선택 테마는 후보에서 제외 + 프롬프트에도 명시 |
| 6 | 직접 편집한 코스의 **도보 시간이 0/미표시** | 좌표 없는 장소에서 `float(None)` 크래시 + 프론트 미갱신 | `_route_or_default`(예외 시 0)로 견고화 + 프론트 `recomputeTravelTimes()`로 즉시 재계산 |
| 7 | **솔로/그룹 찜이 섞여** 보임 | `get_user_hearts`가 그룹 컨텍스트를 구분 못 함 | 솔로는 개인 찜(`active_group__isnull=True`)만, 그룹은 그룹 컨텍스트만 반환하도록 분기 + 회귀 테스트 6건 |
| 8 | 인기 코스 API **테스트 실패**(stale test) | 테스트가 `is_public` 미지정(기본 `False`)으로 코스 생성 | 뷰는 정상 — 테스트를 공개 코스 기준으로 수정 |

### 대규모 전환 두 가지

- **DB: SQLite → Supabase(PostgreSQL)** — 엔진/접속정보를 `.env` 기반으로 교체, 세션 풀러에 `sslmode=require`,
  풀러 슬롯 점유 방지를 위해 `CONN_MAX_AGE=0`. 장소 카탈로그만 `dumpdata`/`loaddata`로 이관하고 시퀀스 재설정.
  원본 SQL 미사용·`JSONField→jsonb`·대소문자 무관 조회로 **이식성**을 확보해 모델/쿼리 변경 없이 전환.
- **프론트: CDN Vue(sprinkles) → Vite + Vue 3 SPA** — 6개 템플릿/9개 JS에 흩어진 ~3,600줄 중복(헤더·모달·카드·CSRF/fetch·지도 초기화)을
  공용 컴포넌트·Pinia 스토어·`useKakaoMap` 컴포저블로 단일화. **동일 출처(django-vite)** 라 CORS·쿠키 변경 없이
  세션/CSRF/OAuth가 그대로 동작하며, **페이지 단위 점진 이식**으로 안전하게 전환.

---

## 7. AI 에이전틱 코딩 원칙

이 프로젝트는 **AI 코딩 에이전트**와 함께 개발되었으며, 일관성과 회귀 방지를 위해 다음 원칙을 지켰습니다.

1. **작업 단위마다 검증한다.** 모든 변경은 `manage.py check` + 단위/회귀 테스트(`courses`/`places`/`accounts`/`groups`)와
   실행 중인 서버에서의 동작 확인으로 마무리합니다. *"고쳤다"가 아니라 "고쳤고 검증했다"* 를 기준으로 합니다.

2. **버그를 고치면 회귀 테스트를 남긴다.** place_id 환각 차단, 후보 0개 404, 솔로/그룹 찜 분리, 테마카페 필터,
   좌표 없는 장소의 동선 견고화 등 — 한 번 고친 문제는 테스트로 못 박았습니다.

3. **작업 로그를 누적한다.** 작업 단위가 끝나면 `document/working_log.html`에 한국어 `commit-group` 요약을
   같은 포맷으로 덧붙입니다. *무엇을·왜·어떻게 검증했는지*가 항상 남습니다.

4. **에이전트 가이드를 코드와 함께 유지한다.** [`AGENTS.md`](AGENTS.md)(= `CLAUDE.md`)에 아키텍처·비직관적 규칙을,
   [`SKILLS.md`](SKILLS.md)에 **재사용 가능한 헬퍼 카탈로그**를 정리해, *새로 짜기 전에 기존 헬퍼를 먼저 찾도록* 합니다.

5. **비직관적 제약을 문서화한다.** 다음과 같은 "함정"을 가이드에 명시해 에이전트가 같은 실수를 반복하지 않게 합니다.
   - `<str:username>/` **catch-all 뒤에 라우트를 추가하면 마이페이지로 흡수**됨 → 항상 앞에 등록.
   - `Place.lattitude`/`longtitude`는 **의도적 오타**(프론트 호환) → 신규 파이썬 코드는 `latitude`/`longitude` 프로퍼티 사용.
   - `rating_avg=None`("미조회")은 실제 `0.0`과 **구분**해야 함.
   - LLM 호출은 **`finally`에서 `LLMLog` 기록**을 반드시 유지.
   - 찜 공개는 **친구가 아니라 그룹 공동 소속**으로 게이트(그 외 403).

6. **외부 호출은 실패에 관대하게(graceful fallback).** LLM·임베딩·스크래핑·외부 검색은 모두 실패해도 앱 흐름을 깨지 않고
   `None`/빈 결과/결정론 폴백으로 처리합니다(추천은 인기 코스로, 평점은 미조회 유지).

7. **컨벤션을 따른다.** 함수형 `@api_view`, 에러는 `{"error": "<한글 메시지>"}` + 명시적 `status=`,
   `.env` 키는 언더스코어→하이픈 폴백, 모델 응답은 가능하면 DRF 시리얼라이저 재사용.

---

## 부록 — 마이페이지

<p align="center">
  <img src="document/screenshots/mypage.png" width="700" alt="마이페이지" />
</p>
<p align="center">
  <em>마이페이지 — 프로필·상태메시지·친구 관리, 찜한 장소 / 좋아요·직접 만든 코스 탭.</em>
</p>

---

## 📅 프로젝트 기간

- 2026.05.04 ~ 2026.06.23
