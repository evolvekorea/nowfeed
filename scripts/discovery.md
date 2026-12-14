# 나우피드 사연 발행과 검색 목록 갱신

기존 site-content-publisher의 prepared 묶음에 적용한다. 저장소 루트에서 실행한다.
실행 전 stage/data/posts.json의 새 항목에 topic을 지정한다. 기존 category와 communityId는 유지한다.

- work 직장 생활, lunch 직장인 점심, service 손님과 가게, commute 출퇴근과 이동
- wedding 결혼 준비와 하객, inlaws 시댁과 친정, holidays 명절과 가족 행사
- couples 부부 생활, family 부모님과 형제자매, life 이웃과 일상

새 사연의 본문·투표·표지(images/og-{id}.png), 홈 최신 3개 및 전체 목록 폴백을 먼저 준비한다.
기존 글을 복사할 때 .nf-crumb 및 .nf-related를 본문으로 가져오지 않는다.
Python 3.11+ 및 beautifulsoup4가 필요하다. Node에서 sharp를 찾지 못하면 저장소 밖의 도구 폴더에 한 번 설치한다.

```powershell
$deps = Join-Path $env:LOCALAPPDATA 'nowfeed-publisher'
npm.cmd install --prefix $deps --no-audit --no-fund sharp@0.34.5
$env:NODE_PATH = Join-Path $deps 'node_modules'
$skill = Join-Path $HOME '.codex/skills/site-content-publisher'
$py = Join-Path $skill '.venv/Scripts/python.exe'
# $bundle 은 해당 날짜 묶음의 manifest.json이 있는 폴더
& $py scripts/build-discovery.py $bundle
& $py scripts/check-discovery.py $bundle
& $py "$skill/scripts/publish.py" validate $bundle
```

오류 시 적용을 중단한다. 생성기는 stage 안에서만 목록용 WebP, 주제, 관련 사연, 메타데이터, 사이트맵 및 최신 20건 RSS를 갱신하며 manifest의 해시를 다시 계산한다. 미리보기 확인 후 기존 발행 절차대로 적용하고 manifest.files에 명시된 변경분만 커밋한다. 적용 후에는 scripts/check-discovery.py를 인자 없이 실행한다. 운영 글, 홈, 해당 주제, /rss.xml, /sitemap.xml의 새 글 링크를 대조한다.

