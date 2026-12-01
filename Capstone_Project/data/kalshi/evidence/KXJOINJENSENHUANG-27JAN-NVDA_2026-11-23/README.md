# Kalshi timing evidence: KXJOINJENSENHUANG-27JAN-NVDA, Nov 22–23, 2026

Market: "Where will Jensen Huang work in 2026?" — outcome **Nvidia** (YES if Jensen Huang joins Nvidia before Jan 1, 2027).
Opened 2026-11-15 21:46Z; closed 2026-11-23 15:13Z (10:13 ET); settled **YES** 2026-11-23 15:43Z (10:43 ET).

Purpose: check when the market priced Huang's return against the earliest news item we collected
(Yahoo Finance, Google News timestamp Sun Nov 22 23:23 ET). Evidence only: nothing in scoring, the export or the
week-of-Nov-16 snapshot (`data/kalshi/2026-11-16/`) was changed, and no new snapshot was taken for the week of Nov 23.

## Files

| File | What |
|---|---|
| `market.json` | `GET /markets/KXJOINJENSENHUANG-27JAN-NVDA`, as returned |
| `candles_daily.json` | daily candles (`period_interval=1440`), Nov 13 – Nov 24 |
| `candles_hourly.json`, `candles_hourly.csv` | hourly candles (`60`), Nov 22 12:00 ET – Nov 23 12:00 ET |
| `candles_minute.json`, `candles_minute.csv` | 1-minute candles (`1`), same window; minutes with no activity are absent |
| `fetch_manifest.json` | request paths and parameters, fetch time (2026-11-28 23:45:30Z), sha 256 of each JSON file |

Public Kalshi market-data API (`https://external-api.kalshi.com/trade-api/v2`), no key. The CSVs are the JSON
reduced to readable columns. Prices are in dollars (= probability of YES).

**Timestamps.** Each candle's `end_period_ts` is the **end** of its period: the hourly candle labelled 23:00 ET covers
22:00–23:00 ET; the minute labelled 08:57 ET covers 08:56–08:57 ET. `close` is the last trade in the period.

## Findings

**The "as of Nov 22" 10% in the week-of-Nov-16 snapshot** (`as_of_utc` 2026-11-23T05:00Z, `prob_source` candle_close,
`prob_7d_before` 0.23) is the daily candle with `end_period_ts` = **2026-11-23T05:00:00Z = Mon Nov 23 00:00 ET**.
It covers Sun Nov 22 00:00–24:00 ET; its close 0.10 is the last trade of that day (minute ending 23:55 ET,
bid 0.09 / ask 0.10). Kalshi daily candles end at midnight US Eastern (05:00Z in November).

**Sunday evening (Nov 22, ET).** 0.07 until 22:00; a move to 0.08 at 22:05 (78k contracts), 0.09 at 22:17,
a high of 0.12 at 22:36, then 0.08–0.11 until midnight. This rise came **before** the 23:23 ET Yahoo item.

**Just before 23:23 ET:** last trade 0.10 in the minute ending 23:20 ET (bid 0.09 / ask 0.10).
**After 23:23 ET:** no move. Trades at 0.08–0.10 through the night and until 08:50 ET Monday.

**Monday Nov 23 (ET):**

| Minute ending (ET) | Close | Note |
|---|---|---|
| 08:56 | 0.15 | first move: 0.10 → 0.15, 73.8k contracts |
| 08:57 | 0.69 (bid 0.51) | first above 50% |
| 09:01 | 0.90 (high 0.95, bid 0.90) | first at/above 90% |
| 09:11–09:12 | 0.92 / 0.62 (lows 0.40 / 0.34) | brief drop |
| 09:13 | 0.91 | back above 90%; minute closes 0.91–0.99 until trading closed at 10:13 |

**Reading (inference, not confirmed):** the market priced the return from about 08:56 ET on Monday Nov 23. The
Yahoo Finance item dated Nov 22 23:23 ET ("US stocks surge and recover half of last week's plunge after Jensen Huang
returns as Nvidia's CEO") describes a stock-market session, so its Google News timestamp is probably not the time the
news broke. The earliest time supported by this data is Nov 23 ~08:56 ET.
