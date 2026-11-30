#!/usr/bin/env python3
"""'In the headlines' collector: the week's big stories and how hot they were. Point in time, no model calls.

    python3.13 Capstone_Project/headlines/collect_headlines.py --week 2026-11-16
    python3.13 Capstone_Project/headlines/collect_headlines.py --week 2026-11-16 --offline     # re-build from saved files only

1. Google News RSS, one date-bounded search per query in config/queries.json (padded a day each side, then only items
   published Monday 00:00 to Sunday 23:59 US Eastern are kept). Honest User-Agent, one request every 3 seconds, backs
   off on HTTP 429. Each response is saved under data/headlines/<week>/raw/ and reused on a re-run (--refetch to fetch
   again). Obvious noise (sports, entertainment, celebrity, product reviews, "Is X down" trackers) is dropped and listed.
2. Stories: headlines clustered by word overlap (Jaccard >= 0.3) or a shared entity plus event keyword (connected
   components); outlets = distinct outlets, syndicated copies (headline Jaccard >= 0.8) counted once.
3. GDELT DOC 2.0 heat for the top clusters: distinct domains (ArtList) and daily volume (TimelineVol) -> peak_day and
   peak_vs_prior = peak / average of the 7 days before the week. Cached under data/headlines/<week>/gdelt/. If GDELT is
   unreachable the run continues with Google-only heat and says so in run_log.json.
4. data/headlines/<week>/headline_candidates.csv (outlets >= 3, at most 30 rows), candidate_clusters.json (all sources
   of each candidate, GDELT domains and daily volume), articles.csv, filtered_out.csv, run_log.json.

Separate from the card news pipeline (validation/weekly_news_run.py, data/events/...): own config, own outputs, never
read by scoring. Standard library only. A week is collected only after it has ended (Sunday 23:59 ET).
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hl_core as C  # noqa: E402
import gdelt as G  # noqa: E402

REPO = C.PROJECT.parent
_spec = importlib.util.spec_from_file_location("google_news_helpers", C.PROJECT / "validation" / "google_news.py")
GN = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(GN)   # RSS parsing / publisher URL only (code, not config)

CANDIDATE_COLUMNS = ["cluster_id", "top_headline", "outlets", "gdelt_outlets", "peak_day", "peak_vs_prior", "articles",
                     "first_seen", "last_seen", "matched_queries", "sample_sources", "heat_source", "gdelt_query"]
ARTICLE_COLUMNS = ["id", "cluster_id", "base_cluster_id", "copy_of", "published_utc", "date_et", "outlet", "tier", "title", "url",
                   "queries", "groups"]
FILTERED_COLUMNS = ["id", "published_utc", "date_et", "outlet", "title", "reason", "google_link"]


class NetworkBlocked(RuntimeError):
    pass


def run_command(week: str, extra: str = "") -> str:
    return f"cd {REPO} && /opt/anaconda3/bin/python3.13 Capstone_Project/headlines/collect_headlines.py --week {week}{extra}"


# ------------------------------------------------------------------ Google News
def google_get(url: str, settings: dict):
    req = urllib.request.Request(url, headers={"User-Agent": settings["user_agent"], "Accept": "application/rss+xml, application/xml"})
    try:
        with urllib.request.urlopen(req, timeout=settings["google"]["timeout_seconds"]) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except (urllib.error.URLError, TimeoutError, OSError):
        return None, b""


def feed_url(settings: dict, query: str, week: str) -> str:
    g = settings["google"]
    return g["feed_url"] + "?" + urllib.parse.urlencode({"q": C.search_query(query, week, g["query_pad_days"]), **g["feed_params"]})


def fetch_google(week: str, queries, settings: dict, raw_dir: Path, fetch=None, sleep=time.sleep, clock=time.monotonic,
                 offline=False, refetch=False):
    """Fetch (or reuse saved) RSS per query. Returns (items with group/query, manifest, complete)."""
    g = settings["google"]
    limiter = G.RateLimiter(g["min_request_interval_seconds"], clock, sleep)
    fetch = fetch or (lambda url: google_get(url, settings))
    raw_dir.mkdir(parents=True, exist_ok=True)
    items, manifest, complete, network_ok = [], [], True, False
    for group, q in queries:
        url = feed_url(settings, q, week)
        path = raw_dir / f"{group}_{C.sha(q)[:10]}.xml"
        entry = {"group": group, "query": q, "url": url, "raw_file": str(path.relative_to(raw_dir.parent))}
        if path.exists() and not refetch:
            status, body, entry["source"] = 200, path.read_bytes(), "saved"
            entry["fetched_utc"] = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(timespec="seconds")
        elif offline:
            entry.update(source="missing_offline", http_status=None)
            manifest.append(entry); complete = False
            continue
        else:
            backoff, attempt = list(g["backoff_seconds_on_429"]), 0
            while True:
                limiter.wait()
                status, body = fetch(url)
                if status == 429 and attempt < len(backoff):
                    entry.setdefault("backoffs", []).append(backoff[attempt])
                    sleep(backoff[attempt]); attempt += 1
                    continue
                break
            entry["source"] = "fetched"
            if status is None and not network_ok:
                raise NetworkBlocked(url)
            network_ok = network_ok or status is not None
            if status == 200:
                path.write_bytes(body)
                entry["fetched_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        entry.update(http_status=status, bytes=len(body), sha256=C.sha(body) if body else None)
        if status == 429:
            entry["note"] = "rate limited after back-off; collection stopped (re-run later: saved responses are reused)"
            manifest.append(entry); complete = False
            break
        if status != 200:
            entry["note"] = "no response" if status is None else f"HTTP {status}"
            manifest.append(entry); complete = False
            continue
        try:
            parsed = GN.parse_rss(body, {})
        except Exception as e:                          # malformed feed: recorded, not fatal
            entry["parse_error"] = repr(e)[:200]; parsed = []
        entry["items"] = len(parsed)
        items += [{**i, "group": group, "query": q} for i in parsed]
        manifest.append(entry)
    return items, manifest, complete


# ------------------------------------------------------------------ articles
def articles_in_week(items: list[dict], week: str, settings: dict):
    """Strict ET week filter, then one article per Google link (and per outlet + normalised headline), queries merged."""
    al = settings.get("outlet_aliases", {})
    by_link, by_title, out = {}, {}, []
    outside = 0
    for i in sorted(items, key=lambda i: (i["published_at_utc"], i["google_link"])):
        ts = datetime.fromisoformat(i["published_at_utc"])
        if not C.in_week(ts, week):
            outside += 1
            continue
        tkey = (C.outlet_key(i["outlet"], al), GN.norm_title(i["title"]))
        a = by_link.get(i["google_link"]) or by_title.get(tkey)
        if a is None:
            a = {"id": C.sha(i["google_link"] or (i["outlet"] + i["title"]))[:16], "title": i["title"], "outlet": i["outlet"],
                 "outlet_url": i["outlet_url"], "outlet_key": tkey[0], "published_utc": ts.astimezone(timezone.utc).isoformat(timespec="seconds"),
                 "date_et": ts.astimezone(C.ET).date().isoformat(), "google_link": i["google_link"],
                 "url": i["publisher_url"] or i["google_link"], "tier": C.source_tier(i["outlet"], i["outlet_url"], settings),
                 "queries": [], "groups": []}
            out.append(a)
        by_link[i["google_link"]] = a; by_title[tkey] = a
        if i["query"] not in a["queries"]:
            a["queries"].append(i["query"])
        if i["group"] not in a["groups"]:
            a["groups"].append(i["group"])
    return out, outside


def drop_noise(arts: list[dict], settings: dict):
    reason = C.compile_noise(settings)
    kept, dropped = [], []
    for a in arts:
        r = reason(a["title"], a["outlet"])
        (dropped if r else kept).append({**a, "reason": r} if r else a)
    return kept, dropped


# ------------------------------------------------------------------ build
def build(week: str, settings: dict, queries, out_dir: Path, google_fetch=None, gdelt_fetch=None, sleep=time.sleep,
          clock=time.monotonic, offline=False, refetch=False, skip_gdelt=False, now=None, skip_reason=None,
          merges_path=C.MANUAL_MERGES):
    now = now or datetime.now(timezone.utc)
    C.monday(week)
    if not C.week_over(week, now):
        raise SystemExit(f"The week of {week} ends {C.week_bounds(week)[1].isoformat()} (US Eastern); collect it after that.")
    out_dir.mkdir(parents=True, exist_ok=True)
    items, manifest, complete = fetch_google(week, queries, settings, out_dir / "raw", google_fetch, sleep, clock, offline, refetch)
    arts, outside = articles_in_week(items, week, settings)
    kept, dropped = drop_noise(arts, settings)
    C.annotate(kept, settings)
    clog: dict = {}
    groups = C.cluster(kept, settings["clustering"]["jaccard"], settings["clustering"], clog)
    base_ids = [C.cluster_id(week, [kept[i] for i in g]) for g in groups]
    for g, cid in zip(groups, base_ids):
        for i in g:
            kept[i]["base_cluster_id"] = cid
    merges = C.load_manual_merges(merges_path)
    merge_entry = {m["merged_cluster_id"]: m for m in merges if m.get("week") == week}
    try:
        merged, merge_log = C.apply_manual_merges(week, groups, base_ids, merges)
    except ValueError as e:
        raise SystemExit(f"{e}")
    clusters = []
    for g, cid in merged:
        members = [kept[i] for i in g]
        leads = merge_entry.get(cid, {}).get("lead_sources") or []
        prefer = {m["id"] for m in members if any(x in (m["id"], m.get("url"), m.get("google_link")) for x in leads)}
        s = C.summarize(week, members, settings, cid, prefer)
        s["manual_merge"] = any(m["merged_cluster_id"] == cid for m in merge_log)
        for a in members:
            a["cluster_id"] = s["cluster_id"]
        clusters.append(s)
    cand = settings["candidates"]
    hot = sorted((c for c in clusters if c["outlets"] >= cand["min_outlets"]),
                 key=lambda c: (-c["outlets"], -c["articles"], c["cluster_id"]))
    gd_cfg = settings["gdelt"]
    gd = None if skip_gdelt else G.Gdelt(settings, out_dir / "gdelt", gdelt_fetch, sleep, clock, offline)
    for n, c in enumerate(hot):
        h = {"gdelt_query": "", "gdelt_outlets": None, "gdelt_domains": [], "gdelt_daily": {}, "peak_day": None,
             "peak_vs_prior": None, "gdelt_status": "skipped" if gd is None else "not_queried (below the top max_clusters)"}
        if gd is not None and n < gd_cfg["max_clusters"]:
            h = G.story_heat(gd, C.gdelt_terms(c, settings), week)
        c.update(h)
        c["heat_source"] = "google+gdelt" if c["gdelt_outlets"] is not None or c["peak_vs_prior"] is not None else "google"
        if c["peak_day"] is None:
            c["peak_day"] = c["google_peak_day"]
            c["peak_day_source"] = "google_article_count"
        else:
            c["peak_day_source"] = "gdelt_timelinevol"
    for c in clusters:                     # manually merged stories: the peak day's coverage first within each tier
        pk = c.get("peak_day") or c["google_peak_day"]
        if c["manual_merge"] and pk:
            ranked = C.rank_sources(c["_originals"], pk)
            leads = merge_entry.get(c["cluster_id"], {}).get("lead_sources") or []
            try:
                ranked = C.apply_lead_sources(ranked, c["_members"], leads)
            except ValueError as e:
                raise SystemExit(f"manual merge {c['cluster_id']}: {e} (check lead_sources in config/manual_merges.json)")
            c["sources"] = [C.source_entry(a) for a in ranked]
            c["source_order"] = ((f"{len(leads)} pinned lead_sources first, then " if leads else "")
                                 + f"tier, then articles published on the peak day {pk}, then date (manual merge)")
        else:
            c["source_order"] = "tier, then date"
    hot.sort(key=C.candidate_sort_key)
    top = hot[:cand["max_rows"]]
    rows = [{"cluster_id": c["cluster_id"], "top_headline": c["top_headline"], "outlets": c["outlets"],
             "gdelt_outlets": "" if c["gdelt_outlets"] is None else c["gdelt_outlets"], "peak_day": c["peak_day"] or "",
             "peak_vs_prior": "" if c["peak_vs_prior"] is None else c["peak_vs_prior"], "articles": c["articles"],
             "first_seen": c["first_seen"], "last_seen": c["last_seen"], "matched_queries": json.dumps(c["matched_queries"], ensure_ascii=False),
             "sample_sources": json.dumps([{k: s[k] for k in ("outlet", "headline", "url", "date")} for s in c["sources"][:cand["sample_sources"]]], ensure_ascii=False),
             "heat_source": c["heat_source"], "gdelt_query": c["gdelt_query"]} for c in top]
    detail = {"week": week, "clusters": {c["cluster_id"]: {
        "top_headline": c["top_headline"], "outlets": c["outlets"], "outlet_names": c["outlet_names"], "articles": c["articles"],
        "gdelt_outlets": c["gdelt_outlets"], "gdelt_domains": c["gdelt_domains"], "gdelt_daily": c["gdelt_daily"],
        "gdelt_query": c["gdelt_query"], "gdelt_status": c["gdelt_status"], "peak_day": c["peak_day"], "peak_day_source": c["peak_day_source"],
        "peak_vs_prior": c["peak_vs_prior"], "first_seen": c["first_seen"], "last_seen": c["last_seen"],
        "matched_queries": c["matched_queries"], "sources": c["sources"], "member_ids": c["member_ids"],
        "manual_merge": c["manual_merge"], "source_order": c["source_order"]} for c in top}}
    gl = gd.log if gd else {}
    got = any(c["heat_source"] == "google+gdelt" for c in hot)
    failed = gd is not None and (gd.unreachable or gd.log["failed"] > 0 or gd.log["not_cached_offline"] > 0)
    gdelt_state = ("skipped" if gd is None else "unreachable" if failed and not got else "partial" if failed else "ok")
    run_log = {
        "week": week, "window_et": [C.week_bounds(week)[0].isoformat(), C.week_bounds(week)[1].isoformat()],
        "window_note": "Monday 00:00 to Sunday 23:59:59 US Eastern (end exclusive); Google searches padded a day each side, then filtered by pubDate",
        "run_utc": now.isoformat(timespec="seconds"), "offline": offline, "complete": complete,
        "git_head": _git_head(),
        "google": {"queries": len(queries), "responses_saved": sum(e.get("source") == "saved" for e in manifest),
                   "requests": sum(e.get("source") == "fetched" for e in manifest),
                   "http_errors": sum(e.get("http_status") not in (200, None) for e in manifest),
                   "items": len(items), "items_outside_week": outside, "articles_in_week": len(arts),
                   "noise_dropped": len(dropped), "noise_by_reason": dict(Counter(d["reason"] for d in dropped)),
                   "articles_clustered": len(kept), "by_tier": dict(Counter(a["tier"] for a in kept))},
        "clusters": {"total": len(clusters), "with_min_outlets": len(hot), "min_outlets": cand["min_outlets"],
                     "candidates": len(rows), "largest_cluster_articles": max((c["articles"] for c in clusters), default=0),
                     "oversized_components_split": clog.get("oversized_split", []),
                     "manual_merges": merge_log},
        "gdelt": {"state": gdelt_state, "max_clusters": gd_cfg["max_clusters"], **gl,
                  "note": {"ok": "GDELT heat for the top clusters", "partial": "some GDELT requests failed; those clusters use Google-only heat",
                           "unreachable": "GDELT unreachable: Google-only heat (outlets, peak day from Google article counts, no peak_vs_prior)",
                           "skipped": "GDELT skipped (--skip-gdelt): Google-only heat"}[gdelt_state]
                          + (f". {skip_reason}" if skip_reason else "")
                          + (". Stopped after the max_minutes time budget" if gl.get("time_budget_reached") else ""),
                  **({"future_enhancement": "Add GDELT heat (gdelt_outlets, peak_day, peak_vs_prior) by re-running "
                                            "collect_headlines.py for this week from a network GDELT does not throttle; saved "
                                            "Google responses are reused, and approvals keep their cluster_ids as long as the "
                                            "clustering inputs are unchanged."} if gdelt_state != "ok" else {})},
        "settings_sha256": C.sha(json.dumps(settings, sort_keys=True)),
        "manual_merges_sha256": C.sha(Path(merges_path).read_bytes()) if Path(merges_path).exists() else None, "queries_sha256": C.sha(json.dumps(queries)),
        "fetch_manifest": manifest}
    write_csv(out_dir / "headline_candidates.csv", rows, CANDIDATE_COLUMNS)
    write_csv(out_dir / "articles.csv", [{**a, "copy_of": a.get("copy_of") or "", "queries": "|".join(a["queries"]),
                                           "groups": "|".join(a["groups"])} for a in sorted(kept, key=lambda a: (a["published_utc"], a["id"]))],
              ARTICLE_COLUMNS)
    write_csv(out_dir / "filtered_out.csv", sorted(dropped, key=lambda a: (a["published_utc"], a["id"])), FILTERED_COLUMNS)
    (out_dir / "candidate_clusters.json").write_text(json.dumps(detail, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (out_dir / "run_log.json").write_text(json.dumps(run_log, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return rows, run_log


def _git_head():
    try:
        return subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=10).stdout.strip() or None
    except Exception:
        return None


def write_csv(path: Path, rows: list[dict], fields: list[str]):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader(); w.writerows(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--week", required=True, help="Monday, YYYY-MM-DD")
    ap.add_argument("--offline", action="store_true", help="no network: saved RSS and cached GDELT responses only")
    ap.add_argument("--refetch", action="store_true", help="fetch Google News again even when a saved response exists")
    ap.add_argument("--skip-gdelt", action="store_true", help="Google-only heat")
    ap.add_argument("--skip-reason", help="why GDELT was skipped (recorded in run_log.json)")
    ap.add_argument("--out-dir", type=Path, help="default: Capstone_Project/data/headlines/<week>")
    a = ap.parse_args(argv)
    settings = C.load_settings()
    queries = C.expand_queries(json.loads(C.QUERIES.read_text(encoding="utf-8")))
    out = a.out_dir or C.DATA_DIR / a.week
    try:
        rows, log = build(a.week, settings, queries, out, offline=a.offline, refetch=a.refetch, skip_gdelt=a.skip_gdelt,
                          skip_reason=a.skip_reason)
    except NetworkBlocked as e:
        print(f"Network blocked: no response from {e}.\nRun this in your own terminal:\n  {run_command(a.week)}", file=sys.stderr)
        return 3
    g = log["google"]
    print(f"{out.relative_to(REPO) if out.is_relative_to(REPO) else out}: {len(rows)} candidates from {log['clusters']['total']} stories "
          f"({g['articles_clustered']} articles in the week, {g['noise_dropped']} noise dropped); GDELT {log['gdelt']['state']}"
          f"{'' if log['complete'] else '; Google collection INCOMPLETE (see run_log.json)'}")
    if log["gdelt"]["state"] in ("unreachable", "partial", "skipped") and not a.offline:
        print(f"To add GDELT heat later (saved Google responses are reused):\n  {run_command(a.week)}")
    return 0 if log["complete"] else 2


if __name__ == "__main__":
    sys.exit(main())
