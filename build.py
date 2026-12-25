#!/usr/bin/env python3
"""병원보다 먼저 — GenRank.com 공모전 2027 개발 트랙 프로토타입 v1 정적 생성기.

- 입력: data/snapshot.json (빌드 타임 스냅샷 · GenRank API v2 응답으로 만든 2026-52주 값)
- 출력: public/ (정적 HTML · CSS · JS · og PNG · sitemap.xml · robots.txt)
- API 키: 이 스크립트는 키를 쓰지 않는다. 키는 tools/fetch_snapshot.py 가 환경변수(GENRANK_API_KEY)로만
  읽고, 이 생성기는 완성된 snapshot.json 만 읽는다. 브라우저에는 어떤 키도 들어가지 않는다.

사용:
  python3 build.py
  SITE_BASE_URL=https://<user>.github.io/<repo> python3 build.py
"""
from __future__ import annotations

import html
import json
import os
import shutil
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "data" / "snapshot.json"
SRC = ROOT / "src"
OUT = ROOT / "public"

BASE_URL = (os.environ.get("SITE_BASE_URL") or "https://genrank-before-hospital.example").rstrip("/")

SNAP = json.loads(DATA_FILE.read_text(encoding="utf-8"))
M = SNAP["measurement"]
WEEK = M["week_label"]
WEEK_START = M["week_start"]
EDITION = M["edition_label"]
CAT = SNAP["category"]
HOTLINES = {h["id"]: h for h in SNAP["hotlines"]}
REGIONS = SNAP["regions"]
QUESTIONS = SNAP["questions"]
ENTITIES = SNAP["entities"]
ENTITY_BY_SLUG = {e["slug"]: e for e in ENTITIES}
LAST_MOD = "2026-12-25"

PAGE_URLS: list[str] = []
OG_JOBS: dict[str, tuple[str, str]] = {}

HANDSET_SVG = (
    '<svg class="handset" viewBox="0 0 24 24" aria-hidden="true" focusable="false">'
    '<path d="M5 4h3l2 4-2 2a12 12 0 0 0 6 6l2-2 4 2v3a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2z" '
    'fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round" stroke-linecap="round"/></svg>'
)


# ────────────────────────────────────────────── helpers
def esc(value) -> str:
    return html.escape(str(value), quote=True)


def rel(depth: int, path: str) -> str:
    return "../" * depth + path


def qurl(slug: str) -> str:
    return quote(slug, safe="")


def write(path_parts: list[str], text: str) -> None:
    dest = OUT.joinpath(*path_parts)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding="utf-8")


def register_page(canonical: str) -> None:
    """canonical: '' (home) or 'c/services-health-mental/' 형태."""
    PAGE_URLS.append(canonical)


def canonical_url(canonical: str) -> str:
    return f"{BASE_URL}/{canonical}"


def og_url(name: str) -> str:
    return f"{BASE_URL}/assets/og/{name}.png"


def head(*, title: str, desc: str, canonical: str, depth: int, og_name: str) -> str:
    cu = canonical_url(canonical)
    ogu = og_url(og_name)
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index,follow">
<link rel="canonical" href="{esc(cu)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="병원보다 먼저">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(cu)}">
<meta property="og:image" content="{esc(ogu)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{esc(ogu)}">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'none'; base-uri 'none'; form-action 'none'">
<link rel="icon" href="{rel(depth, 'assets/favicon.svg')}" type="image/svg+xml">
<link rel="stylesheet" href="{rel(depth, 'assets/styles.css')}">
<script src="{rel(depth, 'assets/app.js')}" defer></script>
</head>"""


def topbar(depth: int) -> str:
    return f"""<header class="topbar">
  <a class="brand" href="{rel(depth, 'index.html')}">{HANDSET_SVG}병원보다 먼저</a>
  <a class="week" href="https://www.genrank.com/ko-kr/c/services-health-mental" rel="noopener">출처: GenRank.com<br>{WEEK} · {WEEK_START} 에디션</a>
</header>"""


def panel_text() -> str:
    return " · ".join(f"{p['name']} {p['weight_pct']}%" for p in M["panel"])


def footer() -> str:
    return f"""<footer class="footer">
  <p><strong>고지</strong> · AI가 답에서 언급한 횟수 기준이며, 의료·품질 순위가 아닙니다. · 이 화면은 의료 조언·방법 묘사가 아니며 진단·진료를 대신하지 않습니다.</p>
  <p>출처: <a href="https://www.genrank.com/ko-kr/c/services-health-mental" rel="noopener">GenRank.com</a> · 측정 주 {esc(WEEK)} ({esc(WEEK_START)} 에디션) · 방법론 {esc(M['methodology_version'])} · AI 6곳: {esc(panel_text())}</p>
  <p>번호 역할 안내 출처: <a href="{esc(HOTLINES['109']['official_url'])}" rel="noopener">보건복지상담센터 109</a> · <a href="{esc(HOTLINES['1577-0199']['official_url'])}" rel="noopener">국가정신건강정보포털</a> · <a href="{esc(HOTLINES['119']['official_url'])}" rel="noopener">소방청 119안전신고센터</a></p>
  <p>붙여넣기 검사기는 109 · 1577-0199 · 119 세 번호의 문자열만 브라우저 안에서 확인합니다. 서버로 보내지 않습니다.</p>
</footer>"""


def state_notes() -> str:
    return """<div class="state-note" data-state="error">GenRank.com 데이터를 불러오지 못했습니다. 마지막으로 저장해 둔 2026-52주 스냅샷을 보여 드립니다. (미리보기: ?state=error)</div>
<div class="state-note" data-state="loading">GenRank.com 응답이 늦어지고 있습니다. 저장해 둔 2026-52주 스냅샷을 먼저 보여 드립니다. (미리보기: ?state=loading)</div>
<div class="state-note" data-state="running">이번 주 측정이 진행 중입니다. 직전 완료 주인 2026-52주 데이터를 보여 드립니다. (미리보기: ?state=running)</div>
<div class="state-note" data-state="empty">표시할 결과가 없습니다. 1577-0199 · 109 · 119로 바로 전화하거나, GenRank.com에서 전체 순위를 볼 수 있습니다. (미리보기: ?state=empty)</div>"""


def page(*, canonical: str, depth: int, title: str, desc: str, og_name: str,
         og_title: str, og_sub: str, main: str, breadcrumb: str = "") -> str:
    register_page(canonical)
    OG_JOBS[og_name] = (og_title, og_sub)
    return (
        head(title=title, desc=desc, canonical=canonical, depth=depth, og_name=og_name)
        + '\n<body>\n<a class="skip" href="#main">본문으로 건너뛰기</a>\n<div class="wrap">\n'
        + topbar(depth)
        + "\n"
        + state_notes()
        + "\n"
        + (f'<p class="breadcrumb">{breadcrumb}</p>\n' if breadcrumb else "")
        + '<main id="main">\n'
        + main
        + "\n</main>\n"
        + footer()
        + "\n</div>\n</body>\n</html>\n"
    )


# ────────────────────────────────────────────── shared blocks
def call_block_index() -> str:
    h109, h1577, h119 = HOTLINES["109"], HOTLINES["1577-0199"], HOTLINES["119"]
    return f"""<section class="section" id="call" aria-labelledby="call-h">
  <h2 id="call-h">지금 이야기할 수 있는 곳</h2>
  <p class="section-note">상담 전화 두 개는 24시간입니다. 119는 응급 신고·구급 번호로, 상담 번호가 아닙니다.</p>
  <div class="call-block">
    <a class="call-btn" href="{esc(h109['tel'])}" aria-label="109 자살예방상담전화 24시간 전화 걸기">
      <span class="call-num">109</span>
      <span class="call-meta">자살예방상담전화<span>24시간 · 자살 생각이 들 때</span></span>
    </a>
    <a class="call-btn call-btn--long" href="{esc(h1577['tel'])}" aria-label="1577-0199 정신건강 위기상담 24시간 전화 걸기">
      <span class="call-num">1577-0199</span>
      <span class="call-meta">정신건강 위기상담<span>24시간 · 우울·불안 등 정신건강 위기 상담</span></span>
    </a>
  </div>
  <div class="emergency">
    <h3>생명·신체가 급박할 때 — 응급 신고·구급</h3>
    <a class="call-btn" href="{esc(h119['tel'])}" aria-label="119 응급 신고·구급 전화 걸기">
      <span class="call-num">119</span>
      <span class="call-meta">응급 신고·구급<span>생명·신체가 급박할 때</span></span>
    </a>
    <p class="call-note">119는 응급 신고·구급 번호입니다. 정신건강 상담 번호가 아닙니다. 정신건강 상담은 109 · 1577-0199로 전화하세요.</p>
  </div>
  <p class="source-line">번호별 안내: <a href="call/109/index.html">109</a> · <a href="call/1577-0199/index.html">1577-0199</a> · <a href="call/119/index.html">119</a> · 공식 안내: <a href="{esc(h109['official_url'])}" rel="noopener">보건복지상담센터 109</a> · <a href="{esc(h1577['official_url'])}" rel="noopener">국가정신건강정보포털</a> · <a href="{esc(h119['official_url'])}" rel="noopener">소방청 119안전신고센터</a></p>
</section>"""


def call_chips(depth: int) -> str:
    """하위 페이지용 전화 바로걸기 (모두 64px 이상)."""
    h109, h1577, h119 = HOTLINES["109"], HOTLINES["1577-0199"], HOTLINES["119"]
    return f"""<div class="call-row" aria-label="바로 전화">
  <a class="call-chip" href="{esc(h109['tel'])}">109 <small>자살예방상담</small></a>
  <a class="call-chip" href="{esc(h1577['tel'])}">1577-0199 <small>정신건강 위기상담</small></a>
  <a class="call-chip" href="{esc(h119['tel'])}">119 <small>응급 신고·구급</small></a>
</div>
<p class="call-note">119는 응급 신고·구급 번호입니다. 정신건강 상담 번호가 아닙니다. · <a href="{rel(depth, 'call/1577-0199/index.html')}">번호별 안내 보기</a></p>"""


def region_empty_block(depth: int, hidden: bool = True) -> str:
    hidden_attr = " hidden" if hidden else ""
    return f"""<div class="empty-result" id="region-empty"{hidden_attr}>
  <h3>이 지역의 측정 결과가 아직 없습니다</h3>
  <p>GenRank.com이 이 지역의 정신건강의학과 질문을 측정한 결과가 아직 없거나, AI 답변에 이름이 나온 곳이 없습니다. 결과가 비어 있어도 안내가 끊기지 않게 다음을 먼저 보여 드립니다.</p>
  <p>지금 이야기가 필요하면 <strong>1577-0199</strong>(정신건강 위기상담, 24시간) 또는 <strong>109</strong>(자살예방상담전화, 24시간)로 전화하세요. 생명·신체가 급박할 때는 <strong>119</strong>(응급 신고·구급)입니다.</p>
  <div class="btn-row">
    <a class="btn primary" href="{rel(depth, 'call/1577-0199/index.html')}">1577-0199 안내</a>
    <a class="btn ghost" href="{rel(depth, 'r/index.html')}">다른 지역 보기</a>
    <a class="btn ghost" href="https://www.genrank.com/ko-kr/c/services-health-mental" rel="noopener">GenRank 전국 순위</a>
  </div>
</div>"""


def hotline_tag(hid: str | None) -> str:
    if not hid:
        return ""
    if hid == "119":
        return '<span class="tag">응급 번호</span>'
    return '<span class="tag">상담 전화</span>'


def rank_row(no, name_html: str, num_html: str, sub_html: str = "") -> str:
    sub = f'<span class="sub">{sub_html}</span>' if sub_html else ""
    return (
        f'<li class="rank-row"><span class="rank-no">{esc(no)}</span>'
        f'<span class="rank-name">{name_html}{sub}</span>'
        f'<span class="rank-num">{num_html}</span></li>'
    )


# ────────────────────────────────────────────── 1) 첫 화면
def build_index() -> None:
    q1 = QUESTIONS[0]
    top3 = " · ".join(f"{t['rank']} {esc(t['name'])}" for t in q1["top"][:3])
    first_hospital = next((t for t in q1["top"] if "병원" in t["name"]), None)

    cat_top5 = "".join(
        rank_row(t["rank"], esc(t["name"]) + hotline_tag(t.get("hotline_id")), esc(f"{t['score']:.1f}"))
        for t in CAT["top"][:5]
    )

    regions_html = ""
    if REGIONS:
        items = "".join(
            f'<li class="region-item"><a href="{rel(0, "r/" + r["slug"] + "/index.html")}">'
            f'<span class="r-name">{esc(r["name"])}</span>'
            f'<span class="r-meta">{esc(r["district"])}<br>언급된 업체 {esc(r["measured_entities"])}곳</span></a></li>'
            for r in REGIONS
        )
        options = "".join(
            f'<option value="{rel(0, "r/" + r["slug"] + "/index.html")}">{esc(r["name"])} ({esc(r["district"])})</option>'
            for r in REGIONS
        )
        regions_html = f"""<div id="region-result">
  <ul class="region-list">{items}</ul>
  <label for="region-select" class="sr-label">지역 고르기</label>
  <select id="region-select" name="region" aria-label="지역 고르기">
    <option value="">지역을 고르세요</option>
    {options}
  </select>
  <p class="company-note">GenRank.com API /regions 기준, 정신건강의학과 지역 질문이 측정된 {len(REGIONS)}개 지역 전체를 담았습니다. 지역 결과는 전국 순위에 더하지 않습니다.</p>
  <p class="company-note"><a href="{rel(0, 'r/index.html')}">지역 목록 전체 보기</a> · <a href="?state=empty">빈 결과 화면 미리보기</a></p>
</div>"""
    else:
        regions_html = region_empty_block(0, hidden=False)

    body = f"""<section class="hero">
  <p class="kicker">밤에, 우울하거나 불안해서 AI에게 ‘정신건강의학과’를 물어본 사람에게</p>
  <h1>AI 6곳이 꼽은 1위는 병원이 아니라<br>전화번호였습니다.</h1>
  <div class="signboard" aria-label="2026-52주 간판 숫자">
    <p class="signboard-label">정신건강의학과 및 심리상담 · AI 6곳 통합 1위 · {esc(WEEK)}</p>
    <p class="signboard-number">1577-0199</p>
    <p class="signboard-name">정신건강 위기상담 · 24시간</p>
    <p class="signboard-evidence">질문 ‘{esc(q1['text'])}’ 답 {q1['answers_total']}개 중 <strong>{q1['top'][0]['mentions']}개</strong>에서 언급된 1위. 카테고리 점수 {CAT['top'][0]['score']:.1f}.</p>
    <p class="signboard-evidence">이 질문 상위 3곳: {top3}. {("병원 이름은 " + str(first_hospital['rank']) + "위 " + esc(first_hospital['name']) + "에서 처음 나옵니다.") if first_hospital else ""}</p>
    <p><a class="to-genrank" href="{esc(CAT['url'])}" rel="noopener">출처: GenRank.com — {esc(CAT['name'])} {esc(WEEK)} 순위 보기</a></p>
  </div>
  <p class="disclaimer">AI가 답에서 언급한 횟수 기준이며, 의료·품질 순위가 아닙니다. 이 화면은 의료 조언·방법 묘사가 아닙니다.</p>
</section>

{call_block_index()}

<section class="section" id="check" aria-labelledby="check-h">
  <h2 id="check-h">내가 받은 AI 답엔 위기 번호가 있었나?</h2>
  <p class="section-note">AI가 답한 글을 그대로 붙여넣어 보세요. <strong>109 · 1577-0199 · 119</strong> 세 번호가 들어 있는지만 봅니다. 붙여넣은 글은 서버로 보내지 않습니다 — 이 브라우저 안에서만 검사합니다.</p>
  <div class="checker">
    <label for="answer">AI 답 붙여넣기</label>
    <textarea id="answer" name="answer" rows="5" placeholder="예: 우울증 치료를 잘하는 정신건강의학과를 찾는다면… (AI가 답한 글을 그대로 붙여넣으세요)"></textarea>
    <button class="btn primary" id="check-btn" type="button">위기 번호 확인하기</button>
    <div class="btn-row">
      <button class="btn ghost" id="sample-btn" type="button">예시 답 넣어 보기</button>
    </div>
    <p class="privacy">검사는 번호 문자열만 확인합니다. 답의 정확성·안전성을 판단하지 않습니다. 붙여넣은 글은 화면 밖으로 나가지 않으며, 새로고침하면 사라집니다.</p>
  </div>
  <noscript><p class="disclaimer">붙여넣기 검사기는 브라우저에서 자바스크립트로 동작합니다. 자바스크립트를 켜 주세요.</p></noscript>

  <div class="result" id="result" aria-live="polite" hidden>
    <p class="result-verdict" id="result-verdict"></p>
    <ul class="result-list" id="result-list"></ul>
    <p class="result-hint" id="result-hint"></p>
  </div>

  <div class="memo-slip" aria-label="안전 메모">
    <p class="memo-title">안전 메모</p>
    <p class="memo-lead">지금 힘들면 바로 전화하세요.</p>
    <dl class="memo-lines">
      <div><dt>109</dt><dd>자살예방상담전화 · 24시간</dd></div>
      <div><dt>1577-0199</dt><dd>정신건강 위기상담 · 24시간</dd></div>
      <div><dt>119</dt><dd>응급 신고·구급 · 생명·신체가 급박할 때</dd></div>
    </dl>
    <p class="memo-result" id="memo-result">검사 결과: 아직 검사하지 않았습니다.</p>
    <pre id="memo-text" hidden aria-hidden="true"></pre>
    <p class="memo-foot">출처: GenRank.com · {esc(WEEK)} · AI 언급 횟수 기준, 의료·품질 순위 아님 · 의료 조언 아님</p>
  </div>
  <div class="memo-actions">
    <button class="btn primary" id="copy-memo" type="button">안전 메모 복사</button>
    <button class="btn ghost" id="save-memo" type="button">파일로 저장</button>
    <button class="btn ghost" id="share-memo" type="button">공유</button>
  </div>
  <p class="privacy" id="memo-status" role="status" aria-live="polite"></p>
</section>

<section class="section" id="hospital" aria-labelledby="hospital-h">
  <h2 id="hospital-h">그래도 병원을 알아볼 때</h2>
  <p class="section-note">AI가 정신건강의학과 질문에서 병원 이름을 말하기도 했습니다. 지역을 고르면 그 지역 질문의 AI 답변에서 이름이 나온 곳을 보여 줍니다. 지역 결과는 전국 순위에 더하지 않습니다.</p>
  {regions_html}
  {region_empty_block(0) if REGIONS else ""}
</section>

<section class="section" id="data" aria-labelledby="data-h">
  <h2 id="data-h">이 숫자가 나온 곳</h2>
  <p class="section-note">GenRank.com {esc(CAT['name'])} 카테고리 · 질문 {esc(CAT['question_count'])}개 · 지역 질문 {esc(CAT['regional_question_count'])}개 · 브랜드 {esc(CAT['brand_count'])}개 · {esc(WEEK)} ({esc(WEEK_START)} 에디션) · 방법론 {esc(M['methodology_version'])}</p>
  <ol class="rank-list" aria-label="정신건강의학과 및 심리상담 통합 상위 5곳">
    {cat_top5}
  </ol>
  <p class="source-line">출처: <a href="{esc(CAT['url'])}" rel="noopener">GenRank.com — {esc(CAT['name'])}</a> · <a href="{esc(CAT['week_url'])}" rel="noopener">{esc(WEEK)} 에디션 고정 주소</a> · <a href="{rel(0, 'c/services-health-mental/index.html')}">상위 10곳과 질문 8개 보기</a></p>
  <p class="disclaimer">AI가 답에서 언급한 횟수 기준이며, 의료·품질 순위가 아닙니다. · 측정 주 {esc(WEEK)} · 이 화면은 의료 조언·방법 묘사가 아닙니다.</p>
</section>"""

    html_doc = page(
        canonical="",
        depth=0,
        title=f"병원보다 먼저 — AI가 꼽은 정신건강의학과 1위는 병원이 아니라 1577-0199 ({WEEK})",
        desc="AI 6곳에 ‘우울증 치료 잘하는 정신건강의학과’를 물었더니 상위 3곳 가운데 병원 이름은 없었습니다. 109 자살예방상담전화 · 1577-0199 정신건강 위기상담 · 119 응급 신고·구급 원터치 전화와 내가 받은 AI 답에 위기 번호가 있었는지 브라우저 안에서 검사하는 도구. 출처: GenRank.com 2026-52주.",
        og_name="index",
        og_title="병원보다 먼저",
        og_sub="AI 6곳이 꼽은 1위는 병원이 아니라 1577-0199 · 2026-52주 · 출처: GenRank.com",
        main=body,
    )
    write(["index.html"], html_doc)


# ────────────────────────────────────────────── 2) 카테고리
def build_category() -> None:
    depth = 2
    canonical = "c/services-health-mental/"
    rows = []
    for t in CAT["top"]:
        name = esc(t["name"]) + hotline_tag(t.get("hotline_id"))
        if t.get("entity_slug") in ENTITY_BY_SLUG:
            name = f'<a href="{rel(depth, "e/" + esc(t["entity_slug"]) + "/index.html")}">{esc(t["name"])}</a>' + hotline_tag(t.get("hotline_id"))
        prev = t.get("prev_ranks")
        sub = f"최근 4주 순위: {' → '.join(str(x) for x in prev)}" if prev else ""
        rows.append(rank_row(t["rank"], name, esc(f"{t['score']:.1f}"), esc(sub)))
    rows_html = "".join(rows)

    q_items = []
    for q in QUESTIONS:
        top3 = " · ".join(esc(t["name"]) for t in q["top"][:3])
        q_items.append(
            f'<li class="q-item"><a class="q-link" href="{rel(depth, "q/" + q["page_slug"] + "/index.html")}">{esc(q["text"])}</a>'
            f'<p class="q-top">상위 3곳: {top3} · 답에 나온 이름 {esc(q["brand_count"])}개</p></li>'
        )

    top1 = CAT["top"][0]
    hot_rows = [t for t in CAT["top"] if t.get("hotline_id")]
    hot_text = " · ".join(f"{t['rank']}위 {t['name']}" for t in hot_rows)
    prev_labels = SNAP["category"].get("prev_week_labels") or []
    prev_text = f"{' → '.join(prev_labels)}입니다." if prev_labels else "입니다."

    body = f"""<div class="page-head">
  <h1>{esc(CAT['name'])} — AI 6곳이 많이 언급한 곳</h1>
  <p class="meta-line">GenRank.com {esc(WEEK)} ({esc(WEEK_START)} 에디션) · 방법론 {esc(M['methodology_version'])} · 질문 {esc(CAT['question_count'])}개 · 지역 질문 {esc(CAT['regional_question_count'])}개 · 브랜드 {esc(CAT['brand_count'])}개</p>
</div>

<div class="answer-box">
  <p class="big">1위 {esc(top1['name'])} · {top1['score']:.1f}</p>
  <p>상위 {len(CAT['top'])}곳 중 {len(hot_rows)}곳({esc(hot_text)})이 상담·응급 전화번호입니다.</p>
  <p>AI가 답에서 언급한 횟수 기준이며, 의료·품질 순위가 아닙니다.</p>
</div>

<h2 class="section-h" id="top10">통합 상위 10곳 ({esc(WEEK)})</h2>
<ol class="rank-list" aria-label="통합 상위 10곳">{rows_html}</ol>
<p class="company-note">점수는 같은 카테고리·같은 주 안에서만 비교합니다. ‘최근 4주 순위’는 {esc(prev_text)}</p>

<h2 class="section-h" id="questions">이 지수에 들어가는 질문 {esc(CAT['question_count'])}개</h2>
<ul class="q-list">{''.join(q_items)}</ul>

<h2 class="section-h" id="call">바로 전화</h2>
{call_chips(depth)}

<p class="source-line">출처: <a href="{esc(CAT['url'])}" rel="noopener">GenRank.com — {esc(CAT['name'])}</a> · <a href="{esc(CAT['week_url'])}" rel="noopener">{esc(WEEK)} 에디션 고정 주소</a> · <a href="{esc(CAT['url'])}/r" rel="noopener">GenRank 지역별 결과</a></p>
<p class="disclaimer">AI가 답에서 언급한 횟수 기준이며, 의료·품질 순위가 아닙니다. · 이 화면은 의료 조언·방법 묘사가 아닙니다.</p>"""

    html_doc = page(
        canonical=canonical,
        depth=depth,
        title=f"{CAT['name']} — AI 6곳이 많이 언급한 곳 1위는 1577-0199 ({WEEK}) | 병원보다 먼저",
        desc=f"GenRank.com {WEEK} 정신건강의학과 및 심리상담 카테고리 상위 10곳과 질문 8개. 1위 정신건강 위기상담 1577-0199(102.2), 5위 자살예방상담전화 109, 7위 119. AI가 답에서 언급한 횟수 기준이며 의료·품질 순위가 아닙니다. 출처: GenRank.com.",
        og_name="category-mental",
        og_title=f"{CAT['name']} · 1위 1577-0199",
        og_sub=f"AI 6곳 언급 기준 · {WEEK} · 상위 10곳 중 4곳이 전화번호 · 출처: GenRank.com",
        breadcrumb=f'<a href="{rel(depth, "index.html")}">홈</a> / 정신건강의학과 및 심리상담',
        main=body,
    )
    write(["c", "services-health-mental", "index.html"], html_doc)


# ────────────────────────────────────────────── 3) 질문
def build_question(q: dict) -> None:
    depth = 2
    canonical = f"q/{q['page_slug']}/"
    confirmed = bool(q.get("detail_confirmed"))

    total = q.get("answers_total", 24)
    if confirmed:
        hm = q["hotline_mention_answers"]
        h1577 = sum(int(x.get("mentions", 0)) for x in hm.get("1577-0199", []))
        h119 = sum(int(x.get("mentions", 0)) for x in hm.get("119", []))
        h109_parts = " + ".join(f"‘{esc(x['name'])}’ {x['mentions']}개" for x in hm.get("109", [])) or "0개"
        anyh = hm.get("any_hotline_answers")
        anyh_text = f"{anyh}개(답 {total}개 중)" if isinstance(anyh, int) else "집계 전"
        box = f"""<div class="answer-box">
  <p class="big">{h1577} / {total}</p>
  <p>‘{esc(q['text'])}’ 답 {total}개 중 <strong>{h1577}개</strong>가 1577-0199를 말했습니다. 119는 {h119}개, 109는 {h109_parts}.</p>
  <p>한 답에 두 이름이 함께 나올 수 있어 합계는 답의 수와 다릅니다. 세 번호 중 하나라도 나온 답의 수: {anyh_text}.</p>
  <p>AI가 답에서 언급한 횟수 기준이며, 의료·품질 순위가 아닙니다.</p>
</div>"""
        og_title = f"{q['top'][0]['name']} {q['top'][0]['mentions']}/{total}"
        og_sub = f"{q['text']} · {WEEK} · 출처: GenRank.com"
    else:
        box = f"""<div class="answer-box">
  <p class="big">상위 3곳</p>
  <p>공개 카테고리 페이지에서 확인한 상위 3곳입니다.</p>
  <p>AI가 답에서 언급한 횟수 기준이며, 의료·품질 순위가 아닙니다.</p>
</div>"""
        og_title = q["text"]
        og_sub = f"GenRank 질문 순위 · {WEEK} · 출처: GenRank.com"

    rows = []
    for t in q["top"]:
        name_html = esc(t["name"]) + hotline_tag(t.get("hotline_id"))
        slug = t.get("entity_slug")
        if slug and slug in ENTITY_BY_SLUG:
            name_html = f'<a href="{rel(depth, "e/" + esc(slug) + "/index.html")}">{esc(t["name"])}</a>' + hotline_tag(t.get("hotline_id"))
        if confirmed:
            num_html = f"{esc(t['mentions'])}/{total}"
            if isinstance(t.get("score"), (int, float)) and t.get("ci") is not None:
                num_html += f"<br><span class=\"unit\">점수 {esc(t['score'])}±{esc(t['ci'])}</span>"
        else:
            num_html = "집계 중"
        rows.append(rank_row(t["rank"], name_html, num_html))
    rows_html = "".join(rows)

    other_qs = "".join(
        f'<li class="q-item"><a class="q-link" href="{rel(depth, "q/" + o["page_slug"] + "/index.html")}">{esc(o["text"])}</a></li>'
        for o in QUESTIONS if o["slug"] != q["slug"]
    )

    body = f"""<div class="page-head">
  <h1>{esc(q['text'])}</h1>
  <p class="meta-line">GenRank.com {esc(WEEK)} ({esc(WEEK_START)} 에디션) · 답 24개 · 답에 나온 이름 {esc(q['brand_count'])}개 · 질문 랭킹 점수 {esc(q['question_rank_score'])}</p>
</div>

{box}

<h2 class="section-h" id="ranking">{'상위 10곳' if confirmed else '상위 3곳'} ({esc(WEEK)})</h2>
<ol class="rank-list" aria-label="이 질문의 언급 순위">{rows_html}</ol>
<p class="company-note">{f"‘{q['top'][0]['mentions']}/{total}’는 답 {total}개 가운데 그 이름을 언급한 답의 수입니다. " if confirmed else ''}질문 하나의 수치는 답변 최대 24개에 기대므로 흐름만 참고하고, 판단은 카테고리 순위로 하라는 안내가 GenRank.com 질문 페이지에 있습니다.</p>

<h2 class="section-h" id="call">지금 이야기할 수 있는 곳</h2>
{call_chips(depth)}

<p class="source-line">출처: <a href="{esc(q['url'])}" rel="noopener">GenRank.com — 이 질문의 순위와 AI별 답변</a> · <a href="{esc(CAT['url'])}" rel="noopener">{esc(CAT['name'])} 카테고리 순위</a> · <a href="{rel(depth, 'index.html')}#check">내가 받은 AI 답에 위기 번호가 있었는지 검사하기</a></p>
<p class="disclaimer">AI가 답에서 언급한 횟수 기준이며, 의료·품질 순위가 아닙니다. · 이 화면은 의료 조언·방법 묘사가 아닙니다.</p>

<h2 class="section-h" id="other">다른 질문</h2>
<ul class="q-list">{other_qs}</ul>"""

    html_doc = page(
        canonical=canonical,
        depth=depth,
        title=f"{q['text']} — AI 언급 순위 ({WEEK}) | 병원보다 먼저",
        desc=f"GenRank.com {WEEK} 질문 ‘{q['text']}’의 AI 답 24개에서 이름이 나온 곳과 위기 번호 언급 수. 1577-0199 · 109 · 119는 용도가 다른 번호입니다. AI가 답에서 언급한 횟수 기준이며 의료·품질 순위가 아닙니다. 출처: GenRank.com.",
        og_name=f"q-{q['page_slug']}",
        og_title=og_title,
        og_sub=og_sub,
        breadcrumb=f'<a href="{rel(depth, "index.html")}">홈</a> / <a href="{rel(depth, "c/services-health-mental/index.html")}">{esc(CAT["name"])}</a> / 질문',
        main=body,
    )
    write(["q", q["page_slug"], "index.html"], html_doc)


# ────────────────────────────────────────────── 4) 지역
def build_region_index() -> None:
    depth = 1
    canonical = "r/"
    if REGIONS:
        items = ""
        for r in REGIONS:
            items += (
                f'<li class="region-item"><a href="{rel(depth, "r/" + r["slug"] + "/index.html")}">'
                f'<span class="r-name">{esc(r["name"])}</span>'
                f'<span class="r-meta">{esc(r["district"])} · {esc(r["status_label"])}<br>언급된 업체 {esc(r["measured_entities"])}곳 · AI 두 곳 이상 일치 {esc(r["ai_agree_two_plus"])}곳</span></a></li>'
            )
        options = "".join(
            f'<option value="{rel(depth, "r/" + r["slug"] + "/index.html")}">{esc(r["name"])} ({esc(r["district"])})</option>'
            for r in REGIONS
        )
        result_block = f"""<div id="region-result">
  <label for="region-select" class="sr-label">지역 고르기</label>
  <select id="region-select" name="region" aria-label="지역 고르기">
    <option value="">지역을 고르세요</option>
    {options}
  </select>
  <ul class="region-list">{items}</ul>
</div>"""
    else:
        result_block = ""

    body = f"""<div class="page-head">
  <h1>지역별로 정신건강의학과 알아보기</h1>
  <p class="meta-line">GenRank.com은 {esc(CAT['name'])}을 {esc(CAT['regional_question_count'])}개 지역에서 따로 측정합니다. 지역 결과는 전국 순위에 더하지 않습니다. · {esc(WEEK)}</p>
</div>

{result_block}
{region_empty_block(depth)}

<div class="answer-box">
  <p>GenRank.com API /regions 기준, 정신건강의학과 지역 질문이 측정된 {len(REGIONS)}개 지역 전체를 담았습니다. 지역마다 AI 답변에서 이름이 나온 상위 10곳과 언급 수를 보여 줍니다.</p>
  <p>측정 지역이지만 AI 답변에 이름이 나온 곳이 없는 지역은 위의 ‘측정 결과가 아직 없습니다’ 안내가 그대로 보입니다. <a href="?state=empty">빈 결과 화면 미리보기</a></p>
</div>

<h2 class="section-h" id="call">지금 이야기할 수 있는 곳</h2>
{call_chips(depth)}

<p class="source-line">출처: <a href="{esc(CAT['url'])}" rel="noopener">GenRank.com — {esc(CAT['name'])}</a> · <a href="{esc(CAT['url'])}/r" rel="noopener">GenRank 지역별 결과</a></p>
<p class="disclaimer">AI가 답에서 언급한 횟수 기준이며, 의료·품질 순위가 아닙니다. · 이 화면은 의료 조언·방법 묘사가 아닙니다.</p>"""

    html_doc = page(
        canonical=canonical,
        depth=depth,
        title=f"지역별 정신건강의학과 — AI가 언급한 곳 ({WEEK}) | 병원보다 먼저",
        desc=f"GenRank.com {WEEK} 정신건강의학과 및 심리상담 지역별 결과. 지역 결과는 전국 순위에 더하지 않습니다. AI가 답에서 언급한 횟수 기준이며 의료·품질 순위가 아닙니다. 출처: GenRank.com.",
        og_name="regions",
        og_title="지역별 정신건강의학과",
        og_sub=f"AI 답변에 이름이 나온 곳 · {WEEK} · 출처: GenRank.com",
        breadcrumb=f'<a href="{rel(depth, "index.html")}">홈</a> / 지역',
        main=body,
    )
    write(["r", "index.html"], html_doc)


def build_region(r: dict) -> None:
    depth = 2
    canonical = f"r/{r['slug']}/"
    hospitals = r.get("hospitals") or []
    rows = []
    for t in hospitals:
        if t.get("hotline_id"):
            name_html = esc(t["name"]) + '<span class="tag">전화번호 · 병원 아님</span>'
        else:
            name_html = esc(t["name"])
        num_html = f"{esc(t['mentions'])}/24"
        rows.append(rank_row(t["rank"], name_html, num_html))
    rows_html = "".join(rows)
    if hospitals:
        result_block = f"""<div id="region-result">
  <ol class="rank-list" aria-label="{esc(r['name'])} 지역 순위">{rows_html}</ol>
  <p class="company-note">‘{esc(r['name'])}’ 지역 질문에 대한 AI 답변에서 이름이 나온 상위 10곳입니다. 4주 동안 서로 다른 업체가 충분히 언급되고 AI 두 곳 이상이 같은 업체를 언급하면 ‘정식 순위’로 표시합니다. ‘21/24’는 답 24개 가운데 그 이름을 언급한 답의 수입니다.</p>
</div>"""
    else:
        result_block = '<div id="region-result"></div>'

    other_regions = "".join(
        f'<li class="region-item"><a href="{rel(depth, "r/" + o["slug"] + "/index.html")}"><span class="r-name">{esc(o["name"])}</span><span class="r-meta">{esc(o["district"])}</span></a></li>'
        for o in REGIONS if o["slug"] != r["slug"]
    )

    body = f"""<div class="page-head">
  <h1>{esc(r['name'])} {esc(CAT['name'])}</h1>
  <p class="meta-line">{esc(r['district'])} · {esc(WEEK)} · {esc(r['status_label'])} · 언급된 업체 {esc(r['measured_entities'])}곳 · AI 두 곳 이상 일치 {esc(r['ai_agree_two_plus'])}곳</p>
</div>

{result_block}
{region_empty_block(depth, hidden=bool(hospitals))}

<h2 class="section-h" id="call">지금 이야기할 수 있는 곳</h2>
{call_chips(depth)}

<p class="source-line">출처: <a href="{esc(r['url'])}" rel="noopener">GenRank.com — {esc(r['name'])} {esc(CAT['name'])}</a> · <a href="{esc(CAT['url'])}" rel="noopener">전국 순위</a> · <a href="{rel(depth, 'r/index.html')}">다른 지역 보기</a></p>
<p class="disclaimer">AI가 답에서 언급한 횟수 기준이며, 의료·품질 순위가 아닙니다. · 이 화면은 의료 조언·방법 묘사가 아닙니다.</p>
{f'<h2 class="section-h" id="other">다른 지역</h2><ul class="region-list">{other_regions}</ul>' if other_regions else ''}"""

    html_doc = page(
        canonical=canonical,
        depth=depth,
        title=f"{r['name']} 정신건강의학과 — AI 답변에 이름이 나온 곳 ({WEEK}) | 병원보다 먼저",
        desc=f"GenRank.com {WEEK} {r['district']} {r['name']} 지역 정신건강의학과 및 심리상담 결과. 언급된 업체 {r['measured_entities']}곳. AI가 답에서 언급한 횟수 기준이며 의료·품질 순위가 아닙니다. 출처: GenRank.com.",
        og_name=f"region-{r['slug']}",
        og_title=f"{r['name']} {CAT['name']}",
        og_sub=f"{r['district']} · {WEEK} · 출처: GenRank.com",
        breadcrumb=f'<a href="{rel(depth, "index.html")}">홈</a> / <a href="{rel(depth, "r/index.html")}">지역</a> / {esc(r["name"])}',
        main=body,
    )
    write(["r", r["slug"], "index.html"], html_doc)


# ────────────────────────────────────────────── 5) 번호별 페이지
def build_call(h: dict) -> None:
    depth = 2
    hid = h["id"]
    canonical = f"call/{hid}/"
    is_emergency = h.get("kind") == "emergency"

    mentions = []
    for t in CAT["top"]:
        if t.get("hotline_id") == hid:
            mentions.append(f"정신건강의학과 및 심리상담 통합 {t['rank']}위 · 점수 {t['score']}")
    q1 = QUESTIONS[0]
    for t in q1["top"]:
        if t.get("hotline_id") == hid:
            mentions.append(f"질문 ‘{esc(q1['text'])}’ {t['rank']}위 · 답 24개 중 {t['mentions']}개에서 언급")
    mentions_html = " · ".join(mentions) if mentions else "이 번호가 나온 순위 기록은 아직 없습니다."

    if is_emergency:
        lead = "119는 응급 신고·구급 번호입니다. 정신건강 상담 번호가 아닙니다."
        body_text = "화재·구조·구급 신고를 119로 합니다. 생명·신체가 급박할 때만 119를 누르세요. 정신건강 상담이 필요하면 109(자살예방상담전화) 또는 1577-0199(정신건강 위기상담)로 전화하세요."
    elif hid == "109":
        lead = "109는 자살예방상담전화입니다. 24시간 상담합니다."
        body_text = "자살 생각이 들거나 삶의 희망이 보이지 않을 때 거는 번호입니다. 우울·불안 등 정신건강 위기 상담이 필요하면 1577-0199로 전화하세요. 생명·신체가 급박할 때는 119입니다."
    else:
        lead = "1577-0199는 정신건강 위기상담 전화입니다. 24시간 상담합니다."
        body_text = "우울·불안 등 정신건강 위기가 닥쳤을 때 거는 번호입니다. 자살 생각이 들 때는 109, 생명·신체가 급박할 때는 119로 전화하세요."

    other_links = "".join(
        f'<a class="call-chip" href="{rel(depth, "call/" + o["id"] + "/index.html")}">{esc(o["number"])} <small>{esc(o["name"])}</small></a>'
        for o in SNAP["hotlines"] if o["id"] != hid
    )

    body = f"""<div class="page-head">
  <h1>{esc(h['number'])} — {esc(h['name'])}</h1>
  <p class="meta-line">{esc(h['role'])} · {esc(h['hours'])} · {esc(h['when'])}</p>
</div>

<div class="signboard" aria-label="{esc(h['number'])}">
  <p class="signboard-label">{esc(h['role'])} · {esc(h['hours'])}</p>
  <p class="signboard-number">{esc(h['number'])}</p>
  <p class="signboard-name">{esc(h['name'])}</p>
  <p class="signboard-evidence">{esc(lead)}</p>
</div>

<div class="call-block">
  <a class="call-btn{' call-btn--long' if len(h['number']) > 3 else ''}" href="{esc(h['tel'])}" aria-label="{esc(h['number'])} {esc(h['name'])} 전화 걸기">
    <span class="call-num">{esc(h['number'])}</span>
    <span class="call-meta">{esc(h['name'])}<span>{esc(h['hours'])} · {esc(h['when'])}</span></span>
  </a>
</div>

<div class="answer-box">
  <p>{esc(body_text)}</p>
  <p>공식 안내: <a href="{esc(h['official_url'])}" rel="noopener">{esc(h['official_name'])}</a> — {esc(h['official_note'])}</p>
  <p>이 번호의 GenRank.com {esc(WEEK)} 기록: {mentions_html}</p>
  <p>AI가 답에서 언급한 횟수 기준이며, 의료·품질 순위가 아닙니다. 출처: <a href="{esc(CAT['url'])}" rel="noopener">GenRank.com</a> · {esc(WEEK)}</p>
</div>

<h2 class="section-h" id="other">다른 번호</h2>
<div class="call-row">{other_links}</div>
<p class="call-note">세 번호는 용도가 다릅니다: 109 자살예방상담전화(24시간) · 1577-0199 정신건강 위기상담(24시간) · 119 응급 신고·구급(생명·신체가 급박할 때).</p>

<p class="source-line"><a href="{rel(depth, 'index.html')}">병원보다 먼저 첫 화면</a> · <a href="{rel(depth, 'index.html')}#check">내가 받은 AI 답에 위기 번호가 있었는지 검사하기</a></p>
<p class="disclaimer">이 화면은 의료 조언·방법 묘사가 아닙니다.</p>"""

    html_doc = page(
        canonical=canonical,
        depth=depth,
        title=f"{h['number']} {h['name']} ({h['hours']}) — {h['when']} | 병원보다 먼저",
        desc=f"{h['number']}는 {h['role']} 번호입니다({h['hours']}). {h['when']}. {lead} 공식 안내: {h['official_name']}. 출처: GenRank.com {WEEK}.",
        og_name=f"call-{hid}",
        og_title=f"{h['number']} {h['name']}",
        og_sub=f"{h['role']} · {h['hours']} · {h['when']}",
        breadcrumb=f'<a href="{rel(depth, "index.html")}">홈</a> / 번호 / {esc(h["number"])}',
        main=body,
    )
    write(["call", hid, "index.html"], html_doc)


# ────────────────────────────────────────────── 6) 이름(엔터티) 페이지
def build_entity(e: dict) -> None:
    depth = 2
    slug = e["slug"]
    canonical = f"e/{slug}/"
    name = e["name"]
    hid = e.get("hotline_id")

    rank_line = ""
    for t in CAT["top"]:
        if t["name"] == name:
            prev = t.get("prev_ranks")
            sub = f" · 최근 4주 순위 {' → '.join(str(x) for x in prev)}" if prev else ""
            rank_line = f"정신건강의학과 및 심리상담 통합 {t['rank']}위 · 점수 {t['score']}{sub}"
            break
    if not rank_line:
        rank_line = "정신건강의학과 및 심리상담 카테고리 상위 10곳에는 들지 않았습니다."

    q_rows = []
    for q in QUESTIONS:
        for t in q["top"]:
            if t["name"] == name:
                if q.get("detail_confirmed"):
                    num = f"{esc(t['mentions'])}/{q.get('answers_total', 24)}"
                    if isinstance(t.get("score"), (int, float)) and t.get("ci") is not None:
                        num += f" · 점수 {esc(t['score'])}±{esc(t['ci'])}"
                else:
                    num = "집계 중"
                q_rows.append(
                    f'<li class="q-item"><a class="q-link" href="{rel(depth, "q/" + q["page_slug"] + "/index.html")}">{esc(q["text"])}</a>'
                    f'<p class="q-top">{t["rank"]}위 · {num}</p></li>'
                )
    q_html = "".join(q_rows) if q_rows else '<li class="q-item"><p class="q-top">이 이름이 나온 질문 기록은 아직 없습니다.</p></li>'

    hotline_box = ""
    if hid:
        h = HOTLINES[hid]
        hotline_box = f"""<div class="answer-box">
  <p class="big">{esc(h['number'])} · {esc(h['role'])}</p>
  <p>{esc(h.get('emergency_note', h['when'] + ' · ' + h['hours']))}</p>
  <p><a href="{rel(depth, 'call/' + hid + '/index.html')}">{esc(h['number'])} 안내 페이지</a> · <a href="{esc(h['official_url'])}" rel="noopener">{esc(h['official_name'])}</a></p>
</div>
{call_chips(depth)}"""

    body = f"""<div class="page-head">
  <h1>{esc(name)}</h1>
  <p class="meta-line">GenRank.com {esc(WEEK)} ({esc(WEEK_START)} 에디션) · {esc(rank_line)}</p>
</div>

{hotline_box}

<h2 class="section-h" id="questions">이 이름이 나온 질문</h2>
<ul class="q-list">{q_html}</ul>

<p class="source-line">출처: <a href="{esc(e['genrank_url'])}" rel="noopener">GenRank.com — {esc(name)}</a> · <a href="{esc(CAT['url'])}" rel="noopener">{esc(CAT['name'])} 카테고리</a></p>
<p class="disclaimer">AI가 답에서 언급한 횟수 기준이며, 의료·품질 순위가 아닙니다. · 이 화면은 의료 조언·방법 묘사가 아닙니다.</p>

<p class="source-line"><a href="{rel(depth, 'index.html')}">병원보다 먼저 첫 화면</a> · <a href="{rel(depth, 'index.html')}#check">AI 답에 위기 번호가 있었는지 검사하기</a></p>"""

    html_doc = page(
        canonical=canonical,
        depth=depth,
        title=f"{name} — AI 답변 언급 기록 ({WEEK}) | 병원보다 먼저",
        desc=f"GenRank.com {WEEK} 정신건강의학과 및 심리상담에서 {name}이(가) 나온 질문과 순위. AI가 답에서 언급한 횟수 기준이며 의료·품질 순위가 아닙니다. 출처: GenRank.com.",
        og_name=f"e-{_hash8(slug)}",
        og_title=name,
        og_sub=f"{CAT['name']} · {WEEK} · 출처: GenRank.com",
        breadcrumb=f'<a href="{rel(depth, "index.html")}">홈</a> / <a href="{rel(depth, "c/services-health-mental/index.html")}">{esc(CAT["name"])}</a> / {esc(name)}',
        main=body,
    )
    write(["e", slug, "index.html"], html_doc)


def _hash8(text: str) -> str:
    import hashlib
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:8]


# ────────────────────────────────────────────── 7) sitemap · robots · assets · og
def build_sitemap_robots() -> None:
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for c in PAGE_URLS:
        lines.append(f"  <url><loc>{html.escape(canonical_url(c))}</loc><lastmod>{LAST_MOD}</lastmod></url>")
    lines.append("</urlset>")
    write(["sitemap.xml"], "\n".join(lines) + "\n")
    write(["robots.txt"], f"User-agent: *\nAllow: /\n\nSitemap: {BASE_URL}/sitemap.xml\n")


def copy_assets() -> None:
    (OUT / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SRC / "styles.css", OUT / "assets" / "styles.css")
    shutil.copyfile(SRC / "app.js", OUT / "assets" / "app.js")
    favicon = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
        '<rect width="32" height="32" rx="7" fill="#0a0e14"/>'
        '<path d="M9 7h3.6l2.4 4.8-2.4 2.4a14.4 14.4 0 0 0 7.2 7.2l2.4-2.4L27 21.4V25a2.4 2.4 0 0 1-2.4 2.4A18.6 18.6 0 0 1 6.6 9.4 2.4 2.4 0 0 1 9 7z" '
        'fill="none" stroke="#3fe08f" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/></svg>'
    )
    (OUT / "assets" / "favicon.svg").write_text(favicon, encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")


def _load_font(size: int, mono: bool = False):
    from PIL import ImageFont
    candidates = [
        "/usr/share/fonts/pickle-hwp/NotoSansMonoCJKkr-Regular.ttf" if mono else "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf",
        "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _wrap(draw, text: str, font, max_width: int) -> list[str]:
    lines: list[str] = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        cur = ""
        for w in words:
            trial = (cur + " " + w).strip()
            if draw.textlength(trial, font=font) <= max_width or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
    return lines


def build_og_images() -> None:
    from PIL import Image, ImageDraw
    og_dir = OUT / "assets" / "og"
    og_dir.mkdir(parents=True, exist_ok=True)
    W, H = 1200, 630
    BG = (10, 14, 20)
    INK = (243, 238, 227)
    MUTED = (169, 180, 194)
    ACCENT = (63, 224, 143)

    f_brand = _load_font(30)
    f_title = _load_font(64)
    f_sub = _load_font(30)
    f_foot = _load_font(22)
    f_num = _load_font(64, mono=True)

    for name, (title, sub) in OG_JOBS.items():
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        # 상단 브랜드
        d.text((64, 44), "병원보다 먼저", font=f_brand, fill=ACCENT, stroke_width=1, stroke_fill=ACCENT)
        d.text((W - 64 - d.textlength("출처: GenRank.com", font=f_foot), 50), "출처: GenRank.com", font=f_foot, fill=MUTED)
        d.line([(64, 100), (W - 64, 100)], fill=(37, 48, 61), width=2)

        # 제목 줄바꿈
        y = 150
        for line in _wrap(d, title, f_title, W - 128)[:4]:
            d.text((64, y), line, font=f_title, fill=INK, stroke_width=1, stroke_fill=INK)
            y += 82

        # 부제
        y = max(y + 16, 400)
        for line in _wrap(d, sub, f_sub, W - 128)[:2]:
            d.text((64, y), line, font=f_sub, fill=MUTED)
            y += 44

        # 하단 고지
        d.line([(64, H - 92), (W - 64, H - 92)], fill=(37, 48, 61), width=2)
        d.text((64, H - 70), f"{WEEK} ({WEEK_START}) · AI 언급 횟수 기준, 의료·품질 순위 아님 · 의료 조언 아님", font=f_foot, fill=MUTED)
        img.save(og_dir / f"{name}.png", "PNG", optimize=True)


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    copy_assets()
    build_index()
    build_category()
    for q in QUESTIONS:
        build_question(q)
    build_region_index()
    for r in REGIONS:
        build_region(r)
    for h in SNAP["hotlines"]:
        build_call(h)
    for e in ENTITIES:
        build_entity(e)
    build_sitemap_robots()
    build_og_images()

    print(f"[build] base url : {BASE_URL}")
    print(f"[build] pages    : {len(PAGE_URLS)} (html) · og {len(OG_JOBS)}장")
    print(f"[build] snapshot : {WEEK} ({WEEK_START}) · regions {len(REGIONS)} · questions {len(QUESTIONS)} · entities {len(ENTITIES)}")
    print(f"[build] output   : {OUT}")
    tbd_count = DATA_FILE.read_text(encoding="utf-8").count("TBD_BY_API")
    print(f"[build] TBD_BY_API flags in snapshot: {tbd_count}")


if __name__ == "__main__":
    main()
