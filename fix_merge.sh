#!/usr/bin/env bash
# ============================================================
#  GitLab MR 충돌 복구 스크립트  (dabin -> master)
#  실행 방법: 저장소 폴더에서 "Git Bash" 를 열고
#             bash fix_merge.sh
#  * 실행 전에 VS Code / SourceTree 등 Git GUI/에디터를 모두 닫아주세요.
# ============================================================
set -e
cd "$(dirname "$0")"

echo "==> 0) 현재 브랜치 확인"
git rev-parse --abbrev-ref HEAD || true

echo "==> 1) 손상된 index / 잠금 파일 제거"
rm -f .git/index.lock .git/index.stash.*.lock .git/index 2>/dev/null || true
# Windows에서 위 rm이 막히면 아래를 PowerShell(관리자)에서 실행:
#   Remove-Item -Force .git\index.lock, .git\index.stash.3.lock, .git\index

echo "==> 2) index 재생성 + CRLF 줄바꿈 잡음(실제 변경 아님) 정리"
git config core.autocrlf input      # 앞으로 CRLF 잡음 방지
git reset --hard HEAD               # dabin 최신 커밋 기준으로 작업트리 정리

echo "==> 3) 최신 master 가져오기"
git fetch origin

echo "==> 4) master 를 dabin 에 머지"
# 충돌은 courses/views.py, landing.html 두 파일에서만 발생합니다.
if git merge origin/master --no-edit; then
  echo "   충돌 없이 머지 완료"
else
  echo "==> 5) 충돌 파일을 dabin(우리 쪽) 버전으로 해결"
  #  dabin 버전이 더 완성본이라 --ours(=현재 dabin) 로 채택
  git checkout --ours courses/views.py places/templates/places/landing.html
  git add courses/views.py places/templates/places/landing.html
  # 혹시 다른 충돌 파일이 더 있으면 알려주고 중단
  REMAIN=$(git diff --name-only --diff-filter=U)
  if [ -n "$REMAIN" ]; then
    echo "!! 아직 해결되지 않은 충돌 파일이 있습니다:"
    echo "$REMAIN"
    echo "   위 파일을 직접 확인 후 git add 하고 git commit 하세요."
    exit 1
  fi
  git commit --no-edit
  echo "   충돌 해결 및 커밋 완료"
fi

echo "==> 6) 원격 dabin 으로 푸시 (로그인 창이 뜨면 SSAFY 계정으로 로그인)"
git push origin dabin

echo ""
echo "==> 완료! GitLab MR 페이지를 새로고침하면 충돌이 사라져 있습니다."
