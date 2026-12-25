# 「병원보다 먼저」 프로토타입 v1 — 모의 채점 자체 점검 리포트

- 점검일: 2026-12-25 · 대상: `contests/genrank-2027/app/public/` (32쪽 정적 사이트) · `data/snapshot.json` (2026-52주, 공개 페이지 확인 값)
- 도구: `python3 ../judge/judge_score.py --track dev --verdicts self-audit-v1.verdicts.json --top 12`
- 판정표: `self-audit-v1.verdicts.json` (심사위원 6명: Claude · GPT · Gemini · JEV · Drex · Liquid, 조건별 yes/no + 근거) · 점수 원본: `self-audit-v1.score.json`
- **이 점수는 공식 점수가 아니다.** 공식 AI 심사위원 6명이 아니라 같은 작업 환경에서 공개 rubric(`judge/rubric_dev.json`)을 조건별로 대조해 넣은 모의 판정이다. 실제 심사는 제출 뒤 `genrank.com/ko-kr/contest/works/dev/<번호>` 에 공개된다.

## 1. 한 장 결과

| 항목 | v1 모의 점수 | /10 | 상태 |
|---|---:|---:|---|
| d1 독창성 | 8.8 | 10 | 첫 화면 = 위기 번호 먼저 + 로컬 검사기 + 지역 찾기 |
| d2 데이터의 새 쓰임 | 7.2 | 10 | **API 응답 미연결(−2.0)** · 발견은 원문 근거로 제시 |
| d3 사용자와 문제 | 8.3 | 10 | 대상·순간·한 줄·첫 화면 행동 있음 |
| d4 핵심 기능 | 9.5 | 10 | 전화·붙여넣기 검사·안전 메모·지역 결과 동작 |
| d5 디자인과 만듦새 | 8.3 | 10 | CSS 실측 있음 · 렌더 스크린샷 미확인(−1.67) |
| d6 검색 노출 | 5.5 | 10 | **공개 배포 전(−4.0)** · 메타·주소는 32쪽 모두 있음 |
| d7 GenRank.com 연결 | 9.0 | 10 | 출처·측정 주·딥링크 전 페이지 · 주간 자동 갱신 전(−1.0) |
| d8 안정성 | 9.5 | 10 | 키 0 노출 · 4상태 문구 · README |
| **예선 1차 합계** | **66.2 / 80** | | 확산 2항목(d9·d10)은 인기상 집계 때 |

> 참고: 계획(`plan.md` §8.3)의 v1 목표는 60~65. 모의 66.2는 “첫 심사 전 로컬 프로토타입” 기준이며, 아래 1~3순위 놓친 조건을 채우면 66.2 → 74.4(+8.2)까지 오른다.

## 2. 놓친 조건 Top 11 (갖추면 오르는 점수 순)

| # | 못 받은 점수 | 항목 | 조건 | 현재 | 고치는 방법 |
|---:|---:|---|---|---|---|
| 1 | **+4.0** | 검색 노출 (d6c1) | 누구나 여는 공개 주소에 검색엔진이 색인할 수 있게 배포(noindex·robots 차단 없이, 첫 HTML에 본문) | 0/6 | GitHub 공개 저장소 푸시 → GitHub Pages 배포(`SITE_BASE_URL=https://<user>.github.io/<repo> python3 build.py`) → 배포 URL 200 OK 확인 |
| 2 | **+2.0** | 데이터의 새 쓰임 (d2c2) | 화면의 핵심 결과를 GenRank.com API 응답으로 만든다 | 0/6 | **API 키 확보 → `GENRANK_API_KEY=… python3 tools/fetch_snapshot.py` → `python3 build.py`** (JSON 구조 그대로 교체) |
| 3 | +1.67 | 사용자와 문제 (d3c3) | 설명 없이 첫 화면에서 바로 쓰고, 다시 찾아올 이유 | 4/6 | 배포 후 “매주 월요일 갱신” 자동화(§5) + 첫 화면에 ‘이번 주 스냅샷 갱신일’ 표시 |
| 4 | +1.67 | 디자인과 만듦새 (d5c3) | 휴대폰에서도 완성도가 눈에 띄게 높다 | 4/6 | 배포 후 390×844·360×800 실제 렌더 스크린샷을 README에 첨부(가로 넘침 0 실측) |
| 5 | +1.0 | GenRank.com 연결 (d7c3) | 저장해 두고 새 주 측정이 나오면 다시 읽어 갱신 | 3/6 | GitHub Actions 주간 워크플로(`runs` 확인 → `fetch_snapshot.py` → `build.py` → Pages 배포) |
| 6 | +0.83 | 독창성 (d1c3) | “이런 것도 되는구나” 하고 알리고 싶을 만큼 새롭다 | 5/6 | 간판 숫자(§4)를 API 원문으로 확정해 첫 화면 문장을 더 세게 |
| 7 | +0.83 | 데이터의 새 쓰임 (d2c3) | 이 서비스가 아니면 알 수 없던 사실 + 근거 | 5/6 | 질문 답 24개 원문에서 “세 번호 중 하나라도 나온 답 ○개”(TBD_BY_API) 확정 |
| 8 | +0.5 | 핵심 기능 (d4c1) | 실제 GenRank 데이터로 의미 있는 결과 | 5/6 | d2c2와 같이 API 스냅샷 교체 |
| 9 | +0.5 | 검색 노출 (d6c2) | 페이지마다 제목·설명·og:image | 5/6 | 배포 후 `og:image` 200 OK 실주소 확인 |
| 10 | +0.5 | 안정성 (d8c2) | 빈 결과·느린 응답·API 오류 화면 알림 | 5/6 | `?state=empty|error|loading|running` 미리보기를 실제 빌드 상태(스냅샷 오류 시 `error`)와 연결 |
| 11 | +0.33 | 독창성 (d1c2) | 같은 사람에게 같은 결과를 주지 않는다 | 5/6 | 지역을 61곳 전체로 확장(§4) |

## 3. 조건별 판정표 (24조건)

| 조건 | 배점 | yes/6 | 못 받은 점수 | 판정 근거 (화면·파일) |
|---|---:|---:|---:|---|
| d1c1 이미 많이 나온 형식 아님 | 3 | 6/6 | 0 | `public/index.html` #call(54행)·#check(78행)·#hospital(118행) — 순위표·대시보드·챗봇 아님 |
| d1c2 입력에 따라 결과가 다름 | 2 | 5/6 | 0.33 | `src/app.js` `scan()`(22행) · 지역 선택 `r/seoul-gangbuk/`·`r/yeosu/` |
| d1c3 알리고 싶을 만큼 새로움 | 5 | 5/6 | 0.83 | 로컬 붙여넣기 검사 → 안전 메모 복사·저장·공유(`app.js` 173·208·225행) |
| d2c1 다른 데이터·기능과 결합 | 3 | 6/6 | 0 | tel: 연결(58·62·69행) · 공식 번호 안내(129.go.kr·mentalhealth.go.kr·119.go.kr) · 지역 선택 |
| d2c2 핵심 결과가 API 응답 | 2 | 0/6 | 2.0 | **미충족** — `data/snapshot.json`은 공개 페이지 2026-52주 확인 값. `tools/fetch_snapshot.py` 준비됨(키 없음) |
| d2c3 이 서비스 아니면 모를 사실+근거 | 5 | 5/6 | 0.83 | 1위 1577-0199(102.2) · 질문 상위 3곳에 병원 없음 · 답 24개 중 9개(`q/depression-psychiatry/`) |
| d3c1 쓰는 사람과 순간 | 3 | 6/6 | 0 | 첫 화면 kicker “밤에, 우울하거나 불안해서 AI에게 ‘정신건강의학과’를 물어본 사람에게” |
| d3c2 첫 화면 한 줄 | 2 | 6/6 | 0 | h1 “AI 6곳이 꼽은 1위는 병원이 아니라 전화번호였습니다.” |
| d3c3 바로 쓰고 다시 찾아올 이유 | 5 | 4/6 | 1.67 | 첫 화면 tel: 3개·검사 버튼 즉시 동작. 주간 갱신 자동화 전 |
| d4c1 실제 데이터로 의미 있는 결과 | 3 | 5/6 | 0.5 | 2026-52주 값(102.2 · 9/24 · 4/24 · 3/24)으로 발견 제시 |
| d4c2 사람이 넣은 것에 따라 결과 | 2 | 6/6 | 0 | 붙여넣은 글(있음/없음/횟수) · 지역 선택 |
| d4c3 결과 뒤 바로 할 일 | 5 | 6/6 | 0 | tel: 109·1577-0199·119(96px) · 안전 메모 복사·파일 저장·공유 · GenRank 링크 |
| d5c1 흔한 AI 디자인 아님 | 3 | 6/6 | 0 | 밤 배경·종이 진료카드·초록 버튼 하나. 그라데이션·이모지·카드 격자 0 (`check_site.py`) |
| d5c2 구체적 문구 | 2 | 6/6 | 0 | “AI 기반·한눈에·인사이트·스마트한” 0회, 실제 수치·이름만 |
| d5c3 휴대폰 완성도 | 5 | 4/6 | 1.67 | 대비 16.72:1(본문)·9.20:1(보조)·10.98:1(버튼) · 17px · 96px/64px · 72px · clamp 390/360. **실렌더 스크린샷 미확인** |
| d6c1 공개 주소 배포 | 4 | 0/6 | 4.0 | **미충족** — 첫 HTML에 본문·robots 허용·noindex 없음은 충족. 배포 전(`SITE_BASE_URL` 플레이스홀더) |
| d6c2 페이지별 제목·설명·og:image | 3 | 5/6 | 0.5 | 32쪽 모두 고유 title·description·og:image PNG(1200×630)·canonical |
| d6c3 브랜드·카테고리·질문별 주소 | 3 | 6/6 | 0 | 카테고리 1 · 질문 8 · 이름 16 · 지역 2 · 번호 3 = 32쪽 + `sitemap.xml` |
| d7c1 데이터 옆 GenRank 링크 | 5 | 6/6 | 0 | 카테고리·질문·이름·지역 원문 링크(모든 데이터 블록) + `출처: GenRank.com` |
| d7c2 측정 주 표기 | 3 | 6/6 | 0 | 전 페이지 “2026-52주 (2026-12-20 에디션)” |
| d7c3 저장·새 주 갱신 | 2 | 3/6 | 1.0 | `data/snapshot.json` + `tools/fetch_snapshot.py`(준비). 실제 갱신·스케줄 전 |
| d8c1 키 미노출 | 4 | 6/6 | 0 | `check_site.py`: `grk_` 0건 · 키는 env로만 · CSP `connect-src 'none'` |
| d8c2 빈 결과·오류·느림 알림 | 3 | 5/6 | 0.5 | `#region-empty`(빈 결과) · `.state-note[data-state]` 4종 + `?state=` 미리보기(`app.js` 244행) |
| d8c3 README | 3 | 6/6 | 0 | `README.md` — 무엇·실행·API 경로·항목별 화면/코드 표·실측표·TBD 목록 |

## 4. API 키 확보 뒤 바로 채울 칸 (TBD_BY_API)

| 자리 | 지금 화면 | 채우는 방법 |
|---|---|---|
| `pending_api.any_hotline_answers` | 질문 1 “세 번호 중 하나라도 나온 답의 수: TBD_BY_API” | `/questions/health-mental-best-depression-anxiety-3/results` 원문 24개를 같은 숫자 규칙으로 스캔 |
| `pending_api.question_mentions_2to8` | 질문 2~8 상위 3곳의 언급 수·점수 TBD | `/questions/{slug}/results` 7개 |
| `pending_api.regions_full_list` | 지역 2곳(수유·여수)만 있음 → 나머지 59개 TBD | `/regions` → `region_id`별 `/categories/services-health-mental/questions`·`results` |
| `pending_api.regional_hotline_rate` | 지역 질문 61개 중 위기 연락처가 나온 비율 TBD | 지역 결과의 `109`·`1577-0199`·`119` 행 집계 |

교체 절차(키는 채팅·파일·화면에 남기지 않는다):

```bash
cd contests/genrank-2027/app
GENRANK_API_KEY=… python3 tools/fetch_snapshot.py   # data/snapshot.json 갱신 (--dry-run 먼저)
python3 build.py
python3 tools/check_site.py
```

## 5. v2에서 할 일 (우선순위)

1. **배포** — GitHub 공개 저장소에 `app/` 푸시 → GitHub Pages. `SITE_BASE_URL` 실제 주소로 `build.py` 재실행. (d6c1 +4.0, d6c2 +0.5)
2. **API 스냅샷** — 키 확보 → `fetch_snapshot.py` → `build.py`. (d2c2 +2.0, d4c1 +0.5, d7c3 +1.0)
3. **휴대폰 실측** — 390×844·360×800 렌더 스크린샷·가로 넘침 측정값을 README 표에 채움. (d5c3 +1.67)
4. **주간 갱신 자동화** — GitHub Actions `schedule`(월요일 09:00 KST): `/runs` → 새 주면 `fetch_snapshot.py` → `build.py` → 배포. (d7c3·d3c3)
5. **간판 숫자 확정** — 원문 24개에서 “세 번호 중 하나라도 나온 답 ○개”·지역 61곳 위기 연락처 비율. (d2c3·d1c3)

## 6. 이번 점검의 한계

- 모의 판정은 AI 심사위원 6명의 독립 실행이 아니라 한 작업 환경에서 rubric을 대조해 넣은 것이다. 항목 점수는 참고용이며 공식 점수가 아니다.
- 브라우저 도구를 쓰지 않는 조건이어서 실제 렌더링(폰트·줄바꿈·390px 넘침)은 픽셀 단위로 확인하지 않았다. 대신 CSS 규칙·대비 계산·정적 링크 검사(`tools/check_site.py`, 실패 0건)로 대체했다.
- `d2c2`·`d6c1`·`d7c3`은 프로토타입 자체의 결함이 아니라 **아직 하지 않은 배포·API 작업** 때문에 비어 있다.
