# SKILLS.md

Catalog of reusable helpers and patterns already in this codebase. **Check here before writing new code** — prefer calling an existing helper over reinventing it. See `CLAUDE.md` / `AGENTS.md` for overall architecture.

## Auth & current user
- `get_current_user(request)` — `places/utils.py`. Returns `request.user` if authenticated, else `None`. The standard way to resolve the caller in any view (auth is session-based, not token-based).
- `serialize_user(user)` — `accounts/views.py`. Canonical user → dict for API responses. Use instead of hand-building user payloads.
- `_accepted_group_ids(user)` / `shares_accepted_group(viewer, target)` — `accounts/views.py`. Whether two users share an `accepted` group. **Gate like-visibility through these** (return 403 if false) rather than re-querying memberships.
- `_friend_state(viewer, target)` — `accounts/views.py`. Relationship status used in search/profile results.

## Active group (session)
- Active group is `request.session['active_group_id']`, set by `groups/views.py` `switch_group`. Read it (don't re-derive) for group-scoped behavior.
- `_serialize_member_user(user)` — `groups/views.py`. Member → dict for group member listings.

## Places, routes & geo
- `get_route_distance_duration(p1, p2)` — `places/utils.py`. **Use for any "travel time / distance between two places."** Checks `RouteCache`, else computes a Haversine walking estimate (min 3 min) and caches it. Returns `(duration_minutes, distance_meters)`.
- `haversine(lon1, lat1, lon2, lat2)` — `places/utils.py`. Raw great-circle distance in meters (used internally by the above).
- `search_tmap_keyword(keyword, api_key)` — `places/utils.py`. Tmap POI keyword search; returns the `poi` list.
- `get_or_create_place_obj_from_poi(poi)` — `places/utils.py`. Convert a Tmap POI dict into a deduplicated `Place` row (matches on name+address). Use this when ingesting POIs instead of constructing `Place` directly.
- `Place.latitude` / `Place.longitude` **properties** — `places/models.py`. Use these in new code; the underlying DB fields are the misspelled `lattitude` / `longtitude`.
- `seed_database()` — `places/utils.py`. Idempotently seeds default `Theme` rows (called from the landing page).

## Ratings (Selenium scraping)
- `search_rating(name=None, place_url=None)` — `places/user_func.py`. Scrapes a Kakao place rating (headless Chrome). Guarded by `SELENIUM_AVAILABLE`; returns `None` when no rating is found — keep `None` distinct from `0.0`.
- `update_rating_in_background(place_id, place_name, place_url=None)` — `places/views.py`. Submit to the module-level `rating_update_executor` (`ThreadPoolExecutor`, 2 workers); it calls `close_old_connections()` after DB writes. Use this for non-blocking rating refresh; don't scrape inline in a request.

## AI course generation
- `call_ai_for_course(region, categories, places_data, user=None, group=None)` — `courses/views.py`. POSTs to the SSAFY GMS proxy (`gpt-4o-mini`, JSON mode), parses the result, and logs every attempt to `LLMLog` in a `finally`. Reuse this for LLM course calls; if you add LLM features, mirror its `LLMLog` logging pattern.
- `PointHistory.objects.create(...)` + `user.total_points += ...; user.save(update_fields=['total_points'])` — the established pattern for awarding points (see `create_course_review` in `courses/views.py`). Keep both writes together.

## Serialization
- DRF `ModelSerializer`s with `fields = '__all__'`:
  - `PlaceSerializer`, `ThemeSerializer`, `HeartSerializer` — `places/serializers.py`
  - `CourseSerializer`, `CourseDetailSerializer`, `ReviewSerializer` — `courses/serializers.py`
- Prefer these over manual dict-building for model responses.

## Conventions to follow when adding helpers
- Views are function-based `@api_view`; errors are `{"error": "<Korean message>"}` with an explicit `status=status.HTTP_*`.
- Read `.env` keys with the underscore-then-hyphen fallback pattern (`os.getenv('X_Y') or os.getenv('X-Y')`).
- New top-level URL routes must be registered **before** the `<str:username>/` catch-all in `dearplace/urls.py`.
