"""SPA 셸 서빙.

이식 완료된 페이지는 이 뷰가 SPA 셸을 내려준다.
- 개발(settings.USE_VITE_DEV=True): Vite dev 서버(:5173)에서 HMR로 에셋을 로드하는 셸.
  → 진입점이 Django(:8000) 하나로 통일되며, SPA 페이지도 핫리로드된다.
- 운영/빌드 검증(USE_VITE_DEV=False): static/spa 의 빌드 결과(index.html)를 서빙.

페이지가 SPA로 이식되면 해당 Django URL의 타깃을 템플릿 렌더 뷰 -> spa_view 로 바꾼다.
"""
from django.conf import settings
from django.http import HttpResponse

SPA_INDEX = settings.BASE_DIR / 'static' / 'spa' / 'index.html'

# 개발용 셸: Vite dev 서버에서 클라이언트/엔트리를 모듈로 로드 (HMR)
_DEV_SHELL = '''<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>DearPlace</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Outfit:wght@400;500;600;700;800&family=Noto+Sans+KR:wght@300;400;500;700&display=swap" rel="stylesheet">
    <script type="module" src="{vite}/@vite/client"></script>
</head>
<body>
    <div class="bg-glow bg-glow-1"></div>
    <div class="bg-glow bg-glow-2"></div>
    <div class="bg-glow bg-glow-3"></div>
    <div id="app"></div>
    <script type="module" src="{vite}/src/main.js"></script>
</body>
</html>'''


def spa_view(request, *args, **kwargs):
    if getattr(settings, 'USE_VITE_DEV', False):
        vite = settings.VITE_DEV_SERVER_URL.rstrip('/')
        return HttpResponse(_DEV_SHELL.format(vite=vite))
    try:
        html = SPA_INDEX.read_text(encoding='utf-8')
    except FileNotFoundError:
        return HttpResponse(
            'SPA 빌드를 찾을 수 없습니다. frontend 디렉터리에서 `npm run build` 를 실행하거나, '
            '개발 시 USE_VITE_DEV=True 로 두고 Vite dev 서버(:5173)를 켜세요.',
            status=503,
            content_type='text/plain; charset=utf-8',
        )
    return HttpResponse(html)
