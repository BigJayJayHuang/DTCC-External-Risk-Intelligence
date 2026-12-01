"""GDELT DOC 2.0 client for story heat (no API key). Rate-limited (about one request per 5 seconds), backs off on HTTP 429,
caches every 200 response under data/headlines/<week>/gdelt/, and gives up for the run after a few consecutive failures or after max_minutes
(the caller then continues with Google-only heat and notes it in run_log.json). Standard library only.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import hl_core as C


class RateLimiter:
    def __init__(self, interval: float, clock=time.monotonic, sleep=time.sleep):
        self.interval, self.clock, self.sleep, self.last = interval, clock, sleep, None

    def wait(self):
        if self.last is not None:
            remaining = self.interval - (self.clock() - self.last)
            if remaining > 0:
                self.sleep(remaining)
        self.last = self.clock()


def http_get(url: str, user_agent: str, timeout: float):
    """(status, body); status None on a network error (DNS, refused, timeout)."""
    req = urllib.request.Request(url, headers={"User-Agent": user_agent, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except (urllib.error.URLError, TimeoutError, OSError):
        return None, b""


class Gdelt:
    def __init__(self, settings: dict, cache_dir: Path, fetch=None, sleep=time.sleep, clock=time.monotonic, offline=False):
        self.g = settings["gdelt"]
        self.cache_dir = Path(cache_dir)
        self.fetch = fetch or (lambda url: http_get(url, settings["user_agent"], self.g["timeout_seconds"]))
        self.sleep = sleep
        self.limiter = RateLimiter(self.g["min_request_interval_seconds"], clock, sleep)
        self.offline = offline
        self.unreachable = False
        self.started = clock()
        self.clock = clock
        self.consecutive_failures = 0
        self.log = {"requests": 0, "cache_hits": 0, "http_429": 0, "network_errors": 0, "failed": 0, "non_json": 0,
                    "not_cached_offline": 0, "gave_up_after_consecutive_failures": False, "time_budget_reached": False}

    def url(self, mode: str, query: str, start: datetime, end: datetime) -> str:
        p = {"query": f"{query} sourcelang:{self.g['language']}", "mode": mode, "format": "json",
             "startdatetime": C.utc_stamp(start), "enddatetime": C.utc_stamp(end)}
        if mode == "ArtList":
            p["maxrecords"] = str(self.g["maxrecords"])
        return self.g["url"] + "?" + urllib.parse.urlencode(p)

    def _cache_path(self, url: str, mode: str) -> Path:
        return self.cache_dir / f"{mode}_{C.sha(url)[:16]}.json"

    def get(self, mode: str, query: str, start: datetime, end: datetime):
        """(json body or None, status) where status is ok / cached / non_json / failed / unreachable / not_cached."""
        url = self.url(mode, query, start, end)
        path = self._cache_path(url, mode)
        if path.exists():
            self.log["cache_hits"] += 1
            rec = json.loads(path.read_text(encoding="utf-8"))
            return rec.get("body"), "cached" if rec.get("body") is not None else "non_json"
        if self.offline:
            self.log["not_cached_offline"] += 1
            return None, "not_cached"
        budget = self.g.get("max_minutes")
        if not self.unreachable and budget is not None and self.clock() - self.started > budget * 60:
            self.unreachable = True                  # throttled for a long time: stop asking, Google-only for the rest
            self.log["time_budget_reached"] = True
        if self.unreachable:
            return None, "unreachable"
        backoff = list(self.g["backoff_seconds_on_429"])
        attempt = 0
        while True:
            self.limiter.wait()
            self.log["requests"] += 1
            status, body = self.fetch(url)
            if status == 200:
                break
            if status == 429:
                self.log["http_429"] += 1
            elif status is None:
                self.log["network_errors"] += 1
            if (status == 429 or status is None or (status and status >= 500)) and attempt < len(backoff):
                self.sleep(backoff[attempt]); attempt += 1
                continue
            self.log["failed"] += 1
            self.consecutive_failures += 1
            if self.consecutive_failures >= self.g["max_consecutive_failures"]:
                self.unreachable = True
                self.log["gave_up_after_consecutive_failures"] = True
            return None, "failed"
        self.consecutive_failures = 0
        try:
            parsed = json.loads(body.decode("utf-8", "replace")) if body.strip() else {}
            state = "ok"
        except ValueError:
            parsed, state = None, "non_json"
            self.log["non_json"] += 1
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"url": url, "fetched_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                    "http_status": status, "body": parsed,
                                    "text": None if parsed is not None else body.decode("utf-8", "replace")[:500]},
                                   ensure_ascii=False) + "\n", encoding="utf-8")
        return parsed, state


def story_heat(gd: Gdelt, terms: list[str], week: str) -> dict:
    """gdelt_outlets (distinct domains in ArtList, at most maxrecords articles), the daily TimelineVol, peak_day and
    peak_vs_prior (peak / average of the prior 7 days) for one story. Missing parts are None, with gdelt_status saying why."""
    out = {"gdelt_query": " ".join(terms), "gdelt_outlets": None, "gdelt_domains": [], "gdelt_daily": {},
           "peak_day": None, "peak_vs_prior": None, "gdelt_status": "no_terms"}
    if not terms:
        return out
    start, end = C.week_bounds(week)
    q = " ".join(terms)
    arts, s1 = gd.get("ArtList", q, start, end - timedelta(seconds=1))
    if arts is not None:
        out["gdelt_domains"] = C.gdelt_domains(arts)
        out["gdelt_outlets"] = len(out["gdelt_domains"])
    tl, s2 = gd.get("TimelineVol", q, start - timedelta(days=gd.g["prior_days"]), end - timedelta(seconds=1))
    if tl is not None:
        out["gdelt_daily"] = C.parse_timeline(tl)
        out["peak_day"], out["peak_vs_prior"] = C.peak_stats(out["gdelt_daily"], week, gd.g["prior_days"])
    out["gdelt_status"] = "ok" if arts is not None and tl is not None else f"artlist:{s1} timeline:{s2}"
    return out
