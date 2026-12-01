"""'In the headlines' core: week bounds, headline words, noise filter, story clustering and heat. Pure functions,
standard library only, no network. Used by collect_headlines.py, headlines_export.py and the tests.

Separate from the card news pipeline (validation/google_news.py, data/events/...): own config (headlines/config/),
own outputs (data/headlines/<week>/), and nothing here is read by scoring.
"""
from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
CONFIG_DIR = HERE / "config"
SETTINGS = CONFIG_DIR / "settings.json"
QUERIES = CONFIG_DIR / "queries.json"
MANUAL_MERGES = CONFIG_DIR / "manual_merges.json"
DATA_DIR = PROJECT / "data" / "headlines"
ET = ZoneInfo("America/New_York")
TIER_RANK = {"official": 0, "major_media": 1, "other": 2}


def load_settings(path: Path = SETTINGS) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha(b: bytes | str) -> str:
    return hashlib.sha256(b.encode() if isinstance(b, str) else b).hexdigest()


# ------------------------------------------------------------------ week bounds (US Eastern)
def monday(week: str | date) -> date:
    d = date.fromisoformat(week) if isinstance(week, str) else week
    if d.weekday() != 0:
        raise ValueError(f"{d} is not a Monday")
    return d


def week_bounds(week: str | date) -> tuple[datetime, datetime]:
    """[Monday 00:00 ET, next Monday 00:00 ET): the week runs Monday 00:00 to Sunday 23:59:59 US Eastern."""
    m = monday(week)
    start = datetime.combine(m, time(0), tzinfo=ET)
    end = datetime.combine(m + timedelta(days=7), time(0), tzinfo=ET)
    return start, end


def in_week(ts: datetime, week: str | date) -> bool:
    start, end = week_bounds(week)
    return start <= ts < end


def week_over(week: str | date, now: datetime) -> bool:
    return now >= week_bounds(week)[1]


def utc_stamp(dt: datetime) -> str:
    """GDELT's YYYYMMDDHHMMSS in UTC."""
    return dt.astimezone(timezone.utc).strftime("%Y%m%d%H%M%S")


def search_query(query: str, week: str | date, pad_days: int = 1) -> str:
    """Google's after:/before: are whole dates (exclusive) in an unstated zone, so the search is padded by pad_days on
    each side; the strict ET bounds are applied to each item's pubDate afterwards."""
    m = monday(week)
    after = m - timedelta(days=1 + pad_days)
    before = m + timedelta(days=7 + pad_days)
    return f"{query} after:{after.isoformat()} before:{before.isoformat()}"


# ------------------------------------------------------------------ queries
def expand_queries(cfg: dict) -> list[tuple[str, str]]:
    """[(group, query)] from queries.json: plain lists, or every entity x every combine_with word."""
    out = []
    for group, g in cfg["groups"].items():
        for q in g.get("queries", []):
            out.append((group, q))
        for e in g.get("entities", []):
            for w in g.get("combine_with", []):
                out.append((group, f"{e} {w}"))
    seen, uniq = set(), []
    for gq in out:
        if gq[1].lower() not in seen:
            seen.add(gq[1].lower()); uniq.append(gq)
    return uniq


# ------------------------------------------------------------------ headline words
_STOP_CACHE: dict[int, frozenset] = {}


def stop_set(settings: dict) -> frozenset:
    """stop_words plus generic_words (stock, shares, market, falls, ...): words that join unrelated headlines."""
    k = id(settings)
    if k not in _STOP_CACHE:
        _STOP_CACHE[k] = frozenset(w.lower() for w in settings.get("stop_words", []) + settings.get("generic_words", []))
    return _STOP_CACHE[k]


def words(text: str, stop: frozenset | set = frozenset()) -> frozenset:
    """Lower-case words of 3+ letters minus stop words (possessive 's dropped: Nvidia's -> nvidia)."""
    t = (text or "").lower().replace("’", "'")
    t = re.sub(r"'s\b", "", t)
    return frozenset(w for w in re.findall(r"[a-z]+", t) if len(w) >= 3 and w not in stop)


def jaccard(a: frozenset, b: frozenset) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    return inter / (len(a) + len(b) - inter)


def _phrase_regex(p: str) -> re.Pattern:
    return re.compile(r"(?<![a-z0-9])" + re.escape(p.lower()).replace(r"\ ", r"[\s-]+") + r"(?:s|es|ed|d|ing)?(?![a-z0-9])")


def phrase_matcher(names: dict[str, list[str]] | list[str]):
    """Return f(text) -> set of matched names (entities: {name: [aliases]}; keywords: [words])."""
    items = names.items() if isinstance(names, dict) else ((k, [k]) for k in names)
    pats = [(name, [_phrase_regex(a) for a in aliases]) for name, aliases in items]

    def match(text: str) -> set[str]:
        t = (text or "").lower().replace("’", "'")
        return {name for name, rs in pats if any(r.search(t) for r in rs)}
    return match


# ------------------------------------------------------------------ outlets and tiers
def outlet_key(outlet: str, aliases: dict | None = None) -> str:
    k = re.sub(r"\s+", " ", (outlet or "").strip().lower())
    k = (aliases or {}).get(k, k)
    k = re.sub(r"^the ", "", k)
    k = re.sub(r"\.(com|org|net|co\.uk)$", "", k)
    return (aliases or {}).get(k, k)


def source_tier(outlet: str, outlet_url: str, settings: dict) -> str:
    t = settings["tiers"]
    host = (urllib.parse.urlparse(outlet_url or "").hostname or "").lower()
    if any(host == h or host.endswith("." + h) for h in t["official_hosts"]):
        return "official"
    al = settings.get("outlet_aliases", {})
    key = outlet_key(outlet, al)
    if key in {outlet_key(o, al) for o in t["official_outlets"]}:
        return "official"
    if key in {outlet_key(o, al) for o in t["major_media_outlets"]}:
        return "major_media"
    return "other"


# ------------------------------------------------------------------ noise filter
def compile_noise(settings: dict):
    n = settings.get("noise", {})
    title = [(cat, re.compile(p, re.I)) for cat, ps in n.get("title_patterns", {}).items() for p in ps]
    al = settings.get("outlet_aliases", {})
    outlets = {outlet_key(o, al): cat for cat, os_ in n.get("outlets", {}).items() for o in os_}

    def reason(title_text: str, outlet: str) -> str | None:
        cat = outlets.get(outlet_key(outlet, al))
        if cat:
            return f"{cat} (outlet)"
        for c, rx in title:
            if rx.search(title_text or ""):
                return c
        return None
    return reason


# ------------------------------------------------------------------ clustering
class UnionFind:
    def __init__(self, n: int):
        self.p = list(range(n))

    def find(self, x: int) -> int:
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a: int, b: int):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[max(ra, rb)] = min(ra, rb)


def annotate(articles: list[dict], settings: dict) -> list[dict]:
    """Add words / entities / keywords to each article (from its headline)."""
    stop = stop_set(settings)
    ent, kw = phrase_matcher(settings.get("entities", {})), phrase_matcher(settings.get("event_keywords", []))
    for a in articles:
        a["words"] = words(a["title"], stop)
        a["entities"] = ent(a["title"])
        a["keywords"] = kw(a["title"])
    return articles


def _jaccard_edges(articles, ids, uf, threshold, min_shared):
    index: dict[str, list[int]] = {}
    for p, i in enumerate(ids):
        for w in articles[i]["words"]:
            index.setdefault(w, []).append(p)
    for p, i in enumerate(ids):
        a = articles[i]["words"]
        seen = set()
        for w in a:
            for q in index[w]:
                if q <= p or q in seen:
                    continue
                seen.add(q)
                b = articles[ids[q]]["words"]
                if uf.find(p) != uf.find(q) and len(a & b) >= min_shared and jaccard(a, b) >= threshold - 1e-12:
                    uf.union(p, q)


def _components(ids, uf):
    groups: dict[int, list[int]] = {}
    for p, i in enumerate(ids):
        groups.setdefault(uf.find(p), []).append(i)
    return list(groups.values())


def cluster(articles: list[dict], threshold: float = 0.3, opts: dict | None = None, log: dict | None = None) -> list[list[int]]:
    """Connected components over two kinds of edge (all articles are of the same week):
    - headline word overlap: Jaccard >= threshold with at least min_shared_words shared words;
    - a shared distinctive entity plus a shared event keyword, published within entity_keyword_max_day_gap days, each
      headline naming at most entity_keyword_max_entities entities, with word Jaccard >= entity_keyword_min_jaccard.
    A component larger than max_cluster_articles is re-split by word overlap alone at a stricter threshold
    (threshold + split_step, then + 2 steps, ...) up to split_max_jaccard. Returns lists of article indexes, largest first."""
    o = {"min_shared_words": 2, "entity_keyword_max_day_gap": 1, "entity_keyword_max_entities": 2, "entity_keyword_min_jaccard": 0.1,
         "max_cluster_articles": None, "split_step": 0.1, "split_max_jaccard": 0.8, **(opts or {})}
    ids = list(range(len(articles)))
    uf = UnionFind(len(ids))
    _jaccard_edges(articles, ids, uf, threshold, o["min_shared_words"])
    buckets: dict[tuple, list[int]] = {}
    for i, a in enumerate(articles):
        if len(a.get("entities", ())) <= o["entity_keyword_max_entities"]:
            for e in a.get("entities", ()):
                for k in a.get("keywords", ()):
                    buckets.setdefault((e, k), []).append(i)
    for members in buckets.values():
        for x, i in enumerate(members):
            for j in members[x + 1:]:
                if uf.find(i) == uf.find(j):
                    continue
                a, b = articles[i], articles[j]
                gap = abs((date.fromisoformat(a["date_et"]) - date.fromisoformat(b["date_et"])).days) if a.get("date_et") and b.get("date_et") else 0
                if gap <= o["entity_keyword_max_day_gap"] and jaccard(a["words"], b["words"]) >= o["entity_keyword_min_jaccard"] - 1e-12:
                    uf.union(i, j)
    groups = _components(ids, uf)
    cap = o["max_cluster_articles"]
    if cap:
        out, stack = [], [(g, threshold) for g in groups]
        while stack:
            g, th = stack.pop()
            if len(g) <= cap or th + o["split_step"] > o["split_max_jaccard"] + 1e-9:
                out.append(g); continue
            nth = round(th + o["split_step"], 4)
            if log is not None:
                log.setdefault("oversized_split", []).append({"articles": len(g), "resplit_jaccard": nth})
            sub = UnionFind(len(g))
            _jaccard_edges(articles, g, sub, nth, o["min_shared_words"])
            stack += [(s, nth) for s in _components(g, sub)]
        groups = out
    return sorted((sorted(g) for g in groups), key=lambda g: (-len(g), g[0]))


def collapse_syndication(members: list[dict], threshold: float = 0.8, aliases: dict | None = None, prefer=()) -> list[dict]:
    """Mark syndicated copies: an article whose headline has Jaccard >= threshold with an earlier article from another
    outlet is a copy of it (copy_of = that article's id). Returns the originals; outlets are counted on them.
    prefer: article ids treated first (pinned lead sources of a manual merge), so a pinned wire story keeps the
    originating outlet and the earlier republication becomes its copy; the outlet count is unchanged."""
    originals = []
    pref = set(prefer)
    for a in sorted(members, key=lambda a: (a["id"] not in pref, a["published_utc"], a["id"])):
        a["copy_of"] = None
        ok = outlet_key(a["outlet"], aliases)
        for o in originals:
            if outlet_key(o["outlet"], aliases) != ok and jaccard(a["words"], o["words"]) >= threshold - 1e-12:
                a["copy_of"] = o["id"]
                break
        if a["copy_of"] is None:
            originals.append(a)
    return originals


def independent_outlets(members: list[dict], threshold: float = 0.8, aliases: dict | None = None) -> set[str]:
    """Distinct outlets of a cluster, syndicated copies counted once (on the original)."""
    return {outlet_key(a["outlet"], aliases) for a in collapse_syndication(members, threshold, aliases)}


def rank_sources(arts: list[dict], peak_day: str | None = None) -> list[dict]:
    """One entry per outlet, ranked official, then major media, then other; earliest first within a tier.
    With peak_day (used for manually merged stories only): within a tier, articles published on that ET date come first."""
    def key(a):
        return (TIER_RANK.get(a["tier"], 9), peak_day is not None and a["date_et"] != peak_day, a["published_utc"], a["id"])
    best: dict[str, dict] = {}
    for a in sorted(arts, key=key):
        best.setdefault(a["outlet_key"], a)
    return sorted(best.values(), key=key)


def apply_lead_sources(ranked: list[dict], members: list[dict], leads: list[str]) -> list[dict]:
    """Pinned lead sources (manual_merges.json "lead_sources": article ids or URLs) first, in the given order, then the
    ranked list without the pinned outlets (still one entry per outlet). A pinned article may be a syndicated copy.
    Raises ValueError when a lead is not an article of the story."""
    out, used = [], set()
    for x in leads:
        a = next((m for m in members if x in (m["id"], m.get("url"), m.get("google_link"))), None)
        if a is None:
            raise ValueError(f"lead source {x!r} is not an article of this story")
        out.append(a); used.add(a["outlet_key"])
    return out + [a for a in ranked if a["outlet_key"] not in used]


def source_entry(a: dict) -> dict:
    return {"outlet": a["outlet"], "headline": a["title"], "url": a["url"], "date": a["date_et"], "tier": a["tier"]}


def medoid(arts: list[dict]) -> dict:
    """The headline closest to the others (highest summed Jaccard); ties: higher tier, then earliest."""
    if len(arts) <= 2:
        return sorted(arts, key=lambda a: (TIER_RANK.get(a["tier"], 9), a["published_utc"], a["id"]))[0]
    sample = arts if len(arts) <= 400 else sorted(arts, key=lambda a: (a["published_utc"], a["id"]))[:400]
    return max(sample, key=lambda a: (sum(jaccard(a["words"], b["words"]) for b in sample),
                                      -TIER_RANK.get(a["tier"], 9), -_ts(a["published_utc"]), a["id"]))


def _ts(iso: str) -> float:
    return datetime.fromisoformat(iso).timestamp()


def cluster_id(week: str, members: list[dict]) -> str:
    anchor = sorted(members, key=lambda a: (a["published_utc"], a["id"]))[0]
    return f"HL{week.replace('-', '')}-{sha(anchor['id'])[:6]}"


def load_manual_merges(path: Path = MANUAL_MERGES) -> list[dict]:
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")).get("merges", []) if p.exists() else []


def apply_manual_merges(week: str, groups: list[list[int]], base_ids: list[str], merges: list[dict]):
    """Analyst-decided merges (config/manual_merges.json) for this week: each entry's cluster_ids (ids from the automatic
    clustering) become one story with the entry's merged_cluster_id. Returns ([(members, cluster_id)], log). Raises
    ValueError when a listed id is unknown (e.g. the clustering changed) or listed twice."""
    by_id = {cid: g for g, cid in zip(groups, base_ids)}
    used, out, log = set(), [], []
    mine = [m for m in merges if m.get("week") == week]
    for m in mine:
        mid, ids = m.get("merged_cluster_id", ""), m.get("cluster_ids") or []
        if not re.fullmatch(r"HL\d{8}-m[a-z0-9-]+", mid or "") or mid[2:10] != week.replace("-", ""):
            raise ValueError(f"manual merge {mid!r}: merged_cluster_id must look like HL{week.replace('-', '')}-m<name>")
        missing = [c for c in ids if c not in by_id]
        twice = [c for c in ids if c in used]
        if missing or twice or len(ids) < 2:
            raise ValueError(f"manual merge {mid}: unknown cluster_ids {missing} / listed twice {twice} / needs at least 2 ids "
                             f"(re-check config/manual_merges.json against this week's articles.csv base_cluster_id)")
        used |= set(ids)
        out.append((sorted(i for c in ids for i in by_id[c]), mid))
        log.append({"merged_cluster_id": mid, "clusters": len(ids), "articles": sum(len(by_id[c]) for c in ids)})
    out += [(g, cid) for g, cid in zip(groups, base_ids) if cid not in used]
    return sorted(out, key=lambda x: (-len(x[0]), x[0][0])), log


def summarize(week: str, members: list[dict], settings: dict, cid: str | None = None, prefer=()) -> dict:
    """One story: counts, dates, top headline, ranked sources, outlets (syndicated copies once) and a Google-only peak day."""
    c = settings["clustering"]
    al = settings.get("outlet_aliases", {})
    originals = collapse_syndication(members, c["syndication_jaccard"], al, prefer)
    outlets = sorted({a["outlet_key"] for a in originals})
    days = Counter(a["date_et"] for a in originals)
    google_peak = min(days, key=lambda d: (-days[d], d)) if days else None
    top = medoid(originals)
    return {"cluster_id": cid or cluster_id(week, members), "top_headline": top["title"], "outlets": len(outlets),
            "outlet_names": outlets, "articles": len(members),
            "first_seen": min(a["date_et"] for a in members), "last_seen": max(a["date_et"] for a in members),
            "matched_queries": sorted({q for a in members for q in a["queries"]}),
            "google_peak_day": google_peak, "sources": [source_entry(a) for a in rank_sources(originals)],
            "member_ids": [a["id"] for a in sorted(members, key=lambda a: (a["published_utc"], a["id"]))],
            "words": sorted(Counter(w for a in originals for w in a["words"]).items(), key=lambda kv: (-kv[1], kv[0])),
            "entities": sorted(Counter(e for a in originals for e in a["entities"]).items(), key=lambda kv: (-kv[1], kv[0])),
            "n_originals": len(originals), "_originals": originals, "_members": members}


def heat(c: dict) -> int:
    return max(c.get("outlets") or 0, c.get("gdelt_outlets") or 0)


def candidate_sort_key(c: dict):
    """max(outlets, gdelt_outlets) desc, then peak_vs_prior desc (missing last), then outlets, articles, id."""
    pvp = c.get("peak_vs_prior")
    return (-heat(c), pvp is None, -(pvp or 0), -(c.get("outlets") or 0), -(c.get("articles") or 0), c["cluster_id"])


# ------------------------------------------------------------------ GDELT terms
def gdelt_terms(c: dict, settings: dict) -> list[str]:
    """2-4 distinctive terms: entities found in at least min_term_share of the story's headlines (as quoted phrases when
    they have a space), then the most frequent non-generic words. Empty when fewer than min_terms qualify."""
    g = settings["gdelt"]
    n = max(c["n_originals"], 1)
    need = max(1, int(round(g["min_term_share"] * n))) if n >= 3 else 1
    generic = {w.lower() for w in settings.get("generic_words", [])}
    terms, used = [], set()
    for e, k in c["entities"]:
        if k >= need and len(terms) < g["max_terms"]:
            terms.append(f'"{e}"' if " " in e else e)
            used |= set(words(e))
    for w, k in c["words"]:
        if len(terms) >= min(3, g["max_terms"]) and terms:
            break
        if k >= need and w not in generic and w not in used and len(w) >= 3:
            terms.append(w); used.add(w)
    return terms if len(terms) >= g["min_terms"] else []


def parse_timeline(body: dict) -> dict[str, float]:
    """GDELT TimelineVol JSON -> {YYYY-MM-DD: value}. Daily bins keep their UTC date; finer bins are averaged per ET date."""
    series = (body or {}).get("timeline") or []
    data = series[0].get("data", []) if series else []
    pts = []
    for p in data:
        try:
            pts.append((datetime.strptime(p["date"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc), float(p["value"])))
        except (KeyError, ValueError, TypeError):
            continue
    if not pts:
        return {}
    step = min((b[0] - a[0] for a, b in zip(pts, pts[1:])), default=timedelta(days=1))
    out: dict[str, list[float]] = {}
    for ts, v in pts:
        d = ts.date() if step >= timedelta(days=1) else ts.astimezone(ET).date()
        out.setdefault(d.isoformat(), []).append(v)
    return {d: sum(v) / len(v) for d, v in sorted(out.items())}


def peak_stats(daily: dict[str, float], week: str, prior_days: int = 7) -> tuple[str | None, float | None]:
    """(peak_day in the week, peak / average of the prior_days days before the week); ratio None when the prior average is 0."""
    m = monday(week)
    wk = [(m + timedelta(days=i)).isoformat() for i in range(7)]
    prior = [(m - timedelta(days=i)).isoformat() for i in range(prior_days, 0, -1)]
    vals = [(d, daily.get(d, 0.0)) for d in wk]
    if not any(v for _, v in vals):
        return None, None
    peak_day, peak = max(vals, key=lambda dv: (dv[1], -wk.index(dv[0])))
    avg = sum(daily.get(d, 0.0) for d in prior) / prior_days
    return peak_day, (round(peak / avg, 2) if avg > 0 else None)


def gdelt_domains(body: dict) -> list[str]:
    return sorted({(a.get("domain") or "").lower() for a in (body or {}).get("articles") or [] if a.get("domain")})
