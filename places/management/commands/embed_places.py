"""임베딩이 없는 장소(Place)들의 임베딩을 백필 생성한다.

사용 예:
    python manage.py embed_places              # 임베딩 없는 장소 전체
    python manage.py embed_places --limit 50   # 최대 50개만(테스트)
    python manage.py embed_places --all         # 이미 있어도 다시 생성
"""
import concurrent.futures

from django.core.management.base import BaseCommand

from places.models import Place
from courses.embeddings import embed_place


class Command(BaseCommand):
    help = "임베딩이 없는 장소(Place)의 임베딩을 생성한다."

    def add_arguments(self, parser):
        parser.add_argument('--limit', type=int, default=0, help='처리할 최대 개수 (0=전체)')
        parser.add_argument('--workers', type=int, default=4, help='동시 처리 스레드 수')
        parser.add_argument('--all', action='store_true', help='이미 임베딩이 있어도 다시 생성')

    def handle(self, *args, **opts):
        qs = Place.objects.all().order_by('id')
        if not opts['all']:
            qs = qs.filter(embedding__isnull=True)
        ids = list(qs.values_list('id', flat=True))
        if opts['limit']:
            ids = ids[:opts['limit']]

        self.stdout.write(f"임베딩 대상 장소 {len(ids)}개 (workers={opts['workers']})")
        done = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=opts['workers']) as ex:
            for _ in ex.map(embed_place, ids):
                done += 1
                if done % 25 == 0:
                    self.stdout.write(f"  ... {done}/{len(ids)}")

        total = Place.objects.exclude(embedding__isnull=True).count()
        self.stdout.write(self.style.SUCCESS(
            f"완료: {done}개 처리 / 현재 임베딩 보유 장소 {total}개"
        ))
