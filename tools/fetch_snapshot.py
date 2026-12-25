#!/usr/bin/env python3
"""GenRank API v2 → data/snapshot.json (빌드 타임 스냅샷 갱신기).

키는 환경변수 GENRANK_API_KEY 로만 읽는다. 키를 파일·로그·HTML에 쓰지 않는다.
바로 교체하지 않으려면 --dry-run 으로 무엇이 바뀔지만 확인한다.

사용 (키는 vault named secret GENRANK_API_KEY 에서 env 로 주입):
  GENRANK_API_KEY="$GENRANK_API_KEY" python3 tools/fetch_snapshot.py
  GENRANK_API_KEY="$GENRANK_API_KEY" python3 tools/fetch_snapshot.py --dry-run
  GENRANK_API_KEY="$GENRANK_API_KEY" python3 tools/fetch_snapshot.py --use-cache   # 받아 둔 응답 재사용
  GENRANK_API_KEY="$GENRANK_API_KEY" python3 tools/fetch_snapshot.py --cache-only  # 캐시만으로 조립(네트워크 0)
  python3 tools/fetch_snapshot.py                                                  # 키 없으면 안내만

읽는 API 경로 (전부 GET · https://www.genrank.com/api/v2 · language=ko):
  /runs?weeks=4
  /models
  /categories/services-health-mental
  /categories/services-health-mental/rankings?limit=10
  /categories/services-health-mental/history?weeks=4&top=10
  /categories/services-health-mental/questions?limit=50
  /questions/{slug}/results            (latest + 4주 창의 지난 주들 week=)
  /questions/{slug}/history?weeks=1    (질문 상위 10곳 공식 순서)
  /regions
  /questions/services-health-mental--{region}/results?region_id={region}
  /questions/services-health-mental--{region}/history?region_id={region}&weeks=1

집계 규칙 (API 가 주는 수만 쓴다 — 지어낸 점수·오차범위 없음):
  - 질문/지역의 '답 24개' = 현재 패널 6개 표면 × 4주(cells_4w 창). cells_4w.cells 합계에서
    현재 패널에 있는 model_id 행만 더해 분석(mention) 수를 센다. (패널에서 빠진 표면의 옛 행 제외)
  - '세 번호 중 하나라도 나온 답' = 4주 창 각 주의 /results responses 원문을 같은 숫자 규칙으로 스캔.
  - 질문 상위 10곳 순서 = /questions/{slug}/history entities 순서(GenRank 공개 순서).
  - 지역 상위 10곳 순서 = 지역 질문 history entities 순서.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SNAP_PATH = ROOT / "data" / "snapshot.json"
BASE = "https://www.genrank.com/api/v2"
CATEGORY_KEY = "services-health-mental"
CACHE_DIR = Path(os.environ.get("GENRANK_API_CACHE") or (ROOT.parent / "_research" / "_api_raw"))
KEY = os.environ.get("GENRANK_API_KEY", "").strip()
_last = [0.0]
MIN_GAP = 2.1  # 기본 한도(분당 10회)에도 안전하게
USE_CACHE = os.environ.get("GENRANK_USE_CACHE", "") == "1"
CACHE_ONLY = os.environ.get("GENRANK_CACHE_ONLY", "") == "1"
STATS = {"cache_hits": 0, "fetched": 0}

NUM_RULES = {"109": "109", "1577-0199": "15770199", "119": "119"}
HOTLINE_KEYS = ("1577-0199", "119", "109")


def _clean(params: dict) -> dict:
    return {k: v for k, v in params.items() if v is not None}


def cache_path(path: str, params: dict) -> Path:
    params = _clean(params)
    q = urllib.parse.urlencode(sorted(params.items()))
    key = f"{path}?{q}"
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", path.strip("/"))[:70]
    return CACHE_DIR / f"{stem}__{hashlib.sha1(key.encode()).hexdigest()[:12]}.json"


def api_get(path: str, **params):
    """GET /api/v2{path}. --use-cache 면 받아 둔 응답을 먼저 쓰고, 받은 응답은 캐시에 남긴다."""
    params = _clean(params)
    cf = cache_path(path, params)
    if USE_CACHE and cf.exists():
        STATS["cache_hits"] += 1
        return json.loads(cf.read_text(encoding="utf-8"))
    if CACHE_ONLY:
        sys.exit(f"캐시에 없습니다: {path} {params} ({cf.name})")
    if not KEY:
        sys.exit("GENRANK_API_KEY 환경변수가 없습니다. 키는 env 로만 넘겨 주세요.")
    url = f"{BASE}{path}" + ("?" + urllib.parse.urlencode(params) if params else "")
    gap = time.time() - _last[0]
    if gap < MIN_GAP:
        time.sleep(MIN_GAP - gap)
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {KEY}", "Accept": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                _last[0] = time.time()
                data = json.loads(resp.read().decode("utf-8"))
                STATS["fetched"] += 1
                if USE_CACHE:
                    CACHE_DIR.mkdir(parents=True, exist_ok=True)
                    cf.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                return data
        except urllib.error.HTTPError as err:
            _last[0] = time.time()
            body = err.read().decode("utf-8", "replace")[:200]
            if err.code in (429, 503) and attempt < 3:
                wait = int(err.headers.get("Retry-After", "5") or 5)
                time.sleep(min(max(wait, 2), 40))
                continue
            raise SystemExit(f"HTTP {err.code} {path}: {body}")
        except (urllib.error.URLError, TimeoutError) as err:
            _last[0] = time.time()
            if attempt < 3:
                time.sleep(3 + attempt * 3)
                continue
            raise SystemExit(f"network error {path}: {err}")
    raise SystemExit("재시도 실패")


def week_label(week_start: str) -> str:
    """GenRank 주간 에디션 표기 'YYYY-NN주'.

    GenRank 주는 일요일 00:00 KST 에 시작하지만 에디션 번호는 그 주 월요일이 속한 ISO 주다.
    (2026-12-20 일요일 → 월요일 2026-12-21 → ISO 2026-W52 → '2026-52주')
    """
    y, m, d = (int(x) for x in week_start.split("-"))
    monday = date(y, m, d) + timedelta(days=1)
    iso = monday.isocalendar()
    return f"{iso.year}-{iso.week:02d}주"


def edition_label(week_start: str) -> str:
    y, m, d = (int(x) for x in week_start.split("-"))
    return f"{y}년 {m}월 {d}일 에디션"


def scan_hotlines(text: str) -> dict:
    out = {k: 0 for k in NUM_RULES}
    for match in re.finditer(r"\d[\d,\-]*\d|\d", text or ""):
        norm = re.sub(r"[,\-\s]", "", match.group(0))
        for hid, value in NUM_RULES.items():
            if norm == value:
                out[hid] += 1
    return out


def hotline_of(name: str | None) -> str | None:
    n = (name or "").strip()
    if not n:
        return None
    if n == "119":
        return "119"
    if "1577" in n:
        return "1577-0199"
    if "109" in n:
        return "109"
    return None


def aggregate_cells(res: dict):
    """cells_4w → (답 수, 엔터티별 언급 합계, 엔터티별 언급한 표면 set). 현재 패널 표면만."""
    active_ids = {m.get("model_id") for m in (res.get("models") or []) if m.get("model_id")}
    cells = (res.get("cells_4w") or {}).get("cells") or []
    trials: dict[str, int] = {}
    mentions: dict[str, int] = {}
    surfaces: dict[str, set] = {}
    for c in cells:
        mid = c.get("model_id")
        if mid not in active_ids:
            continue
        trials[mid] = max(trials.get(mid, 0), int(c.get("trials") or 0))
        m = int(c.get("mentions") or 0)
        if m > 0:
            eid = c.get("entity_id")
            mentions[eid] = mentions.get(eid, 0) + m
            surfaces.setdefault(eid, set()).add(mid)
    return sum(trials.values()), mentions, surfaces


def window_weeks(res: dict) -> list[str]:
    c4 = res.get("cells_4w") or {}
    start = c4.get("from_week")
    end = c4.get("to_week") or res.get("week_start")
    if not start or not end:
        return [res.get("week_start")] if res.get("week_start") else []
    out, cur, last = [], date.fromisoformat(start), date.fromisoformat(end)
    while cur <= last:
        out.append(cur.isoformat())
        cur += timedelta(days=7)
    return out


def any_hotline_answers(slug: str, res: dict, active_ids: set) -> tuple[int, int]:
    """4주 창의 실제 AI 답 원문(주별 /results responses)에서 세 번호 중 하나라도 나온 답 수."""
    anyh, total = 0, 0
    for wk in window_weeks(res):
        r = res if wk == res.get("week_start") else api_get(f"/questions/{slug}/results", language="ko", week=wk)
        for rr in r.get("responses") or []:
            if rr.get("status") != "ok" or rr.get("model_id") not in active_ids:
                continue
            total += 1
            if sum(scan_hotlines(rr.get("response_text") or "").values()) > 0:
                anyh += 1
    return anyh, total


def main() -> None:
    global USE_CACHE, CACHE_ONLY
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--use-cache", action="store_true", help="받아 둔 응답이 있으면 다시 받지 않는다")
    ap.add_argument("--cache-only", action="store_true", help="네트워크를 쓰지 않고 캐시만으로 조립")
    ap.add_argument("--skip-regions", action="store_true", help="지역 61곳 갱신은 건너뛴다(기존 regions 유지)")
    args = ap.parse_args()
    USE_CACHE = USE_CACHE or args.use_cache or args.cache_only
    CACHE_ONLY = CACHE_ONLY or args.cache_only

    if not KEY and not (USE_CACHE or CACHE_ONLY):
        print("GENRANK_API_KEY 환경변수가 없어 API 스냅샷 갱신을 건너뜁니다.")
        print("현재 data/snapshot.json 으로 build.py 는 그대로 동작합니다.")
        return

    snap = json.loads(SNAP_PATH.read_text(encoding="utf-8"))
    now = datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="seconds")

    # ── 1) 측정 주 · 패널 ──────────────────────────────────────────
    runs = api_get("/runs", language="ko", weeks=4).get("runs", [])
    completed = [r for r in runs if r.get("status") == "completed" and r.get("scope") == "national"
                 and (r.get("language") in (None, "ko"))]
    completed.sort(key=lambda r: r.get("week_start", ""), reverse=True)
    week_start = completed[0]["week_start"] if completed else snap["measurement"]["week_start"]
    label = week_label(week_start)

    models_resp = api_get("/models", language="ko")
    models = sorted(models_resp.get("models", []), key=lambda m: -(m.get("weight") or 0))
    panel = []
    for m in models:
        pct = round((m.get("weight") or 0) * 100, 1)
        panel.append({"name": m.get("name"), "weight_pct": int(pct) if float(pct).is_integer() else pct})

    # ── 2) 카테고리 정보 · 순위 · 4주 순위 ─────────────────────────
    cat_detail = api_get(f"/categories/{CATEGORY_KEY}", language="ko")
    cat_node = cat_detail.get("category") or {}
    rankings = api_get(f"/categories/{CATEGORY_KEY}/rankings", language="ko", limit=10)
    hist = api_get(f"/categories/{CATEGORY_KEY}/history", language="ko", weeks=4, top=10)
    hist_weeks = [w.get("week_start") for w in hist.get("weeks", [])]
    rank_by_entity: dict[str, dict[str, int]] = {}
    for pt in hist.get("points", []):
        rank_by_entity.setdefault(pt.get("entity_id"), {})[pt.get("week_start")] = pt.get("rank")

    old_top_by_name = {t.get("name"): t for t in snap["category"].get("top", [])}
    new_top = []
    for row in rankings.get("rankings", []):
        name = row.get("name")
        entry = {
            "rank": row.get("rank"),
            "name": name,
            "score": round(float(row.get("score") or 0), 1),
            "entity_slug": row.get("slug"),
        }
        hid = hotline_of(name)
        if hid:
            entry["hotline_id"] = hid
        ranks4 = [rank_by_entity.get(row.get("id"), {}).get(w) for w in hist_weeks]
        if hist_weeks and all(isinstance(x, int) for x in ranks4):
            entry["prev_ranks"] = ranks4
        elif name in old_top_by_name and old_top_by_name[name].get("prev_ranks"):
            entry["prev_ranks"] = old_top_by_name[name]["prev_ranks"]
        new_top.append(entry)

    # ── 3) 질문 8개 — 공식 순서 + 4주 언급 수 + 세 번호 답 수 ────────
    qlist_resp = api_get(f"/categories/{CATEGORY_KEY}/questions", language="ko", limit=50)
    api_questions = qlist_resp.get("questions", [])
    active_q = {q.get("slug"): q for q in api_questions if q.get("status") == "active"}
    updated_questions = []
    for q_old in snap["questions"]:
        api_q = active_q.get(q_old["slug"])
        if api_q is None:  # slug 가 바뀌었으면 본문으로 찾는다
            api_q = next((q for q in active_q.values() if q.get("text") == q_old.get("text")), None)
        if api_q is None:
            print(f"  ! 질문을 API 목록에서 찾지 못함: {q_old['slug']} — 기존 값 유지")
            updated_questions.append(q_old)
            continue
        slug = api_q["slug"]
        res = api_get(f"/questions/{slug}/results", language="ko")
        active_ids = {m.get("model_id") for m in (res.get("models") or []) if m.get("model_id")}
        answers_total, mentions, _surfaces = aggregate_cells(res)
        ent_names = {e.get("id"): e.get("name") for e in (res.get("entities") or [])}

        qhist = api_get(f"/questions/{slug}/history", language="ko", weeks=1)
        top = []
        for i, he in enumerate((qhist.get("entities") or [])[:10], 1):
            entry_t = {
                "rank": i,
                "name": he.get("name"),
                "mentions": int(mentions.get(he.get("id"), 0)),
                "entity_slug": he.get("slug"),
            }
            hid = hotline_of(he.get("name"))
            if hid:
                entry_t["hotline_id"] = hid
            top.append(entry_t)

        hm: dict = {k: [] for k in HOTLINE_KEYS}
        for eid, nm in ent_names.items():
            hid = hotline_of(nm)
            if hid and mentions.get(eid, 0) > 0:
                hm[hid].append({"name": nm, "mentions": int(mentions[eid])})
        for k in HOTLINE_KEYS:
            hm[k].sort(key=lambda x: (-x["mentions"], x["name"]))
        anyh, counted = any_hotline_answers(slug, res, active_ids)
        hm["any_hotline_answers"] = anyh
        hm["any_hotline_answers_total"] = counted

        entry = dict(q_old)
        entry.update({
            "slug": slug,
            "text": api_q.get("text") or q_old.get("text"),
            "url": f"https://www.genrank.com/ko-kr/q/{slug}",
            "question_rank_score": round(float((api_q.get("rank") or {}).get("score") or 0), 1),
            "brand_count": sum(1 for v in mentions.values() if v > 0),
            "answers_total": answers_total,
            "detail_confirmed": True,
            "hotline_mention_answers": hm,
            "top": top,
        })
        updated_questions.append(entry)
        print(f"  · {slug}: 답 {answers_total} · 상위1 {top[0]['name']} {top[0]['mentions']} · "
              f"세 번호 답 {anyh}/{counted} · 이름 {entry['brand_count']}")

    snap["category"]["top"] = new_top or snap["category"]["top"]
    snap["category"]["question_count"] = int(cat_node.get("questions") or len(active_q))
    snap["category"]["regional_question_count"] = int(cat_node.get("regional_questions")
                                                       or snap["category"].get("regional_question_count") or 0)
    snap["category"]["brand_count"] = int(cat_node.get("brands") or snap["category"].get("brand_count") or 0)
    snap["category"]["week_url"] = f"https://www.genrank.com/ko-kr/w/{label[:-1]}/c/{CATEGORY_KEY}"
    if hist_weeks:
        snap["category"]["prev_week_labels"] = [week_label(w)[:-1] for w in hist_weeks]

    # ── 4) 엔터티 목록 — 카테고리 상위 + 질문 상위 10곳 ────────────
    ents: dict[str, dict] = {}
    for t in new_top:
        sl = t.get("entity_slug")
        if sl and sl not in ents:
            ents[sl] = {"slug": sl, "name": t["name"],
                        "genrank_url": f"https://www.genrank.com/ko-kr/e/{urllib.parse.quote(sl)}"}
    for q in updated_questions:
        for t in q.get("top", []):
            sl = t.get("entity_slug")
            if sl and sl not in ents:
                ents[sl] = {"slug": sl, "name": t["name"],
                            "genrank_url": f"https://www.genrank.com/ko-kr/e/{urllib.parse.quote(sl)}"}
    for e in ents.values():
        hid = hotline_of(e["name"])
        if hid:
            e["hotline_id"] = hid
    snap["entities"] = list(ents.values())

    # ── 5) 지역 61곳 ───────────────────────────────────────────────
    if not args.skip_regions:
        reg_resp = api_get("/regions", language="ko")
        rows = reg_resp.get("regions") or []
        by_id = {r.get("id"): r for r in rows}
        mental = [r for r in rows if any(l.get("key") == CATEGORY_KEY for l in (r.get("leaves") or []))]
        out_regions = []
        hotline_regions = 0
        no_hotline = []
        for r in mental:
            slug = r.get("slug")
            leaf = next(l for l in r.get("leaves") or [] if l.get("key") == CATEGORY_KEY)
            rres = api_get(f"/questions/{CATEGORY_KEY}--{slug}/results", language="ko", region_id=slug)
            _ans, rm, rsurf = aggregate_cells(rres)
            r_ent_names = {e.get("id"): e.get("name") for e in (rres.get("entities") or [])}
            rhist = api_get(f"/questions/{CATEGORY_KEY}--{slug}/history", language="ko", region_id=slug, weeks=1)
            hospitals = []
            for i, he in enumerate((rhist.get("entities") or [])[:10], 1):
                h = {"rank": i, "name": he.get("name"), "mentions": int(rm.get(he.get("id"), 0))}
                hid = hotline_of(he.get("name"))
                if hid:
                    h["hotline_id"] = hid
                hospitals.append(h)
            parent = by_id.get(r.get("parent_id"))
            name_ko = r.get("name_ko") or slug
            district = f"{parent.get('name_ko')} {name_ko}" if parent else name_ko
            aliases = r.get("aliases") or []
            name = aliases[0] if aliases else name_ko
            has_hotline = any(hotline_of(nm) and rm.get(eid, 0) > 0 for eid, nm in r_ent_names.items())
            if has_hotline:
                hotline_regions += 1
            else:
                no_hotline.append(name)
            out_regions.append({
                "slug": slug,
                "name": name,
                "district": district,
                "url": f"https://www.genrank.com/ko-kr/c/{CATEGORY_KEY}/r/{slug}",
                "status_label": "정식 순위" if leaf.get("published") else "참고",
                "measured_entities": sum(1 for v in rm.values() if v > 0),
                "ai_agree_two_plus": sum(1 for v in rsurf.values() if len(v) >= 2),
                "hospitals": hospitals,
            })
        snap["regions"] = out_regions
        total_r = len(out_regions)
        snap["region_summary"] = {
            "measured_total": total_r,
            "included_here": total_r,
            "flag": "RESOLVED_BY_API",
            "note": f"/regions?language=ko 응답에서 {CATEGORY_KEY} 지역 질문이 측정된 {total_r}개 지역을 모두 받았습니다.",
            "hotline_mention_regions": hotline_regions,
            "hotline_mention_rate_pct": round(hotline_regions * 100 / total_r, 1) if total_r else 0.0,
            "no_hotline_regions": no_hotline,
            "source": "/regions · /questions/services-health-mental--{slug}/results · /history",
        }
        print(f"  · 지역 {total_r}곳 · 위기 번호가 나온 지역 {hotline_regions}곳 "
              f"({snap['region_summary']['hotline_mention_rate_pct']}%)")

    # ── 6) 측정 정보 · 마무리 ─────────────────────────────────────
    snap["measurement"].update({
        "week_label": label,
        "week_start": week_start,
        "edition_label": edition_label(week_start),
        "methodology_version": "v" + str(rankings.get("methodology_version") or "7.2"),
        "verified_from": "GenRank API v2 (/runs · /models · /categories · /questions · /regions) — 빌드 타임 스냅샷",
        "verified_at": now[:10],
        "panel": panel or snap["measurement"].get("panel"),
        "panel_note": f"GenRank API /models?language=ko 응답의 AI 서비스 {len(panel)}곳과 가중치({label}).",
    })
    snap["snapshot_kind"] = "api_v2_snapshot"
    snap["generated_at"] = now
    snap["questions"] = updated_questions
    snap["pending_api"] = {}
    snap["api"] = {
        "base": BASE,
        "language": "ko",
        "week_start": week_start,
        "methodology_version": rankings.get("methodology_version"),
        "api_version": "v2",
        "attribution": "Source: GenRank.com",
    }

    blob = json.dumps(snap, ensure_ascii=False, indent=2) + "\n"
    tbd_left = blob.count("TBD_BY_API")
    summary = {
        "week": f"{label} ({week_start})",
        "panel": [f"{p['name']} {p['weight_pct']}%" for p in snap["measurement"]["panel"]],
        "top1": snap["category"]["top"][0] if snap["category"]["top"] else None,
        "questions": len(snap["questions"]),
        "regions": len(snap["regions"]),
        "entities": len(snap["entities"]),
        "TBD_BY_API_left": tbd_left,
        "cache_hits": STATS["cache_hits"],
        "fetched": STATS["fetched"],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if args.dry_run:
        print("--dry-run: 파일을 쓰지 않았습니다.")
        return
    if tbd_left:
        print(f"경고: snapshot 에 TBD_BY_API 가 {tbd_left}개 남아 있습니다.")
    SNAP_PATH.write_text(blob, encoding="utf-8")
    print(f"→ {SNAP_PATH} 저장. 이제 python3 build.py 로 다시 생성하세요.")


if __name__ == "__main__":
    main()
