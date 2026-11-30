"""'In the headlines' export for docs/data/risk_output.json (display only; never read by scoring).

headlines        one row per approved story per snapshot week (config/headlines_approved.csv, approved == Y, weeks in the
                 export only): analyst title and why_it_matters, outlets (syndicated copies once), gdelt_outlets, peak_day,
                 peak_vs_prior, first/last seen, top 5 sources ranked official, major media, other (one per outlet), all
                 sources, family, line tag, related cards, and the Kalshi market of that week when the ticker has a price in
                 that week's market_odds (prices are never borrowed from another week).
headline_strip   per snapshot week and time range (week / 30 / 90 / all): the top 5 stories by heat
                 (max(outlets, gdelt_outlets), then peak_vs_prior). A row's date is its peak_day; the N-day ranges take rows
                 dated within the N days ending at the snapshot's Sunday and never anything after it. Rows of the same story
                 (same story_id, or headline word overlap >= 0.5) show once: outlets combined (distinct), date range,
                 the latest week's title and why_it_matters, and Kalshi for the window's latest snapshot (the selected week).
Standard library only.
"""
from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import hl_core as C  # noqa: E402
import approvals as A  # noqa: E402

RANGES = {"week": 0, "30": 30, "90": 90, "all": None}   # same keys as the page's Time filter
MAX_TILES = 5
TOP_SOURCES = 5
STORY_OVERLAP = 0.5


def _split(v):
    return [x.strip() for x in (v or "").split("|") if x.strip()]


def load_clusters(week: str, root: Path) -> dict:
    p = Path(root) / week / "candidate_clusters.json"
    return json.loads(p.read_text(encoding="utf-8"))["clusters"] if p.exists() else {}


def kalshi_for(odds: list[dict], snapshot: str, tickers: list[str]):
    by = {(r["snapshot"], r["market_ticker"]): r for r in odds if r.get("prob_as_of") is not None}
    for t in tickers:
        r = by.get((snapshot, t))
        if r:
            return {"snapshot": snapshot, "market_ticker": t, "short_title": r.get("short_title", ""), "prob_as_of": r["prob_as_of"],
                    "change_7d_pts": r.get("change_7d_pts"), "big_move": bool(r.get("big_move")), "kalshi_url": r.get("kalshi_url", ""),
                    "as_of_utc": r.get("as_of_utc", ""), "close_time": r.get("close_time", "")}
    return None


def _src(s: dict) -> dict:
    return {"outlet": s["outlet"], "headline": s["headline"], "url": s["url"], "date": s["date"], "tier": s.get("tier", "other")}


def rank_merged_sources(lists: list[list[dict]], aliases=None) -> list[dict]:
    best = {}
    for s in sorted((s for l in lists for s in l), key=lambda s: (C.TIER_RANK.get(s.get("tier"), 9), s["date"], s["outlet"])):
        best.setdefault(C.outlet_key(s["outlet"], aliases), s)
    return sorted(best.values(), key=lambda s: (C.TIER_RANK.get(s.get("tier"), 9), s["date"], s["outlet"]))


def build_rows(weeks, odds, approved_rows, root: Path, settings: dict) -> tuple[list[dict], dict]:
    """(exported rows, private extras by (snapshot, cluster_id): outlet names and GDELT domains for merging)."""
    al = settings.get("outlet_aliases", {})
    rows, extras, clusters = [], {}, {}
    for r in approved_rows:
        if r["approved"] != "Y" or r["week"] not in weeks:
            continue
        w = r["week"]
        if w not in clusters:
            clusters[w] = load_clusters(w, root)
        c = clusters[w].get(r["cluster_id"])
        if c is None:
            raise ValueError(f"{r['week']} {r['cluster_id']}: approved, but not in data/headlines/{w}/candidate_clusters.json")
        if c.get("manual_merge"):                    # manual merges keep the collector's order (peak day first within a tier)
            srcs = [_src(s) for s in c["sources"]]
        else:
            srcs = [_src(s) for s in rank_merged_sources([c["sources"]], al)]
        tickers = [r["kalshi_ticker"]] if r["kalshi_ticker"] else []
        row = {"snapshot": w, "cluster_id": r["cluster_id"], "story_id": r["story_id"] or None, "title": r["display_title"],
               "why_it_matters": r["why_it_matters"], "top_headline": c["top_headline"], "outlets": c["outlets"],
               "gdelt_outlets": c.get("gdelt_outlets"), "heat": C.heat(c), "peak_day": c.get("peak_day"),
               "peak_vs_prior": c.get("peak_vs_prior"), "first_seen": c["first_seen"], "last_seen": c["last_seen"],
               "top_sources": srcs[:TOP_SOURCES], "sources_count": len(srcs), "all_sources": srcs,
               "risk_family": r["risk_family"], "risk_subfamily": r["risk_subfamily"] or None, "line_tag": r["line_tag"],
               "related_card_ids": _split(r["related_card_ids"]), "kalshi_ticker": r["kalshi_ticker"] or None,
               "kalshi": kalshi_for(odds, w, tickers), "added_by": r["added_by"], "added_on": r["added_on"]}
        rows.append(row)
        extras[(w, r["cluster_id"])] = {"outlet_names": set(c.get("outlet_names") or []), "gdelt_domains": set(c.get("gdelt_domains") or [])}
    rows.sort(key=lambda x: (x["snapshot"], -x["heat"], x["cluster_id"]))
    return rows, extras


def row_date(r: dict) -> str:
    return r["peak_day"] or r["last_seen"]


def in_window(r: dict, snapshot: str, rng: str) -> bool:
    end = date.fromisoformat(snapshot) + timedelta(days=6)
    if r["snapshot"] > snapshot or row_date(r) > end.isoformat():
        return False
    days = RANGES[rng]
    if days == 0:
        return r["snapshot"] == snapshot
    if days is None:
        return True
    return row_date(r) >= (end - timedelta(days=days - 1)).isoformat()


def same_story(a: dict, b: dict, stop) -> bool:
    if a["story_id"] and a["story_id"] == b["story_id"]:
        return True
    return any(C.jaccard(C.words(a[k], stop), C.words(b[k], stop)) >= STORY_OVERLAP for k in ("top_headline", "title"))


def merge_stories(rows: list[dict], extras: dict, odds: list[dict], snapshot: str, settings: dict) -> list[dict]:
    stop = C.stop_set(settings)
    uf = C.UnionFind(len(rows))
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            if same_story(rows[i], rows[j], stop):
                uf.union(i, j)
    groups = {}
    for i in range(len(rows)):
        groups.setdefault(uf.find(i), []).append(rows[i])
    tiles = []
    al = settings.get("outlet_aliases", {})
    for g in groups.values():
        g.sort(key=lambda r: (r["snapshot"], row_date(r), r["cluster_id"]))
        latest = g[-1]
        ex = [extras.get((r["snapshot"], r["cluster_id"]), {}) for r in g]
        outlets = set().union(*(e.get("outlet_names", set()) for e in ex)) if ex else set()
        domains = set().union(*(e.get("gdelt_domains", set()) for e in ex)) if ex else set()
        n_out = len(outlets) or max(r["outlets"] for r in g)
        n_gd = len(domains) if domains else (max((r["gdelt_outlets"] or 0) for r in g) if any(r["gdelt_outlets"] is not None for r in g) else None)
        with_pvp = [r for r in g if r["peak_vs_prior"] is not None]
        top_pvp = max(with_pvp, key=lambda r: (r["peak_vs_prior"], r["snapshot"])) if with_pvp else None
        srcs = g[0]["all_sources"] if len(g) == 1 else rank_merged_sources([r["all_sources"] for r in g], al)
        tickers = [r["kalshi_ticker"] for r in reversed(g) if r["kalshi_ticker"]]
        dates = sorted(row_date(r) for r in g)
        tiles.append({"key": "|".join(f"{r['snapshot']}:{r['cluster_id']}" for r in g), "story_id": latest["story_id"],
                      "title": latest["title"], "why_it_matters": latest["why_it_matters"], "outlets": n_out, "gdelt_outlets": n_gd,
                      "heat": max(n_out, n_gd or 0), "peak_vs_prior": top_pvp["peak_vs_prior"] if top_pvp else None,
                      "peak_vs_prior_day": top_pvp["peak_day"] if top_pvp else None, "date_from": dates[0], "date_to": dates[-1],
                      "weeks": sorted({r["snapshot"] for r in g}), "cluster_ids": [r["cluster_id"] for r in g],
                      "risk_family": latest["risk_family"], "risk_subfamily": latest["risk_subfamily"], "line_tag": latest["line_tag"],
                      "related_card_ids": list(dict.fromkeys(c for r in reversed(g) for c in r["related_card_ids"])),
                      "top_sources": srcs[:TOP_SOURCES], "sources_count": len(srcs), "all_sources": srcs,
                      "kalshi": kalshi_for(odds, snapshot, tickers)})
    tiles.sort(key=lambda t: (-t["heat"], t["peak_vs_prior"] is None, -(t["peak_vs_prior"] or 0), -int(t["date_to"].replace("-", "")), t["key"]))
    return tiles[:MAX_TILES]


def strip(rows, extras, odds, weeks, settings) -> list[dict]:
    out = []
    for w in sorted(weeks, reverse=True):
        end = date.fromisoformat(w) + timedelta(days=6)
        for rng, days in RANGES.items():
            mine = [r for r in rows if in_window(r, w, rng)]
            tiles = merge_stories(mine, extras, odds, w, settings) if mine else []
            start = w if days == 0 else None if days is None else (end - timedelta(days=days - 1)).isoformat()
            out.append({"snapshot": w, "range": rng, "window_start": start, "window_end": end.isoformat(), "tiles": tiles})
    return out


def export(weeks, odds, card_ids=None, approved_path=None, root=None, watchlist_path=None, settings=None):
    """(headlines rows, headline_strip). Raises ValueError when the approvals file breaks a rule."""
    root = Path(root or C.DATA_DIR)
    settings = settings or C.load_settings()
    approved = A.load(approved_path or A.APPROVED)
    errs = A.errors(approved, card_ids, A.watchlist_tickers(watchlist_path), lambda w: A.candidate_ids(w, root))
    if errs:
        raise ValueError(f"{approved_path or A.APPROVED}: " + "; ".join(errs))
    rows, extras = build_rows(set(weeks), odds, approved, root, settings)
    return rows, strip(rows, extras, odds, weeks, settings)
