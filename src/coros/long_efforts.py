"""Mile and 5K splits of every recorded marathon, half marathon and 10K — the
tables behind the Race Paces tab (first built as the marathon-durability
corpus).

An EFFORT is a logged race's watch activity, whole, on the watch's ACTIVITY
CLOCK (Max, 2026-12-09: "Mid-race pauses should be ignored, and this
tracking should use activity time"): a button pause is taken out of the
clock (``_activity_clock``) and breaks nothing. Before that a race counted
only as an unbroken stretch from the gun of 18+ miles, and one accidental
1 s press 20 minutes into a half marathon dropped the race.

START TO FINISH, ON THE OFFICIAL TIME (Max, 2026-12-09: "It must conform to
the race's official time"). The race is the stretch of the recording between
two points: on a course line, where the watch's own fixes cross the line's
start point and its finish point (``course_lines.pin``; a watch started in
the corral or left running past the mat is cut there), and the recording's
own end where they cross neither — its first sample, the last one that
moved; for a race without a line and for a track race, the recording's own
ends (a track race stops at the first sample at its distance). Between the
two the positions span the line's whole length and the clock is scaled onto
the official time (``_official_clock``), so every race starts at 0 and ends
at its distance and its result exactly. ``clock_adj_s`` is what the scaling
added — the official time less the watch's own: 11.1 s for Boston 2021,
within 4.6 s for every other race. The one other case is a watch started
well after the gun (more than ``course_lines.LATE_START_S`` short, its fixes
never crossing the start): the missing start is counted back from the finish
(``course_lines.pin``). Nothing here names a race or a runner.

THE EXCEPTION IS A TIME TRIAL (event name holding ``TIME_TRIAL``; Max,
2026-12-09: "A time trial's logged time is the watch's, so pauses do make it
invalid. Anything labeled time trial with any pause should not be on the
graph"): a race's result is the official clock, which runs through a pause;
a time trial's is the timer, so a pause there is time off the record. The
2023-11-02 marathon time trial (seven pauses, 27 minutes) is out by it.

THREE CLASSES (``race_class``; Max, Dec 2026 — the page shows each as its
own plot): ``marathon``, any race of ``MIN_MILES`` or more (every one so far
is a marathon); ``half`` and ``10k``, the two distances
``course_lines.SHORT_RACES_M`` builds lines for, on the road or the track.
Nothing else differs between them: one walk rule, one smoothing, one
pace-range rule, one grade engine.

A RACE ON THE TRACK (surface ``Track``; Max, 2026-12-09: "their track should
be treated as regular 400m loops, with the race itself providing the
repetition required to lock it") takes its distance from its own laps
(``_track_laps``): the fixes repeat one closed loop, the loop is read off
them, and every fix is ``TRACK_LAP_M`` times the laps run since the first
fix — whatever mode the watch was in (Track mode, sport 103, draws the fixes
on an oval of its own; run mode leaves them raw). It is flat: no vertical,
no hills, flat-equivalent pace = pace, and none of the elevation backfill or
the GPS gate is asked for. Measured on the four Shoreline 10,000 m
(2021-24): the recordings cover 24.94 / 25.04 / 24.98 / 25.00 laps from
first fix to last (25.04: the watch was stopped 5 s late); in Track mode the
lap times agree with the watch's own to 0.1 s from lap 3 on (its distance
runs ~20 m ahead in the first lap); in run mode (2022) the watch's own
distance was 405 m a lap, 1.4% long. Two things to read the ends by: the
fixes lag at a standing start (they take ~10 s to reach running speed), and
Track mode moves its last fix ~15 m on to the finish line in one second.

RACES ONLY. Long runs were in the first cut and came out (Max, Dec 2026):
they add caveats to an otherwise consistent race dataset, not information.

* The clock is activity time: what the watch's timer showed. Paused seconds
  do not exist on it. Standing still while the
  watch RUNS is on the clock: that is either a real stop (a bonk — the thing
  this corpus exists to capture) or a GPS anomaly (tunnels, downtown
  canyons), and in both cases the time belongs to the mile it happened in.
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

A race with no public recording to build a line from (Boulderthon 2024, the
time trials, Tom King 2023, Honeywagon 2024) falls back to the watch: its whole recorded distance is scaled onto
the official figure by one factor — i.e. its error is assumed to accrue
evenly along the run — after the GPS blackouts below are bridged. The
blackout machinery serves only these races.

Each split carries its measured pace and its FLAT-EQUIVALENT pace — the
two-channel grade engine (``shared.elevation_cost``) applied to the split as
one window on the same substrate the backfill measured: the day's stitched,
baro+DEM-fused profile and the veto-cleaned hills of ``elevation_hills.csv``.
SPLITS are miles and 5 km (``_effort_rows``); the last row is the stretch left
to the finish, shorter — in the tables for the cumulative clock, not drawn as
a pace (Max, 2026-12-09).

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

TWO CLOCKS run along every race, for the page's cumulative view:
``elapsed_s`` (the official clock at a split's end, at a curve cell) and
``flat_elapsed_s``, its flat-equivalent — per view the running sum of what
that view shows: the splits' own flat-equivalent times, and for the curve
each second over (1 + its grade cost) (``_flat_clock``; its total is
``flat_time_s``). The engine is not linear in its window, so the three
totals differ by seconds (49 s at most, Boston 2021).

Writes ``long_effort_splits.csv`` (one row per mile split),
``long_effort_5k.csv`` (one per 5K split), ``long_effort_curve.csv`` (the
curve) and ``long_effort_walks.csv`` (one row per walk) into the data folder
of the profile being built (``DATA_DIR``):
run_pipeline.sh's ``race_paces`` step for the hand-log profile,
``build_profiles.build_coros_data`` for a watch profile. Everything about the
runner — races, watch cache, departures from a course — is that profile's
(``_profile``); the course lines are shared.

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
from src.coros import mappings as M
from src.coros import weather_hrrr as WX
from src.coros.build_current_log import Activity, strip_paused
from src.coros.daily_envelopes import ELEV_SPORTS
from src.shared.elevation_cost import engine_params, hill_cost_frac
from src.shared.paths import DATA_DIR
from src.shared.units import FT_PER_M, METERS_PER_MILE as MI

MIN_MILES = 18.0
# The race classes the page shows as separate plots (Max, Dec 2026). A
# marathon is any race of MIN_MILES or more (every one so far is a
# marathon); half marathons and 10Ks are the distances ``course_lines``
# builds lines for, off the track.
CLASSES = ('marathon', 'half', '10k')
SHORT_CLASS = dict(zip(CL.SHORT_RACES_M, ('10k', 'half')))
OUT = DATA_DIR / 'long_effort_splits.csv'
OUT_CURVE = DATA_DIR / 'long_effort_curve.csv'
OUT_WALKS = DATA_DIR / 'long_effort_walks.csv'
OUT_5K = DATA_DIR / 'long_effort_5k.csv'

# The event label of a time trial (matched anywhere in the name, any case —
# as the Dashboard does).
TIME_TRIAL = 'time trial'

# A race on the track (module docstring): one lap, and the mean loop the
# laps are locked to — angle bins about its centre, and how many bins either
# side its radius is averaged over (run-mode GPS scatter otherwise draws a
# jagged loop; settings from 180 bins to 720 move no fix more than 1.1 m).
TRACK_LAP_M = 400.0
TRACK_BINS = 360
TRACK_SMOOTH_BINS = 5
TRACK_MIN_FIXES = 60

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
# The splits (``_effort_rows``): miles and 5 km, and how much of one the
# stretch left before the finish must be to stand as a row of its own.
SPLIT_5K_M = 5000.0
SPLIT_MIN_FRAC = 0.01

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

KEYS = ['date', 'event', 'race_class', 'location', 'label_id', 'logged_mi',
        'stated_mi', 'course',
        'dist_adj_pct', 'clock_adj_s', 'fused', 'walk_limit_s', 'city',
        'day_temp_c', 'time_s', 'time_dec', 'flat_time_s']
SPLIT_COLUMNS = ['pace_s', 'flat_pace_s', 'cost_frac', 'gain_ft', 'loss_ft',
                 'g_up', 'g_dn', 'walk_s', 'gps_s', 'temp_c', 'end_mi',
                 'len_mi', 'elapsed_s', 'flat_elapsed_s']
COLUMNS = KEYS + ['mile'] + SPLIT_COLUMNS
COLUMNS_5K = ['date', 'label_id', 'split'] + SPLIT_COLUMNS
CURVE_COLUMNS = ['date', 'label_id', 'mi', 'pace_s', 'flat_pace_s', 'walk',
                 'gps', 'temp_c', 'elapsed_s', 'flat_elapsed_s']
WALK_COLUMNS = ['date', 'label_id', 'start_mi', 'end_mi', 'dur_s']


def race_class(distance_m, surface=None):
    """'marathon' / 'half' / '10k', or None for a race the tables do not
    take: under MIN_MILES and not one of ``course_lines.SHORT_RACES_M``
    (within its tolerance). ``surface`` no longer matters (a track 10,000 m
    is a 10K; its distance comes from ``_track_effort``)."""
    if not distance_m > 0:
        return None
    if distance_m >= MIN_MILES * MI:
        return 'marathon'
    for m, name in SHORT_CLASS.items():
        if abs(distance_m - m) <= CL.SHORT_RACE_TOL * m:
            return name
    return None


def _activity_clock(rec):
    """``rec`` (already ``strip_paused``) on the watch's ACTIVITY clock: each
    sample's timestamp moved back by the paused time before it, so a button
    pause leaves no hole in the clock, and the pause list emptied. The copy
    remembers where the pauses sat (``_pause_at``, activity-clock s) and how
    long they were (``_pause_s``) for ``_wall_clock``; a record without
    pauses is returned as it is."""
    windows = sorted((p[0], p[1]) for p in rec.get('pauses') or []
                     if p[0] is not None and p[1] is not None and p[1] > p[0])
    if not windows or not rec.get('freq'):
        return rec
    ends = np.array([w[1] for w in windows], float)
    gone = np.concatenate(([0.0], np.cumsum([w[1] - w[0] for w in windows])))
    new = dict(rec)
    new['freq'] = [
        f if f[0] is None else
        [f[0] - gone[int(np.searchsorted(ends, f[0], side='left'))]]
        + list(f[1:])
        for f in rec['freq']]
    new['pauses'] = []
    new['_pause_at'] = [(w[0] - g) / 100.0 for w, g in zip(windows, gone)]
    new['_pause_s'] = [(w[1] - w[0]) / 100.0 for w in windows]
    return new


def _wall_clock(rec, clock_s):
    """Activity-clock times (s, epoch-based) of ``rec`` back on the wall
    clock: the paused time before each put back."""
    clock_s = np.asarray(clock_s, float)
    at = np.asarray(rec.get('_pause_at') or [], float)
    if not len(at):
        return clock_s
    gone = np.concatenate(([0.0], np.cumsum(rec['_pause_s'])))
    return clock_s + gone[np.searchsorted(at, clock_s, side='left')]


def _track_laps(x, y):
    """Laps run since the first fix, per fix, on a track (x, y in metres).

    The race is its own survey (Max, 2026-12-09): the laps repeat one closed
    loop, so the loop is read off the fixes themselves and each fix's place
    on it is its share of a lap. The angle about the loop's centre counts
    the laps (unwrapped; a lane-wide error cannot move it); the MEAN LOOP —
    the median radius in each of ``TRACK_BINS`` angle bins, averaged over
    ``TRACK_SMOOTH_BINS`` either side — turns an angle into arc length
    along the loop, as a share of the whole. Nothing about the track's
    shape or size is assumed beyond its being one loop."""
    cx = (np.percentile(x, 1) + np.percentile(x, 99)) / 2.0
    cy = (np.percentile(y, 1) + np.percentile(y, 99)) / 2.0
    th = np.arctan2(y - cy, x - cx)
    r = np.hypot(x - cx, y - cy)
    un = np.unwrap(th)
    if un[-1] < un[0]:
        th, un = -th, -un
    edges = np.linspace(-np.pi, np.pi, TRACK_BINS + 1)
    mid = (edges[:-1] + edges[1:]) / 2.0
    b = np.clip(np.digitize(th, edges) - 1, 0, TRACK_BINS - 1)
    rad = np.array([np.median(r[b == j]) if (b == j).any() else np.nan
                    for j in range(TRACK_BINS)])
    ok = np.isfinite(rad)
    if ok.sum() < TRACK_BINS // 2:
        return None
    rad = np.interp(mid, mid[ok], rad[ok], period=2.0 * np.pi)
    n = TRACK_SMOOTH_BINS
    rad = np.convolve(np.concatenate((rad[-n:], rad, rad[:n])),
                      np.ones(2 * n + 1) / (2 * n + 1), 'valid')
    re = np.interp(edges, mid, rad, period=2.0 * np.pi)
    arc = np.concatenate(([0.0], np.cumsum(np.hypot(
        np.diff(re * np.cos(edges)), np.diff(re * np.sin(edges))))))
    turns = np.floor((un + np.pi) / (2.0 * np.pi))
    laps = turns + np.interp(un - 2.0 * np.pi * turns, edges, arc / arc[-1])
    return np.maximum.accumulate(laps - laps[0])


def _track_effort(rec, distance_m):
    """A track race's stream: (clock s from the activity's first sample,
    distance m, clock0) — distance = ``TRACK_LAP_M`` per lap of the locked
    loop, counted from the first fix (the start line: the fixes begin at a
    standstill there) and ending at the race's distance (a watch stopped
    late runs on round the track). The first sample is the gun, as for every
    race here, so the seconds before the first fix are on the clock. None
    when there is too little to lock."""
    rows = [f for f in rec.get('freq') or []
            if len(f) >= 5 and f[0] is not None and (f[3] or 0) != 0
            and (f[4] or 0) != 0]
    first = next((f[0] for f in rec.get('freq') or [] if f[0] is not None),
                 None)
    if len(rows) < TRACK_MIN_FIXES or first is None:
        return None
    clock0 = first / 100.0
    t = np.array([f[0] / 100.0 - clock0 for f in rows])
    lat = np.array([f[3] / 1e7 for f in rows])
    lon = np.array([f[4] / 1e7 for f in rows])
    lat0 = float(np.median(lat))
    x = (lon - np.median(lon)) * 111320.0 * np.cos(np.radians(lat0))
    y = (lat - lat0) * 110540.0
    laps = _track_laps(x, y)
    if laps is None or not laps[-1] > 0:
        return None
    d = np.minimum(TRACK_LAP_M * laps, distance_m)
    if t[0] > 0:
        t, d = np.concatenate(([0.0], t)), np.concatenate(([0.0], d))
    return t, d, clock0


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
    stitched (t_s, raw_dist_m, fused_alt_m) points and the LEAD samples.

    The barometer needs a few seconds to report, so every activity opens with
    samples that carry distance but no altitude; ``alt_points`` (and so the
    stitch) drops them. Elevation loses nothing, but pace would lose the first
    tens of metres of the run — and a run scaled onto exactly 21.0 mi would
    lose its 21st mile to them. They are returned as (t_s, raw_dist_m) on the
    stitched axes for the pace stream alone.

    It stops reporting early too: the LAST activity's closing samples carry
    distance and no altitude (1-17 s of them in every race; Craft Classic
    2023 lost its last 78 m to them), and are returned with the lead ones.
    Another activity's would overlap the next on the stitched clock, and
    only a race's own activity is ever passed alone."""
    profiles = [DEM.activity_dem_profile(r, dem_cache) for r in recs]
    pts, _bounds = E._stitch(recs, profiles)
    lead, i0 = [], 0
    for rec in recs:
        ap = E.alt_points(rec)
        if not ap:
            continue
        t0, d0 = ap[0][0], ap[0][1]
        base_t, base_d = pts[i0][0], pts[i0][1]
        prev_end = pts[i0 - 1][0] if i0 else -np.inf
        head = [(f[0] / 100.0 - t0 + base_t, f[1] / 100.0 - d0 + base_d)
                for f in rec.get('freq') or []
                if f[1] is not None and f[0] / 100.0 < t0]
        head = [h for h in head if h[0] > prev_end]
        lead += head
        i0 += len(ap)
        if rec is recs[-1]:
            lead += [(f[0] / 100.0 - t0 + base_t, f[1] / 100.0 - d0 + base_d)
                     for f in rec.get('freq') or []
                     if f[1] is not None and f[0] / 100.0 > ap[-1][0]]
    return pts, lead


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


def _pin_to_course(course, rec, clock0, t, rawm, result_s):
    """``course_lines.pin`` for one race activity: (course distance per
    stream sample, untrusted spans, seconds the race had been running at the
    first sample, the race's start and finish on the stream's clock) or
    None. ``result_s`` is the race's official time; it runs through the
    button pauses the activity clock leaves out."""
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
    return CL.pin(course, t, rawm, tf[has], lat[has], lon[has],
                  result_s=result_s - float(np.sum(rec.get('_pause_s') or 0.0)))


def _between(t, start, finish, *cols):
    """The stream from clock ``start`` to ``finish``: the samples between
    the two, and one put AT each (every column read there)."""
    m = (t > start) & (t < finish)
    ends = np.array([start, finish], float)
    out = [np.concatenate((ends[:1], t[m], ends[1:]))]
    for c in cols:
        e = np.interp(ends, t, c)
        out.append(np.concatenate((e[:1], c[m], e[1:])))
    return out


def _official_clock(t, result_s, bad, temp):
    """The stream's clock scaled onto the race's official time (module
    docstring): 0 at its first sample, ``result_s`` at its last. The
    untrusted spans and the temperature series move with it. Returns
    (clock, spans, series, the seconds the scaling added)."""
    t0, own = float(t[0]), float(t[-1] - t[0])
    k = result_s / own

    def on(x):
        return (np.asarray(x, float) - t0) * k

    return (on(t), [(float(on(u)), float(on(v))) for u, v in bad],
            None if temp is None else (on(temp[0]), temp[1]),
            result_s - own)


def _flat_clock(ts, ds, profile):
    """The FLAT-EQUIVALENT clock at each stream sample: every step's time
    over (1 + its grade cost) — what the same effort takes on flat ground —
    summed from the start. ``profile`` is the race's ``_cost_profile``, the
    one the continuous curve is priced by (the splits price each split as
    one window, and keep their own running sum: ``_effort_rows``)."""
    frac = np.interp((ds[:-1] + ds[1:]) / 2.0, *profile)
    return np.concatenate(([0.0], np.cumsum(np.diff(ts) / (1.0 + frac))))


def _effort_curve(ts, ds, cum, hills, params, bad, limit, temp=None,
                  profile=None):
    """The continuous curve of one effort (module docstring); ``limit`` is
    the race's walk limit (s/mi), ``temp`` its (clock s, °C) temperature
    series or None, ``profile`` its ``_cost_profile`` when the caller has
    it. Returns (per_second, curve_rows, walk_rows); ``per_second`` is
    (clock, walk flag, blackout flag, °C) for attributing walking, bridged
    time and temperature to splits."""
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
    xs, cost = (_cost_profile(ds[0], ds[-1], cum, hills, params)
                if profile is None else profile)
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


def _effort_rows(ts, ds, cum, hills, params, per_second, step_m, key):
    """One race cut every ``step_m`` from its start (a mile, 5 km), one row
    per split, numbered from 1 under ``key``: ``ts``/``ds`` its clock and
    course distance (m, strictly increasing), ``cum`` the day's vertical
    cumulants, ``per_second`` the curve's (clock, walk flag, blackout flag,
    °C).

    The last row is what is left to the finish, a shorter split — a
    remainder under ``SPLIT_MIN_FRAC`` of a split is no row of its own, and
    the one before it runs to the finish. The page draws that last, shorter
    row only with Cumulative time on, never as a pace (Max, 2026-12-09: a
    half marathon's 0.11 mi lasts about 30 s, where one second is 9-10 s/mi;
    it read 4:15/mi for a race he rules that out for).
    ``pace_s`` is per mile whatever the split's length (``len_mi``);
    ``elapsed_s`` is the clock at its end (``end_mi``) and
    ``flat_elapsed_s`` the flat-equivalent one: the running sum of these
    splits' own flat-equivalent times."""
    tg, walk, gps, deg = per_second
    span = float(ds[-1] - ds[0])
    # Tolerance: a run scaled onto exactly 21.0 mi must yield its 21st mile.
    n = int(np.floor(span / step_m + 1e-6))
    marks = ds[0] + step_m * np.arange(n + 1)
    if span - n * step_m > SPLIT_MIN_FRAC * step_m:
        marks = np.append(marks, ds[-1])
    elif n:
        marks[-1] = ds[-1]
    tm = np.interp(marks, ds, ts)
    rows, flat = [], 0.0
    for m in range(len(marks) - 1):
        length = float(marks[m + 1] - marks[m]) / MI
        pace = float(tm[m + 1] - tm[m]) / length
        frac, gain, loss, g_up, g_dn = _window_cost(
            marks[m], marks[m + 1], cum, hills, params)
        flat += float(tm[m + 1] - tm[m]) / (1.0 + frac)
        inside = (tg >= tm[m]) & (tg < tm[m + 1])
        rows.append({key: m + 1,
                     'pace_s': round(pace, 1),
                     'flat_pace_s': round(pace / (1.0 + frac), 1),
                     'cost_frac': round(frac, 5),
                     'gain_ft': round(gain, 1), 'loss_ft': round(loss, 1),
                     'g_up': round(g_up, 2), 'g_dn': round(g_dn, 2),
                     'walk_s': int(walk[inside].sum()),
                     'gps_s': int(gps[inside].sum()),
                     'temp_c': (round(float(deg[inside].mean()), 2)
                                if inside.any() else np.nan),
                     'end_mi': round(float(marks[m + 1] - ds[0]) / MI, 4),
                     'len_mi': round(length, 4),
                     'elapsed_s': round(float(tm[m + 1] - ts[0]), 2),
                     'flat_elapsed_s': round(flat, 2)})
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
    # HRRR is asked for the hour it was, not the hour on the timer.
    points = [(float(w), rows[i][3] / 1e7, rows[i][4] / 1e7)
              for w, i in zip(_wall_clock(rec, clock0 + marks), j)]
    track = WX.ensure_track(details, rec['_label_id'], points, fetch=fetch)
    grid = np.append(np.arange(ts[0], ts[-1], 60.0), ts[-1])
    temp = WX.track_temp(track, _wall_clock(rec, clock0 + grid))
    return None if temp is None else (grid, temp)


def _meta(day, race, pick, stated_mi, ratio, on_line, fused, limit, clock):
    """The event-level columns (``KEYS``) of one effort. ``ratio`` is the
    distance used over the watch's own; ``on_line`` whether it came from a
    line (a course line, or a track's own loop) and not the scaled watch;
    ``clock`` the seconds the official time has over the watch's own from
    start to finish."""
    label = (race['event'] if pd.notna(race['event'])
             and str(race['event']).strip() else None)
    loc = day.get('display_name')
    if pd.isna(loc) or not str(loc).strip():
        loc = day.get('location')
    return {'date': day['date'],
            'event': label if label else '',
            'race_class': race['race_class'],
            'location': '' if pd.isna(loc) else str(loc),
            'label_id': pick['_label_id'],
            'logged_mi': float(day['miles']),
            'stated_mi': round(stated_mi, 3),
            'dist_adj_pct': round((ratio - 1.0) * 100.0, 2),
            'clock_adj_s': round(clock, 1),
            'course': int(on_line),
            'fused': fused,
            'walk_limit_s': round(limit, 1),
            'city': ('' if pd.isna(day.get('city_state'))
                     else str(day.get('city_state'))),
            'day_temp_c': (float(day['temp_c'])
                           if pd.notna(day.get('temp_c')) else np.nan),
            # The race's result as entered (races.csv), and the decimals it
            # was entered with.
            'time_s': float(race['time_sec']),
            'time_dec': (int(race['time_dec'])
                         if pd.notna(race.get('time_dec')) else 0)}


def _profile():
    """(runner id, watch detail folder) of the profile whose data folder
    (``DATA_DIR`` — the per-profile build points it) this run reads; the
    runner is None for a folder that is no dashboard profile's. Max's
    details are the test profile's cache, as everywhere."""
    here = DATA_DIR.resolve()
    for rid, data, details in CL._runners():
        if data.resolve() == here:
            return rid, details
    return None, DATA_DIR / 'details'


def _sport(rec):
    try:
        return int((rec.get('summary') or {}).get('sportType'))
    except (TypeError, ValueError):
        return None


def _measured_gate(paths):
    """The GPS gate's inputs for one day, measured from its run activities
    exactly as ``watch_daily`` caches them (``long_runs.measure_day``); None
    when the day has none."""
    acts = []
    for path in paths:
        if not path.exists():
            continue
        rec = json.loads(path.read_text())
        if _sport(rec) in M.RUN_SPORTS:
            acts.append((strip_paused(rec), Activity(rec)))
    if not acts:
        return None
    return LR.measure_day(sorted(acts, key=lambda a: a[1].start_utc))


def iter_efforts(fetch_weather=False):
    """Yield one dict per effort: ``meta`` (the event-level columns) plus
    its stream — ``ts``/``ds`` (the clock, 0 at the start and the official
    time at the finish; distance m from the start to the finish, strictly
    increasing, blackouts already bridged), ``cum`` (the day's
    vertical cumulants), ``hills`` (on the scaled axis), ``bad`` (the
    bridged blackout spans on the clock) and ``temp`` (the temperature
    series, or None; ``fetch_weather`` lets a missing one be fetched). For
    the profile whose data folder this run reads (``_profile``).
    ``build`` turns these into the split rows, the curve and the walks.
    Yields nothing without a watch cache / elevation backfill to build
    from."""
    runner, details = _profile()
    needed = [DATA_DIR / f for f in ('daily.csv', 'races.csv',
                                     'elevation_measured.csv',
                                     'elevation_hills.csv')]
    if (runner is None or not details.exists()
            or not all(p.exists() for p in needed)):
        return
    # date -> the day's watch activity files: from the activity index where
    # the profile has one, else from the files themselves.
    days = CL._watch_days(runner)
    daily = pd.read_csv(DATA_DIR / 'daily.csv', parse_dates=['date'])
    daily['date'] = daily['date'].dt.date.astype(str)
    daily = daily[daily['run_type'] == 'race']
    races = pd.read_csv(DATA_DIR / 'races.csv', dtype={'date': str})
    races['date'] = races['date'].str[:10]
    races['race_class'] = [race_class(float(m), sf) for m, sf in
                           zip(races['distance_m'], races['surface'])]
    races = races[races['race_class'].notna()]
    # The GPS gate's inputs: cached per day on the hand-log profile
    # (watch_daily.csv); measured from the day's activities where a profile
    # has no such cache.
    wd = None
    if (DATA_DIR / 'watch_daily.csv').exists():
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
        rr = races[races['date'] == dte]
        if rr.empty:
            continue
        race = rr.iloc[0]
        # A race on the track needs none of the elevation substrate (it is
        # flat) and no GPS gate (its laps either lock or they do not), and
        # may have been recorded in the watch's Track mode.
        track = race['surface'] == 'Track'
        if not track:
            if dte not in em.index:
                continue
            if wd is None:
                gate = _measured_gate(days.get(dte, []))
            elif dte in wd.index:
                gate = wd.loc[dte].to_dict()
            else:
                gate = None
            if gate is None:
                continue
            # A race with a course line (the stored course for its name and
            # year) is admitted even when the watch's own GPS gate fails
            # (Boston 2022's first fix came 640 s in): the line says where
            # the fixes that did come sit.
            course = CL.load_course(
                dte, race['event'] if isinstance(race['event'], str) else '',
                runner=runner)
            if course is None and not (LR.gps_ok(gate)
                                       or LR.gps_recovered(gate)):
                continue
        sports = ELEV_SPORTS | {M.SPORT_TRACK_RUN} if track else ELEV_SPORTS
        recs = []
        for path in days.get(dte, []):
            if not path.exists():
                continue
            rec = json.loads(path.read_text())
            lid = path.stem
            if _sport(rec) in sports and rec.get('rich') == 2:
                # Pauses out of the stream, then out of the clock.
                rec = _activity_clock(strip_paused(rec))
                rec['_label_id'] = lid
                recs.append(rec)
        if not recs:
            continue
        pick = _race_rec(recs, float(race['distance_m']))
        if pick is None:
            continue
        # A time trial's result is the watch's timer, so one with any pause
        # in it is not a continuous effort (Max, 2026-12-09).
        if (pick.get('_pause_s') and isinstance(race['event'], str)
                and TIME_TRIAL in race['event'].lower()):
            continue
        if track:
            got = _track_effort(pick, float(race['distance_m']))
            if got is None:
                continue
            t, d, clock0 = got
            limit = _walk_limit(t, d, float(d[-1] - d[0]) / MI)
            if limit is None:
                continue
            # Standstills out: the last sample left is the finish — the
            # first to reach the race's distance, or the recording's end.
            keep = np.concatenate(([True], np.diff(d) > 0))
            t, d = t[keep], d[keep]
            if len(t) < 2:
                continue
            watch_m = max(p[0] for p in DEM.track_points(pick))
            ratio = float(d[-1] - d[0]) / max(watch_m, 1e-9)
            # ... which is the race's distance, at its official time.
            d = (d - d[0]) * (float(race['distance_m']) / float(d[-1] - d[0]))
            ts, bad, temp, clock = _official_clock(
                t, float(race['time_sec']), [], _track_temperature(
                    details, pick, clock0, t, fetch_weather))
            # Flat: no vertical, no hills — the flat-equivalent pace is the
            # pace.
            yield {'meta': _meta(day, race, pick,
                                 float(race['distance_m']) / MI, ratio,
                                 True, 0, limit, clock),
                   'ts': ts, 'ds': d,
                   'cum': (np.array([0.0, float(d[-1])]), np.zeros(2),
                           np.zeros(2)),
                   'hills': [], 'bad': bad, 'temp': temp}
            continue
        recs = [pick]
        pts, lead = _day_stream(recs, dem_cache)
        if len(pts) < 60:
            continue
        ta = np.array([p[0] for p in pts])
        da = np.array([p[1] for p in pts])
        a = np.array([p[2] for p in pts])
        # The pace stream: the stitched points plus the activity's
        # altitude-less opening and closing samples.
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
                  else _pin_to_course(course, pick, clock0, t, rawm,
                                      float(race['time_sec'])))
        if pinned is None and not (LR.gps_ok(gate) or LR.gps_recovered(gate)):
            continue
        # The watch's own samples (all of them, but for a late start).
        own = np.ones(len(t), bool)
        if pinned is not None:
            # Distance from the course line: no scaling to apply.
            fixed, bad, lead_s, (start, finish) = pinned
            if lead_s > 0:
                # The watch was started after the gun (``course_lines.pin``):
                # the gun becomes the first sample, at the course's start,
                # and the start the watch missed is covered in the time it
                # missed.
                t = np.concatenate(([t[0] - lead_s], t))
                rawm = np.concatenate(([rawm[0]], rawm))
                fixed = np.concatenate(([0.0], fixed))
            if not finish > start:
                continue
            # The race: from the line's start point to its finish point
            # (the recording's own end where it reaches neither), which are
            # the two ends of the line's whole length.
            t, rawm, fixed = _between(t, start, finish, rawm, fixed)
            if not fixed[-1] > fixed[0]:
                continue
            fixed = (fixed - fixed[0]) * (course.total
                                          / float(fixed[-1] - fixed[0]))
            own = np.ones(len(t), bool)
            own[0] = not lead_s > 0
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
        inc = own.copy()
        inc[own] = np.concatenate(([True], np.diff(rawm[own]) > 0))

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
        # The vertical profile exactly as the backfill grids it ...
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
        if len(t) < 2:
            continue
        # The effort: start to finish, on the official time.
        ts, bad, temp, clock = _official_clock(
            t, float(race['time_sec']), bad, _track_temperature(
                details, pick, clock0, t, fetch_weather))
        yield {'meta': _meta(day, race, pick, stated_mi,
                             float(fixed[-1] - fixed[own][0]) * k
                             / max(float(rawm[-1] - rawm[own][0]), 1e-9),
                             pinned is not None,
                             int(em.at[dte, 'fused'])
                             if pd.notna(em.at[dte, 'fused']) else 0, limit,
                             clock),
               'ts': ts, 'ds': d, 'cum': cum, 'hills': hills, 'bad': bad,
               'temp': temp}


def build(fetch_weather=False):
    """(mile splits, 5K splits, curve, walks) frames — empty when there is
    nothing to build from. ``fetch_weather`` lets a race's missing
    temperature series be fetched (network)."""
    params = engine_params()
    rows, fives, curve, walks = [], [], [], []
    for ef in iter_efforts(fetch_weather):
        meta, ts, ds = ef['meta'], ef['ts'], ef['ds']
        profile = _cost_profile(ds[0], ds[-1], ef['cum'], ef['hills'], params)
        flat_t = _flat_clock(ts, ds, profile)
        per_second, crv, wlk = _effort_curve(
            ts, ds, ef['cum'], ef['hills'], params, ef['bad'],
            meta['walk_limit_s'], ef['temp'], profile)
        key = {'date': meta['date'], 'label_id': meta['label_id']}
        # The curve's flat-equivalent clock at the finish.
        meta = {**meta, 'flat_time_s': round(float(flat_t[-1]), 2)}
        for step, name, out, head in ((MI, 'mile', rows, meta),
                                      (SPLIT_5K_M, 'split', fives, key)):
            out += [{**head, **row} for row in _effort_rows(
                ts, ds, ef['cum'], ef['hills'], params, per_second, step,
                name)]
        # The two clocks where each point of the curve sits.
        at = ds[0] + np.array([c['mi'] for c in crv]) * MI
        for c, e, f in zip(crv, np.interp(at, ds, ts - ts[0]),
                           np.interp(at, ds, flat_t)):
            c.update(elapsed_s=round(float(e), 1),
                     flat_elapsed_s=round(float(f), 1))
        curve += [{**key, **c} for c in crv]
        walks += [{**key, **w} for w in wlk]
    return (pd.DataFrame(rows, columns=COLUMNS),
            pd.DataFrame(fives, columns=COLUMNS_5K),
            pd.DataFrame(curve, columns=CURVE_COLUMNS),
            pd.DataFrame(walks, columns=WALK_COLUMNS))


def main():
    table, fives, curve, walks = build(fetch_weather=True)
    if table.empty:
        print('[long_efforts] no efforts (no watch cache / elevation '
              'backfill?) — nothing written')
        return
    table.to_csv(OUT, index=False)
    fives.to_csv(OUT_5K, index=False)
    curve.to_csv(OUT_CURVE, index=False)
    walks.to_csv(OUT_WALKS, index=False)
    ev = table.drop_duplicates(['date', 'label_id'])
    print(f"[long_efforts] {len(ev)} races, {len(table)} mile splits, "
          f"{len(fives)} 5K splits, {len(curve)} curve points, "
          f"{len(walks)} walks ({walks['date'].nunique()} races) -> "
          f"{OUT.name}, {OUT_5K.name}, {OUT_CURVE.name}, {OUT_WALKS.name}")


if __name__ == '__main__':
    main()
