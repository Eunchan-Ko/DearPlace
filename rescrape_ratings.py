"""
임시 스크립트: DB에 존재하는 Place 중 평점이 None 이거나 0.0 인 항목을
카카오 장소 상세 페이지(또는 상호명 검색 폴백)로 다시 스크래핑한다.

사용법:
    python rescrape_ratings.py                # 전체 재조회
    python rescrape_ratings.py --limit 20     # 최대 20개만
    python rescrape_ratings.py --dry-run      # 조회만 하고 DB 갱신은 하지 않음
    python rescrape_ratings.py --delay 1.0    # 각 조회 사이 대기(초)

조회 결과가 None(평점을 못 찾음)인 경우 DB는 갱신하지 않고 건너뛴다.
"""

import os
import sys
import time
import argparse

import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dearplace.settings')
django.setup()

from django.db.models import Q

from places.models import Place
from places.user_func import search_rating, SELENIUM_AVAILABLE


def main():
    parser = argparse.ArgumentParser(description="평점이 없는 Place 재스크래핑")
    parser.add_argument('--limit', type=int, default=None, help="처리할 최대 개수")
    parser.add_argument('--dry-run', action='store_true', help="DB 갱신 없이 조회만 수행")
    parser.add_argument('--delay', type=float, default=0.5, help="각 조회 사이 대기 시간(초)")
    args = parser.parse_args()

    if not SELENIUM_AVAILABLE:
        print("[중단] Selenium 을 사용할 수 없습니다. selenium 설치 및 ChromeDriver 환경을 확인하세요.")
        sys.exit(1)

    # rating_avg 가 None 이거나 0.0 인 장소
    queryset = Place.objects.filter(Q(rating_avg__isnull=True) | Q(rating_avg=0.0)).order_by('id')
    if args.limit:
        queryset = queryset[:args.limit]

    total = queryset.count()
    print(f"재조회 대상 Place: {total}개 (dry-run={args.dry_run})")
    print("-" * 60)

    updated = 0
    not_found = 0
    failed = 0

    for idx, place in enumerate(queryset, start=1):
        label = f"[{idx}/{total}] id={place.id} {place.name}"
        place_url = place.kakao_place_url or None

        try:
            rating = search_rating(name=place.name, place_url=place_url)
        except Exception as e:  # noqa: BLE001 - 한 건 실패가 전체를 멈추지 않도록
            failed += 1
            print(f"{label} -> 에러: {e}")
            continue

        if rating is None:
            not_found += 1
            print(f"{label} -> 평점 없음 (건너뜀)")
        else:
            print(f"{label} -> 평점 {rating}{' (dry-run, 미저장)' if args.dry_run else ''}")
            if not args.dry_run:
                Place.objects.filter(id=place.id).update(rating_avg=rating)
                updated += 1

        if args.delay:
            time.sleep(args.delay)

    print("-" * 60)
    print(f"완료: 갱신 {updated}개 / 평점없음 {not_found}개 / 실패 {failed}개 (전체 {total}개)")


if __name__ == "__main__":
    main()
