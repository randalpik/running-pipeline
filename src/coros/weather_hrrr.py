"""Run-window weather for Coros activities from NOAA's HRRR model (via Open-Meteo).

Coros attaches an AccuWeather snapshot to each activity, but it is taken at the
START of the run (verified Oct 2026: regressing Coros − ref@start on the
within-run change gives slope −0.02, 95% CI [−0.14, +0.11]; the best-matching
lag sits at −30..+10 min), so morning long runs read ~2 °C cold. A collocation
study against the hand log (Wunderground / a real thermometer, averaged over
start and end), the nearest airport (ASOS) and three ECMWF models ranked HRRR
first for temperature level, within-run change AND wind; humidity was a
three-way tie with Coros and the airport. Full evaluation:
docs/weather-source-reference.md.

So each outdoor activity gets HRRR hourly temperature / humidity / wind at its
first GPS fix (Open-Meteo lapse-adjusts temperature to that point's elevation
at 6.5 °C/km), averaged over the run's elapsed window (start → start + total
time), minute-sampled with linear interpolation between hours.

Storage: one small sidecar per activity, ``details/wx/<labelId>.json``. It
lives inside the cached details directory, so CI persists it with no change to
the actions/cache path list (the list is the cache's identity), and the
non-recursive ``*.json`` globs every details reader uses never see it. A
sidecar is written once per activity; ``src`` is ``hrrr`` or ``none`` (indoor,
no GPS, non-run sport, or outside HRRR's North-American domain — consumers fall
back to the Coros snapshot). A transient failure (network, data not yet
available) writes nothing, so the next build retries.

Values fetched within ``FINAL_AFTER_S`` of the run's end are provisional (the
archive may still settle the most recent hours); ``ensure`` re-fetches them
once after that window and marks them final. ``watch_daily`` re-derives a day
whose sidecars were missing or provisional once they are final.

ALONG A TRACK (``ensure_track`` / ``track_temp``; Dec 2026, the Race Paces
plot). The sidecar above is one number per run, at its first fix. A marathon
lasts hours and can end 40 km from where it began (Nashville 2021 warmed from
0 to 12 °C; Boston runs from Hopkinton to the coast), so a race's temperature
CURVE is a second, separate file, ``details/wx_track/<labelId>.json``: the
hourly HRRR series at the runner's own position every ``TRACK_STEP_S`` of the
clock, blended between consecutive positions by time. Fetched only for the
activities a caller asks for, never by ``ensure``; nothing in the day-level
weather (``temp_c`` and the models that read it) uses it.

    python -m src.coros.weather_hrrr                  # coros profile details
    python -m src.coros.weather_hrrr --details DIR [--limit N]
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from src.coros import mappings as M
from src.coros.build_current_log import Activity

API_URL = "https://historical-forecast-api.open-meteo.com/v1/forecast"
MODEL = "gfs_hrrr"
HOURLY = ("temperature_2m", "relative_humidity_2m", "wind_speed_10m")
WX_DIRNAME = "wx"
SIDECAR_VERSION = 1
TRACK_DIRNAME = "wx_track"       # its own folder: ``ensure`` lists wx/*.json
TRACK_VERSION = 1
TRACK_STEP_S = 1800.0            # a marathoner covers ~2-3 HRRR cells in this
FINAL_AFTER_S = 48 * 3600        # provisional until fetched this long after the run ends
REQUEST_INTERVAL_S = 0.25        # per-worker politeness pause after each request
WORKERS = 4                      # concurrent requests (~4/s; free tier allows 600/min)
MAX_CONSECUTIVE_FAILURES = 5     # circuit breaker: stop fetching this build (offline)
# A hung connection stalls its whole chunk, so keep this short; a timeout is
# transient (no sidecar) and simply retries next build.
TIMEOUT_S = 20
# A race's track (``derive_track``) is ONE request for all its positions, tried
# up to TRACK_TRIES times on a shorter wait, and after TRACK_MAX_FAILED races
# in a row have used up their tries no more are fetched this build. Dec 2026,
# first CI run: about 1 request in 8 stalled in the TLS handshake ("The
# handshake operation timed out"); at one request per position (3-8 a race, no
# retry, any failure dropping the race) that lost half the races, 20 s each.
TRACK_TIMEOUT_S = 10
TRACK_TRIES = 3
TRACK_MAX_FAILED = 3
OUTDOOR_RUN_SPORTS = {M.SPORT_RUN, M.SPORT_TRAIL_RUN, M.SPORT_TRACK_RUN}


class TransientError(Exception):
    """Fetch failed in a way worth retrying next build (no sidecar written)."""


class UnreachableError(TransientError):
    """The request itself failed (network, timeout, server error) — as
    opposed to an answer that is not final yet."""


# ---------- sidecar I/O ----------
def sidecar_path(details_dir, label_id):
    return Path(details_dir) / WX_DIRNAME / f"{label_id}.json"


def load(details_dir, label_id):
    """The activity's sidecar dict, or None if it hasn't been fetched yet."""
    p = sidecar_path(details_dir, label_id)
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text())
    except (ValueError, OSError):
        return None


def attach(rec, details_dir, label_id):
    """Attach the sidecar (if any) to an in-memory detail record as ``wx``.
    Never persisted into the detail file — build_current_log reads it from the
    record. Returns ``rec`` for chaining."""
    wx = load(details_dir, label_id)
    if wx is not None:
        rec["wx"] = wx
    return rec


def is_final(wx):
    return bool(wx) and bool(wx.get("final"))


def _write(details_dir, label_id, wx):
    p = sidecar_path(details_dir, label_id)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(wx))
    tmp.replace(p)


# ---------- derivation ----------
def run_window(act):
    """(t0, t1) epoch seconds: start → start + elapsed time (moving time if the
    elapsed total is missing)."""
    t0 = act.start_utc.timestamp()
    dur = act.total_s if act.total_s and act.total_s > 0 else (act.moving_s or 0.0)
    return t0, t0 + max(dur, 0.0)


def _none(reason, **extra):
    return {"v": SIDECAR_VERSION, "src": "none", "reason": reason,
            "final": True, **extra}


def _request(lats, lons, t0, t1, timeout):
    """One Open-Meteo HRRR request for the hourly series bracketing [t0, t1]
    at each of the positions (``lats``/``lons``, in step). Returns the
    answers, one per position in the order asked, or (None, reason) for a
    permanent client error (4xx). Raises UnreachableError on network/server
    trouble."""
    d0 = datetime.fromtimestamp(t0 - 3600, tz=timezone.utc).date()
    d1 = datetime.fromtimestamp(t1 + 3600, tz=timezone.utc).date()
    q = urllib.parse.urlencode({
        "latitude": ",".join(f"{v:.4f}" for v in lats),
        "longitude": ",".join(f"{v:.4f}" for v in lons),
        "start_date": d0.isoformat(), "end_date": d1.isoformat(),
        "hourly": ",".join(HOURLY), "models": MODEL,
        "wind_speed_unit": "mph", "timezone": "GMT"})
    try:
        with urllib.request.urlopen(f"{API_URL}?{q}", timeout=timeout) as r:
            body = json.loads(r.read())
    except urllib.error.HTTPError as e:
        # 429 (rate limit) is retryable; any other 4xx is a permanent refusal
        # (e.g. coordinates outside the model).
        if 400 <= e.code < 500 and e.code != 429:
            try:
                reason = json.loads(e.read()).get("reason", str(e))
            except (ValueError, OSError):
                reason = str(e)
            return None, reason
        raise UnreachableError(f"HTTP {e.code}") from e
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
        raise UnreachableError(str(e)) from e
    # One position is answered with an object, several with a list of them.
    answers = body if isinstance(body, list) else [body]
    if len(answers) != len(lats):
        raise UnreachableError(
            f"{len(answers)} answers for {len(lats)} positions")
    return answers, None


def _hourly(answer):
    """(epoch_seconds, {var: array}, elevation_m) of one position's answer —
    out-of-domain hours come back as NaN."""
    h = answer.get("hourly") or {}
    times = np.array([datetime.fromisoformat(t).replace(tzinfo=timezone.utc).timestamp()
                      for t in h.get("time", [])], float)
    series = {v: np.array([np.nan if x is None else x for x in h.get(v, [])], float)
              for v in HOURLY}
    return times, series, answer.get("elevation")


def _fetch_hourly(lat, lon, t0, t1):
    """Open-Meteo HRRR hourly series bracketing [t0, t1] at one position:
    ``_hourly``'s triple. A permanent client error (4xx) returns
    (None, None, reason). Raises TransientError on network/server trouble."""
    answers, reason = _request([lat], [lon], t0, t1, TIMEOUT_S)
    if answers is None:
        return None, None, reason
    return _hourly(answers[0])


def derive(rec, *, now=None):
    """Sidecar dict for one detail record, or raise TransientError."""
    now = time.time() if now is None else now
    sport = (rec.get("summary") or {}).get("sportType")
    if sport not in OUTDOOR_RUN_SPORTS:
        return _none("not_outdoor_run", sport_type=sport)
    act = Activity(rec)
    if act.lat is None or act.lon is None:
        return _none("no_gps")
    t0, t1 = run_window(act)
    base = {"v": SIDECAR_VERSION, "model": MODEL, "lat": round(act.lat, 4),
            "lon": round(act.lon, 4), "t0": t0, "t1": t1}
    times, series, elev = _fetch_hourly(act.lat, act.lon, t0, t1)
    if times is None:                       # permanent client error from the API
        return {**_none(f"api: {elev}"), **base}
    grid = np.arange(t0, t1, 60.0)
    grid = np.append(grid, t1) if len(grid) else np.array([t0])
    vals = {v: np.interp(grid, times, series[v]) if len(times) else np.full(len(grid), np.nan)
            for v in HOURLY}
    if not all(np.isfinite(a).all() for a in vals.values()):
        if now - t1 < FINAL_AFTER_S:
            raise TransientError("hours not yet available")
        return {**_none("no_hrrr_coverage"), **base}
    T = vals["temperature_2m"]
    return {**base, "src": "hrrr", "elev_m": elev,
            "temp_c": round(float(T.mean()), 2),
            "temp_start_c": round(float(T[0]), 2),
            "temp_max_c": round(float(T.max()), 2),
            "rh_pct": round(float(vals["relative_humidity_2m"].mean()), 1),
            "wind_mph": round(float(vals["wind_speed_10m"].mean()), 2),
            "fetched_utc": now, "final": now - t1 >= FINAL_AFTER_S}


# ---------- temperature along a track ----------
def track_path(details_dir, label_id):
    return Path(details_dir) / TRACK_DIRNAME / f"{label_id}.json"


def load_track(details_dir, label_id):
    """The activity's track file, or None if there is none (of this version)."""
    p = track_path(details_dir, label_id)
    if not p.exists():
        return None
    try:
        tr = json.loads(p.read_text())
    except (ValueError, OSError):
        return None
    return tr if tr.get("v") == TRACK_VERSION else None


def derive_track(points, *, now=None):
    """Track dict for ``points`` — [(epoch_s, lat, lon)] in clock order, the
    runner's position every ``TRACK_STEP_S`` — or raise TransientError
    (UnreachableError once every try has failed). One request for all the
    points, tried up to ``TRACK_TRIES`` times; each point keeps the hours
    bracketing the whole window."""
    now = time.time() if now is None else now
    t0, t1 = float(points[0][0]), float(points[-1][0])
    for attempt in range(TRACK_TRIES):
        try:
            answers, reason = _request([p[1] for p in points],
                                       [p[2] for p in points], t0, t1,
                                       TRACK_TIMEOUT_S)
            break
        except UnreachableError as e:
            if attempt == TRACK_TRIES - 1:
                raise UnreachableError(
                    f"{e} ({TRACK_TRIES} tries)") from e
        finally:
            time.sleep(REQUEST_INTERVAL_S)
    if answers is None:                     # permanent client error from the API
        return {"v": TRACK_VERSION, "src": "none", "reason": f"api: {reason}",
                "t0": t0, "t1": t1, "final": True}
    out = []
    for (t, lat, lon), answer in zip(points, answers):
        times, series, elev = _hourly(answer)
        keep = (times >= t0 - 3600.0) & (times <= t1 + 3600.0)
        temp = series["temperature_2m"][keep]
        if not keep.any() or not np.isfinite(temp).all():
            if now - t1 < FINAL_AFTER_S:
                raise TransientError("hours not yet available")
            return {"v": TRACK_VERSION, "src": "none",
                    "reason": "no_hrrr_coverage", "t0": t0, "t1": t1,
                    "final": True}
        out.append({"t": float(t), "lat": round(float(lat), 4),
                    "lon": round(float(lon), 4), "elev_m": elev,
                    "hours": [float(x) for x in times[keep]],
                    "temp_c": [round(float(x), 2) for x in temp]})
    return {"v": TRACK_VERSION, "model": MODEL, "src": "hrrr", "t0": t0,
            "t1": t1, "points": out, "fetched_utc": now,
            "final": now - t1 >= FINAL_AFTER_S}


# Races in a row whose track could not be fetched, this process (a build).
_track_failed = 0


def ensure_track(details_dir, label_id, points, *, now=None, fetch=True):
    """The activity's track dict, fetched when there is none or a provisional
    one has settled. None when there is nothing to return: no file and
    ``fetch`` off, too few points, or a transient failure (retried next
    build). A provisional file is returned as it stands if its re-fetch
    fails. Once ``TRACK_MAX_FAILED`` races in a row could not be reached,
    the rest of the build fetches none (offline / API down)."""
    global _track_failed
    now = time.time() if now is None else now
    tr = load_track(details_dir, label_id)
    due = tr is None or (not is_final(tr)
                         and now - float(tr.get("t1") or 0) >= FINAL_AFTER_S)
    if not due or not fetch or len(points) < 2:
        return tr
    if _track_failed >= TRACK_MAX_FAILED:
        return tr
    print(f"[weather_hrrr] fetching temperature along activity {label_id} "
          f"({len(points)} positions, one Open-Meteo HRRR request)", flush=True)
    try:
        new = derive_track(points, now=now)
    except TransientError as e:
        print(f"[weather_hrrr] track {label_id}: {e} — retried next build")
        if isinstance(e, UnreachableError):
            _track_failed += 1
            if _track_failed >= TRACK_MAX_FAILED:
                print(f"[weather_hrrr] {_track_failed} races in a row not "
                      f"reached; no more tracks fetched this build — the "
                      f"rest retry next build")
        return tr
    _track_failed = 0
    p = track_path(details_dir, label_id)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(new))
    tmp.replace(p)
    return new


def track_temp(track, epochs):
    """Temperature (°C) at each of ``epochs`` (s) along a track: each
    position's hourly series read at that time, blended linearly between the
    two positions either side of it on the clock. None when the track carries
    no series."""
    if not track or track.get("src") != "hrrr" or not track.get("points"):
        return None
    epochs = np.asarray(epochs, float)
    pts = track["points"]
    at = np.array([np.interp(epochs, pt["hours"], pt["temp_c"]) for pt in pts])
    if len(pts) == 1:
        return at[0]
    pos = np.interp(epochs, [pt["t"] for pt in pts], np.arange(len(pts)))
    k = np.minimum(pos.astype(int), len(pts) - 2)
    w = pos - k
    cols = np.arange(len(epochs))
    return (1.0 - w) * at[k, cols] + w * at[k + 1, cols]


# ---------- incremental driver ----------
def _due(details_dir, label_id, now):
    """True when this activity needs a (re)fetch: no sidecar, or a provisional
    one whose settling window has passed."""
    wx = load(details_dir, label_id)
    if wx is None:
        return True
    if is_final(wx):
        return False
    return now - float(wx.get("t1") or 0) >= FINAL_AFTER_S


def ensure(details_dir, *, limit=None, now=None, verbose=True):
    """Fetch sidecars for every cached activity that lacks a final one.
    Requests run on a small pool (WORKERS). Returns a counts dict. Stops early
    once MAX_CONSECUTIVE_FAILURES transient failures pile up (offline / API
    down) — the rest retry next build."""
    details_dir = Path(details_dir)
    counts = {"hrrr": 0, "none": 0, "transient": 0, "skipped_final": 0}
    if not details_dir.exists():
        return counts
    now = time.time() if now is None else now
    have = {p.stem for p in (details_dir / WX_DIRNAME).glob("*.json")} \
        if (details_dir / WX_DIRNAME).exists() else set()
    todo = []
    for p in sorted(details_dir.glob("*.json")):
        lid = p.stem
        if lid in M.EXCLUDED_LABEL_IDS:
            continue
        if lid in have and not _due(details_dir, lid, now):
            counts["skipped_final"] += 1
            continue
        todo.append(p)
    if limit is not None:
        todo = todo[:limit]
    if verbose and todo:
        print(f"[weather_hrrr] fetching run-window weather for {len(todo)} "
              f"activit{'y' if len(todo) == 1 else 'ies'} ({details_dir})", flush=True)

    def work(p):
        try:
            rec = json.loads(p.read_text())
        except (ValueError, OSError):
            return p.stem, None, None
        try:
            wx = derive(rec, now=now)
        except TransientError as e:
            return p.stem, None, e
        if "model" in wx:                       # a request was made -> throttle
            time.sleep(REQUEST_INTERVAL_S)
        return p.stem, wx, None

    # Chunked so the circuit breaker can stop between chunks when offline.
    fails, done, chunk = 0, 0, WORKERS * 8
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for start in range(0, len(todo), chunk):
            for lid, wx, err in pool.map(work, todo[start:start + chunk]):
                if err is not None:
                    counts["transient"] += 1
                    fails += 1
                    continue
                if wx is None:
                    continue
                fails = 0
                _write(details_dir, lid, wx)
                counts[wx["src"]] += 1
            done = min(start + chunk, len(todo))
            if fails >= MAX_CONSECUTIVE_FAILURES:
                print(f"[weather_hrrr] {fails} consecutive failures; stopping — "
                      f"remaining activities retry next build")
                break
            if verbose and done % 256 == 0:
                print(f"[weather_hrrr]   {done}/{len(todo)}", flush=True)
    if verbose and (counts["hrrr"] or counts["none"] or counts["transient"]):
        print(f"[weather_hrrr] hrrr={counts['hrrr']} none={counts['none']} "
              f"transient={counts['transient']} (already final: "
              f"{counts['skipped_final']})")
    return counts


def main(argv=None):
    p = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    p.add_argument("--details", help="details dir (default: coros profile's)")
    p.add_argument("--limit", type=int, help="fetch at most N activities")
    a = p.parse_args(argv)
    if a.details:
        d = Path(a.details)
    else:
        from src.profiles import get_profile
        d = get_profile("coros").data_dir / "details"
    if not d.exists():
        print(f"[weather_hrrr] no details cache at {d} — skipped")
        return
    ensure(d, limit=a.limit)


if __name__ == "__main__":
    main()
