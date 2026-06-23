# AGENTS.md

Guidance for AI coding agents working in this repository. This mirrors `CLAUDE.md`; keep the two in sync when either changes. See `SKILLS.md` for a catalog of reusable helpers to call before writing new code.

## Overview

DearPlace is a Django 5.2 + DRF web app (SQLite, server-rendered Django templates + vanilla JS/CSS, no build step) that recommends travel/date "courses" (ordered multi-stop routes) from places a user has liked, with social features (friends, groups, shared likes), AI course generation, points/badges, and reviews. UI text and most comments are in Korean.

## Commands

The virtualenv lives at `.venv/` (committed). Activate it, or call its Python directly.

```bash
python manage.py runserver                 # dev server
python manage.py makemigrations <app>      # per-app: accounts | places | courses | groups
python manage.py migrate
python manage.py test                       # all tests
python manage.py test courses               # one app
python manage.py test courses.tests.SomeTestCase.test_method   # single test
python manage.py check                      # sanity check without running
python manage.py loaddata place             # seed places/fixtures/place.json
python rescrape_ratings.py --limit 20 --dry-run   # re-scrape missing place ratings
```

There is no JS/CSS toolchain despite the README's `npm` mentions; static assets are plain files under each app's `static/` and the top-level `static/`.

## Architecture

### Apps
- **accounts** — custom `User` (`AUTH_USER_MODEL = 'accounts.User'`; adds `status`, `total_points`), `Friend` (one-directional, no approval), `PointHistory`. Session login/logout, signup, Kakao/Google social login, friends, mypage APIs.
- **places** — `Place`, `Theme`, `Heart` (like), `RouteCache`. Tmap search, like toggling, group-shared likes, rating scraping.
- **courses** — `Course`, `CourseDetail` (ordered steps), `Review`, `LLMLog`. AI + legacy course generation, detail/update, reviews.
- **groups** — `Group`, `GroupMember` (status `pending`/`accepted`). Group creation with friend invites, invitation accept/reject, member listing.
- **api** — thin aggregator that re-`include`s `places.urls` and `accounts.urls` under `api/`. Most real API routes are defined inside each app's own `urls.py`, not here.

### URL routing — catch-all caveat
`dearplace/urls.py` ends with `path('<str:username>/', ...)` mapping any single path segment to the mypage view. **Register any new top-level route before this catch-all** (in an app urlconf `include`d earlier), or it resolves to mypage instead.

### Auth & request context
- Auth is **Django sessions**, not tokens. Use `get_current_user(request)` (`places/utils.py`) → `request.user` if authenticated else `None`. Views generally don't use DRF permission classes.
- The **active group** lives in the session: `request.session['active_group_id']` (set in `groups/views.py` `switch_group`). Group-scoped behavior reads from there.

### Sharing model (non-obvious)
Friendship alone shares nothing. `Friend` is a one-way "add" with no acceptance, used only to pick people to invite to groups. **Likes (`Heart`) are visible only between users who share an `accepted` group membership.** Enforce group co-membership (return 403 otherwise) — see `places.views.get_group_hearts`, `accounts.views.shares_accepted_group`.

### AI course generation
- `courses.views.generate_course_personalized` is the main AI endpoint; `call_ai_for_course` POSTs raw `requests` to the **SSAFY GMS proxy** (`https://gms.ssafy.io/gmsapi/api.openai.com/v1/chat/completions`, model `gpt-4o-mini`, `response_format: json_object`) with `GMS_API_KEY` — not the official OpenAI SDK.
- Every call is persisted to `LLMLog` in a `finally` block; preserve this when modifying the call path.
- `generate_course` (no AI) is the legacy rule-based fallback. Travel times come from `get_route_distance_duration` (`places/utils.py`): RouteCache → Haversine walking estimate (min 3 min) → cache.

### External services
Configured via `.env` (loaded by `python-dotenv` in `settings.py`). Keys appear under **both** hyphenated and underscore names; code reads the underscore form with a hyphenated fallback (`os.getenv('KAKAO_JS_KEY') or os.getenv('KAKAO-js-key')`). Services: Kakao (maps JS + OAuth), Google OAuth, Tmap/SK OpenAPI (POI search), GMS (LLM proxy).

### Place rating scraping (Selenium)
`places/user_func.py` scrapes Kakao ratings via **headless Selenium/Chrome**, imported defensively behind `SELENIUM_AVAILABLE`. Ratings update in a background `ThreadPoolExecutor` (`places/views.py`, max 2 workers) and call `close_old_connections()` after writes. `rating_avg=None` means "not yet fetched" and must stay distinct from a real `0.0`.

### Coordinate field naming
`Place.lattitude` / `Place.longtitude` are intentionally misspelled for frontend compatibility. Use the `latitude` / `longitude` **properties** in new Python code; serializers and raw queries still reference the misspelled names.

## Conventions
- Keep DRF `@api_view` function-based views (no class-based viewsets/routers).
- Return errors as `{"error": "<Korean message>"}` with an explicit `status=status.HTTP_*`.
- After completing a unit of work, append a `<div class="commit-group">` summary entry (Korean) to `document/working_log.html`, following the existing format.
