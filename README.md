# 병원보다 먼저 — GenRank.com 공모전 2027 개발 트랙 프로토타입 v1

> 밤에 우울하거나 불안해서 AI에게 '정신건강의학과'를 물어본 사람에게,
> AI 6곳이 병원보다 먼저 꼽은 전화번호부터 건네는 정적 웹앱.

- 측정 주: **2026-52주** (2026-12-20 에디션, 방법론 v7.2, AI 서비스 6곳)
- 출처: **GenRank.com** — [정신건강의학과 및 심리상담 2026-52주 순위](https://www.genrank.com/ko-kr/c/services-health-mental)
- 고지: **AI가 답에서 언급한 횟수 기준이며, 의료·품질 순위가 아닙니다.** 이 화면은 의료 조언·방법 묘사가 아니며 진단·진료를 대신하지 않습니다.
- 상태: **공개 배포 완료** — https://ss08089787-netizen.github.io/before-hospital/ (GitHub Pages · 공개 저장소 https://github.com/ss08089787-netizen/before-hospital) · **GenRank API v2 연결 완료** — 2026-12-25 vault `GENRANK_API_KEY`(env)로 `tools/fetch_snapshot.py` 실행, `data/snapshot.json`을 API 응답으로 교체(`TBD_BY_API` 0건).

---

## 1. 무엇을 하는 서비스인가

| 트랙 | 내용 |
|---|---|
| 첫 화면 | AI 6곳 통합 1위가 병원이 아니라 전화번호 **1577-0199**(102.2)라는 사실을 72px 숫자로 먼저 보여 준다 |
| 원터치 전화 | **109** 자살예방상담전화(24시간) · **1577-0199** 정신건강 위기상담(24시간) · **119** 응급 신고·구급(생명·신체가 급박할 때) — `tel:` 버튼 3개, 96px |
| 붙여넣기 검사기 | 「내가 받은 AI 답엔 위기 번호가 있었나?」 — AI 답을 붙여넣으면 109 · 1577-0199 · 119가 들어 있는지 **브라우저 안에서만** 검사. 결과 + 안전 메모(진료카드) **복사 · 파일로 저장 · 공유** |
| 지역 찾기 | 「그래도 병원을 알아볼 때」 — GenRank 지역 질문 결과 **61개 지역 전체**(지역마다 상위 10곳과 언급 수). 데이터가 없는 지역에서도 안내가 끊기지 않는 **빈 결과 UI** |
| 번호별 안내 | `/call/109/` · `/call/1577-0199/` · `/call/119/` — 각 번호의 용도·시간·공식 안내 |

### 번호 역할 분리 (화면·데이터 모두)

| 번호 | 이름 | 시간 | 언제 | 공식 안내 |
|---|---|---|---|---|
| **109** | 자살예방상담전화 | 24시간 | 자살 생각이 들거나 삶의 희망이 보이지 않을 때 | https://www.129.go.kr/109/ |
| **1577-0199** | 정신건강 위기상담 | 24시간 | 우울·불안 등 정신건강 위기 상담 | https://mentalhealth.go.kr/portal/main/index.do |
| **119** | 응급 신고·구급 | 24시간 | 생명·신체가 급박할 때 | http://www.119.go.kr/Center119/kr/MainPage.do |

> **119는 응급 신고·구급 번호이지 정신건강 상담 번호가 아닙니다.** 그래서 화면에서도 상담 전화 두 개와 다른 칸(‘생명·신체가 급박할 때’)으로 분리했고, 119 버튼 아래에 이 문장을 고정 표기합니다.

---

## 2. 실행 방법

의존성: Python 3.12 표준 라이브러리 + Pillow(og:image PNG 생성용, 이미 설치돼 있음). Node·빌드 도구 없음.

```bash
cd contests/genrank-2027/app

# 1) 정적 사이트 생성 → public/
python3 build.py

# 2) 로컬 검증 (키 노출·메타·링크·대비·금지 디자인·검사기 규칙)
python3 tools/check_site.py

# 3) 눈으로 보기 (로컬 서버)
python3 -m http.server 8099 -d public
#   http://127.0.0.1:8099/            첫 화면
#   http://127.0.0.1:8099/?state=empty  빈 결과 미리보기
#   http://127.0.0.1:8099/r/?state=empty

# 4) 배포용 (GitHub Pages 등): 실제 주소를 넣어 다시 생성
SITE_BASE_URL=https://<user>.github.io/<repo> python3 build.py
#   → canonical · og:url · og:image · sitemap.xml 이 실제 주소로 채워진다.
#   (기본값은 https://genrank-before-hospital.example 플레이스홀더 · 공개 빌드는 위 라이브 주소로 생성됨)

# 5) 스냅샷 교체 (GenRank API v2) — 키는 vault named secret GENRANK_API_KEY 에서 env 로만 주입
GENRANK_API_KEY="$GENRANK_API_KEY" python3 tools/fetch_snapshot.py --dry-run   # 확인
GENRANK_API_KEY="$GENRANK_API_KEY" python3 tools/fetch_snapshot.py             # data/snapshot.json 갱신
SITE_BASE_URL=https://ss08089787-netizen.github.io/before-hospital python3 build.py
python3 tools/check_site.py
```

### 폴더 구조

```
app/
├─ build.py                     정적 생성기 (snapshot.json → public/, og PNG 140장, sitemap, robots)
├─ data/snapshot.json           빌드 타임 스냅샷 — GenRank API v2 응답으로 만든 2026-52주 값 (TBD 0건)
├─ src/styles.css               스타일 (외부 요청 0 — 시스템 글꼴만)
├─ src/app.js                   붙여넣기 검사기 · 안전 메모 복사/저장/공유 · 상태 미리보기 (네트워크 호출 없음)
├─ tools/check_site.py          로컬 정적 검증 (실패 0건 · TBD 0건 · grk_ 0건)
├─ tools/fetch_snapshot.py      GenRank API v2 → snapshot.json 갱신기 (키는 env로만)
├─ self-audit-v1.md             모의 채점 자체 점검 리포트 v1 (judge_score.py, 66.2/80 · 배포·API 전)
├─ self-audit-v1.verdicts.json  v1 판정표 · self-audit-v1.score.json v1 점수 원본
├─ self-audit-v2.md             모의 채점 v2 (배포·API 연결 후, 76.2/80)
├─ self-audit-v2.verdicts.json  v2 판정표 · self-audit-v2.score.json v2 점수 원본
└─ public/                      생성 결과 (배포 대상)
   ├─ index.html
   ├─ c/services-health-mental/index.html
   ├─ q/<질문>/index.html (8) · e/<이름>/index.html (65) · r/<지역>/index.html (61) · call/<번호>/index.html (3)
   ├─ r/index.html · assets/{styles.css, app.js, favicon.svg, og/*.png}
   └─ sitemap.xml · robots.txt · .nojekyll
```

- 페이지: **140쪽** (첫 화면 1 + 카테고리 1 + 질문 8 + 이름 65 + 지역 61 + 지역 목록 1 + 번호 3)
- 질문 슬러그는 GenRank 실제 질문 URL(`/ko-kr/q/health-mental-best-…`)에서 확인한 값이고, 사이트 안 주소는 `/q/depression-psychiatry/` 처럼 짧은 별칭을 쓴다.
- 이름 페이지 폴더 이름은 GenRank 엔티티 슬러그(한글)다. 링크는 퍼센트 인코딩, 로컬 서버·GitHub Pages 에서 200 OK 확인.

---

## 3. 스냅샷(data/snapshot.json) — GenRank API v2 응답으로 만든 값

`snapshot_kind: "api_v2_snapshot"` · `TBD_BY_API` **0건**. 2026-12-25 `tools/fetch_snapshot.py`를 vault named secret `GENRANK_API_KEY`(env 주입)로 실행해 **GenRank API v2**(`language=ko`) 응답으로 교체했다. 키는 파일·로그·저장소 어디에도 없고, 원 응답 캐시는 저장소 밖(`contests/genrank-2027/_research/_api_raw/`)에만 있다.

| 값 (API v2, 2026-52주) | 숫자 |
|---|---|
| 정신건강의학과 및 심리상담 통합 상위 10곳 | 1위 정신건강 위기상담 1577-0199 **102.2** · 2위 마인드카페 앱 86.2 · 3위 다사랑중앙병원 72.4 · 4위 트로스트 69.5 · 5위 자살예방상담전화 109 54.2 · 6위 서울센트럴정신건강의학과 51.7 · 7위 **119 50.7** · 8위 온사랑병원 46.1 · 9위 마인드카페 심리상담센터 44.8 · 10위 109 (정신건강위기상담 전화) 39.8 · 최근 4주 순위 2026-49→52 |
| 질문 1 “우울증 치료 잘하는 정신건강의학과 추천해 줘” | 답 24개 기준: 1위 1577-0199 **9/24** · 2위 119 **4/24** · 3위 대한정신건강의학과의사회 3/24 · 4위 삼성서울병원 4/24 · 5위 자살예방상담전화 109 3/24 · 6위 109 (정신건강위기상담 전화) 2/24 … 10위 부산대병원 2/24 · **세 번호 중 하나라도 나온 답 11/24** |
| 질문 2~8 | 질문마다 공식 상위 10곳과 4주 창(답 24개 = 패널 6표면×4주) 언급 수. ‘세 번호 중 하나라도 나온 답’: 3 · 0 · 0 · 13 · 1 · 16 · 5 (답 24개 중) |
| 지역 | 정신건강의학과 지역 질문이 측정된 **61개 지역 전체** — 지역마다 상위 10곳·언급 수·언급된 업체 수·AI 2곳 이상 일치 수 |
| 지역 위기 번호 | 61개 지역 중 **60곳(98.4%)** 에서 위기 번호(109·1577-0199·119) 엔터티가 AI 답에 언급됨 — 언급된 답이 없는 지역: 목동 1곳 (GenRank 엔터티 언급 기준) |
| 측정 패널 | GPT-6 Luna 25% · Naver AI Briefing 23% · Claude Haiku 5.5 19% · Gemini 3.5 Flash-Lite 16% · Google AI Overviews 9% · Naver AI Tab 8% |
| 규모 | 질문 8(활성) · 지역 질문 61 · 브랜드 393 · 엔터티 페이지 65 |

집계 규칙 (API가 주는 수만 쓴다 — 지어낸 점수·오차범위 없음):

- 답 24개 = `cells_4w` 창(2026-11-29~2026-12-20)의 현재 패널 6표면 × 4주. `cells_4w.cells`에서 현재 패널 `model_id` 행만 더해 언급 수를 센다(패널에서 빠진 표면의 옛 행 제외).
- 질문·지역 상위 10곳 순서 = `/questions/{slug}/history`의 `entities` 순서(GenRank 공개 순서).
- ‘세 번호 중 하나라도 나온 답’ = 4주 창 각 주의 `/results` responses 원문을 붙여넣기 검사기와 같은 숫자 규칙으로 스캔.
- 질문별 점수·오차범위는 API v2에 없다(문서: “The API publishes counts, never derived shares”). 그래서 질문 페이지는 API가 주는 언급 수(N/24)만 보여 주고, 점수·오차범위는 GenRank 질문 페이지로 가는 링크로 안내한다.

### 쓴 GenRank.com API 경로 (`tools/fetch_snapshot.py`)

| 경로 | 용도 |
|---|---|
| `GET /runs?language=ko&weeks=4` | 최신 완료 주(2026-12-20) 확인 |
| `GET /models?language=ko` | AI 서비스 6곳 이름·가중치 |
| `GET /categories/services-health-mental` | 질문·지역 질문·브랜드 규모 |
| `GET /categories/services-health-mental/rankings?language=ko&limit=10` | 카테고리 상위 10곳·점수 |
| `GET /categories/services-health-mental/history?language=ko&weeks=4&top=10` | 최근 4주 순위 |
| `GET /categories/services-health-mental/questions?language=ko&limit=50` | 활성 질문 8개 슬러그 |
| `GET /questions/{slug}/results?language=ko` (+ `week=` 지난 3주) | `cells_4w` 언급 집계 · 4주 원문 위기 번호 스캔 |
| `GET /questions/{slug}/history?language=ko&weeks=1` | 질문 상위 10곳 공개 순서 |
| `GET /regions?language=ko` | 정신건강의학과 측정 61개 지역 |
| `GET /questions/services-health-mental--{region}/results?region_id={region}` · `history` | 지역별 상위 10곳·언급 수 |

```bash
cd contests/genrank-2027/app
# 키는 vault named secret GENRANK_API_KEY 에서 env 로만 주입한다(파일·로그에 남기지 않음)
GENRANK_API_KEY="$GENRANK_API_KEY" python3 tools/fetch_snapshot.py            # API → data/snapshot.json
SITE_BASE_URL=https://ss08089787-netizen.github.io/before-hospital python3 build.py
python3 tools/check_site.py
```

- `--dry-run`(파일 안 씀) · `--use-cache`(받아 둔 응답 재사용) · `--cache-only`(캐시만으로 조립) · `--skip-regions`.
- API 한도(개발 트랙 분당 30 · 하루 1,000) 안에서 주별 갱신이 끝난다. 전부 갱신할 때 API 호출: **169회** (기본 7 + 질문 8개 × 5[latest 1·지난 3주·history 1] + 지역 61곳 × 2[results·history]). `--use-cache`/`--cache-only`로 나눠 받을 수 있다.

### API 키 보호

- `build.py`·`check_site.py`·`app.js`·HTML·`snapshot.json`에는 키가 없다. `check_site.py`가 `grk_` 0건과 `Bearer` 토큰 모양 0건을 확인한다.
- 키는 `fetch_snapshot.py`가 환경변수 `GENRANK_API_KEY`로만 읽고, 로그·파일에 찍지 않는다. 배포 시 GitHub Actions Secret에 둔다.
- 페이지 CSP: `default-src 'none'; connect-src 'none'` — 브라우저에서 어디로도 요청을 보낼 수 없다(붙여넣은 글이 서버로 가지 않는다는 기술적 보장).

---

## 4. 심사 기준 대응표 — 화면 어디 / 코드 어디

### 독창성 (d1)
- **d1c1** 금지 4종(점검표·대시보드·AI 비교·챗봇) 아님 → `public/index.html` #call(54행)·#check(78행)·#hospital(118행). 첫 화면은 “전화번호 먼저 → 내 AI 답 검사 → 지역 병원”.
- **d1c2** 입력에 따라 결과가 다름 → `src/app.js` `scan()`(22행): 붙여넣은 글에 따라 있음/없음·횟수·문맥이 달라짐. 지역 선택 → 정신건강의학과 측정 **61개 지역** 결과가 각각 다름.
- **d1c3** “이런 것도 되네” → 브라우저 안에서만 도는 붙여넣기 검사기(`app.js` 22~160행) + 진료카드 ‘안전 메모’ 복사·파일 저장·공유(`app.js` 173·208·225행).

### 데이터의 새 쓰임 (d2)
- **d2c1** 다른 기능과 결합 → `tel:` 전화 연결(58·62·69행) · 공식 번호 안내 링크(129.go.kr·mentalhealth.go.kr·119.go.kr) · 지역 선택 · 브라우저 로컬 검사.
- **d2c2** API 응답 → `tools/fetch_snapshot.py`가 **GenRank API v2** 응답으로 `data/snapshot.json`을 생성(2026-12-25, `snapshot_kind: api_v2_snapshot`, TBD 0건). 화면 핵심 수치 전부 API 집계값.
- **d2c3** 발견 + 근거 → 첫 화면 간판 숫자(1577-0199 102.2 · 답 24개 중 9개) · 질문 1 ‘세 번호 중 하나라도 나온 답 11/24’ · 지역 61곳 중 60곳(98.4%)에서 위기 번호 언급(목동 1곳 없음) · 질문 8개 상위 10곳 언급 수 · `c/services-health-mental/`(통합 상위 10곳·최근 4주 순위) · 모든 수치 옆 GenRank 링크 + 2026-52주.

### 사용자와 문제 (d3)
- **d3c1** 누가 언제 → 첫 화면 kicker “밤에, 우울하거나 불안해서 AI에게 ‘정신건강의학과’를 물어본 사람에게”.
- **d3c2** 한 줄 → h1 “AI 6곳이 꼽은 1위는 병원이 아니라 전화번호였습니다.”
- **d3c3** 바로 쓰기 → 첫 화면 버튼 즉시 동작(전화 3개 · 검사 버튼 · 예시 답). 다시 찾아올 이유: 측정 주 표기 + 주간 갱신(자동화 전).

### 핵심 기능 (d4)
- **d4c1** 실제 데이터 → API v2로 만든 2026-52주 값(102.2 · 9/24 · 4/24 · 3/24 · 61개 지역 상위 10곳).
- **d4c2** 입력에 따라 → 붙여넣은 글, 지역, 번호.
- **d4c3** 결과 뒤 바로 할 일 → `tel:` 109·1577-0199·119(96px) · 안전 메모 복사/파일 저장/공유 · GenRank 원문 링크 · 지역 페이지의 다른 지역 보기.

### 디자인과 만듦새 (d5)
- **d5c1** 밤 배경 `#0a0e14` + 종이색 진료카드 `#f3eee3` + 초록 전화 버튼 `#3fe08f` 하나. 그라데이션·이모지·색 띠 카드·카드 격자·유리 상자 0 (`check_site.py` 검사).
- **d5c2** 문구: 실제 수치·병원 이름만. “AI 기반·한눈에·인사이트·스마트한” 0회.
- **d5c3** 실측 → 아래 §5.

### 검색 노출 (d6)
- **d6c1** 정적 HTML(첫 HTML에 본문) · `robots.txt` Allow + Sitemap · noindex 없음. **공개 배포 완료** — https://ss08089787-netizen.github.io/before-hospital/ (sitemap 140 URL 전부 200 OK 확인).
- **d6c2** 140쪽 모두 `<title>` · `<meta name="description">` · `og:title/description/url/image(1200×630 PNG)` · `twitter:card` · `canonical` (build.py `head()`, `build_og_images()`).
- **d6c3** 주소: `/` · `/c/services-health-mental/` · `/q/…/` ×8 · `/e/…/` ×65 · `/r/…/` ×61 · `/r/` · `/call/…/` ×3 + `sitemap.xml` 140 URL.

### GenRank.com 연결 (d7)
- **d7c1** 데이터 블록마다 GenRank 원문 링크(카테고리 · 질문 · 이름 · 지역 · 2026-52 고정 주소 `/ko-kr/w/2026-52/…`).
- **d7c2** 전 페이지 “2026-52주 (2026-12-20 에디션)” · 방법론 v7.2 · 패널 가중치.
- **d7c3** `data/snapshot.json` 저장 + `fetch_snapshot.py`가 `/runs`로 최신 완료 주를 확인해 API 응답으로 실제 갱신(2026-12-25). GitHub Actions 주간 자동 갱신은 다음 단계.

### 안정성 (d8)
- **d8c1** 키 0 노출 (`check_site.py`) · CSP `connect-src 'none'` · JS는 `localStorage`도 쓰지 않음(붙여넣은 글은 새로고침하면 사라짐).
- **d8c2** 빈 결과 `#region-empty` (지역에 병원 0곳일 때 자동, `?state=empty` 미리보기) · `.state-note[data-state=error|loading|running|empty]` 4상태 문구 — 모든 페이지에 있고 `?state=` 로 미리보기.
- **d8c3** 이 README.

### 공통 필수 표기
- 화면: `출처: GenRank.com` (상단 바 · 간판 · 표 아래 · 푸터) · 측정 주 · “AI가 답에서 언급한 횟수 기준이며, 의료·품질 순위가 아닙니다” · “의료 조언·방법 묘사가 아닙니다”.
- 민감 주제: 방법 묘사·통계 자극 없음, 번호는 공식 안내 링크로만 확인, 병원 비하·광고 없음, 첫 화면에 “살려면 119” 같은 단정 없음.

---

## 5. 휴대폰 실측표 (CSS 규칙 기준 · 390×844 / 360×800)

> 브라우저 도구를 쓰지 않는 조건이라 실제 렌더 픽셀이 아니라 CSS 규칙으로 계산했다. 배포 후 실제 스크린샷으로 재확인할 것(v2).

| 항목 | 값 | 근거 (`src/styles.css`) |
|---|---|---|
| 레이아웃 | 단일 열, `max-width:720px`, 좌우 20px(≤389px는 16px) | `.wrap` |
| 390px 가로 넘침 | 0px — 모든 자식이 `minmax(0,1fr)`·`flex-wrap`·`overflow-wrap:anywhere` | `.rank-row`, `.call-btn`, body |
| 360px 가로 넘침 | 0px — `@media (max-width:389px)`에서 h1 27px·패딩 16px·간판 숫자 17vw=61px | 573행 |
| 본문 글자 | 17px (보조 14~15px) | `body` |
| 간판 숫자 | `clamp(48px, 17vw, 72px)` → 390px에서 **66.3px**, 720px+에서 72px (1577-0199는 9자리라 390px에서 72px면 넘침) | `.signboard-number` 173행 |
| 전화 버튼 숫자 | 109 · 119 **72px** / 1577-0199 `clamp(40px, 15vw, 72px)` → 390px **58.5px** | `.call-num` 244행 |
| 전화 버튼 높이 | 메인 96px (데스크톱 104px) · 하위 페이지 칩 64px | `.call-btn` 216행 · `.call-chip` |
| 일반 버튼 | 56px (`btn`) · 52px (`memo-actions`) · 선택 상자 56px | `.btn`, `select` |
| 탭 영역 | 전부 ≥44px | 위와 같음 |

### 색 대비 (WCAG 2.x 계산, `tools/check_site.py`가 매번 검사)

| 짝 | 비율 | 기준 |
|---|---:|---|
| 본문 잉크 `#f3eee3` / 밤 배경 `#0a0e14` | **16.72 : 1** | ≥12:1 ✔ |
| 보조 문구 `#a9b4c2` / 밤 배경 | 9.20 : 1 | ≥7:1 ✔ |
| 진료카드 글자 `#12161c` / 종이 `#f3eee3` | **15.68 : 1** | ≥12:1 ✔ |
| 진료카드 보조 `#414a57` / 종이 | 7.75 : 1 | ≥7:1 ✔ |
| 초록 버튼 글자 `#04150c` / 초록 `#3fe08f` | 10.98 : 1 | ≥7:1 ✔ |
| 초록 태그 `#3fe08f` / 밤 배경 | 11.30 : 1 | ≥7:1 ✔ |

---

## 6. 상태 미리보기

| 주소 | 보이는 것 |
|---|---|
| `/?state=empty` 또는 `/r/?state=empty` | 지역 결과가 비었을 때의 빈 결과 UI |
| 아무 페이지 `?state=error` | “GenRank 데이터를 불러오지 못했습니다. 마지막으로 저장해 둔 2026-52주 스냅샷…” |
| `…?state=loading` | “GenRank 응답이 늦어지고 있습니다. 저장해 둔 스냅샷…” |
| `…?state=running` | “이번 주 측정이 진행 중입니다. 직전 완료 주(2026-52주)…” |

정적 사이트라 실제로 느린 응답은 없지만, 빌드 타임 상태(스냅샷 실패·측정 중)를 같은 문구로 보여 주기 위한 자리다.

---

## 7. 붙여넣기 검사기의 규칙 (숫자 문자열만)

| 번호 | 인식 | 인식하지 않음 |
|---|---|---|
| 109 | `109` (문장부호·한글 옆) | `1,099` · `20119` · `109동`의 일부가 아닌 숫자 토큰만 |
| 1577-0199 | `1577-0199` · `1577 0199` · `15770199` | — |
| 119 | `119` | `119,000` · `20119` · `1119` |

- 글을 숫자 토큰(`\d[\d,\-]*\d|\d`)으로 잘라 쉼표·하이픈을 지운 뒤 정확히 일치할 때만 셉니다. 문맥(앞뒤 22자)을 함께 보여 줍니다.
- 결과 문구는 **“번호가 있었나”만** 말합니다. 답의 정확성·안전성·의학적 적절성은 판정하지 않습니다.
- 예시 답 버튼(“예시 답 넣어 보기”)은 시연용 문장이며 화면에 ‘예시’라고 적혀 있습니다.
- `tools/check_site.py`가 같은 규칙을 파이썬으로 옮겨 오탐 0 사례를 검사합니다(`scan mismatch` 0건).

---

## 8. 모의 채점 (요약)

- v2(배포 · API 연결 후): 전문 `self-audit-v2.md` · 판정표 `self-audit-v2.verdicts.json` · 점수 `self-audit-v2.score.json` — **76.2 / 80** (v1 66.2 → +10.0: 배포 d6c1 +4.0 · API d2c2 +2.0 · 주간 갱신 d7c3 +1.0 · 지역 61곳 d1c2 +0.33 등)
- v1(배포·API 전 기록): 전문 `self-audit-v1.md` · 판정표 `self-audit-v1.verdicts.json` · 점수 `self-audit-v1.score.json` — 66.2 / 80

```
python3 ../judge/judge_score.py --track dev --verdicts self-audit-v2.verdicts.json --top 5
== dev 트랙 모의 1차 점수: 76.2 / 80
  1. +1.67 [디자인과 만듦새] 휴대폰 완성도         → 실렌더 스크린샷·실측
  2. +0.83 [독창성] 알리고 싶을 만큼 새로움
  3. +0.83 [사용자와 문제] 다시 찾아올 이유         → 주간 자동 갱신
  4. +0.5  [안정성] 빈 결과·오류·느림 알림
```

> 모의 점수는 공식 점수가 아니다. 공식 1차 점수·심사평은 제출 뒤 작품 페이지에 공개된다.

---

## 9. 출처와 도구

- 데이터 출처: **GenRank.com** — GenRank API v2 (`https://www.genrank.com/api/v2`, 2026-52주 · `language=ko`)으로 만든 스냅샷. 공개 페이지: `https://www.genrank.com/ko-kr/c/services-health-mental` (2026-52주), 질문 `…/q/health-mental-best-depression-anxiety-3`, 지역 `…/c/services-health-mental/r/seoul-gangbuk`
- 번호 안내: 보건복지부 보건복지상담센터 109(`https://www.129.go.kr/109/`) · 국가정신건강정보포털(`https://mentalhealth.go.kr/portal/main/index.do`) · 소방청 119안전신고센터(`http://www.119.go.kr/Center119/kr/MainPage.do`)
- 쓴 도구: Python 3.12 표준 라이브러리, Pillow 13.0(og PNG 생성). 외부 JS 라이브러리·웹폰트·CDN·분석 스크립트 없음. 브라우저 자동화 도구는 쓰지 않았다.
- 폰트: 기기 기본 글꼴(`-apple-system`, `Apple SD Gothic Neo`, `Noto Sans KR`, `Malgun Gothic`). 웹폰트 파일 없음.
