#!/usr/bin/env python3
"""Check a Risk Horizon output file before committing it.

Usage: python3 docs/data/validate_output.py docs/data/risk_output.json [--playbook <card_playbook.csv>]
Exit code 0 = OK, 1 = errors found. Standard library only.
"""
import csv
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

LINES = {"FICC", "ECS", "RDS", "WIS", "ITP", "Asset Services", "DAS", "DDA", "Data Services", "Consulting"}
ALL_LINES = "All"        # business_line of DTCC-wide cards (card_lines.csv): shown only in the Across DTCC view
# DTCC risk taxonomy (display fields only): the 12 families, and the families with sub-families
FAMILIES = ["Business Continuity", "Cybersecurity and Information Protection", "Information Technology", "Data Management",
            "Processing and Operations", "Clearing and Settlement Financial Risks", "Corporate Financial", "Model",
            "Legal and Regulatory Compliance", "Third Party Risk", "Human Capital and People", "Strategic"]
SUBFAMILIES = {"Clearing and Settlement Financial Risks": {"Credit", "Liquidity", "Margin and Collateral"},
               "Strategic": {"AI adoption"}}
FAMILY_COVERAGE = {"monitored", "chain_in_development", "not_externally_monitored"}
STATUSES = {"scored", "news_not_scanned", "data_incomplete", "no_relevant_news"}
UNSCORED = {"news_not_scanned", "data_incomplete", "no_relevant_news"}   # shock may be null only for these
COVERAGE = {"manual_register_only", "headline_level_ai_screen"}           # snapshots[].news_coverage (Amendment F1)
ANALYSIS_FIELDS = ("so_what", "so_now_what")                 # null only while analysis_status is pending_llm / pending_review
ANALYSIS_STATUSES = {"pending_llm", "pending_review", "template", "ai_reviewed"}
_NC_PATH = Path(__file__).resolve().parents[2] / "Capstone_Project/validation/narrative_checks.py"
NC = None
if _NC_PATH.exists():                                         # word limits, banned phrases, fixed texts (standard library)
    _spec = importlib.util.spec_from_file_location("narrative_checks", _NC_PATH)
    NC = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(NC)
_FC_PATH = Path(__file__).resolve().parents[2] / "Capstone_Project/validation/card_front_checks.py"
FC = None
if _FC_PATH.exists():                                         # card front limits, fixed texts, reviewed playbook (standard library)
    _fspec = importlib.util.spec_from_file_location("card_front_checks", _FC_PATH)
    FC = importlib.util.module_from_spec(_fspec); _fspec.loader.exec_module(FC)
PLAYBOOK = Path(__file__).resolve().parents[2] / "Capstone_Project/data/narratives/card_playbook.csv"
FRONT_STATUSES = {"none", "pending_review", "template", "ai_reviewed"}
FRONT_TEXT = ("front_headline", "front_what_happened", "front_so_what", "front_so_now_what", "front_action_id")


def load_playbook(path=None):
    """card_id -> reviewed playbook ({chain_short, actions}) as the export uses it, or None when not checkable."""
    path = Path(path) if path else PLAYBOOK
    if FC is None or not path.exists():
        return None
    with path.open(newline="", encoding="utf-8") as f:
        rows = {r["card_id"]: FC.effective_playbook(r) for r in csv.DictReader(f)}
    return {k: v for k, v in rows.items() if v}


def front_errors(it, playbook):
    """Card front layer (front_* fields): published text only when reviewed, within limits and from the reviewed playbook."""
    errs = []
    fs = it.get("front_status")
    if fs is None:
        return errs
    if fs not in FRONT_STATUSES:
        return [f"front_status '{fs}' is not one of {sorted(FRONT_STATUSES)}"]
    status = it.get("status") or "scored"
    labelled = bool(it.get("front_review_label")) or bool(it.get("front_ai_fields"))
    chain = it.get("front_chain_short")
    if chain is not None:
        if not (isinstance(chain, list) and len(chain) == 3 and all(isinstance(c, str) and c.strip() for c in chain)):
            errs.append("front_chain_short must be a list of 3 labels or null")
        elif FC is not None and any(FC.words(c) > FC.CHAIN_WORDS for c in chain):
            errs.append(f"front_chain_short label over {FC.CHAIN_WORDS if FC else 6} words")
        elif playbook is not None and (playbook.get(it.get("card_id")) or {}).get("chain_short") != chain:
            errs.append("front_chain_short is not the reviewed card_playbook.csv text")
    if not isinstance(it.get("front_sources_line"), str):
        errs.append("front_sources_line must be a string")
    if fs in ("none", "pending_review"):
        if any(it.get(k) is not None for k in FRONT_TEXT):
            errs.append(f"front text published but front_status is {fs} (unreviewed front text is never published)")
        if labelled:
            errs.append(f"front_status {fs} must not carry an AI front label")
    elif fs == "template":
        if status == "scored":
            errs.append("a scored record cannot have template front text")
        if it.get("front_headline") != it.get("title"):
            errs.append("template front headline must be the card name")
        if FC is not None and it.get("front_what_happened") != FC.TEMPLATE_WHAT_HAPPENED.get(status):
            errs.append("template front what_happened differs from the fixed text")
        if any(it.get(k) is not None for k in ("front_so_what", "front_so_now_what", "front_action_id")):
            errs.append("template front has no so what / so now what")
        if labelled:
            errs.append("template front text must not be marked AI-drafted")
    elif fs == "ai_reviewed":
        if status != "scored":
            errs.append("only scored records can have AI front text")
        if FC is not None and it.get("front_review_label") != FC.FRONT_REVIEW_LABEL:
            errs.append(f"ai_reviewed front needs front_review_label '{FC.FRONT_REVIEW_LABEL}'")
        if not {"front_headline", "front_so_what", "front_so_now_what"} <= set(it.get("front_ai_fields") or []):
            errs.append("ai_reviewed front must list its fields in front_ai_fields")
        if any(not isinstance(it.get(k), str) or not it[k].strip() for k in FRONT_TEXT):
            errs.append("ai_reviewed front needs headline, what_happened, so_what, so_now_what and action_id")
        elif FC is not None:
            for k, limit, one in (("front_headline", 10, False), ("front_what_happened", 20, True), ("front_so_what", 20, True),
                                  ("front_so_now_what", FC.ACTION_WORDS, False)):
                if FC.words(it[k]) > limit or (one and FC.NC.sentences(it[k]) > 1):
                    errs.append(f"{k} exceeds {'1 sentence / ' if one else ''}{limit} words")
                if FC.NC.BANNED.search(it[k]):
                    errs.append(f"{k} contains a banned phrase")
            for k in ("front_headline", "front_so_what"):
                if FC.JARGON.search(it[k]):
                    errs.append(f"{k} contains percentiles, scores or jargon ('{FC.JARGON.search(it[k]).group(0)}')")
            if playbook is not None:
                pb = playbook.get(it.get("card_id"))
                if pb is None or pb["actions"].get(it["front_action_id"]) != it["front_so_now_what"]:
                    errs.append("front_so_now_what is not a reviewed card_playbook.csv action of this card")
    return errs


def news_display_errors(it):
    """related_news_display (display order of related_news): every item exactly once, at most 5 at the top and listed
    first (more only when more items are pinned), pinned items first, never an excluded or labelled item at the top
    unless it is pinned (cited by the reviewed card front)."""
    disp = it.get("related_news_display")
    if disp is None:
        return []
    rel = it.get("related_news") or []
    if not isinstance(disp, list) or not all(isinstance(e, dict) and isinstance(e.get("index"), int) for e in disp):
        return ["related_news_display must be a list of {index, top, ...}"]
    errs = []
    if sorted(e["index"] for e in disp) != list(range(len(rel))):
        errs.append("related_news_display must list every related_news item exactly once")
    tops = [n for n, e in enumerate(disp) if e.get("top")]
    pinned = sum(bool(e.get("pinned")) for e in disp)
    if len(tops) > max(5, pinned) or tops != list(range(len(tops))):
        errs.append("related_news_display: at most 5 top items, listed first")
    if any(e.get("top") and (e.get("excluded") or e.get("label")) and not e.get("pinned") for e in disp):
        errs.append("related_news_display: an excluded or labelled item is in the top (allowed only when pinned)")
    if any(e.get("pinned") and not e.get("top") for e in disp) or [e.get("pinned") for e in disp] != sorted((bool(e.get("pinned")) for e in disp), reverse=True):
        errs.append("related_news_display: pinned items must be top items listed first")
    return errs


MARKET_AGREEMENT = {"agrees", "disagrees", "split", "no_lean", "auto_matched", "analyst_mapped"}
MARKET_FACTOR_RANGE = (0.75, 1.25)      # prediction_markets/config/topics.json factor_range (hype x market stays in this band)


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def market_errors(it):
    """Prediction-market box (market_view, display) and shock_adjusted (export --apply-market-factor only).
    With the factor off (no market_view, or market_view.applied false) a shock_adjusted that differs from shock is
    rejected; with it on, shock_adjusted must be min(5, shock x factor) on an event-scored card."""
    errs, mv, sa = [], it.get("market_view"), it.get("shock_adjusted")
    if mv is not None:
        if not isinstance(mv, dict) or not isinstance(mv.get("ok"), bool):
            return ["market_view must be an object with a boolean ok"]
        if not isinstance(mv.get("applied", False), bool):
            errs.append("market_view.applied must be true or false")
        f = mv.get("factor", 1.0)
        if not _num(f) or not MARKET_FACTOR_RANGE[0] <= f <= MARKET_FACTOR_RANGE[1]:
            errs.append(f"market_view.factor must be a number in [{MARKET_FACTOR_RANGE[0]}, {MARKET_FACTOR_RANGE[1]}]")
        if mv.get("match") == "auto" and f != 1.0:
            errs.append("market_view: a subject match (match auto) is box only; factor must be 1.0")
        if mv.get("agreement") == "analyst_mapped" and (f != 1.0 or mv.get("applied") is not False):
            errs.append("market_view: an analyst-mapped (watchlist) box is box only; factor must be 1.0 and applied false")
        if mv.get("as_of") and not is_date(mv["as_of"]):
            errs.append("market_view.as_of is not ISO 8601")
        if mv["ok"]:
            if mv.get("agreement") not in MARKET_AGREEMENT:
                errs.append(f"market_view.agreement '{mv.get('agreement')}' is not one of {sorted(MARKET_AGREEMENT)}")
            rows = mv.get("rows") if mv.get("rows") else [mv]
            ar = mv.get("analyst_rows")
            if ar is not None and not (isinstance(ar, int) and not isinstance(ar, bool) and 0 <= ar <= (len(rows) if isinstance(rows, list) else 0)):
                errs.append("market_view.analyst_rows must be a whole number no larger than the number of rows")
            if not isinstance(rows, list) or not 1 <= len(rows) <= 3:
                errs.append("market_view.rows must list 1 to 3 markets")
            else:
                for k, r in enumerate(rows):
                    if not isinstance(r, dict) or not r.get("question") or not _num(r.get("p_yes")) or not 0 <= r["p_yes"] <= 1:
                        errs.append(f"market_view.rows[{k}] needs a question and p_yes in [0, 1]")
                    elif r.get("url") and not str(r["url"]).startswith(("https://", "http://")):
                        errs.append(f"market_view.rows[{k}].url must be http(s)")
    applied = isinstance(mv, dict) and mv.get("applied") is True
    shock = it.get("shock")
    if not applied:
        if sa is not None and sa != shock:
            errs.append(f"shock_adjusted {sa} differs from shock {shock} but the market factor is not applied")
    else:
        if "event" not in (it.get("S_source") or ""):
            errs.append("market factor applied to a card whose shock does not come from an event")
        if not _num(shock) or not _num(sa) or not _num(mv.get("factor")):
            errs.append("market factor applied but shock, shock_adjusted or factor is missing")
        elif sa != round(min(5.0, shock * mv["factor"]), 1):
            errs.append(f"shock_adjusted {sa} is not min(5, shock {shock} x factor {mv['factor']})")
    return errs


EVENT_KINDS = {"Reviewed event", "Hand-entered event", "AI-classified event (not reviewed)"}


def event_source_errors(it):
    """Register-event sources (one per source, http(s) links, an outlet label) and the "Signal this week" event line
    (no raw URLs in the text, a known event kind)."""
    errs, seen = [], set()
    srcs = it.get("event_sources")
    if srcs is not None:
        if not isinstance(srcs, list):
            return ["event_sources must be a list"]
        for k, s in enumerate(srcs):
            if not isinstance(s, dict) or not str(s.get("outlet") or "").strip() or not str(s.get("url", "")).startswith(("https://", "http://")):
                errs.append(f"event_sources[{k}] needs an outlet and an http(s) url")
            elif s["url"] in seen:
                errs.append(f"event_sources[{k}]: url listed twice")
            elif ";" in s["outlet"]:
                errs.append(f"event_sources[{k}]: outlet is a joined list ('{s['outlet'][:40]}')")
            else:
                seen.add(s["url"])
    sig = it.get("event_signal")
    if sig is not None:
        if not isinstance(sig, dict) or sig.get("kind") not in EVENT_KINDS or not sig.get("event_id"):
            errs.append(f"event_signal needs a kind in {sorted(EVENT_KINDS)} and an event_id")
        if "http://" in (it.get("what_happened") or "") or "https://" in (it.get("what_happened") or ""):
            errs.append("what_happened contains a raw URL")
    if ";" in (it.get("front_sources_line") or ""):
        errs.append("front_sources_line contains a joined outlet list (';')")
    return errs


BIG_MOVE_PTS = 15.0
PLACEMENTS = {"card", "horizon", "both"}


def _lines_ok(lines):
    return isinstance(lines, list) and (lines == [ALL_LINES] or (bool(lines) and all(x in LINES for x in lines)))


def big_move_rule(p, p7, ch):
    """Same rule as prediction_markets/watchlist.py: |7-day change| >= 15 points or the probability crossed 50%."""
    if ch is None and _num(p) and _num(p7):
        ch = (p - p7) * 100
    if _num(ch) and abs(ch) >= BIG_MOVE_PTS - 1e-9:
        return True
    return _num(p) and _num(p7) and (p >= 0.5) != (p7 >= 0.5)


def horizon_errors(data, snap_ids):
    """week_as_of, scheduled and market_odds (display only, never used in scoring), when present."""
    errs = []
    as_of = {}
    for r in data.get("week_as_of") or []:
        as_of[r.get("snapshot")] = r.get("as_of")
        if r.get("snapshot") not in snap_ids or not is_date(r.get("as_of")):
            errs.append(f"week_as_of: {r.get('snapshot')}: needs a listed snapshot and an ISO as_of date")
        elif r.get("kalshi_as_of_utc") and not is_date(r["kalshi_as_of_utc"]):
            errs.append(f"week_as_of: {r.get('snapshot')}: kalshi_as_of_utc is not ISO 8601")
    for n, s in enumerate(data.get("scheduled") or []):
        tag = f"scheduled[{n}] ({s.get('title')})"
        w = s.get("snapshot")
        if w not in snap_ids:
            errs.append(f"{tag}: snapshot {w} is not listed")
            continue
        if not is_date(s.get("date")) or not is_date(s.get("as_of")):
            errs.append(f"{tag}: date and as_of must be ISO dates"); continue
        d, a = datetime.fromisoformat(s["date"]).date(), datetime.fromisoformat(s["as_of"]).date()
        if as_of and s["as_of"] != as_of.get(w):
            errs.append(f"{tag}: as_of differs from week_as_of for {w}")
        if d < a:
            errs.append(f"{tag}: dated before the week's as-of date {a} (must be dropped)")
        if s.get("days_left") != (d - a).days:
            errs.append(f"{tag}: days_left must be {(d - a).days} (counted from {a})")
        try:
            limit = a.replace(year=a.year + 1)
        except ValueError:
            limit = a.replace(year=a.year + 1, day=28)
        if s.get("beyond_12m") is not (d > limit):
            errs.append(f"{tag}: beyond_12m must be {d > limit}")
        if not _lines_ok(s.get("business_lines")):
            errs.append(f"{tag}: business_lines must be [All] or dashboard lines")
        errs.extend(f"{tag}: {e}" for e in family_errors(s.get("risk_family"), s.get("risk_subfamily")))
    seen = set()
    for n, r in enumerate(data.get("market_odds") or []):
        tag = f"market_odds[{n}] ({r.get('market_ticker')}, {r.get('snapshot')})"
        w = r.get("snapshot")
        if w not in snap_ids:
            errs.append(f"{tag}: snapshot is not listed"); continue
        if (w, r.get("market_ticker")) in seen:
            errs.append(f"{tag}: listed twice for the week")
        seen.add((w, r.get("market_ticker")))
        if not is_date(r.get("as_of_utc")):
            errs.append(f"{tag}: as_of_utc is not ISO 8601")
        else:                                       # the week's own prices: Sunday close of that week, never another week
            end = datetime.fromisoformat(w).date()
            got = datetime.fromisoformat(r["as_of_utc"].replace("Z", "+00:00")).date()
            if not 6 <= (got - end).days <= 7:
                errs.append(f"{tag}: as_of_utc {r['as_of_utc']} is not the end of the week of {w}")
        for k in ("prob_as_of", "prob_7d_before"):
            if r.get(k) is not None and not (_num(r[k]) and 0 <= r[k] <= 1):
                errs.append(f"{tag}: {k} must be in [0, 1] or null")
        if r.get("big_move") is not bool(big_move_rule(r.get("prob_as_of"), r.get("prob_7d_before"), r.get("change_7d_pts"))):
            errs.append(f"{tag}: big_move does not follow the rule (|change| >= 15 pts either way, or crossed 50%)")
        if r.get("kalshi_url") and not str(r["kalshi_url"]).startswith(("https://", "http://")):
            errs.append(f"{tag}: kalshi_url must be http(s)")
        errs.extend(f"{tag}: {e}" for e in family_errors(r.get("risk_family"), r.get("risk_subfamily")))
        if not _lines_ok(r.get("business_lines")):
            errs.append(f"{tag}: business_lines must be [All] or dashboard lines")
        if r.get("placement") not in PLACEMENTS:
            errs.append(f"{tag}: placement must be one of {sorted(PLACEMENTS)}")
        elif r["placement"] in ("card", "both") and not r.get("related_card_ids"):
            errs.append(f"{tag}: placement {r['placement']} needs a related card")
        if r.get("approved") != "Y" and r.get("draft") is not True:
            errs.append(f"{tag}: not approved, so it must be marked draft")
    return errs


HEADLINE_RANGES = {"week": 0, "30": 30, "90": 90, "all": None}
HEADLINE_LINE_TAGS = LINES | {"DTCC-wide"}
HEADLINE_TIERS = {"official", "major_media", "other"}


def _week_end(w):
    from datetime import timedelta
    return (datetime.fromisoformat(w).date() + timedelta(days=6)).isoformat()


def _headline_common(tag, h):
    errs = []
    if not isinstance(h.get("title"), str) or not h["title"].strip() or len(h["title"].split()) > 10:
        errs.append(f"{tag}: title must be 1-10 words")
    if not isinstance(h.get("why_it_matters"), str) or not h["why_it_matters"].strip():
        errs.append(f"{tag}: why_it_matters is empty")
    if not (isinstance(h.get("outlets"), int) and h["outlets"] >= 0):
        errs.append(f"{tag}: outlets must be an integer >= 0")
    if h.get("gdelt_outlets") is not None and not (isinstance(h["gdelt_outlets"], int) and h["gdelt_outlets"] >= 0):
        errs.append(f"{tag}: gdelt_outlets must be an integer >= 0 or null")
    if h.get("peak_vs_prior") is not None and not (_num(h["peak_vs_prior"]) and h["peak_vs_prior"] >= 0):
        errs.append(f"{tag}: peak_vs_prior must be a number >= 0 or null")
    errs.extend(f"{tag}: {e}" for e in family_errors(h.get("risk_family"), h.get("risk_subfamily")))
    if h.get("line_tag") not in HEADLINE_LINE_TAGS:
        errs.append(f"{tag}: line_tag must be a dashboard line or DTCC-wide")
    top = h.get("top_sources") or []
    if len(top) > 5:
        errs.append(f"{tag}: at most 5 top_sources")
    for s in top + (h.get("all_sources") or []):
        if not (s.get("outlet") and s.get("headline") and str(s.get("url", "")).startswith(("https://", "http://"))):
            errs.append(f"{tag}: each source needs outlet, headline and an http(s) url"); break
        if s.get("tier") not in HEADLINE_TIERS:
            errs.append(f"{tag}: source tier must be one of {sorted(HEADLINE_TIERS)}"); break
    ranks = [{"official": 0, "major_media": 1, "other": 2}.get(s.get("tier"), 9) for s in top]
    if ranks != sorted(ranks):
        errs.append(f"{tag}: top_sources must be ranked official, then major media, then other")
    k = h.get("kalshi")
    if k is not None and not (_num(k.get("prob_as_of")) and 0 <= k["prob_as_of"] <= 1 and k.get("market_ticker")):
        errs.append(f"{tag}: kalshi needs market_ticker and prob_as_of in [0, 1]")
    return errs


def headline_errors(data, snap_ids):
    """headlines / headline_strip ("In the headlines", display only, never used in scoring), when present."""
    errs, per_week = [], {}
    odds = {(r.get("snapshot"), r.get("market_ticker")) for r in data.get("market_odds") or []}
    for n, h in enumerate(data.get("headlines") or []):
        tag = f"headlines[{n}] ({h.get('snapshot')}, {h.get('cluster_id')})"
        w = h.get("snapshot")
        if w not in snap_ids:
            errs.append(f"{tag}: snapshot is not listed"); continue
        per_week[w] = per_week.get(w, 0) + 1
        errs.extend(_headline_common(tag, h))
        for d in ("peak_day", "first_seen", "last_seen"):
            if h.get(d) and not (w <= h[d] <= _week_end(w)):
                errs.append(f"{tag}: {d} {h[d]} is outside the week of {w}")
        k = h.get("kalshi")
        if k is not None and (k.get("snapshot") != w or (w, k.get("market_ticker")) not in odds):
            errs.append(f"{tag}: kalshi must be that week's own market_odds price")
    for w, k in per_week.items():
        if k > 5:
            errs.append(f"headlines: {k} approved headlines in the week of {w} (at most 5)")
    for n, e in enumerate(data.get("headline_strip") or []):
        tag = f"headline_strip[{n}] ({e.get('snapshot')}, {e.get('range')})"
        w = e.get("snapshot")
        if w not in snap_ids or e.get("range") not in HEADLINE_RANGES:
            errs.append(f"{tag}: needs a listed snapshot and a range in {sorted(HEADLINE_RANGES)}"); continue
        if e.get("window_end") != _week_end(w):
            errs.append(f"{tag}: window_end must be the snapshot's Sunday {_week_end(w)}")
        tiles = e.get("tiles") or []
        if len(tiles) > 5:
            errs.append(f"{tag}: at most 5 tiles")
        for t_n, t in enumerate(tiles):
            ttag = f"{tag} tile {t_n}"
            errs.extend(_headline_common(ttag, t))
            if not (t.get("date_from") and t.get("date_to") and t["date_from"] <= t["date_to"] <= _week_end(w)):
                errs.append(f"{ttag}: date_from <= date_to <= the snapshot's Sunday")
            elif e.get("window_start") and t["date_from"] < e["window_start"]:
                errs.append(f"{ttag}: dated before the window start {e['window_start']}")
            if any(x > w for x in t.get("weeks") or []):
                errs.append(f"{ttag}: includes a week after the snapshot")
            if e["range"] == "week" and (t.get("weeks") or []) != [w]:
                errs.append(f"{ttag}: the selected-week strip may only use that week")
            k = t.get("kalshi")
            if k is not None and (k.get("snapshot") != w or (w, k.get("market_ticker")) not in odds):
                errs.append(f"{ttag}: kalshi must be the selected week's own market_odds price")
        heats = [t.get("heat") for t in tiles]
        if heats != sorted(heats, reverse=True):
            errs.append(f"{tag}: tiles must be ordered by heat")
    return errs


# Business-line rows per card (scoring v1.3), including the FICC and ECS rows of cross-entity (XE-) cards
CARD_LINES = Path(__file__).resolve().parents[2] / "Capstone_Project/results/scoring/v1.3_indicator/config/card_lines.csv"


def load_card_lines():
    """(card_id, business_line) -> (record id, risk_family, risk_subfamily or None)."""
    if not CARD_LINES.exists():
        return None
    rows = {}
    with CARD_LINES.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rid = r["card_id"].lower() + (f"-{r['id_suffix']}" if r["id_suffix"] else "")
            rows[(r["card_id"], r["business_line"])] = (rid, (r.get("risk_family") or "").strip(), (r.get("risk_subfamily") or "").strip() or None)
    return rows


def family_errors(fam, sub):
    """risk_family must be one of the 12 DTCC families; risk_subfamily only where SUBFAMILIES allows it
    (Clearing and Settlement Financial Risks: Credit / Liquidity / Margin and Collateral; Strategic: AI adoption)."""
    if fam not in FAMILIES:
        return [f"risk_family '{fam}' is not one of the 12 DTCC risk families"]
    if sub in (None, ""):
        return []
    if fam not in SUBFAMILIES:
        return [f"risk_subfamily '{sub}' is not allowed for {fam} (sub-families exist only for {' and '.join(SUBFAMILIES)})"]
    if sub not in SUBFAMILIES[fam]:
        return [f"risk_subfamily '{sub}' is not one of {sorted(SUBFAMILIES[fam])}"]
    return []


def family_table_errors(data):
    """Top-level risk_families (coverage strip) and events tables, when present. Both are derived from the items in the same
    export run; a mismatch with the items (e.g. a cut-down test file) is a warning, the taxonomy rules are errors."""
    errs, warns = [], []
    items = data.get("items", [])
    table = data.get("risk_families")
    if table is not None:
        names = [r.get("family") for r in table if isinstance(r, dict)]
        if sorted(n for n in names if n) != sorted(FAMILIES) or len(names) != len(table):
            errs.append("risk_families must list the 12 DTCC families exactly once")
        orders = [r.get("display_order") for r in table if isinstance(r, dict)]
        if orders != sorted(orders) or len(set(orders)) != len(orders) or not all(isinstance(o, int) for o in orders):
            errs.append("risk_families: display_order must be distinct whole numbers, listed in order")
        for r in table if isinstance(table, list) else []:
            if not isinstance(r, dict):
                continue
            fam, cov = r.get("family"), r.get("coverage")
            if cov not in FAMILY_COVERAGE:
                errs.append(f"risk_families: {fam}: coverage '{cov}' is not one of {sorted(FAMILY_COVERAGE)}")
            if not str(r.get("short_label") or "").strip():
                errs.append(f"risk_families: {fam}: short_label is empty")
            mine = [i for i in items if i.get("risk_family") == fam]
            if mine and cov != "monitored":
                errs.append(f"risk_families: {fam} has cards but coverage is '{cov}' (must be monitored)")
            if cov == "monitored" and not mine:
                warns.append(f"risk_families: {fam} is monitored but has no card")
            want = {}
            for i in mine:
                w = want.setdefault(i.get("snapshot"), {})
                w[i.get("business_line")] = w.get(i.get("business_line"), 0) + 1
            for s in r.get("subfamilies") or []:
                if not isinstance(s, dict) or s.get("name") not in SUBFAMILIES.get(fam, set()):
                    errs.append(f"risk_families: {fam}: sub-family {s.get('name') if isinstance(s, dict) else s!r} is not allowed")
            got = {w: {l: n for l, n in c.items() if n} for w, c in (r.get("cards") or {}).items()}
            if {w: c for w, c in got.items() if c} != want:
                warns.append(f"risk_families: {fam}: card counts per week and business line do not match the items")
    events = data.get("events")
    if events is not None:
        by_item = {(i.get("id"), i.get("snapshot")): i for i in items}
        for e in events:
            tag = f"events ({e.get('event_id')}, {e.get('snapshot')})"
            attached = [i for i in items if i.get("snapshot") == e.get("snapshot")
                        and any(x.get("event_id") == e.get("event_id") for x in (i.get("event_manual") or {}).get("events") or [])]
            if sorted(i.get("id") for i in attached) != sorted(e.get("record_ids") or []) or not all((r, e.get("snapshot")) in by_item for r in e.get("record_ids") or []):
                warns.append(f"{tag}: record_ids must be the cards the event is attached to")
            if set(e.get("risk_families") or []) != {i.get("risk_family") for i in attached}:
                warns.append(f"{tag}: risk_families must be the families of every card the event is attached to")
    return errs, warns


def is_date(s):
    try:
        datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def score_ok(v, allow_none=False):
    if v is None:
        return allow_none
    return isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= 5


def main(path, playbook_path=None):
    errors, warnings = [], []
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    snaps = data.get("snapshots", [])
    snap_ids = set()
    for n, s in enumerate(snaps):
        if not s.get("id"):
            errors.append(f"snapshots[{n}]: missing id")
        elif not is_date(s.get("date", s["id"])):
            errors.append(f"snapshots[{n}]: date is not ISO (YYYY-MM-DD)")
        snap_ids.add(s.get("id"))
        if "news_coverage" in s and s["news_coverage"] not in COVERAGE:
            errors.append(f"snapshots[{n}]: news_coverage '{s['news_coverage']}' is not one of {sorted(COVERAGE)}")
    coverage = {s.get("id"): s.get("news_coverage", "manual_register_only") for s in snaps}

    playbook = load_playbook(playbook_path)
    card_lines = load_card_lines()
    if card_lines is None:
        warnings.append(f"{CARD_LINES} not found: card/business-line rows not checked")
    seen = set()
    for n, it in enumerate(data.get("items", [])):
        tag = f"items[{n}] ({it.get('id', '?')})"
        for k in ("id", "snapshot", "business_line", "title", "risk_family"):
            if not it.get(k):
                errors.append(f"{tag}: missing {k}")
        if it.get("snapshot") and it["snapshot"] not in snap_ids:
            warnings.append(f"{tag}: snapshot {it['snapshot']} not listed in snapshots (page will add it)")
        if it.get("business_line") and it["business_line"] not in LINES | {ALL_LINES}:
            errors.append(f"{tag}: business_line '{it['business_line']}' is not one of the 10 lines or All")
        if it.get("risk_family"):
            errors.extend(f"{tag}: {e}" for e in family_errors(it["risk_family"], it.get("risk_subfamily")))
        status = it.get("status")
        if status is not None and status not in STATUSES:
            errors.append(f"{tag}: status '{status}' is not one of {sorted(STATUSES)}")
        if not score_ok(it.get("shock"), allow_none=status in UNSCORED):
            errors.append(f"{tag}: shock must be an integer 1-5" + (" (null only when status is news_not_scanned or data_incomplete)"
                                                                     if it.get("shock") is None else ""))
        if status in UNSCORED and it.get("shock") is not None:
            errors.append(f"{tag}: status {status} must have shock null")
        cov = coverage.get(it.get("snapshot"), "manual_register_only")
        if status == "no_relevant_news" and cov != "headline_level_ai_screen":       # Amendment F2/F3
            errors.append(f"{tag}: no_relevant_news only in a week with news_coverage headline_level_ai_screen (this week: {cov})")
        if status == "news_not_scanned" and cov == "headline_level_ai_screen":
            errors.append(f"{tag}: news_not_scanned in a week the news screen covered; expected no_relevant_news")
        if status == "no_relevant_news" and it.get("show_on_main"):
            errors.append(f"{tag}: no_relevant_news must have show_on_main false")
        astatus = it.get("analysis_status")
        if astatus is not None and astatus not in ANALYSIS_STATUSES:
            errors.append(f"{tag}: analysis_status '{astatus}' is not one of {sorted(ANALYSIS_STATUSES)}")
        for k in ANALYSIS_FIELDS:
            if k in it and it[k] is None and astatus not in ("pending_llm", "pending_review"):
                errors.append(f"{tag}: {k} is null; allowed only when analysis_status is 'pending_llm' or 'pending_review'")
            elif it.get(k) is not None and not isinstance(it[k], str):
                errors.append(f"{tag}: {k} must be a string or null")
            elif it.get(k) is not None and astatus in ("pending_llm", "pending_review"):
                errors.append(f"{tag}: {k} has text but analysis_status is {astatus} (unreviewed text is never published)")
        ai_fields = set(it.get("ai_generated_fields") or [])
        if astatus == "ai_reviewed":
            if not {"so_what", "so_now_what"} <= ai_fields:
                errors.append(f"{tag}: ai_reviewed text must list so_what and so_now_what in ai_generated_fields")
            if it.get("narrative_review_label") != "AI-written, reviewed by analyst":
                errors.append(f"{tag}: ai_reviewed text needs narrative_review_label 'AI-written, reviewed by analyst'")
            if NC is not None:
                for k in ANALYSIS_FIELDS:
                    text = it.get(k) or ""
                    max_sent, max_words = NC.LIMITS[k]
                    if len(text.split()) > max_words or NC.sentences(text) > max_sent:
                        errors.append(f"{tag}: {k} exceeds {max_sent} sentences / {max_words} words")
                    if NC.BANNED.search(text):
                        errors.append(f"{tag}: {k} contains a banned phrase")
        if astatus == "template":
            if ai_fields & {"so_what", "so_now_what"}:
                errors.append(f"{tag}: template text must not be marked AI-generated")
            if NC is not None and (it.get("so_what"), it.get("so_now_what")) != (NC.TEMPLATE_SO_WHAT, NC.TEMPLATE_SO_NOW_WHAT):
                errors.append(f"{tag}: template text differs from the fixed template")
        if card_lines is not None and it.get("card_id"):
            row = card_lines.get((it["card_id"], it.get("business_line")))
            if row is None:
                errors.append(f"{tag}: card {it['card_id']} has no '{it.get('business_line')}' row in card_lines.csv")
            elif it.get("id") != row[0]:
                errors.append(f"{tag}: id should be '{row[0]}' for card {it['card_id']} on {it.get('business_line')}")
            elif (it.get("risk_family"), it.get("risk_subfamily") or None) != row[1:]:
                errors.append(f"{tag}: risk_family / risk_subfamily should be {row[1]!r} / {row[2]!r} (card_lines.csv)")
        if not score_ok(it.get("vulnerability"), allow_none=True):
            errors.append(f"{tag}: vulnerability must be an integer 1-5 or null (never 0)")
        if it.get("updated_at") and not is_date(it["updated_at"]):
            errors.append(f"{tag}: updated_at is not ISO 8601")
        key = (it.get("id"), it.get("snapshot"))
        if key in seen:
            errors.append(f"{tag}: duplicate id within snapshot {it.get('snapshot')}")
        seen.add(key)
        rel = it.get("related_news")
        if rel is not None:
            if not isinstance(rel, list):
                errors.append(f"{tag}: related_news must be a list")
            else:
                for k, n in enumerate(rel):
                    if not isinstance(n, dict) or not n.get("title") or not str(n.get("url", "")).startswith(("https://", "http://")):
                        errors.append(f"{tag}: related_news[{k}] needs a title and an http(s) url")
                    elif n.get("label") not in (None, "", "membership/onboarding"):
                        errors.append(f"{tag}: related_news[{k}] label '{n.get('label')}' is not a known label (Amendment G3)")
        ai_ev = it.get("ai_unreviewed_events")
        if ai_ev is not None and not (isinstance(ai_ev, list) and all(isinstance(x, str) for x in ai_ev)):
            errors.append(f"{tag}: ai_unreviewed_events must be a list of event ids")
        if ai_ev and it.get("ai_review_label") != "AI-classified, not reviewed":
            errors.append(f"{tag}: unreviewed AI events {ai_ev} but no 'AI-classified, not reviewed' label")
        errors.extend(f"{tag}: {e}" for e in front_errors(it, playbook))
        errors.extend(f"{tag}: {e}" for e in news_display_errors(it))
        errors.extend(f"{tag}: {e}" for e in market_errors(it))
        errors.extend(f"{tag}: {e}" for e in event_source_errors(it))
        if isinstance(it.get("market_view"), dict) and it["market_view"].get("applied") is True:
            warnings.append(f"{tag}: market factor applied (export ran with --apply-market-factor); the score uses shock_adjusted")
        tr = it.get("transmission")
        if tr is not None and not all(k in tr for k in ("event", "mechanism", "dtcc_process")):
            warnings.append(f"{tag}: transmission should have event, mechanism, dtcc_process")

    for line, entry in data.get("lines", {}).items():
        if line not in LINES:
            errors.append(f"lines: '{line}' is not one of the 10 lines")
        for k, r in enumerate((entry or {}).get("review") or []):
            if isinstance(r, dict) and r.get("risk_family"):
                errors.extend(f"lines.{line}.review[{k}]: {e}" for e in family_errors(r["risk_family"], r.get("risk_subfamily")))
    fe, fw = family_table_errors(data)
    errors.extend(fe); warnings.extend(fw)
    errors.extend(horizon_errors(data, snap_ids))
    errors.extend(headline_errors(data, snap_ids))

    for w in warnings:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    print(f"{len(data.get('items', []))} items, {len(snaps)} snapshots: "
          f"{'OK' if not errors else str(len(errors)) + ' error(s)'}")
    return 1 if errors else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    pb = None
    if "--playbook" in args:                                  # local tests: check against another card_playbook.csv
        i = args.index("--playbook"); pb = args[i + 1]; del args[i:i + 2]
    sys.exit(main(args[0] if args else "docs/data/risk_output.json", pb))
