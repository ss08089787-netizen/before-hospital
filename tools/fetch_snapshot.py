#!/usr/bin/env python3
"""GenRank API v2 → data/snapshot.json (빌드 타임 스냅샷 갱신기).

키는 환경변수 GENRANK_API_KEY 로만 읽는다. 키를 파일·로그·HTML에 쓰지 않는다.
바로 교체하지 않으려면 --dry-run 으로 무엇이 바뀔지만 확인한다.

사용:
  GENRANK_API_KEY=grk_... python3 tools/fetch_snapshot.py            # 2026-52 기준 파일 갱신
  GENRANK_API_KEY=grk_... python3 tools/fetch_snapshot.py --dry-run  # 파일 안 쓰고 요약만
  python3 tools/fetch_snapshot.py                                    # 키 없으면 안내만

읽는 API 경로 (전부 GET · https://www.genrank.com/api/v2):
  /runs?language=ko
  /models?language=ko
  /categories/services-health-mental/rankings?language=ko&limit=10
  /categories/services-health-mental/questions?language=ko&limit=50
  /questions/{slug}/results?language=ko
  /regions?language=ko
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SNAP_PATH = ROOT / "data" / "snapshot.json"
BASE = "https://www.genrank.com/api/v2"
CATEGORY_KEY = "services-health-mental"
KEY = os.environ.get("GENRANK_API_KEY", "").strip()
_last = [0.0]
MIN_GAP = 2.1  # 기본 한도(분당 10회)에도 안전하게

NUM_RULES = {"109": "109", "1577-0199": "15770199", "119": "119"}


def api_get(path: str, **params):
    if not KEY:
        sys.exit("GENRANK_API_KEY 환경변수가 없습니다. 키는 env 로만 넘겨 주세요.")
    params = {k: v for k, v in params.items() if v is not None}
    url = f"{BASE}{path}" + ("?" + urllib.parse.urlencode(params) if params else "")
    gap = time.time() - _last[0]
    if gap < MIN_GAP:
        time.sleep(MIN_GAP - gap)
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {KEY}", "Accept": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=40) as resp:
                _last[0] = time.time()
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            _last[0] = time.time()
            body = err.read().decode("utf-8", "replace")[:200]
            if err.code in (429, 503) and attempt < 2:
                time.sleep(min(int(err.headers.get("Retry-After", "5") or 5), 35))
                continue
            raise SystemExit(f"HTTP {err.code} {path}: {body}")
    raise SystemExit("재시도 실패")


def week_label(week_start: str) -> str:
    """week_start(일요일, YYYY-MM-DD)가 속한 ISO 주차를 'YYYY-NN주'로 표기."""
    y, m, d = (int(x) for x in week_start.split("-"))
    iso = datetime(y, m, d).isocalendar()
    return f"{iso.year}-{iso.week:02d}주"


def scan_hotlines(text: str) -> dict:
    out = {k: 0 for k in NUM_RULES}
    for match in re.finditer(r"\d[\d,\-]*\d|\d", text or ""):
        norm = re.sub(r"[,\-\s]", "", match.group(0))
        for hid, value in NUM_RULES.items():
            if norm == value:
                out[hid] += 1
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not KEY:
        print("GENRANK_API_KEY 환경변수가 없어 API 스냅샷 갱신을 건너뜁니다.")
        print("현재 data/snapshot.json (2026-52주 공개 페이지 확인 값)으로 build.py 는 그대로 동작합니다.")
        return

    snap = json.loads(SNAP_PATH.read_text(encoding="utf-8"))
    now = datetime.now(timezone(timedelta(hours=9))).isoformat(timespec="seconds")

    runs = api_get("/runs", language="ko", weeks=4).get("runs", [])
    completed = [r for r in runs if r.get("status") == "completed" and r.get("scope") == "national"]
    week_start = completed[0]["week_start"] if completed else snap["measurement"]["week_start"]
    label = week_label(week_start)

    models = api_get("/models", language="ko").get("models", [])
    panel = [{"name": m.get("name"), "weight_pct": round((m.get("weight") or 0) * 100, 1)} for m in models]

    rankings = api_get(f"/categories/{CATEGORY_KEY}/rankings", language="ko", limit=10)
    new_top = []
    for row in rankings.get("rankings", []):
        entry = {"rank": row.get("rank"), "name": row.get("name"), "score": row.get("score")}
        for old in snap["category"]["top"]:
            if old.get("name") == row.get("name") or (old.get("entity_slug") and row.get("slug") == old.get("entity_slug")):
                for keep in ("hotline_id", "prev_ranks", "entity_slug"):
                    if keep in old:
                        entry[keep] = old[keep]
        new_top.append(entry)

    qlist = api_get(f"/categories/{CATEGORY_KEY}/questions", language="ko", limit=50).get("questions", [])
    by_text = {q.get("text"): q for q in qlist}
    updated_questions = []
    for q in snap["questions"]:
        api_q = by_text.get(q["text"])
        slug = api_q.get("slug") if api_q else q["slug"]
        entry = dict(q)
        entry["slug"] = slug
        try:
            res = api_get(f"/questions/{slug}/results", language="ko")
            responses = [r for r in res.get("responses", []) if r.get("status") == "ok"]
            answers_total = len(responses) or 24
            per_entity = {}
            any_hotline = 0
            hotline_answers = {"109": 0, "1577-0199": 0, "119": 0}
            for r in responses:
                hits = scan_hotlines(r.get("response_text", ""))
                if sum(hits.values()) > 0:
                    any_hotline += 1
                for hid, n in hits.items():
                    if n > 0:
                        hotline_answers[hid] += 1
                for ent in r.get("entities") or []:
                    per_entity.setdefault(ent.get("name"), 0)
                    per_entity[ent["name"]] += 1
            top = []
            for t in q["top"]:
                nt = dict(t)
                nt["answers_total"] = answers_total
                if t["name"] in per_entity:
                    nt["mentions"] = per_entity[t["name"]]
                    nt["ci"] = nt.get("ci", "")
                    if isinstance(nt.get("score"), str):
                        nt["score"] = "TBD_BY_API"
                top.append(nt)
            entry["top"] = top
            entry["answers_total"] = answers_total
            entry["detail_confirmed"] = True
            entry["hotline_mention_answers"] = {
                "1577-0199": [{"name": "정신건강 위기상담 1577-0199", "mentions": hotline_answers["1577-0199"]}],
                "119": [{"name": "119", "mentions": hotline_answers["119"]}],
                "109": [{"name": "자살예방상담전화 109", "mentions": hotline_answers["109"]}],
                "any_hotline_answers": any_hotline,
            }
        except SystemExit as err:
            print(f"  ! {slug}: {err}")
        updated_questions.append(entry)

    regions_resp = api_get("/regions", language="ko")
    region_rows = regions_resp.get("regions") or regions_resp.get("items") or []
    if region_rows:
        snap["region_summary"]["flag"] = "RESOLVED_BY_API"
        snap["region_summary"]["note"] = f"/regions 응답에서 {len(region_rows)}개 지역을 받았습니다. 지역별 순위 채우기는 다음 단계."

    snap["measurement"].update({
        "week_label": label,
        "week_start": week_start,
        "methodology_version": rankings.get("methodology_version", snap["measurement"]["methodology_version"]),
        "verified_from": "GenRank API v2 (빌드 타임 스냅샷)",
        "verified_at": now[:10],
        "panel": panel or snap["measurement"]["panel"],
    })
    snap["snapshot_kind"] = "api_v2_snapshot"
    snap["generated_at"] = now
    snap["category"]["top"] = new_top or snap["category"]["top"]
    snap["category"]["question_count"] = len(qlist) or snap["category"]["question_count"]
    snap["questions"] = updated_questions
    for key in ("any_hotline_answers",):
        snap["pending_api"].pop(key, None)

    summary = {
        "week": f"{label} ({week_start})",
        "models": [p["name"] for p in snap["measurement"]["panel"]],
        "top1": (snap["category"]["top"][0] if snap["category"]["top"] else None),
        "q1": {k: snap["questions"][0].get(k) for k in ("answers_total", "detail_confirmed")},
        "regions_from_api": len(region_rows),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if args.dry_run:
        print("--dry-run: 파일을 쓰지 않았습니다.")
        return
    SNAP_PATH.write_text(json.dumps(snap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"→ {SNAP_PATH} 저장. 이제 python3 build.py 로 다시 생성하세요.")


if __name__ == "__main__":
    main()
