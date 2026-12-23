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

## 상황별 비교와 본문 사진

- 10개 주제와 별도로 scripts/collections.json의 비교 페이지를 유지합니다. 이름과 URL은 고정하고 기존 사연 ID와 확인한 사실만 작성합니다. 모든 사연이 투표·댓글을 그대로 사용합니다.
- scripts/focus.py의 TERMS에 제목이 맞는 신규 글은 해당 비교 페이지에 추가됩니다. 미리보기에서 제목, 포함된 사연, 실제 투표 선택지를 확인합니다. 비교 사례 안에 다른 사연의 결론이나 예상 투표 수를 옮기지 않습니다.
- 새 글에는 기존과 같이 .story-cover 안에 img 원본을 넣습니다. 빌드할 때 목록용 640px와 본문용 최대 1320px WebP를 만들고 picture 요소에 연결합니다. 공유·RSS 원본 PNG를 보존합니다.
- 화면 검증에서 img.src는 원본 PNG, currentSrc는 실제로 사용하는 WebP일 수 있습니다. 원본은 발행 도구 검증을 위해 유지합니다.
- GA4의 related_story_click, topic_open, topic_story_click은 링크 클릭입니다. story_vote_saved와 story_comment_saved는 저장 성공 횟수로, 순사용자 수와 구분합니다.
