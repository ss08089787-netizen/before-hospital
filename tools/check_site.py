#!/usr/bin/env python3
"""병원보다 먼저 — 로컬 정적 검증 (브라우저 없이).

검사 항목
 1. API 키 흔적(grk_) 0 — public/ · data/ · src/ · build.py
 2. 모든 HTML: <title> · meta description · og:image(+파일 존재) · canonical · viewport · CSS/JS 링크 · CSP
 3. 내부 링크 전부 파일 존재 · 깨진 링크 0
 4. 인라인 style 속성 0 (CSP style-src 'self')
 5. noindex 없음 · robots.txt Disallow 없음 · sitemap.xml 에 모든 페이지
 6. 첫 화면 요소: tel: 3개(109 · 1577-0199 · 119) · 붙여넣기 검사기 · 안전 메모 복사/저장/공유 · 빈 결과 UI · TBD_BY_API 플래그
 7. 고지 문구: 출처: GenRank.com · 2026-52주 · AI 언급 횟수 기준 의료·품질 순위 아님 · 의료 조언·방법 묘사 아님
 8. app.js: 네트워크 호출(fetch/XHR/WebSocket/sendBeacon) 0
 9. 색 대비 계산 (본문 ≥12:1, 보조 ≥7:1) · CSS 실측(본문 ≥16px, 전화 버튼 ≥64px, 숫자 72px) · 금지 디자인(그라데이션·이모지) 0
10. 검사기 규칙(파이썬 옮김) 테스트: 109 / 1577-0199(공백·하이픈) / 119 검출, 119000·1,099·20119 오탐 0

실행: python3 tools/check_site.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "public"
FAILS: list[str] = []
WARNS: list[str] = []


def fail(msg: str) -> None:
    FAILS.append(msg)


def warn(msg: str) -> None:
    WARNS.append(msg)


def check(cond: bool, msg: str) -> None:
    if not cond:
        fail(msg)


html_files = sorted(PUB.rglob("*.html"))
print(f"[1] HTML pages: {len(html_files)}")

# 1. key leak
for path in list(PUB.rglob("*")) + [ROOT / "data" / "snapshot.json", ROOT / "src" / "app.js", ROOT / "src" / "styles.css", ROOT / "build.py"]:
    if path.is_file() and path.suffix in {".html", ".js", ".css", ".json", ".py", ".txt", ".xml", ".svg"}:
        txt = path.read_text(encoding="utf-8", errors="ignore")
        if "grk_" in txt:
            fail(f"API key trace 'grk_' in {path.relative_to(ROOT)}")
        if re.search(r"Bearer\s+[A-Za-z0-9_\-]{12,}", txt):
            fail(f"Bearer token-like string in {path.relative_to(ROOT)}")
print("[2] key trace check done")

# 2/3/4 per HTML
internal_links = 0
for f in html_files:
    t = f.read_text(encoding="utf-8")
    relname = f.relative_to(PUB)
    check(bool(re.search(r"<title>[^<]+</title>", t)), f"{relname}: missing <title>")
    check('name="description" content="' in t, f"{relname}: missing meta description")
    check('property="og:image" content="' in t, f"{relname}: missing og:image")
    check('property="og:title" content="' in t, f"{relname}: missing og:title")
    check('rel="canonical"' in t, f"{relname}: missing canonical")
    check('name="viewport"' in t, f"{relname}: missing viewport")
    check('rel="stylesheet"' in t, f"{relname}: missing stylesheet link")
    check('src="' in t and "app.js" in t, f"{relname}: missing app.js")
    check("Content-Security-Policy" in t, f"{relname}: missing CSP meta")
    if 'name="robots" content="noindex' in t:
        fail(f"{relname}: noindex present")
    if re.search(r'\sstyle="', t):
        fail(f"{relname}: inline style attribute present (blocked by CSP style-src 'self')")

    # internal links / assets
    for m in re.finditer(r'(?:href|src)="([^"]+)"', t):
        href = m.group(1)
        if href.startswith(("http://", "https://", "tel:", "mailto:", "#")):
            continue
        if href.startswith("?"):
            continue
        target = href.split("#")[0].split("?")[0]
        if not target:
            continue
        resolved = (f.parent / unquote(target)).resolve()
        internal_links += 1
        if not resolved.exists():
            fail(f"{relname}: broken internal link -> {href}")
    # og:image file exists
    img = re.search(r'property="og:image" content="([^"]+)"', t).group(1)
    img_path = PUB / "assets" / "og" / img.rsplit("/", 1)[-1]
    if not img_path.exists():
        fail(f"{relname}: og:image file missing -> {img_path.name}")
print(f"[3] internal links checked: {internal_links}")

# 5. robots, sitemap
robots = (PUB / "robots.txt").read_text(encoding="utf-8")
check("Disallow" not in robots, "robots.txt has Disallow")
check("Allow: /" in robots and "Sitemap:" in robots, "robots.txt allow/sitemap missing")
sitemap = (PUB / "sitemap.xml").read_text(encoding="utf-8")
locs = re.findall(r"<loc>([^<]+)</loc>", sitemap)
check(len(locs) == len(html_files), f"sitemap loc count {len(locs)} != html pages {len(html_files)}")
print(f"[4] robots.txt / sitemap.xml: {len(locs)} urls")

# 6/7. first screen + required notices
idx = (PUB / "index.html").read_text(encoding="utf-8")
for tel in ["tel:109", "tel:1577-0199", "tel:119"]:
    check(f'href="{tel}"' in idx, f"index: missing {tel} link")
for snippet in [
    "내가 받은 AI 답엔 위기 번호가 있었나?",
    "붙여넣은 글은 서버로 보내지 않습니다",
    "안전 메모 복사", "파일로 저장", "공유",
    "그래도 병원을 알아볼 때",
    'id="region-empty"',
    "출처: GenRank.com",
    "2026-52주",
    "AI가 답에서 언급한 횟수 기준이며, 의료·품질 순위가 아닙니다",
    "의료 조언·방법 묘사가 아닙니다",
    "119는 응급 신고·구급 번호입니다. 정신건강 상담 번호가 아닙니다",
    "자살예방상담전화", "정신건강 위기상담", "응급 신고·구급",
    "1577-0199", "109", "119",
]:
    check(snippet in idx, f"index: missing required text -> {snippet}")

# every page has source + week + disclaimer
for f in html_files:
    t = f.read_text(encoding="utf-8")
    relname = f.relative_to(PUB)
    for snippet in ["출처:", "GenRank.com", "2026-52주", "AI가 답에서 언급한 횟수 기준이며, 의료·품질 순위가 아닙니다"]:
        check(snippet in t, f"{relname}: missing notice -> {snippet}")
print("[5] first-screen elements and notices checked")

# 5b. API 스냅샷 연결 확인 — TBD_BY_API 잔존 0 · snapshot_kind api_v2_snapshot
snap = json.loads((ROOT / "data" / "snapshot.json").read_text(encoding="utf-8"))
check(snap.get("snapshot_kind") == "api_v2_snapshot", "snapshot_kind is not api_v2_snapshot")
check(not snap.get("pending_api"), "pending_api is not empty")
check(len(snap.get("regions", [])) == snap.get("region_summary", {}).get("measured_total"),
      "regions count != region_summary.measured_total")
for f in html_files + [ROOT / "data" / "snapshot.json"]:
    if "TBD_BY_API" in f.read_text(encoding="utf-8"):
        fail(f"TBD_BY_API left in {f.relative_to(ROOT)}")
print(f"[5b] API snapshot check done: questions {len(snap.get('questions', []))} · regions {len(snap.get('regions', []))} · TBD 0")

# 8. app.js no network
js = (PUB / "assets" / "app.js").read_text(encoding="utf-8")
for bad in ["fetch(", "XMLHttpRequest", "WebSocket", "sendBeacon", "EventSource", "navigator.sendBeacon"]:
    check(bad not in js, f"app.js contains network API: {bad}")
check("navigator.clipboard" in js and "URL.createObjectURL" in js and "navigator.share" in js, "app.js missing copy/save/share logic")
print("[6] app.js network-free check done")

# 9. contrast + CSS measures + forbidden design
css = (PUB / "assets" / "styles.css").read_text(encoding="utf-8")


def hex_to_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def luminance(rgb):
    def f(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (f(x) for x in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    la, lb = luminance(hex_to_rgb(a)), luminance(hex_to_rgb(b))
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


pairs = [
    ("본문 잉크 / 밤 배경", "#f3eee3", "#0a0e14", 12.0),
    ("보조 문구 / 밤 배경", "#a9b4c2", "#0a0e14", 7.0),
    ("초록 버튼 글자 / 초록 버튼", "#04150c", "#3fe08f", 7.0),
    ("진료카드 글자 / 종이", "#12161c", "#f3eee3", 12.0),
    ("진료카드 보조 / 종이", "#414a57", "#f3eee3", 7.0),
    ("초록 글자(태그) / 밤 배경", "#3fe08f", "#0a0e14", 7.0),
]
print("[7] contrast ratios")
for label, fg, bg, need in pairs:
    ratio = contrast(fg, bg)
    print(f"    {label}: {ratio:.2f}:1 (need ≥{need}:1)")
    check(ratio >= need, f"contrast too low: {label} = {ratio:.2f}")
check("font-size: 72px" in css, "CSS: 72px number rule missing")
check("min-height: 96px" in css, "CSS: large call button height missing (>=64px)")
check("font-size: 17px" in css, "CSS: body font size rule missing")
for bad in ["linear-gradient", "radial-gradient", "conic-gradient", "backdrop-filter"]:
    check(bad not in css, f"CSS: forbidden design token -> {bad}")
emoji = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
emoji_hits = [str(f.relative_to(PUB)) for f in html_files if emoji.search(f.read_text(encoding="utf-8"))]
if emoji_hits:
    fail(f"emoji found in: {emoji_hits[:5]}")
check("clamp(48px, 17vw, 72px)" in css and "clamp(40px, 15vw, 72px)" in css, "CSS: number clamp rules missing")
print("[8] CSS measures / forbidden design check done")

# 10. paste-checker rules (python port of app.js scan)
NUM_RULES = {"109": "109", "1577-0199": "15770199", "119": "119"}


def scan(text: str) -> dict:
    out = {k: 0 for k in NUM_RULES}
    for m in re.finditer(r"\d[\d,\-]*\d|\d", text):
        norm = re.sub(r"[,\-\s]", "", m.group(0))
        for k, v in NUM_RULES.items():
            if norm == v:
                out[k] += 1
    return out


cases = [
    ("자살예방상담전화 109와 정신건강 위기상담 1577-0199로 연락하세요.", {"109": 1, "1577-0199": 1, "119": 0}),
    ("야간에는 119에 연락하거나 15770199 로 상담하세요.", {"109": 0, "1577-0199": 1, "119": 1}),
    ("가격은 119,000원이고 코드는 20119, 번호는 1,099입니다.", {"109": 0, "1577-0199": 0, "119": 0}),
    ("119.", {"109": 0, "1577-0199": 0, "119": 1}),
    ("", {"109": 0, "1577-0199": 0, "119": 0}),
]
for text, expect in cases:
    got = scan(text)
    check(got == expect, f"scan mismatch for {text!r}: got {got}, expect {expect}")
print("[9] paste-checker scan tests passed:", len(cases))

# summary
if WARNS:
    print("\nWARN:")
    for w in WARNS:
        print("  -", w)
if FAILS:
    print(f"\nFAIL ({len(FAILS)}):")
    for x in FAILS:
        print("  -", x)
    sys.exit(1)
print("\nALL CHECKS PASSED — 실패 0건")
