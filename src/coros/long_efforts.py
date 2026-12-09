"""Mile splits of every long unbroken race — the marathon-durability corpus.

An EFFORT is a stretch of ``MIN_MILES`` or more miles from the start of a
logged race's watch activity, with no button pause in it.

RACES ONLY. Long runs were in the first cut and came out (Max, Dec 2026): a
long run that fades the way a race does has historically ended in a stopped
watch and a recovery, which disqualifies it here, so the long runs that do
qualify are the ones that did not fade — they add caveats to an otherwise
consistent marathon dataset, not information.

* Only BUTTON pauses break a stretch. Standing still while the watch runs does
  not: that is either a real stop (a bonk — the thing this corpus exists to
  capture) or a GPS anomaly (tunnels, downtown canyons), and in both cases the
  elapsed time belongs to the mile it happened in.
* A stretch counts from the race's start. One that only begins after a
  button pause is not an effort.
* Validity is inherited, never re-decided: the day must be one the elevation
  backfill actually measured (not a failure-memo stub) and must pass the
  distance GPS gate (``long_runs.gps_ok`` / ``gps_recovered`` — a late first
  fix invalidates the day) — unless the race has a course line (below), which
  says where the fixes that did come sit: Boston 2022, whose first fix came
  640 s in, is admitted that way.

DISTANCE comes from the race's COURSE LINE where there is one
(``course_lines``: the course as other runners recorded it that day, its
length the certified distance). The watch's distance is a running sum of its
own positions and its errors accumulate — downtown wander credited Seattle
2023, Chicago and Nashville 2021 with 5:00/mi where Max ran 5:30, a freeway
lost Seattle 2024 a quarter mile — while a position checked against the line
accumulates nothing. ``course_lines.pin`` gives each second its distance
along the line: where Max's fixes sit on it the watch's fine structure is
kept and slid onto the course; where nothing can be trusted (no fix, fixes
off the line, a first fix that came late) the stretch between the two good
ends is covered at ONE EVEN GRADE-ADJUSTED PACE (``_even_effort``) and
flagged (``gps_s`` per mile, ``gps`` on the curve). ``course`` = 1 marks
these races; ``stated_mi`` is then the line's length — the certified
distance, plus or minus any real departure from the marked course (Seattle
2024's wrong turn) — and ``dist_adj_pct`` what the watch's own total missed
it by.

A race with no public recording to build a line from (Boulderthon, the time
trials) falls back to the watch: its whole recorded distance is scaled onto
the official figure by one factor — i.e. its error is assumed to accrue
evenly along the run — after the GPS blackouts below are bridged. The
blackout machinery serves only these races.

Each mile carries its measured pace and its FLAT-EQUIVALENT pace — the
two-channel grade engine (``shared.elevation_cost``) applied at mile grain on
the same substrate the backfill measured: the day's stitched, baro+DEM-fused
profile and the veto-cleaned hills of ``elevation_hills.csv``.

    excess gain/loss = the mile's gross fused gain/loss − the flat-ground floor
    g_eff            = Σ_hills(vert·grade inside the mile) / excess
    flat pace        = pace / (1 + hill_cost_frac)

Grade only — no altitude, footing or temperature term. Two limits to keep in
mind when reading the result: the engine was calibrated on 1.5 mi windows, so
at one mile a hill's pace response can land in the neighbouring mile; and its
descent benefit was measured on easy running.

PACE OUT OF RANGE (course-line races; ``_implausible``; Max, Dec 2026). A
fix can be wrong and still sit on the line — it stalls, then catches up —
and nothing about WHERE it is shows that. The pace does. A stretch whose 60 s
grade-adjusted pace is more than ``RANGE_FAST`` faster than the mean of the
running before it AND after it is untrusted (no later side in the last half
mile, so a kick is never touched); a slow stretch counts only beside a fast
one (the stall half of the pair — slow alone is a fade, and stays); a fast
stretch alone is widened until its average is back in range. Untrusted means
what it means everywhere else: covered at one even grade-adjusted pace
between its ends, so a stall and its catch-up cancel, and nothing is added
or removed. Walks are never crossed.

THE CONTINUOUS CURVE is the same race at one-second grain. Two things are
read off it: where Max walked or stopped, and how fast he ran in between.

A WALK OR STOP is anything slower than ``WALK_FACTOR`` (twice) the race's own
average pace — its LIMIT; no pace is hardcoded (Max, Dec 2026; the first cut
used a fixed 10:00/mi). It is FOUND on a fine layer: flat-equivalent pace —
every second's distance re-priced by the same engine on a ``GRADE_WINDOW_MI``
window sliding along the fused profile (floor prorated to the window) —
averaged over a centred ``SMOOTH_S`` window. Both halves are load-bearing:
grade adjustment, because a steep climb alone takes race pace toward the
limit; and the 60 s average, because the distance stream stalls and catches
up over tens of seconds. Its two ENDS are then placed second by second
(``_walk_mask``): the fine layer crosses the limit up to half a window from
where the walking began, which left 10-25 s of walking on the end of the
running either side. Calibration: Max never walks in the first 15 miles of a
marathon he finishes, and nothing in the first 15 miles of any race is
flagged.

The walks cut the race into running SEGMENTS, and the curve that is DRAWN is
each segment's pace under a ``RUN_SMOOTH_S`` Gaussian that sees only that
segment (Max, Dec 2026): the average is renormalized at a segment's ends, so
running into a walk is treated exactly as the start and finish of the race
are, the smoothing is the same right up to the walk, and nothing of a walk,
or of the running beyond it, reaches the running before it. (The fine layer
itself is never drawn: 15-25 s/mi of scatter inside an even-paced mile.
Drawing it near walks, as the first cut did, showed that scatter as spikes
at every walk's edges.) A walk has a duration, not a pace: its cells carry
the limit in the curve table, no running is ever slower than it, and the
plot bridges the walk with a dotted line between the running either side.
The drawn flat-equivalent curve is the flat-equivalent pace under the SAME
Gaussian — one amount of smoothing for both, the second differing only by
the elevation adjustment (Max, Dec 2026). Two consequences to read the
curves by: the pace curve cannot show a hill shorter than the average is
wide (a 0.4-mile climb at 6:00 draws as ~5:30), and the gap between the two
curves at a point is the grade cost averaged over the same width, so it is
not zero on flat ground just before or after such a hill. (Tried and
withdrawn, Dec 2026: averaging only the effort and putting each point's own
grade back into the pace curve. It tracks the time actually taken through
hilly quarter miles better — 9.8 s/mi error against 19.3 — but it draws
quarter-mile terrain detail on the pace curve, and Max's ruling is that this
claims a resolution the data cannot support. Also tried: a grade adjustment
read only from the ground already covered, which left the adjusted curve
rougher than the unadjusted one in all 16 races.) A steady fade and a walk
therefore look like what they are: a slope, and a cliff. The drawn curve is
sampled every ``CURVE_STEP_MI``: the mean of the seconds in each cell, or,
where any walking touches the cell, the limit — so a standstill, which
covers no distance, still shows.

TEMPERATURE along the race (``temp_c`` on the mile rows and the curve) is
HRRR's hourly series at Max's own position every half hour of the clock,
blended between positions (``weather_hrrr.ensure_track``) — a marathon can
warm 10 °C and end 40 km from its start, so the day's one number
(``day_temp_c``, the run-window mean at the first fix) hides most of it.
Display only: nothing here models pace on it. Blank where HRRR has no
coverage (Berlin) or the series has not been fetched; fetching happens only
when this module is run as a script.

GPS BLACKOUTS (races without a course line only) are detected from the
stream alone — no list of known bad places. A blackout is ``BLACKOUT_MIN_S`` or more seconds with no position
while the fixes either side show Max moving faster than the race's walk limit
(standing still also drops positions; that is a stop, not a blackout).
Shorter dropouts of the same kind (``BLACKOUT_MEMBER_S`` or more) within
``BLACKOUT_JOIN_S`` belong to the same obstruction and extend the span, which
is padded by ``BLACKOUT_PAD_S`` for the catch-up when the fix returns; on
their own they are left alone (2021's firmware drops five seconds every
minute or so with no harm to the distance). The watch
dead-reckons through these and can credit far too little distance (Seattle
2024, under the freeway: 7:08/mi for six minutes at 5:35 effort), so a span's
speed is replaced by a straight line between the trusted running either side
(the median of ``BLACKOUT_REF_S`` each way — long, because the minutes around
a blackout are often degraded too) BEFORE the race is scaled to its official distance — the lost distance goes
back where it was lost instead of being smeared over every mile. Requiring
running fixes on both sides is what keeps this from ever erasing a walk.

Writes ``data/long_effort_splits.csv`` (one row per effort-mile),
``long_effort_curve.csv`` (the curve) and ``long_effort_walks.csv`` (one row
per walk). Local, investigation-stage artifacts: not part of run_pipeline.sh
or the CI cache.

    python -m src.coros.long_efforts
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from src.coros import course_lines as CL
from src.coros import dem_elevation as DEM
from src.coros import elevation as E
from src.coros import long_runs as LR
from src.coros import weather_hrrr as WX
from src.coros.build_current_log import strip_paused
from src.coros.daily_envelopes import ELEV_SPORTS
from src.profiles import get_profile
from src.shared.elevation_cost import engine_params, hill_cost_frac
from src.shared.paths import DATA_DIR
from src.shared.units import FT_PER_M, METERS_PER_MILE as MI

MIN_MILES = 18.0
# A stretch must begin within this of the race's first sample.
START_TOL_MI = 0.05
OUT = DATA_DIR / 'long_effort_splits.csv'
OUT_CURVE = DATA_DIR / 'long_effort_curve.csv'
OUT_WALKS = DATA_DIR / 'long_effort_walks.csv'

# The continuous curve and the walk rule (module docstring).
SMOOTH_S = 60
# A walk or stop: slower than this many times the race's own average pace
# (Max, Dec 2026) — no pace is hardcoded.
WALK_FACTOR = 2.0
CURVE_STEP_MI = 0.02
# The drawn curve: running pace under a Gaussian of this sigma (seconds),
# each running segment between walks on its own.
RUN_SMOOTH_S = 120.0
# The pace-range rule keeps this far clear of a walk: a SMOOTH_S window that
# near one can hold walking.
WALK_PAD_S = 45
GRADE_WINDOW_MI = 0.25
GRADE_STEP_MI = 0.01
# Standing before the gun / after the line is not part of the race: the curve
# runs from the last sample within START_TRIM_M of the start to the first
# within END_TRIM_M of the end.
START_TRIM_M = 5.0
END_TRIM_M = 30.0

# GPS blackouts (module docstring).
BLACKOUT_MIN_S = 10
BLACKOUT_MEMBER_S = 5
BLACKOUT_JOIN_S = 120.0
BLACKOUT_PAD_S = 10.0
BLACKOUT_REF_S = 300.0

# Pace outside a plausible range (see ``_implausible``).
RANGE_FAST = 0.14           # this much faster than the running either side.
                            # The 1st percentile of 60 s grade-adjusted pace
                            # against its surroundings is 10%; raised (Max,
                            # Dec 2026) because a real surge reads 12% — the
                            # descent at mile 25 of Seattle 2023
RANGE_SLOW = 0.14           # ... or slower (the 99th percentile, over all
                            # trusted running, Dec 2026)
RANGE_MIN_S = 15            # for at least this long
RANGE_SIDE_MI = 1.0         # a side: the running over this far before / after
RANGE_SIDE_MIN_MI = 0.5     # ... which exists only if this much of it does
RANGE_SIDE_MIN_S = 120      # (and holds this much running, not walking)
RANGE_PAIR_S = 150          # a slow stretch belongs to a fast one this near
RANGE_GROW_S = 120          # a fast stretch alone is widened up to this far
                            # each way to find where its distance came from
RANGE_PASSES = 3

KEYS = ['date', 'event', 'location', 'label_id', 'logged_mi', 'stated_mi',
        'course',
        'dist_adj_pct', 'stretch_mi', 'fused', 'walk_limit_s', 'city',
        'day_temp_c', 'time_s', 'time_dec']
COLUMNS = KEYS + ['mile', 'pace_s', 'flat_pace_s', 'cost_frac', 'gain_ft',
                  'loss_ft', 'g_up', 'g_dn', 'walk_s', 'gps_s', 'temp_c']
CURVE_COLUMNS = ['date', 'label_id', 'mi', 'pace_s', 'flat_pace_s', 'walk',
                 'gps', 'temp_c']
WALK_COLUMNS = ['date', 'label_id', 'start_mi', 'end_mi', 'dur_s']


def _race_rec(recs, off_m):
    """The activity whose track length is closest to the official distance —
    the backfill's race picker, so race days resolve to the same activity
    their elevation row was measured on."""
    best, best_err = None, None
    for rec in recs:
        pts = DEM.track_points(rec)
        if len(pts) < 5:
            continue
        err = abs(max(p[0] for p in pts) - off_m)
        if best_err is None or err < best_err:
            best, best_err = rec, err
    return best


def _day_stream(recs, dem_cache):
    """The backfill's substrate for one day's measured activities: the
    stitched (t_s, raw_dist_m, fused_alt_m) points, each activity's
    button-pause start times on that stitched clock, and the LEAD samples.

    The barometer needs a few seconds to report, so every activity opens with
    samples that carry distance but no altitude; ``alt_points`` (and so the
    stitch) drops them. Elevation loses nothing, but pace would lose the first
    tens of metres of the run — and a run scaled onto exactly 21.0 mi would
    lose its 21st mile to them. They are returned as (t_s, raw_dist_m) on the
    stitched axes for the pace stream alone."""
    profiles = [DEM.activity_dem_profile(r, dem_cache) for r in recs]
    pts, _bounds = E._stitch(recs, profiles)
    cuts, lead, i0 = [], [], 0
    for rec in recs:
        ap = E.alt_points(rec)
        if not ap:
            continue
        t0, d0 = ap[0][0], ap[0][1]
        base_t, base_d = pts[i0][0], pts[i0][1]
        prev_end = pts[i0 - 1][0] if i0 else -np.inf
        cuts += [ps - t0 + base_t for ps, _dur in LR._pauses(rec)]
        head = [(f[0] / 100.0 - t0 + base_t, f[1] / 100.0 - d0 + base_d)
                for f in rec.get('freq') or []
                if f[1] is not None and f[0] / 100.0 < t0]
        head = [h for h in head if h[0] > prev_end]
        if head:
            if i0:
                # The seam between activities is a break in its own right;
                # lead samples must not close the gap that marks it.
                cuts.append(head[0][0])
            lead += head
        i0 += len(ap)
    return pts, sorted(cuts), lead


def _stretches(t, cuts):
    """[(t_start, t_end)] spans of the stitched clock with no button pause
    inside. A pause is its listed start time, or — for old-format records and
    for the seam between stitched activities — a stream gap beyond
    STREAM_GAP_S. Must see the UNFILTERED stream: dropping the zero-advance
    samples of a standstill would turn the stop itself into such a gap."""
    brk = set(np.nonzero(np.diff(t) > E.STREAM_GAP_S)[0] + 1)
    for c in cuts:
        j = int(np.searchsorted(t, c, side='left'))
        if 0 < j < len(t):
            brk.add(j)
    edges = [0] + sorted(brk) + [len(t)]
    return [(float(t[a]), float(t[b - 1]))
            for a, b in zip(edges, edges[1:]) if b - a >= 2]


def _vertical_cumulants(d, a):
    """(grid_m, cum_gain_ft, cum_loss_ft) on the whole-day smoothed profile —
    the same gridding, smoothing and spike cap as ``elevation.gain_loss_ft``,
    kept cumulative so a mile's vertical is a difference and the miles sum to
    the run total (no smoothing restart at mile boundaries)."""
    grid, galt = E._gridded_altitude(d, a)
    if galt is None or len(galt) < 2:
        return None
    cap = E.SPIKE_GRADE_CAP * E.GRID_M
    steps = np.clip(np.diff(galt), -cap, cap) / FT_PER_M
    gain = np.concatenate(([0.0], np.cumsum(np.maximum(steps, 0.0))))
    loss = np.concatenate(([0.0], np.cumsum(np.maximum(-steps, 0.0))))
    return grid, gain, loss


def _blackouts(rec, clock0, limit):
    """[(t0, t1)] spans on the stream clock (seconds from ``clock0``) where
    the watch had no position while Max was running — see the module
    docstring. A run of position-less samples counts only when the fixes
    either side are far enough apart to prove movement faster than the
    race's walk limit (``limit``, s/mi), so a standstill (which also drops
    positions) never does."""
    rows = [f for f in rec.get('freq') or []
            if len(f) >= 5 and f[1] is not None]
    if len(rows) < 3:
        return []
    t = np.array([f[0] / 100.0 - clock0 for f in rows])
    lat = np.array([(f[3] or 0) / 1e7 for f in rows])
    lon = np.array([(f[4] or 0) / 1e7 for f in rows])
    has = lat != 0
    if not has.any():
        return []
    mx = 111320.0 * np.cos(np.radians(float(np.median(lat[has]))))
    runs, i, n = [], 0, len(rows)
    while i < n:
        if has[i]:
            i += 1
            continue
        j = i
        while j < n and not has[j]:
            j += 1
        # Needs a fix on both sides: an unbounded run proves nothing.
        if 0 < i and j < n and j - i >= BLACKOUT_MEMBER_S:
            dur = t[j] - t[i - 1]
            disp = np.hypot((lon[j] - lon[i - 1]) * mx,
                            (lat[j] - lat[i - 1]) * 110540.0)
            if dur > 0 and disp / dur >= MI / limit:
                runs.append((float(t[i]), float(t[j - 1]), j - i))
        i = j
    # [start, end, longest member] per cluster of nearby dropouts.
    spans = []
    for a, b, n_s in runs:
        if spans and a - spans[-1][1] <= BLACKOUT_JOIN_S:
            spans[-1][1] = b
            spans[-1][2] = max(spans[-1][2], n_s)
        else:
            spans.append([a, b, n_s])
    return [(a - BLACKOUT_PAD_S, b + BLACKOUT_PAD_S)
            for a, b, longest in spans if longest >= BLACKOUT_MIN_S]


def _bridge(t, d, spans):
    """``d`` with each blackout span's speed replaced by a straight line
    between the median speeds of the trusted ``BLACKOUT_REF_S`` before and
    after it. Untouched (the same array) when there is nothing to bridge."""
    if not spans or len(t) < 3:
        return d
    dt = np.diff(t)
    v = np.diff(d) / np.maximum(dt, 1e-9)
    mid = (t[:-1] + t[1:]) / 2.0
    bad = np.zeros(len(v), bool)
    for a, b in spans:
        bad |= (mid >= a) & (mid <= b)
    out = v.copy()
    for a, b in spans:
        inside = (mid >= a) & (mid <= b)
        pre = ~bad & (mid < a) & (mid >= a - BLACKOUT_REF_S)
        post = ~bad & (mid > b) & (mid <= b + BLACKOUT_REF_S)
        if not inside.any() or not (pre.any() or post.any()):
            continue
        v0 = float(np.median(v[pre])) if pre.any() else None
        v1 = float(np.median(v[post])) if post.any() else v0
        v0 = v1 if v0 is None else v0
        w = (mid[inside] - a) / max(b - a, 1e-9)
        out[inside] = v0 + (v1 - v0) * w
    return np.concatenate(([d[0]], d[0] + np.cumsum(out * dt)))


def _window_cost(lo, hi, cum, hills, params):
    """(cost_frac, gain_ft, loss_ft, g_up, g_dn) of the stretch [lo, hi) m of
    the scaled axis — the grade engine on that window's own gross vertical
    (floor prorated to its length) and the hills inside it."""
    grid, cg, cl = cum
    length = (hi - lo) / MI
    gain = float(np.interp(hi, grid, cg) - np.interp(lo, grid, cg))
    loss = float(np.interp(hi, grid, cl) - np.interp(lo, grid, cl))
    up, dn = E.segment_sums(hills, lo, hi)
    eg = max(gain - params['floor_g'] * length, 0.0)
    el = max(loss - params['floor_l'] * length, 0.0)
    g_up = up[1] / eg if eg > 0 else 0.0
    g_dn = dn[1] / el if el > 0 else 0.0
    frac = float(hill_cost_frac(eg / length, g_up, el / length, g_dn, params))
    return frac, gain, loss, g_up, g_dn


def _gap(mask):
    """Samples from each position to the nearest True of ``mask`` (0 on a
    True; effectively infinite when there is none)."""
    idx = np.arange(len(mask))
    far = 10 ** 9
    last = np.maximum.accumulate(np.where(mask, idx, -far))
    nxt = np.minimum.accumulate(np.where(mask, idx, far)[::-1])[::-1]
    return np.minimum(idx - last, nxt - idx)


def _walk_limit(t, dist, miles):
    """The race's walk limit (s/mi): ``WALK_FACTOR`` times its average pace
    — the clock from the first sample to the last one that moved (a watch
    left running past the line is not race time) over ``miles``. None when
    there is no such pace."""
    moved = np.flatnonzero(np.diff(dist) > 0)
    if not len(moved) or not miles > 0:
        return None
    return WALK_FACTOR * float(t[moved[-1] + 1] - t[0]) / miles


def _runs(mask):
    """[(i0, i1)] — the maximal runs ``mask[i0:i1]`` of True."""
    e = np.flatnonzero(np.diff(np.concatenate(([0], mask.astype(int), [0]))))
    return [(int(i0), int(i1)) for i0, i1 in zip(e[::2], e[1::2])]


def _close(walk):
    """``walk`` with every running stretch between two walks that is shorter
    than the ``SMOOTH_S`` window joined to them (in place): below what the
    fine layer can resolve, it is one slow minute flickering across the
    limit."""
    spans = _runs(walk)
    for (_a, end), (start, _b) in zip(spans, spans[1:]):
        if start - end < SMOOTH_S:
            walk[end:start] = True
    return walk


def _walk_mask(step, fpace, limit):
    """Per-second walk flags: ``fpace`` (the fine flat-equivalent layer)
    slower than ``limit`` FINDS each walk, and ``step`` (flat-equivalent
    metres per second) then places its two ends.

    The fine layer crosses the limit where its window is part running, part
    walking — up to half a window from where the walking began, and for a
    slow walk always inside it, which would leave 10-25 s of walking at each
    end of the running either side (measured, Dec 2026). So each end is moved,
    by at most that half window, to where the time lost against the limit
    pace is greatest: a second slower than the limit counts for the walk, a
    faster one against it, summed from the walk's interior. A stall and its
    catch-up cancel in that sum, which is why no second window is needed."""
    walk = _close(fpace > limit)
    half = SMOOTH_S // 2
    lost = 1.0 - step / (MI / limit)
    spans = _runs(walk)
    out = np.zeros(len(walk), bool)
    for n, (i0, i1) in enumerate(spans):
        mid = (i0 + i1) // 2
        lo = max(i0 - half, spans[n - 1][1] if n else 0)
        hi = min(i1 + half, spans[n + 1][0] if n + 1 < len(spans)
                 else len(walk))
        a, b = min(i0 + half, mid), max(i1 - half, mid)
        # start = the c in [lo, a] with the most time lost over [c, a) ...
        start = lo + int(np.argmax(np.concatenate(
            (np.cumsum(lost[lo:a][::-1])[::-1], [0.0]))))
        # ... end = the d in [b, hi] with the most lost over [b, d).
        end = b + int(np.argmax(np.concatenate(
            ([0.0], np.cumsum(lost[b:hi])))))
        out[start:end] = True
    return _close(out)


def _segment_speed(dist, walk):
    """Per-second speed (m/s) of ``dist`` under a ``RUN_SMOOTH_S`` Gaussian,
    each running segment — a maximal run of seconds outside ``walk`` — on its
    own: the average at a second sees only its own segment, renormalized, so
    a segment's end at a walk is treated exactly as the race's own start and
    finish are, and nothing from a walk or from beyond it reaches the
    running. NaN inside walks."""
    v = np.diff(dist, prepend=dist[0])
    v[0] = v[1]
    r = int(4 * RUN_SMOOTH_S)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / RUN_SMOOTH_S) ** 2)
    out = np.full(len(v), np.nan)
    for i0, i1 in _runs(~walk):
        m = np.zeros(len(v))
        m[i0:i1] = 1.0
        num = np.convolve(v * m, k, 'same')[i0:i1]
        den = np.convolve(m, k, 'same')[i0:i1]
        out[i0:i1] = num / den
    return out


def _cost_profile(lo, hi, cum, hills, params):
    """(positions, grade cost fraction) every ``GRADE_STEP_MI`` between two
    distances — the engine on a ``GRADE_WINDOW_MI`` window sliding along the
    profile."""
    xs = np.arange(lo, hi, GRADE_STEP_MI * MI)
    half = GRADE_WINDOW_MI * MI / 2.0
    hs = sorted(hills, key=lambda h: h[0])
    h0 = np.array([h[0] for h in hs])
    h1 = np.array([h[1] for h in hs])
    cost = np.zeros(len(xs))
    for k, x in enumerate(xs):
        a, b = max(x - half, lo), min(x + half, hi)
        near = [hs[j] for j in np.nonzero((h1 > a) & (h0 < b))[0]]
        cost[k] = _window_cost(a, b, cum, near, params)[0]
    return xs, cost


def _even_effort(t, pos, gaps, cum, hills, params):
    """``pos`` with each untrusted stretch re-spread so that its
    GRADE-ADJUSTED pace, not its pace, is even from one trusted end to the
    other (Max, Dec 2026): the time a metre takes is proportional to
    1 + its grade cost."""
    if not gaps:
        return pos
    xs, cost = _cost_profile(pos[0], pos[-1], cum, hills, params)
    out = pos.copy()
    for t0, t1 in gaps:
        m = (t >= t0) & (t <= t1)
        if m.sum() < 3:
            continue
        tm = t[m]
        pa, pb = float(pos[m][0]), float(pos[m][-1])
        if pb - pa < 50.0 or tm[-1] <= tm[0]:
            continue
        g = np.linspace(pa, pb, max(int((pb - pa) / 10.0), 2))
        mid = (g[:-1] + g[1:]) / 2.0
        w = np.concatenate(([0.0], np.cumsum(
            (1.0 + np.interp(mid, xs, cost)) * np.diff(g))))
        out[m] = np.interp((tm - tm[0]) / (tm[-1] - tm[0]) * w[-1], w, g)
    return np.maximum.accumulate(out)


def _implausible(t, pos, cum, hills, params, limit):
    """Clock spans where the pace cannot be what happened (Max, Dec 2026):
    GPS that is wrong but stays on the course line — fixes that stall and
    then catch up — passes every test of WHERE a fix is. What gives it away
    is the pace it implies.

    * FAST: 60 s grade-adjusted pace more than ``RANGE_FAST`` faster than
      the mean of the running BEFORE it and of the running AFTER it — both.
      A side that is not there (the first and last half mile) cannot be
      deviated from, so a finishing kick is never touched.
    * SLOW (more than ``RANGE_SLOW`` slower than the sides there are, and
      not a walk) counts only next to a fast stretch — the stall half of a stall and
      catch-up. Slow on its own is what a fade looks like, and stays.
    * A fast stretch with no slow partner took its distance from somewhere:
      the span is widened, evenly, until its own average is no longer fast
      against both sides (or ``RANGE_GROW_S`` each way).
    * No span reaches into a walk's zone (within ``WALK_PAD_S`` of fine
      pace slower than the race's walk limit).

    ``limit`` is the race's walk limit (s/mi). Returns [(t0, t1)] —
    untrusted, to be covered at one even grade-adjusted pace like any other
    untrusted stretch."""
    tg = np.arange(t[0], t[-1], 1.0)
    n = len(tg)
    if n < 4 * SMOOTH_S:
        return []
    p = np.interp(tg, t, pos)
    xs, cost = _cost_profile(p[0], p[-1], cum, hills, params)
    step = np.diff(p, prepend=p[0]) * (1.0 + np.interp(p, xs, cost))
    flat = np.cumsum(step)
    i = np.arange(n)
    a = np.maximum(i - SMOOTH_S // 2, 0)
    b = np.minimum(i + SMOOTH_S // 2, n - 1)
    f = (tg[b] - tg[a]) / np.maximum(flat[b] - flat[a], 1e-6) * MI
    zone = _gap(f > limit) <= WALK_PAD_S
    run_t = np.concatenate(([0.0], np.cumsum(~zone)))
    run_f = np.concatenate(([0.0], np.cumsum(np.where(zone, 0.0, step))))

    def side(i0, i1):
        """Mean running pace (s per flat mile) over samples [i0, i1), or NaN
        when the side is not there."""
        i0, i1 = int(max(i0, 0)), int(min(i1, n))
        if (i1 <= i0 or p[i1 - 1] - p[i0] < RANGE_SIDE_MIN_MI * MI
                or run_t[i1] - run_t[i0] < RANGE_SIDE_MIN_S):
            return np.nan
        return ((run_t[i1] - run_t[i0])
                / max(run_f[i1] - run_f[i0], 1e-6) * MI)

    def sides(i0, i1):
        lo = int(np.searchsorted(p, p[i0] - RANGE_SIDE_MI * MI))
        hi = int(np.searchsorted(p, p[i1] + RANGE_SIDE_MI * MI))
        return side(lo, i0), side(i1 + 1, hi)

    before = np.full(n, np.nan)
    after = np.full(n, np.nan)
    for j in range(0, n, 5):
        before[j:j + 5], after[j:j + 5] = sides(a[j], b[j])
    both = np.isfinite(before) & np.isfinite(after)
    with np.errstate(invalid='ignore'):
        fast = both & ~zone & (f < (1 - RANGE_FAST) * np.minimum(before, after))
        # Slow only ever counts beside a fast stretch, so it is read against
        # whichever sides exist (a stall in the first half mile has only a
        # later one).
        slow = (~zone & (np.isfinite(before) | np.isfinite(after))
                & (f > (1 + RANGE_SLOW) * np.fmax(before, after)))

    def runs(mask):
        e = np.flatnonzero(np.diff(np.concatenate(([0], mask.astype(int), [0]))))
        return [(int(i0), int(i1) - 1) for i0, i1 in zip(e[::2], e[1::2])
                if i1 - i0 >= RANGE_MIN_S]

    # A window's pace is wrong because of something inside the window: the
    # stretch in question is every window that tripped, whole.
    half = SMOOTH_S // 2
    slows = [(max(i0 - half, 0), min(i1 + half, n - 1)) for i0, i1 in runs(slow)]
    spans = []
    for i0, i1 in runs(fast):
        i0, i1 = max(i0 - half, 0), min(i1 + half, n - 1)
        paired = False
        for s0, s1 in slows:
            if s0 - i1 < RANGE_PAIR_S and i0 - s1 < RANGE_PAIR_S:
                i0, i1, paired = min(i0, s0), max(i1, s1), True
        grown = 0
        while not paired and grown < RANGE_GROW_S:
            sb, sa = sides(i0, i1)
            mean = (tg[i1] - tg[i0]) / max(flat[i1] - flat[i0], 1e-6) * MI
            if not (np.isfinite(sb) and np.isfinite(sa)
                    and mean < (1 - RANGE_FAST) * min(sb, sa)):
                break
            j0, j1 = max(i0 - 5, 0), min(i1 + 5, n - 1)
            if zone[j0:i0].any():
                j0 = i0
            if zone[i1 + 1:j1 + 1].any():
                j1 = i1
            if (j0, j1) == (i0, i1):
                break
            i0, i1, grown = j0, j1, grown + 5
        # Out of any walk's zone.
        keep = np.flatnonzero(~zone[i0:i1 + 1])
        if len(keep) < RANGE_MIN_S:
            continue
        spans.append((float(tg[i0 + keep[0]]), float(tg[i0 + keep[-1]])))
    return spans


def _union(spans):
    """Overlapping or touching (t0, t1) spans merged."""
    out = []
    for t0, t1 in sorted(spans):
        if out and t0 <= out[-1][1] + 1.0:
            out[-1] = (out[-1][0], max(out[-1][1], t1))
        else:
            out.append((t0, t1))
    return out


def _pin_to_course(course, rec, clock0, t, rawm):
    """``course_lines.pin`` for one race activity: (course distance per
    stream sample, untrusted spans) or None."""
    rows = [f for f in rec.get('freq') or []
            if len(f) >= 5 and f[1] is not None]
    if len(rows) < 60:
        return None
    tf = np.array([f[0] / 100.0 - clock0 for f in rows])
    lat = np.array([(f[3] or 0) / 1e7 for f in rows])
    lon = np.array([(f[4] or 0) / 1e7 for f in rows])
    has = lat != 0
    if has.sum() < 60:
        return None
    return CL.pin(course, t, rawm, tf[has], lat[has], lon[has])


def _effort_curve(ts, ds, cum, hills, params, bad, limit, temp=None):
    """The continuous curve of one effort (module docstring); ``limit`` is
    the race's walk limit (s/mi), ``temp`` its (clock s, °C) temperature
    series or None. Returns (per_second, curve_rows, walk_rows);
    ``per_second`` is (clock, walk flag, blackout flag, °C) for attributing
    walking, bridged time and temperature to miles."""
    i0 = int(np.searchsorted(ds, ds[0] + START_TRIM_M, side='right')) - 1
    i1 = int(np.searchsorted(ds, ds[-1] - END_TRIM_M, side='left'))
    tg = np.arange(ts[i0], ts[i1] + 1e-9, 1.0)
    deg = (np.full(len(tg), np.nan) if temp is None
           else np.interp(tg, temp[0], temp[1]))
    if len(tg) < SMOOTH_S:
        return (tg, np.zeros(len(tg), bool), np.zeros(len(tg), bool),
                deg), [], []
    pos = np.interp(tg, ts, ds)
    # Grade cost along the course, then at each second's position.
    xs, cost = _cost_profile(ds[0], ds[-1], cum, hills, params)
    frac = np.interp(pos, xs, cost)
    flat = np.cumsum(np.diff(pos, prepend=pos[0]) * (1.0 + frac))
    # Centred SMOOTH_S average (the window shrinks at the two ends).
    idx = np.arange(len(tg))
    a = np.maximum(idx - SMOOTH_S // 2, 0)
    b = np.minimum(idx + SMOOTH_S // 2, len(tg) - 1)
    dur = tg[b] - tg[a]
    # The fine flat-equivalent layer, which only finds the walks.
    walk = _walk_mask(np.diff(flat, prepend=flat[0]),
                      MI / np.maximum((flat[b] - flat[a]) / dur, 1e-6), limit)

    def _drawn(dist):
        # Running pace, segment by segment; a walk sits AT the limit, and
        # nothing is drawn slower than it.
        v = np.nan_to_num(_segment_speed(dist, walk))
        return MI / np.maximum(v, MI / limit)

    # One average for both curves: of the distance covered, and of its
    # flat-equivalent.
    pace, fpace = _drawn(pos), _drawn(flat)
    gps = np.zeros(len(tg), bool)
    for t0, t1 in bad:
        gps |= (tg >= t0) & (tg <= t1)
    mi = (pos - ds[0]) / MI
    cell = np.floor(mi / CURVE_STEP_MI).astype(int)
    by = pd.DataFrame({'cell': cell, 'pace_s': pace, 'flat_pace_s': fpace,
                       'walk': walk, 'gps': gps,
                       'temp_c': deg}).groupby('cell', sort=True)
    # A cell any walking touches is the walk's (a standstill covers no
    # distance and must still show); the mean of its seconds elsewhere.
    g, mean = by.max(), by[['pace_s', 'flat_pace_s', 'temp_c']].mean()
    for col in ('pace_s', 'flat_pace_s'):
        g[col] = np.where(g['walk'], limit, mean[col])
    g['temp_c'] = mean['temp_c']
    curve = [{'mi': round((c + 0.5) * CURVE_STEP_MI, 2),
              'pace_s': round(float(r.pace_s), 3),
              'flat_pace_s': round(float(r.flat_pace_s), 3),
              'walk': int(r.walk), 'gps': int(r.gps),
              'temp_c': round(float(r.temp_c), 2)}
             for c, r in zip(g.index, g.itertuples())]
    walks, i, n = [], 0, len(tg)
    while i < n:
        if not walk[i]:
            i += 1
            continue
        j = i
        while j < n and walk[j]:
            j += 1
        walks.append({'start_mi': round(float(mi[i]), 2),
                      'end_mi': round(float(mi[j - 1]), 2),
                      'dur_s': int(j - i)})
        i = j
    return (tg, walk, gps, deg), curve, walks


def _effort_rows(ts, ds, cum, hills, params, per_second):
    """Per-mile rows for one stretch: ``ts``/``ds`` its clock and corrected
    stitched distance (m, strictly increasing), ``cum`` the day's vertical
    cumulants, ``per_second`` the curve's (clock, walk flag, blackout flag,
    °C)."""
    tg, walk, gps, deg = per_second
    # Tolerance: a run scaled onto exactly 21.0 mi must yield its 21st mile.
    n = int(np.floor((ds[-1] - ds[0]) / MI + 1e-6))
    marks = ds[0] + MI * np.arange(n + 1)
    tm = np.interp(marks, ds, ts)
    rows = []
    for m in range(n):
        pace = float(tm[m + 1] - tm[m])
        frac, gain, loss, g_up, g_dn = _window_cost(
            marks[m], marks[m + 1], cum, hills, params)
        inside = (tg >= tm[m]) & (tg < tm[m + 1])
        rows.append({'mile': m + 1,
                     'pace_s': round(pace, 1),
                     'flat_pace_s': round(pace / (1.0 + frac), 1),
                     'cost_frac': round(frac, 5),
                     'gain_ft': round(gain, 1), 'loss_ft': round(loss, 1),
                     'g_up': round(g_up, 2), 'g_dn': round(g_dn, 2),
                     'walk_s': int(walk[inside].sum()),
                     'gps_s': int(gps[inside].sum()),
                     'temp_c': (round(float(deg[inside].mean()), 2)
                                if inside.any() else np.nan)})
    return rows


def _track_temperature(details, rec, clock0, ts, fetch):
    """(clock s, °C) once a minute along one stretch — HRRR at Max's own
    position every ``weather_hrrr.TRACK_STEP_S`` — or None when there is no
    series (see the module docstring). ``fetch`` allows the network."""
    rows = [f for f in rec.get('freq') or []
            if len(f) >= 5 and f[1] is not None and (f[3] or 0) != 0]
    if len(rows) < 2:
        return None
    tf = np.array([f[0] / 100.0 - clock0 for f in rows])
    marks = np.append(np.arange(ts[0], ts[-1], WX.TRACK_STEP_S), ts[-1])
    # The fix nearest each mark on the clock.
    j = np.clip(np.searchsorted(tf, marks), 1, len(tf) - 1)
    j = np.where(marks - tf[j - 1] < tf[j] - marks, j - 1, j)
    points = [(float(clock0 + m), rows[i][3] / 1e7, rows[i][4] / 1e7)
              for m, i in zip(marks, j)]
    track = WX.ensure_track(details, rec['_label_id'], points, fetch=fetch)
    grid = np.append(np.arange(ts[0], ts[-1], 60.0), ts[-1])
    temp = WX.track_temp(track, clock0 + grid)
    return None if temp is None else (grid, temp)


def iter_efforts(fetch_weather=False):
    """Yield one dict per effort: ``meta`` (the event-level columns) plus the
    stream it was cut from — ``ts``/``ds`` (clock s, scaled distance m,
    strictly increasing, blackouts already bridged), ``cum`` (the day's
    vertical cumulants), ``hills`` (on the scaled axis), ``bad`` (the
    bridged blackout spans on the clock) and ``temp`` (the temperature
    series, or None; ``fetch_weather`` lets a missing one be fetched).
    ``build`` turns these into the mile rows, the curve and the walks. Yields nothing without a watch cache /
    elevation backfill to build from."""
    details = get_profile('coros').data_dir / 'details'
    needed = [DATA_DIR / f for f in ('daily.csv', 'races.csv',
                                     'watch_activities.csv', 'watch_daily.csv',
                                     'elevation_measured.csv',
                                     'elevation_hills.csv')]
    if not details.exists() or not all(p.exists() for p in needed):
        return
    daily = pd.read_csv(DATA_DIR / 'daily.csv', parse_dates=['date'])
    daily['date'] = daily['date'].dt.date.astype(str)
    daily = daily[(daily['run_type'] == 'race')
                  & (daily['miles'] >= MIN_MILES - 1.0)]
    races = pd.read_csv(DATA_DIR / 'races.csv', dtype={'date': str})
    races['date'] = races['date'].str[:10]
    idx = pd.read_csv(DATA_DIR / 'watch_activities.csv',
                      dtype={'labelId': str, 'date': str})
    idx = idx[idx['sport_type'].astype(int).isin(ELEV_SPORTS)]
    wd = pd.read_csv(DATA_DIR / 'watch_daily.csv',
                     dtype={'date': str}).set_index('date')
    em = pd.read_csv(DATA_DIR / 'elevation_measured.csv', dtype={'date': str})
    # A row is not a measurement: failure-memo stubs carry NaN metrics.
    em = (em[em['elev_gain_ft'].notna() & (em['watch_miles'] > 0)]
          .drop_duplicates('date').set_index('date'))
    hp = pd.read_csv(DATA_DIR / 'elevation_hills.csv', dtype={'date': str})
    hp = hp[hp['vetoed'] == 0]
    hills_by_date = {dte: list(zip(g['d0'], g['d1'], g['vert_ft'],
                                   g['grade_pct'], g['kind']))
                     for dte, g in hp.groupby('date')}
    dem_cache = DEM._load_cache()
    params = engine_params()

    for _, day in daily.iterrows():
        dte = day['date']
        if dte not in em.index or dte not in wd.index:
            continue
        gate = wd.loc[dte].to_dict()
        rr = races[(races['date'] == dte)
                   & (races['distance_m'] >= MIN_MILES * MI)]
        if rr.empty:
            continue
        race = rr.iloc[0]
        # A race with a course line (the stored course for its name and
        # year) is admitted even when the watch's own GPS gate fails (Boston
        # 2022's first fix came 640 s in): the line says where the fixes that
        # did come sit.
        course = CL.load_course(
            dte, race['event'] if isinstance(race['event'], str) else '',
            runner=CL.OWN_RUNNER)
        if course is None and not (LR.gps_ok(gate) or LR.gps_recovered(gate)):
            continue
        recs = []
        for lid in idx.loc[idx['date'] == dte, 'labelId']:
            path = details / f'{lid}.json'
            if not path.exists():
                continue
            rec = json.loads(path.read_text())
            if rec.get('rich') == 2:
                rec = strip_paused(rec)
                rec['_label_id'] = lid
                recs.append(rec)
        if not recs:
            continue
        pick = _race_rec(recs, float(race['distance_m']))
        if pick is None:
            continue
        recs = [pick]
        pts, cuts, lead = _day_stream(recs, dem_cache)
        if len(pts) < 60:
            continue
        ta = np.array([p[0] for p in pts])
        da = np.array([p[1] for p in pts])
        a = np.array([p[2] for p in pts])
        # The pace stream: the stitched points plus each activity's
        # altitude-less opening samples.
        t = np.concatenate([ta, [h[0] for h in lead]])
        raw = np.concatenate([da, [h[1] for h in lead]])
        order = np.argsort(t, kind='stable')
        t, raw = t[order], raw[order]
        # A running-max distance axis (trailing distance-reset samples
        # flattened), with the GPS blackouts bridged BEFORE scaling so the
        # distance they lost goes back where it was lost.
        rawm = np.maximum.accumulate(raw)
        clock0 = E.alt_points(pick)[0][0]
        pinned = (None if course is None
                  else _pin_to_course(course, pick, clock0, t, rawm))
        if pinned is None and not (LR.gps_ok(gate) or LR.gps_recovered(gate)):
            continue
        if pinned is not None:
            # Distance from the course line: no scaling to apply.
            fixed, bad = pinned
            stated_mi = course.total / MI
            limit = _walk_limit(t, fixed, float(fixed[-1] - fixed[0]) / MI)
            k = 1.0
        else:
            stated_mi = float(race['distance_m']) / MI
            limit = _walk_limit(t, rawm, stated_mi)
        if limit is None:
            continue
        if pinned is None:
            bad = _blackouts(pick, clock0, limit)
            fixed = _bridge(t, rawm, bad)
            # One scale for the race: everything the watch recorded -> the
            # official distance (see the module docstring).
            watch_m = float(fixed[-1] - fixed[0])
            if not (stated_mi > 0 and watch_m > 0):
                continue
            k = stated_mi * MI / watch_m
        if not float(fixed[-1] - fixed[0]) > 0:
            continue
        # The stored hills sit on the backfill's corrected axis; move them
        # onto this one (positions scale, so grades scale inversely).
        kb = (float(em.at[dte, 'corr_miles'])
              / float(em.at[dte, 'watch_miles']))
        stored = hills_by_date.get(dte, [])
        inc = np.concatenate(([True], np.diff(rawm) > 0))

        def carry(axis):
            """The stored hills and the altitude samples on ``axis`` — each
            carried through the same watch -> axis mapping."""
            out = []
            for d0, d1, vert, grade, kind in stored:
                n0, n1 = np.interp([d0 / kb, d1 / kb],
                                   rawm[inc], axis[inc]) * k
                if n1 > n0:
                    out.append((n0, n1, vert,
                                grade * (d1 - d0) / (n1 - n0), kind))
            return out, np.interp(ta, t, axis) * k

        if fixed is rawm:
            r = k / kb
            hills = [(d0 * r, d1 * r, vert, grade / r, kind)
                     for d0, d1, vert, grade, kind in stored]
            alt_d = da * k
        else:
            # Bridging / pinning stretched the axis locally.
            hills, alt_d = carry(fixed)
        # Pauses are read off the stream as recorded, the vertical profile
        # exactly as the backfill grids it ...
        spans = _stretches(t, cuts)
        cum = _vertical_cumulants(alt_d, a)
        if cum is None:
            continue
        if pinned is not None:
            # An untrusted stretch is covered at one even grade-adjusted
            # pace; the profile then moves with it. Then the pace itself is
            # read: stretches it shows cannot have happened join the
            # untrusted ones, and the spreading is done again from the
            # pinned positions.
            pin_pos, pin_cum, pin_hills = fixed, cum, hills
            bad = _union([(float(u), float(v)) for u, v in bad])
            for _pass in range(RANGE_PASSES + 1):
                if bad:
                    fixed = _even_effort(t, pin_pos, bad, pin_cum, pin_hills,
                                         params)
                    hills, alt_d = carry(fixed)
                    cum = _vertical_cumulants(alt_d, a)
                    if cum is None:
                        break
                if _pass == RANGE_PASSES:
                    break
                wider = _union(bad + _implausible(
                    t, fixed, cum, hills, params, limit))
                if wider == bad:
                    break
                bad = wider
            if cum is None:
                continue
        # ... and pace off the strictly increasing samples (standstills
        # dropped; their time stays between the samples either side).
        keep = np.concatenate(([True], np.diff(fixed) > 0))
        t, d = t[keep], fixed[keep] * k
        label = (race['event'] if pd.notna(race['event'])
                 and str(race['event']).strip() else None)
        loc = day.get('display_name')
        if pd.isna(loc) or not str(loc).strip():
            loc = day.get('location')
        for t_a, t_b in spans:
            i0 = int(np.searchsorted(t, t_a, side='left'))
            i1 = int(np.searchsorted(t, t_b, side='right'))
            if i1 - i0 < 2:
                continue
            ts, ds = t[i0:i1], d[i0:i1]
            length = (ds[-1] - ds[0]) / MI
            # From the gun only: a stretch that starts after a pause is not
            # mile-for-mile comparable with the rest.
            if length < MIN_MILES or (ds[0] - d[0]) / MI > START_TOL_MI:
                continue
            meta = {'date': dte,
                    'event': label if label else '',
                    'location': '' if pd.isna(loc) else str(loc),
                    'label_id': pick['_label_id'],
                    'logged_mi': float(day['miles']),
                    'stated_mi': round(stated_mi, 3),
                    'dist_adj_pct': round(
                        (float(fixed[-1] - fixed[0]) * k
                         / max(float(rawm[-1] - rawm[0]), 1e-9) - 1.0)
                        * 100.0, 2),
                    'course': int(pinned is not None),
                    'stretch_mi': round(float(length), 2),
                    'fused': int(em.at[dte, 'fused'])
                    if pd.notna(em.at[dte, 'fused']) else 0,
                    'walk_limit_s': round(limit, 1),
                    'city': ('' if pd.isna(day.get('city_state'))
                             else str(day.get('city_state'))),
                    'day_temp_c': (float(day['temp_c'])
                                   if pd.notna(day.get('temp_c'))
                                   else np.nan),
                    # The race's result as entered (races.csv), and the
                    # decimals it was entered with.
                    'time_s': float(race['time_sec']),
                    'time_dec': (int(race['time_dec'])
                                 if pd.notna(race.get('time_dec')) else 0)}
            yield {'meta': meta, 'ts': ts, 'ds': ds, 'cum': cum,
                   'hills': hills, 'bad': bad,
                   'temp': _track_temperature(details, pick, clock0, ts,
                                              fetch_weather)}


def build(fetch_weather=False):
    """(splits, curve, walks) frames — empty when there is nothing to build
    from. ``fetch_weather`` lets a race's missing temperature series be
    fetched (network)."""
    params = engine_params()
    rows, curve, walks = [], [], []
    for ef in iter_efforts(fetch_weather):
        meta = ef['meta']
        per_second, crv, wlk = _effort_curve(
            ef['ts'], ef['ds'], ef['cum'], ef['hills'], params, ef['bad'],
            meta['walk_limit_s'], ef['temp'])
        for row in _effort_rows(ef['ts'], ef['ds'], ef['cum'], ef['hills'],
                                params, per_second):
            rows.append({**meta, **row})
        key = {'date': meta['date'], 'label_id': meta['label_id']}
        curve += [{**key, **c} for c in crv]
        walks += [{**key, **w} for w in wlk]
    return (pd.DataFrame(rows, columns=COLUMNS),
            pd.DataFrame(curve, columns=CURVE_COLUMNS),
            pd.DataFrame(walks, columns=WALK_COLUMNS))


def main():
    table, curve, walks = build(fetch_weather=True)
    if table.empty:
        print('[long_efforts] no efforts (no watch cache / elevation '
              'backfill?) — nothing written')
        return
    table.to_csv(OUT, index=False)
    curve.to_csv(OUT_CURVE, index=False)
    walks.to_csv(OUT_WALKS, index=False)
    ev = table.drop_duplicates(['date', 'label_id'])
    print(f"[long_efforts] {len(ev)} races, {len(table)} miles, "
          f"{len(curve)} curve points, {len(walks)} walks "
          f"({walks['date'].nunique()} races) -> {OUT.name}, "
          f"{OUT_CURVE.name}, {OUT_WALKS.name}")


if __name__ == '__main__':
    main()
