"""Course lines — an independent trace of each marathon course, and the
watch's distance pinned to it.

WHY. The watch's distance is a running sum of its own GPS positions, so its
errors accumulate and no amount of smoothing removes them: wander between
tall buildings inflates it (Seattle 2023, Chicago, Nashville starts read
5:00/mi where Max ran 5:30), dead reckoning under a freeway deflates it
(Seattle 2024), and a late first fix loses the start altogether (Boston
2022). A position checked against a line the race is known to follow does
not accumulate anything: between two fixes that sit on the line, the
distance covered is the line's.

THE LINE of a race is built from every recording of it made that day: other
runners' public RideWithGPS trips (Max's idea, Dec 2026: "if enough people
captured it, individual failures average out") and the watch of each of the
dashboard's runners who ran it, all alike:

* the MARKED COURSE is the middle of those recordings — ``_sweep``: a
  cross-line stepped along them, perpendicular to their average heading,
  each point the median of where they cross it. No recording is counted
  along and none has a role of its own. Recordings agree to a few metres
  wherever GPS works; two cannot outvote each other's errors (Nashville
  2021: a recording wanders 12-53 m off a straight street downtown). Every
  line is SNAPPED TO THE STREET MAP (OpenStreetMap; Max, Dec 2026) —
  ``_snap_to_streets``: the street sequence that stays near the line, heads
  the way it heads and covers the distance it covers, corners rounded as a
  runner takes them. The recordings' line is kept where the course leaves
  the streets: where no street fits, or where the recordings agree with
  each other and the nearest street is not where they are (the Nashville
  ballpark concourse);
* where the recordings do NOT agree (everyone's GPS fails under the Seattle
  freeway) the stretch is taken from a drawn route instead — the public
  route that best matches the consensus everywhere else;
* an ORGANISER'S OWN TRACK, where Max has approved one for the race
  (``OFFICIAL_TRACKS`` — always named explicitly, never searched for), is
  fused in — ``_follow_official``: the line is the track where the track is
  straight and the recordings run along it (a hand-drawn track fixes a
  straight street exactly, and that is where recordings wander downtown);
  the recordings stand on bends (the track is a few chords there) and
  wherever they agree with each other away from it (Seattle, mile 14: one
  block over in both years);
* the START and FINISH are the middle of where the recordings start and
  stop (a watch started late or left running is not counted), unless Max
  has defined a finish for the course (``FINISH_AT``);
* where Max's own track leaves the marked course FOR REAL his own course
  follows it, longer or shorter by exactly the difference — kept apart from
  the marked course, as a DEPARTURE (below). Real means one of two
  things. Other runners left it with him (the 2024 Seattle field's wrong
  turn, ~+260 m). Or nobody did but the clock proves it: between the on-line
  fix before and the one after, the time he took fits his own path at the
  pace he was running either side and does not fit the line's (Seattle
  2025, mile 15: he is back on the line 62 s later, 548 m further along it
  — 3:02/mi — having covered ~280 m by his own track; the certification
  map, USATF WA25019RMB, shows the loop the others ran, round Gas Works
  Park, as the course). A GPS error cannot change how long he took between
  two good fixes. An excursion with neither
  proof is a GPS error and stays off the line.

DISTANCE along the line comes from the certificate, never from a map (Max,
Dec 2026: "we shouldn't trust even an official course map over the real,
certified course as measured on the ground"). The marked course is scaled so
its whole length is the race's official distance; the recordings supply only
how that distance is spread along it. (Measured why: a consensus line's own
length moves with the smoothing — certified Boston reads +0.1 to +0.6 %,
Seattle 2023 −0.1 to −0.9 % — so it cannot confirm or refute a marathon. A
real excursion's EXTRA length, a local difference, is firmer but still moves
with how the paths are smoothed: the 2024 wrong turn has measured +214 to
+280 m across methods.)

THE STORE (``courses/`` in the repository; Max, Dec 2026: "we obviously must
use the lines we've built ourselves, since we've done custom work to some of
them and I must approve any new lines"). A build writes to the gitignored
working area (``data/courses``) and changes nothing the pipeline sees. A
reviewed line enters the store with ``adopt``, and only stored lines are
loaded (``load_course``) — the same lines on every machine, no downloads in a
pipeline run. ``courses/index.csv`` defines each course by RACE NAME and,
where the course is not the same every year, the YEARS it holds for
(``event, years, file, total_m, built_from``; ``years`` blank = every year,
``2023`` one year, ``2023-2024`` a range). Boston is one course for all
years (a pooled line, below); every other race is stored per year for now.
A stored line is the
built one PRUNED: only the points needed to keep every built point within
``PRUNE_TOL_M`` are kept, position being read as piecewise-linear in course
distance (which is how ``Course`` reads any line), so a straight road is two
points. Measured on the 14 built lines: ~21,100 points each down to
1,700-2,800, 9.2 MB to 0.8 MB, no mile split moved by more than 0.2 s/mi.
COURSE AND RUNNER ARE KEPT APART (Max, 2026-12-09, on a store that held
his wrong turn under the race's name: "My repo would publish a course that
claims to be from a certain race but differs from its official map"). A
stored course is always the MARKED course at the stated distance. Where a
runner really left it, that is a DEPARTURE, stored per runner and race
(``courses/departures/<runner>/<date>.csv``: where it leaves and rejoins the
stored course, and the path run instead) and put in place when that
runner's race is loaded (``load_course(..., runner=)``, ``_with_departures``).
Departures are measured against the STORED course (``measure_departures``,
the same ``_excursions`` proof as ever), so ``adopt`` and ``drop`` measure
the DEFINED ones again for every race of the name, and a departure file
names the course file it belongs to — loading it on another stops the run.
Nothing writes a new one but the ``departures DATE`` command, run once Max
has reviewed it: storing a course only prints what the detector reads on a
race that has none ("Departures should never be written automatically").
Max has two,
one in each of two races: Seattle 2024 (the wrong turn, 0.22-0.47 mi,
+323 m, three other runners with him; 42,515 m as run) and Seattle 2025
(15.22-15.72 mi, -238 m; 41,954 m as run) — a wider way round the
south-east corner of the park loop, with the three fastest recordings while
four others held the line, and straight after it the skipped loop, proved
by the clock. Those two are ONE departure (Max, 2026-12-09: "the wrong turn
shouldn't rejoin the track in the middle of it, because that creates hooks
too"): pieces within ``EXCURSION_MERGE_M`` of each other are joined by his
own fixes, and a departure slides on to the course at each end over
``EXCURSION_TAPER_M`` instead of jumping to it. Measured when the split was
made: against the lines that had them built in, Seattle 2024 moved 0.1 s/mi
at most and Seattle 2025 1.0 s/mi.

A HOOK is taken out of a built line (``_spurs``; Max, 2026-12-09, of
Seattle 2024 at 0.26 mi: "that hook should be smoothed out"): where part of
the field took a wrong turn the recordings' line went ~20 m down their
street and came back, and what that stands for is one corner. The rule
found two in sixteen lines — that one (26.6 m of line that was never
course; his wrong turn there measures +323 m for it, was +301 m) and a 15 m
zigzag in Seattle 2025 just before the mile-12.2 turnaround; both rebuilt
and stored with his approval. Seattle 2024 miles moved 2.1 s at most,
Seattle 2025 3.1 s (5 s of one walk across the mile-24 mark).
What a stored course still owes to Max's race is its two ENDS (his first
and last fixes) — a few metres, not a different course. ``courses/README.md``
says all this to a reader of the repository.

SEATTLE 2023 AND 2024 ARE TWO COURSES (measured 2026-12-09, when pooling
them was tried). Between the same two points of ground, every runner of
each year agreeing (Max and five recordings a year): around mile 19 the
2023 field covered ~1,440 m and the 2024 field ~1,155 m; around mile 22,
~1,765 m against ~2,100 m. They stay stored per year. The same trial showed
why two own tracks cannot lead a pooled line: his two Seattle tracks agree
with each other over only 81 % of the course (``POOL_MIN_OWN``).

POOLED LINES (``pool``; Max, Dec 2026: "the policy should be to pool all
recordings when the same course spans multiple years, giving the most weight
to my own… The error could easily be from people running in different parts
of the road. The way I run the course is probably more consistent."). Where
one course holds for several of Max's races, its line is the consensus of
HIS OWN race tracks, the same median-along-the-course as above. Other
runners enter in two places only. Where his tracks disagree with each other
(tall buildings: the last two miles of Boston) the consensus of the years'
recordings lines stands in, the stretches joined up and the hand-over spread
out so no sideways step adds length. And the build reports, for the
reviewer, how far he runs to one side of the same-year recordings — it does
not act on that: a consistent difference wider than a road is a question
for Max, not a rule. The ends are the median of his own first and last
fixes. Needs ``POOL_MIN_OWN`` own tracks and each year's line built in the
working area. Measured on Boston (six races, 2021-2026): his tracks agree
over 98.1 % of the course; 1,090 m handed to the recordings; he sits a
median 2.3 m right of them, at most ~10 m over any stretch of 100 m+; no
mile is longer or shorter than on any year's recordings line by more than
0.7 %; against the single-year line it replaced, mile splits moved 0.5 s on
average, 2.8 s at most. At each end the line runs straight on past the last
point the pool vouches for (``POOL_END_M``): tracks stop one by one there and
a median of those left steps sideways. The pooled line is then moved on to
the STREET MAP (``_snap_to_streets``, as a single recording is; Max,
2026-12-09: "Can't we follow the road shape...? The line is still wavy
especially near the end"), held as tightly as a recording his own fixes
confirm. Boston: all of it lands on mapped streets, moved a median 2 m, 14 m
at most.

Streets that are EFFECTIVELY STRAIGHT are then drawn straight
(``_straighten``; Max, 2026-12-09, of Beacon Street at mile 24.9: "the
problem is when a track that claims to snap to a road waves around its real
shape ... road segments that are effectively straight should get an actual
straight line"). A street map draws a divided street as two lines that merge
and part, and a line pinned to them weaves across a road that runs straight;
the map on screen may well draw that road as one line. A stretch of 100 m or
more within ``POOL_STRAIGHT_TOL_M`` (4 m, his figure) of one straight line
IS that line; corners and real curves keep the mapped shape. Not tried
again: fitting his own line to the road's heading, estimating the road's
edges from mapped sidewalks ("we've already exceeded the amount of precision
we can defend"). Boston: 86.7 % of the line is straight stretches, a median
0.9 m and at most 3.9 m from the centreline-snapped line. Start to finish
before the total is pinned: 42,290 m with no snapping, 42,338 m on the
centrelines, 42,318 m with the straight streets. Max, 2026-12-09: the
Boston line is "accepted as is" — whatever changes here must build it again
point for point.

EVERY line takes the street's shape this way (Max, 2026-12-09: "We need to
apply the same street snapping we just put on Boston. It should be the
default for every course. Aloha St at Mile 1.1 is wavy"); a consensus of
recordings is its own witness. What the snap is for, in his words: "to
prevent waviness where several recordings have a bad fix". In two kinds of
place the street map does worse than the recordings, and there the
recordings' own line is put back, handing over to the snapped line across
``HAIRPIN_BLEND_M`` (40 m) either side (``_keep_recorded``):

* HAIRPINS AND TURNAROUNDS (``_hairpins``; Max: "reject street snapping and
  follow the aggregate with a handover when the angle of its total turn is
  more than 120 degrees. These are cases where street snapping doesn't help
  measure a corner, and the aggregate gives us more fidelity"). A street map
  draws a turnaround as two centrelines meeting at a point past, or short
  of, where the runners turned. The turn is counted within
  ``HAIRPIN_WINDOW_M`` (60 m) of line. Boston has none (its sharpest is
  93 degrees); Seattle 2024 has 12, Seattle 2025 19.
* OUTSIDE EVERY RECORDING (``_off_street``; Max: "Where the recordings are
  bunched tightly and not on any street, such that you can see the
  discrepancy ..., that means the course probably wasn't on a street
  either", and of the snap: it "cannot add distance or create a corner that
  wasn't measured, it can only smooth out wavy lines") — a path beside the
  road, one side of a wide one, a way the map does not have. Where the
  snapped line lies on one side of EVERY recording and gets more than
  ``UNRECORDED_M`` (6 m) beyond the outermost, the snap is rejected for
  that stretch: nobody recorded the course out there. Judged only where
  most of the recordings are on the line; a lone recording is snapped
  throughout. 6 m leaves Boston alone (its furthest is 5.9 m, mile 13.3).
  Nashville 2022 (three recordings, loose downtown) is stored this way: the
  snap no longer zigzags between mapped ways around miles 4.3-4.9. It
  replaced a first form of the rule (three quarters of the recordings
  within 5 m of their line, the snap more than 8 m outside that bunch),
  which broke into fragments where the bunching hovered around 5 m (Chicago
  miles 1.7-2.1); the stored Seattle 2023/2024/2025 lines were built with
  that first form and differ from a rebuild by 2.0 / 0.2 / 2.7 s in their
  most-changed mile. Measured and dropped: "outside all but one recording"
  (changes Boston at mile 13.2-13.4, undoes snaps Max called valid).

Not tried again (retracted the day it was asked for): the recordings' line
everywhere with only the straight streets taken from the map, "corners must
be real" — the recordings do not stay inside the street between corners
either.

No more ORGANISER TRACKS (Max, 2026-12-09: "official tracks are out"): the
Seattle 2023/2024 one stays as built; none is looked for or added.

    python -m src.coros.course_lines [DATE ...]         build (all, or these)
    python -m src.coros.course_lines pool EVENT [YEARS] build a pooled line
    python -m src.coros.course_lines adopt DATE [YEARS] store the built line
                                                        (YEARS: default the
                                                        date's year; "all")
    python -m src.coros.course_lines adopt EVENT [YEARS]  ... the pooled one
    python -m src.coros.course_lines drop EVENT YEARS   take a course out
    python -m src.coros.course_lines departures DATE... define a departure
                                                        Max has reviewed,
                                                        or measure again

MATCHING (``Course.match``). Each fix takes the FIRST stretch of line it is
on inside a window that only moves forward, reaching back a little from the
furthest point matched so far — so loops, out-and-backs and crossings
resolve by order. (Two bugs this wording records: "nearest point" jumps to
the other leg of an out-and-back, and a step back allowed from the LAST
match compounds until the match walks home down the outbound leg.) A fix
goes behind the furthest point reached only when the line ahead does not
fit as well: where the two legs of a turnaround coincide, the first fixes
of the return leg were matched back on to the outbound leg, no recording
had a fix advancing through the turn, and the consensus cut straight
across it (Seattle 2025, mile 9.8, all eight recordings "agreeing").

PINNING (``pin``). A fix is trusted when it is within ``TOL_M`` of the line,
or beside it by a distance that holds steady (the far side of a wide road, a
street-canyon offset: its place ALONG the line is still good). Wherever
trusted fixes run unbroken for ``MIN_SEG_S`` or more, the watch's distance
is kept for its fine structure and slid onto the course by the smoothed
difference between the two (the watch is precise over seconds, the line
accurate over minutes). Everywhere else — no fix, fixes wandering off the
line, a first fix that came late — nothing about the pace inside is
trusted: the stretch between the two good ends is covered at one even pace
(long_efforts then spreads it as one even GRADE-ADJUSTED pace).

Known limit: where the watch clips a hairpin its fixes lag for some seconds
either side, so a few tens of metres can land a few seconds early or late
around the turn. Mile splits do not notice; the drawn curve's smoothing
absorbs it.

Files: ``data/courses/<date>.csv`` (course distance m, lat, lon),
``data/courses/index.csv`` (one diagnostic row per race) and the downloads
under ``data/courses/raw/``; pooled lines as ``data/courses/pooled-*.csv``.
Building is local and by hand; the pipeline only reads the store.

    python -m src.coros.course_lines            # fetches what is not cached
    python -m src.coros.course_lines 2024-12-01 # just these dates
"""
from __future__ import annotations

import functools
import heapq
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import warnings

import numpy as np
import pandas as pd

from src.coros.build_current_log import strip_paused
from src.profiles import PROFILES, get_profile
from src.shared.paths import DATA_DIR, REPO_ROOT
from src.shared.units import METERS_PER_MILE as MI

# The WORKING AREA (gitignored): what a build downloads and the lines it
# makes, one per race date, for review.
LINE_DIR = DATA_DIR / 'courses'
RAW_DIR = LINE_DIR / 'raw'
INDEX = LINE_DIR / 'index.csv'
# The COURSE STORE (tracked in the repository): the reviewed lines, which are
# the only ones the pipeline reads. See THE STORE in the module docstring.
COURSE_DIR = REPO_ROOT / 'courses'
COURSE_INDEX = COURSE_DIR / 'index.csv'
DEPART_DIR = COURSE_DIR / 'departures'   # <runner>/<date>.csv
OWN_RUNNER = 'max'          # whose watch ``watch_track`` reads
PRUNE_TOL_M = 0.25          # a stored line stays this close to the built one

# A pooled line (one course, several years) — see ``pool``.
POOL_MIN_OWN = 3            # of Max's own tracks, for them to lead the line
POOL_JOIN_M = 200.0         # stretches his tracks disagree on, this close
                            # together, are handed to the recordings as one
POOL_BLEND_M = 100.0        # ... and the hand-over is spread over this far
POOL_STRAIGHT_TOL_M = 4.0   # an effectively straight street: within this of
                            # one straight line (Max approved 4 m, Boston)
POOL_END_M = 50.0           # an end runs straight on in the direction of this
                            # much line before it
POOL_SIDE_M = 5.0           # "to one side of the recordings": by this much,
POOL_SIDE_RUN_M = 100.0     # for this far, in all his years but one

SEARCH_URL = 'https://ridewithgps.com/find/search.json'
ITEM_URL = 'https://ridewithgps.com/{kind}s/{id}.json'
USER_AGENT = 'Mozilla/5.0 (X11; Linux x86_64) course-research'
FETCH_PAUSE_S = 1.0
SEARCH_RADIUS_MI = 40
SEARCH_PAGES = 6            # x100 results, newest first
MAX_TRIPS = 8               # race-day recordings used per race
MAX_TRIP_FETCH = 12         # ... chosen from this many downloaded
ENDS_M = 150.0              # a whole recording starts and ends this close
                            # to where the others do
MAX_ROUTES = 8              # drawn routes tried as the fallback line
MIN_RACE_M = 18.0 * MI
SHORT_RACES_M = (10000.0, 21097.5)  # shorter races that get a line as well:
SHORT_RACE_TOL = 0.005              # a road 10K, a half marathon, to within this
MIN_TRIP_POINTS = 2000      # a recording sparser than this over a marathon
#                             (in proportion over a shorter race) is not used

# A fix this close to the line is on it. Clean races sit 3.5-7 m off their
# line at the median and 21-39 m at the 99th percentile (road width, which
# side of it, ordinary GPS scatter).
TOL_M = 30.0
# Consensus: a stretch is agreed where the recordings' sideways scatter is
# this tight and enough of them are present.
AGREE_SPREAD_M = 15.0
CONSENSUS_REACH_M = 60.0    # a recording counts toward a point within this
LINE_STEP_M = 5.0
LINE_SMOOTH_M = 10.0
# The sweep that draws a race's line through the middle of its recordings
# (``_sweep``).
SWEEP_HOLE_M = 60.0         # consecutive fixes further apart than this: a
#                             hole, the recording is not counted across it
SWEEP_HEAD_M = 10.0         # a recording's heading: from this far before to
#                             this far after where it is
SWEEP_AHEAD_M = 60.0        # its next crossing is looked for this far along it
SWEEP_HOLD_M = 15.0         # one already this little past the cross-line (the
#                             inside of a bend) is counted where it is
SWEEP_RUN_M = 100.0         # the recordings form a consensus where a majority
                            # of them run together for at least this far (two
                            # failing watches cross each other for less)
SWEEP_LOOK_M = 5000.0       # ... looked for this far ahead along each of them
SWEEP_GAP_STRETCH = 1.5     # the mapped ways across a stretch nobody recorded
                            # are the course only while no longer than this
                            # many times the straight line across it
SWEEP_LEN = (0.95, 1.10)    # a swept line outside this share of the race's
#                             distance has lost the course: nothing is written
TURN_SEEN_DEG = 90.0        # a recording turning this much where the built
#                             line has a hairpin has that turn too
# The drawn route replaces the consensus only where disagreement is DENSE
# (this share of a window this long) — an isolated blip keeps the consensus.
BAD_WINDOW_M = 800.0
BAD_SHARE = 0.4
BAD_MIN_M = 300.0
# A real excursion: Max off the line by more than this at its widest ...
EXCURSION_MIN_OFF_M = 60.0
EXCURSION_MIN_EXTRA_M = 50.0    # ... and longer or shorter by this much,
EXCURSION_COMPANION_M = 40.0    # with other runners this close throughout
EXCURSION_COMPANIONS = 2        # (this many of them), their tracks agreeing
EXCURSION_AGREED = 0.8          # over this share of it.
EXCURSION_CONTEXT_S = 120.0     # the clock test's pace: this long either side
EXCURSION_JOIN_S = 20.0         # each end is walked out, at most this long, to
                                # where his track is nearest the line,
EXCURSION_TAPER_M = 30.0        # and slid on to the line over this much path
EXCURSION_MERGE_M = 150.0       # two departures this close are one
EXCURSION_SHARED_OFF_M = 15.0   # the finer, shared-only scale: off the line
EXCURSION_SHARED_PEAK_M = 25.0  # by this much, reaching this far,
EXCURSION_SHARED_FIXES = 5      # the other runners off it too for this many
EXCURSION_SHARED_SHARE = 0.9    # fixes, nearer his path than the line at
                                # this share of them (and he nearer theirs),
EXCURSION_SHARED_EXTRA_M = 10.0  # and longer or shorter by this much
START_LOCK_S = 10.0         # Max's first fix marks the start line if it
                            # came within this long of the gun
# Pinning.
STEADY_S = 10.0             # a fix beside the line still counts where its
STEADY_M = 10.0             # distance from it holds this steady this long
STEADY_REACH_M = 75.0       # ... out to this far (Berlin 2023's walk at mile
                            # 21.8: his watch sits a steady 42-68 m off)
HOLE_S = 10.0               # a valid run survives a hole this long
MIN_SEG_S = 45.0            # shorter islands of valid fixes are not trusted
CORR_SMOOTH_S = 60.0        # Gaussian sigma of the watch -> course correction
LATE_START_S = 30.0         # a watch is taken to have been started after the
                            # gun when the result runs this much longer than
                            # its own time to the finish point (2026-12-09:
                            # 109 s for the one late start, 11 s at most over
                            # the 28 other races on a line — start/stop
                            # presses, a line's last metres)
# Street snapping (a line that rests on ONE recording).
OVERPASS_URL = 'https://overpass-api.de/api/interpreter'
OVERPASS_AGENT = 'course-research/1.0'   # the browser-style agent is refused
OVERPASS_WAITS_S = (15.0, 30.0, 60.0, 120.0, 240.0)   # between tries when busy
OSM_KINDS = ('motorway|motorway_link|trunk|trunk_link|primary|primary_link|'
             'secondary|secondary_link|tertiary|tertiary_link|residential|'
             'unclassified|living_street|service|pedestrian|cycleway|path|'
             'footway|track')
ROAD_KINDS = frozenset(('motorway|motorway_link|trunk|trunk_link|primary|'
                        'primary_link|secondary|secondary_link|tertiary|'
                        'tertiary_link|residential|unclassified|'
                        'living_street').split('|'))    # carriageways
# Courses run entirely on roads through buildings so dense that no watch is
# to be believed about where: the line is the roads, start to finish, and no
# recording is ever kept in place of them. Named by Max, race by race.
ROADS_ONLY = frozenset(('chicago marathon',))
# Courses that LEAN on the mapped ways: the recordings are not their own
# witness there, so a mapped way wins over them out to ``SNAP_OFF_M`` and not
# only ``SNAP_WITNESS_OFF_M``. Named by Max (2026-12-09: "We can't do roads
# only for Mag Mile and Soldier Field because they have non-road parts. We
# should lean on roads though"; Soldier Field: "use the orange variant") —
# the tunnel under McCormick Place bends every recording 39 m off the road
# through it. Run Mag Mile already holds Michigan Avenue and is not named.
LEAN_ON_ROADS = frozenset(('soldier field 10',))
# Finish lines DEFINED by Max, where the recordings do not mark one: (lat, lon) of a point on the line across the course. Only how far
# along the course it is counts, not where across it. Bolder Boulder (Max,
# 2026-12-09: "The official map places the finish at the north 40 yard line
# ... The horizontal position isn't as relevant because the course is a wide
# marked swath of the field"): in 2024 he stopped his watch late, in 2025 it
# lost position inside the stadium, and the other runners stop theirs about
# 11 m past the line. North Shore Classic (approved by Max, 2026-12-09): 12 m
# before where the three recordings stop — the place of the one watch that
# ran through the mat at an even pace at its official finish clock time
# (11.6 m before; it was stopped 6 s later). The count-back of a late-started
# watch reads the finish there (``pin``).
FINISH_AT = {'bolder boulder': (40.009532, -105.267183),
             'north shore classic': (42.188029, -87.799998)}
FINISH_HEAD_M = 20.0        # a line short of its finish runs straight on in
#                             the direction of this much of its end
FINISH_REACH_M = 100.0      # a defined finish further than this from the end
#                             of the line built is not this course's: stop
OSM_AROUND_M = 150.0        # streets fetched within this of the recording,
OSM_AROUND_STEP_M = 200.0   # ... sampled this often
SNAP_STEP_M = 25.0          # one decision this often along the recording
SNAP_REACH_M = 100.0        # a street this far away can still be the course
SNAP_SIGMA_M = 25.0         # how far a recording wanders beside its street
SNAP_TURN_DEG = 30.0        # ... and how far its heading strays from it
SNAP_HEAD_M = 30.0          # heading of the recording: over this far each way
SNAP_OFF_M = 70.0           # a street that fits worse than one this far
                            # away, dead parallel: the course has left the
                            # streets there, and the recording is kept
SNAP_ROADS_ONLY_OFF_M = 400.0   # ... on a roads-only course: never, while
                                # any road can carry the line
SNAP_BETA_M = 10.0          # street distance may differ from recorded
                            # distance by about this much per step
SNAP_JUMP_M = 40.0          # ... and never by more than this
SNAP_SWITCH = 3.0           # cost of stepping on to / off the streets
SNAP_K = 8                  # candidate street segments per decision
SNAP_CORNER_M = 25.0        # a street corner is rounded over this far
SNAP_STRAIGHT_M = 100.0     # a straight stretch is at least this long
HAIRPIN_DEG = 120.0         # a hairpin or turnaround turns more than this in
                            # all (Max's figure) ...
HAIRPIN_WINDOW_M = 60.0     # ... within this far along the line
HAIRPIN_BASE_M = 10.0       # heading of the line: over this far either side
HAIRPIN_BLEND_M = 40.0      # the recordings hand over to the snapped line
                            # over this far (as to an organiser's track)
UNRECORDED_M = 6.0          # a snapped line this far beyond the outermost
                            # recording is where nobody ran
SNAP_WITNESS_M = 15.0       # Max's own fix this close to the recording: two
                            # watches agree, so there the recording is
SNAP_WITNESS_SIGMA_M = 10.0  # good to about this, and a street further
SNAP_WITNESS_OFF_M = 25.0   # than this from it is not the course
SNAP_CUTOFF_M = 400.0       # how far the street search runs between two
# An organiser's own digital track of the course, per race. Always named here
# explicitly (Max, Dec 2026: each one needs his approval, and they come from
# different sources) — never searched for. (source, id).
OFFICIAL_TRACKS = {
    '2023-11-26': ('plotaroute', 2294099),      # Seattle Marathon
    '2024-12-01': ('plotaroute', 2294099),
}
PLOTAROUTE_URL = 'https://www.plotaroute.com/get_route.asp'
OFFICIAL_STRAIGHT_TOL_M = 5.0   # a stretch of the track is straight while it
OFFICIAL_STRAIGHT_M = 200.0     # stays this close to one line this far
OFFICIAL_REACH_M = 40.0     # recordings this close to it run along it
OFFICIAL_BLEND_M = 40.0     # recordings hand over to the track over this far
SPUR_BASE_M = 10.0          # a heading is taken over this much line
SPUR_TURN_DEG = 100.0       # a hook: the line all but reverses ...
SPUR_BACK_DEG = 45.0        # ... and turns back the other way by this much
SPUR_WITHIN_M = 40.0        # ... within this far
SPUR_REACH_M = 30.0         # the corner it stands for is this near both legs
SPUR_TURNAROUND_COS = -0.5  # legs more than 120 degrees apart: a turnaround
MATCH_VMAX = 8.0            # m/s the forward search window opens at
MATCH_BACK_M = 30.0         # ... and reaches back from the furthest match
MATCH_RISE_M = 10.0         # a stretch of line ends once the fix is this
                            # much further from it than at its closest


# ── geometry ────────────────────────────────────────────────────────────

def _xy(lat, lon, lat0):
    return (np.asarray(lon, float) * 111320.0 * np.cos(np.radians(lat0)),
            np.asarray(lat, float) * 110540.0)


class Course:
    """A polyline with a distance along it (``s``, metres). ``total`` scales
    the whole length to a stated distance; None keeps it as drawn."""

    def __init__(self, lat, lon, total=None, step=2.0, s=None, lat0=None):
        lat, lon = np.asarray(lat, float), np.asarray(lon, float)
        self.lat0 = float(np.mean(lat)) if lat0 is None else float(lat0)
        x, y = _xy(lat, lon, self.lat0)
        if s is None:
            seg = np.hypot(np.diff(x), np.diff(y))
            keep = np.concatenate(([True], seg > 0.01))
            x, y = x[keep], y[keep]
            s = np.concatenate(([0.0],
                                np.cumsum(np.hypot(np.diff(x), np.diff(y)))))
            self.drawn_m = float(s[-1])
            if total:
                s = s * (total / s[-1])
        else:
            s = np.asarray(s, float)
            self.drawn_m = float(s[-1])
        g = np.arange(0.0, s[-1], step * s[-1] / max(self.drawn_m, 1e-9))
        self.x, self.y, self.s = np.interp(g, s, x), np.interp(g, s, y), g
        self.total = float(s[-1])

    def latlon(self):
        return (self.y / 110540.0,
                self.x / (111320.0 * np.cos(np.radians(self.lat0))))

    def match(self, t, lat, lon, t0=None, tol=TOL_M):
        """(course distance, metres off the line) of each fix.

        The search window only moves forward, and only from a fix that
        landed within ``tol`` — a fix that is off the line never drags the
        window with it. It reaches back ``MATCH_BACK_M`` from the FURTHEST
        point matched so far (not from the last match: a step back allowed
        at every fix compounds, and on an out-and-back the match then walks
        home down the outbound leg). Inside the window the fix takes the
        FIRST stretch of line it is on, not the nearest one: where the
        course passes the same ground twice the earlier passage comes
        first — except that it does not go back behind the furthest point
        when the line ahead fits it at least as well (a turnaround). ``t0`` is the clock at distance 0 (the gun); a late first
        fix is looked for as far along as it could have got by then."""
        fx, fy = _xy(lat, lon, self.lat0)
        t = np.asarray(t, float)
        out_s = np.full(len(t), np.nan)
        out_x = np.full(len(t), np.nan)
        s_prev, t_prev = 0.0, (t[0] if t0 is None else t0)
        s_top = 0.0
        for i in range(len(t)):
            lo = int(np.searchsorted(self.s, s_top - MATCH_BACK_M))
            hi = int(np.searchsorted(
                self.s, s_prev + MATCH_VMAX * (t[i] - t_prev) + 60.0))
            hi = max(hi, lo + 2)
            d = np.hypot(self.x[lo:hi] - fx[i], self.y[lo:hi] - fy[i])
            j = _first_basin(d, tol)
            if self.s[lo + j] < s_top:
                # Behind the furthest point reached: a step back, or a leg
                # already run. Past a turnaround the way back lies on the
                # way out, and "the earlier passage first" pinned every fix
                # of the return to the outbound leg until it was 60 m off —
                # so a curve after the turn was cut straight across, by
                # every recording alike (Seattle 2025, mile 9.8; Max: "all
                # runners follow the same curve. Why is that?"). The fix
                # goes back only when the line ahead does not fit as well.
                k = int(np.searchsorted(self.s, s_top)) - lo
                if 0 <= k < len(d):
                    j2 = k + _first_basin(d[k:], tol)
                    if d[j2] <= d[j]:
                        j = j2
            out_s[i], out_x[i] = self.s[lo + j], d[j]
            if d[j] <= tol:
                s_prev, t_prev = self.s[lo + j], t[i]
                s_top = max(s_top, s_prev)
        return out_s, out_x


def _first_basin(d, tol):
    """Index of the fix's place in a window of line distances ``d``: the
    lowest point of the first stretch within ``tol``, the stretch ending
    once the distance has climbed ``MATCH_RISE_M`` back out of it. The
    plain minimum when nothing is within ``tol``."""
    within = d <= tol
    if not within.any():
        return int(np.argmin(d))
    a = int(np.argmax(within))
    climb = d[a:] > np.minimum.accumulate(d[a:]) + MATCH_RISE_M
    b = a + (int(np.argmax(climb)) if climb.any() else len(d) - a)
    return a + int(np.argmin(d[a:b]))


def _smooth_xy(x, y, step, width):
    k = max(int(round(width / step)), 1)
    if k <= 1:
        return x, y
    ker = np.ones(k) / k
    xs = np.convolve(np.pad(x, k, mode='edge'), ker, 'same')[k:-k]
    ys = np.convolve(np.pad(y, k, mode='edge'), ker, 'same')[k:-k]
    return xs, ys


def _path_len(x, y):
    return float(np.hypot(np.diff(x), np.diff(y)).sum())


def _runs(mask):
    """[(i, j)] index ranges (j exclusive) of the True runs of ``mask``."""
    m = np.concatenate(([False], np.asarray(mask, bool), [False]))
    d = np.diff(m.astype(int))
    return list(zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]))


# ── sources ─────────────────────────────────────────────────────────────

def _slug(text):
    return re.sub(r'[^a-z0-9]+', '_', str(text).lower()).strip('_')


def _get_json(url, params, cache):
    """A cached GET. Announces every request that actually leaves."""
    if cache.exists():
        return json.loads(cache.read_text())
    cache.parent.mkdir(parents=True, exist_ok=True)
    full = url + ('?' + urllib.parse.urlencode(params) if params else '')
    print(f'[course_lines] fetch {full[:110]}')
    req = urllib.request.Request(full, headers={'User-Agent': USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        body = resp.read().decode('utf-8')
    time.sleep(FETCH_PAUSE_S)
    cache.write_text(body)
    return json.loads(body)


def _search(event, place, trips):
    """Every public result for a race name near a place: recordings (newest
    first, paged) or drawn routes."""
    out = []
    pages = SEARCH_PAGES if trips else 1
    for page in range(pages):
        params = [('search[keywords]', event),
                  ('search[start_location]', place),
                  ('search[start_distance]', SEARCH_RADIUS_MI),
                  ('search[limit]', 100), ('search[offset]', page * 100)]
        if trips:
            params += [('search[models][]', 'Trip'),
                       ('search[sort_by]', 'departed_at desc')]
        kind = 'trips' if trips else 'routes'
        cache = RAW_DIR / f'search_{_slug(event)}_{_slug(place)}_{kind}_{page}.json'
        res = _get_json(SEARCH_URL, params, cache).get('results') or []
        out += res
        if len(res) < 100:
            break
    return out


def _track(kind, ident):
    """(t, lat, lon) of a public trip (t in seconds from its first fix) or a
    drawn route (t is its point index), positions only."""
    d = _get_json(ITEM_URL.format(kind=kind, id=ident), None,
                  RAW_DIR / f'{kind}_{ident}.json')
    d = d.get(kind) or d
    pts = [p for p in d.get('track_points') or [] if 'x' in p and 'y' in p]
    if kind == 'trip':
        pts = [p for p in pts if p.get('t')]
    if len(pts) < 50:
        return None
    lat = np.array([p['y'] for p in pts], float)
    lon = np.array([p['x'] for p in pts], float)
    if kind == 'trip':
        t = np.array([p['t'] for p in pts], float)
        order = np.argsort(t, kind='stable')
        t, lat, lon = t[order] - t[order][0], lat[order], lon[order]
    else:
        t = np.arange(len(pts), dtype=float)
    return t, lat, lon


def _official(date):
    """(id, lat, lon) of the organiser's track approved for a race, or
    None."""
    src = OFFICIAL_TRACKS.get(date)
    if src is None:
        return None
    kind, ident = src
    d = _get_json(PLOTAROUTE_URL, [('RouteID', ident)],
                  RAW_DIR / f'official_{kind}_{ident}.json')
    pts = json.loads(d.get('RouteData') or '[]')
    if len(pts) < 50:
        return None
    return (f'{kind}:{ident}', np.array([q['lat'] for q in pts], float),
            np.array([q['lng'] for q in pts], float))


def _straights(vx, vy):
    """[(s0, s1)] of the stretches of a drawn polyline that are straight:
    every point of the stretch within ``OFFICIAL_STRAIGHT_TOL_M`` of the line
    between its ends, for ``OFFICIAL_STRAIGHT_M`` or more."""
    vs = np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(vx), np.diff(vy)))))
    out, i, n = [], 0, len(vx)

    def fits(a, b):
        dx, dy = vx[b] - vx[a], vy[b] - vy[a]
        ln = max(np.hypot(dx, dy), 1e-9)
        off = np.abs((vx[a:b + 1] - vx[a]) * dy - (vy[a:b + 1] - vy[a]) * dx)
        return float(off.max() / ln) <= OFFICIAL_STRAIGHT_TOL_M

    while i < n - 1:
        j = i + 1
        while j + 1 < n and fits(i, j + 1):
            j += 1
        if vs[j] - vs[i] >= OFFICIAL_STRAIGHT_M:
            out.append((float(vs[i]), float(vs[j])))
        i = j
    return out


def _follow_official(x, y, agree, lat0, la, lo):
    """The consensus line with the organiser's track fused in (Max, Dec
    2026). A hand-drawn track says which streets the course takes, and on a
    STRAIGHT street that is the whole shape — while the recordings wander
    there between tall buildings, and the wander is length the course does
    not have (Seattle 2023, mile 0.75-1.00: +32 m). On a bend it is only a
    few chords, coarser than five watches. So:

    * where the track is straight and the recordings run along it, the line
      is the track (handing over across ``OFFICIAL_BLEND_M`` at each end, so
      corners stay as the runners took them);
    * where the recordings AGREE with each other away from it, they stand
      (the course was laid on the next street that day: Seattle mile 14, one
      block over in both 2023 and 2024);
    * everywhere else — bends — the recordings, and where those do not
      agree (every watch failed) ``_splice`` takes the stretch from the
      track, as it would from any drawn route.

    Returns (x, y, share of the line taken from the track)."""
    f = 111320.0 * np.cos(np.radians(lat0))
    ref = Course(la, lo, lat0=lat0)
    u = np.arange(len(x)) * LINE_STEP_M
    # Pseudo-clock: the search window opens two metres of track per metre of
    # line.
    s, xt = ref.match(u / (MATCH_VMAX / 2.0), y / 110540.0, x / f,
                      tol=OFFICIAL_REACH_M)
    on = xt <= OFFICIAL_REACH_M
    if on.sum() < 10:
        return x, y, 0.0
    idx = np.arange(len(x))
    sr = np.maximum.accumulate(np.interp(idx, idx[on], s[on]))
    # Recordings that agree with each other away from the track stand, out to
    # where the two coincide again.
    stand = np.zeros(len(x), bool)
    for i, j in _runs(~on):
        if agree[i:j].mean() <= 0.5:
            continue
        while i > 0 and xt[i - 1] > TOL_M / 2:
            i -= 1
        while j < len(x) and xt[j] > TOL_M / 2:
            j += 1
        stand[i:j] = True
    # How far inside a straight stretch of the track each point is.
    vx, vy = _xy(la, lo, lat0)
    keep = np.concatenate(([True], np.hypot(np.diff(vx), np.diff(vy)) > 0.01))
    inside = np.zeros(len(x))
    for s0, s1 in _straights(vx[keep], vy[keep]):
        m = (sr > s0) & (sr < s1)
        inside[m] = np.minimum(sr[m] - s0, s1 - sr[m])
    inside[stand] = 0.0
    # ... and how far from the nearest point that keeps the recordings.
    w = np.clip(np.minimum(inside, _gap(inside <= 0) * LINE_STEP_M)
                / OFFICIAL_BLEND_M, 0.0, 1.0)
    rx, ry = np.interp(sr, ref.s, ref.x), np.interp(sr, ref.s, ref.y)
    x, y = x + w * (rx - x), y + w * (ry - y)
    return x, y, float((w >= 0.5).mean())


def _spurs(x, y):
    """The hooks in a line: [(s0, s1, cx, cy)], the stretch of line to drop
    and the single corner that replaces it.

    A consensus of recordings can run a few metres down the wrong street
    before it comes back to the right one — where part of the field took a
    wrong turn, the median goes with them until they are out of reach
    (Seattle 2024, 0.26 mi: 20 m south past the corner, back north-east, then
    on down the course; Max, 2026-12-09: "that hook should be smoothed
    out"). No course does that. A hook is the line all but reversing
    (``SPUR_TURN_DEG`` between the ``SPUR_BASE_M`` before a point and after
    it) and then turning back the other way within ``SPUR_WITHIN_M`` — a
    turnaround on an out-and-back turns once, or twice the same way. What it
    stands for is one corner: where the leg coming in, run on, meets the leg
    going out, run back."""
    s = np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))))
    g = np.arange(0.0, s[-1], 1.0)
    gx, gy = np.interp(g, s, x), np.interp(g, s, y)
    k = int(SPUR_BASE_M)
    if len(g) < 4 * k:
        return []
    hb = np.arctan2(gy[k:-k] - gy[:-2 * k], gx[k:-k] - gx[:-2 * k])
    ha = np.arctan2(gy[2 * k:] - gy[k:-k], gx[2 * k:] - gx[k:-k])
    turn = np.zeros(len(g))
    turn[k:-k] = np.degrees((ha - hb + np.pi) % (2.0 * np.pi) - np.pi)
    out, last = [], -1
    for i, j in _runs(np.abs(turn) >= SPUR_TURN_DEG):
        t1 = i + int(np.argmax(np.abs(turn[i:j])))
        if t1 <= last:
            continue
        w = slice(t1 + 1, min(t1 + int(SPUR_WITHIN_M) + 1, len(g) - 2 * k))
        back = -np.sign(turn[t1]) * turn[w]
        if len(back) == 0 or back.max() < SPUR_BACK_DEG:
            continue
        t2 = w.start + int(np.argmax(back))
        # The leg in, at the point of it nearest the second turn; the leg
        # out, clear of that turn.
        lo = max(t1 - 2 * int(SPUR_WITHIN_M), k)
        a = lo + int(np.argmin(np.hypot(gx[lo:t1] - gx[t2], gy[lo:t1] - gy[t2])))
        b = min(t2 + k // 2, len(g) - k - 1)
        din = np.array([gx[a] - gx[a - k], gy[a] - gy[a - k]])
        dout = np.array([gx[b + k] - gx[b], gy[b + k] - gy[b]])
        din, dout = din / np.hypot(*din), dout / np.hypot(*dout)
        if float(din @ dout) < SPUR_TURNAROUND_COS:
            # The leg out heads back the way the leg in came: a turnaround
            # on an out-and-back (round a bend it turns back twice).
            continue
        det = din[0] * -dout[1] + dout[0] * din[1]
        rhs = np.array([gx[b] - gx[a], gy[b] - gy[a]])
        s0, s1, cx, cy = g[a], g[b], None, None
        if abs(det) > 0.2:
            t = (rhs[0] * -dout[1] + dout[0] * rhs[1]) / det
            u = (din[0] * rhs[1] - din[1] * rhs[0]) / det
            if abs(t) <= SPUR_REACH_M and abs(u) <= SPUR_REACH_M:
                cx, cy = gx[a] + t * din[0], gy[a] + t * din[1]
                s0, s1 = g[a] + min(t, 0.0), g[b] + max(u, 0.0)
        out.append((float(s0), float(s1), cx, cy))
        last = int(np.searchsorted(g, s1))
    return out


def _despur(x, y):
    """``(x, y)`` without its hooks (``_spurs``), and how many there were."""
    found = _spurs(x, y)
    if not found:
        return x, y, 0
    s = np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))))
    keep = np.ones(len(x), bool)
    ins = []
    for s0, s1, cx, cy in found:
        keep &= (s <= s0) | (s >= s1)
        ends = ([np.interp(s0, s, x)], [np.interp(s0, s, y)],
                [np.interp(s1, s, x)], [np.interp(s1, s, y)])
        mid = ([], []) if cx is None else ([cx], [cy])
        ins.append((0.5 * (s0 + s1), ends[0] + mid[0] + ends[2],
                    ends[1] + mid[1] + ends[3]))
    order = np.concatenate((s[keep], [m for m, _x, _y in ins for _ in _x]))
    px = np.concatenate((x[keep], [v for _m, qx, _y in ins for v in qx]))
    py = np.concatenate((y[keep], [v for _m, _x, qy in ins for v in qy]))
    k = np.argsort(order, kind='stable')
    return px[k], py[k], len(found)


def _gap(mask):
    """Samples from each position to the nearest True of ``mask``."""
    idx = np.arange(len(mask))
    far = 10 ** 9
    last = np.maximum.accumulate(np.where(mask, idx, -far))
    nxt = np.minimum.accumulate(np.where(mask, idx, far)[::-1])[::-1]
    return np.minimum(idx - last, nxt - idx)


# ── streets ─────────────────────────────────────────────────────────────

def _streets(x, y, lat0, cache, roads_only=False):
    """The street network along a line, from OpenStreetMap (cached):
    (node x, node y, edge ends (n, 2), edge lengths). Every mapped way a
    runner can be on counts — roads, park roads, greenways, paths — but not
    sidewalks, which only shadow their street."""
    if cache.exists():
        data = json.loads(cache.read_text())
    else:
        s = np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))))
        g = np.arange(0.0, s[-1], OSM_AROUND_STEP_M)
        lat = np.interp(g, s, y) / 110540.0
        lon = np.interp(g, s, x) / (111320.0 * np.cos(np.radians(lat0)))
        pts = ','.join(f'{a:.5f},{b:.5f}' for a, b in zip(lat, lon))
        q = (f'[out:json][timeout:180];way[highway~"^({OSM_KINDS})$"]'
             f'(around:{OSM_AROUND_M:.0f},{pts});out geom;')
        print(f'[course_lines] fetch {OVERPASS_URL} (streets along '
              f'{s[-1] / 1000:.1f} km of line)')
        req = urllib.request.Request(
            OVERPASS_URL, data=urllib.parse.urlencode({'data': q}).encode(),
            headers={'User-Agent': OVERPASS_AGENT})
        # The public server refuses outright when its queue is full (HTTP
        # 502/429/503/504, "retry your request using exponential backoff"):
        # that is its load, not the query. CIM 2026 was refused on five
        # single tries over one day.
        for wait in OVERPASS_WAITS_S + (None,):
            try:
                with urllib.request.urlopen(req, timeout=240) as resp:
                    body = resp.read().decode('utf-8')
                break
            except urllib.error.HTTPError as exc:
                if wait is None or exc.code not in (429, 502, 503, 504):
                    raise
                print(f'[course_lines] street server busy (HTTP {exc.code}); '
                      f'trying again in {wait:.0f} s')
                time.sleep(wait)
        data = json.loads(body)
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(body)
    ids, nx, ny, ends = {}, [], [], set()
    for w in data.get('elements') or []:
        tags, geom = w.get('tags') or {}, w.get('geometry') or []
        if (len(geom) < 2 or tags.get('area') == 'yes'
                or tags.get('footway') in ('sidewalk', 'crossing')
                or tags.get('service') in ('parking_aisle', 'driveway')
                or (roads_only and tags.get('highway') not in ROAD_KINDS)):
            continue
        wx, wy = _xy([p['lat'] for p in geom], [p['lon'] for p in geom], lat0)
        prev = None
        for p, px, py in zip(geom, wx, wy):
            key = (round(p['lat'], 7), round(p['lon'], 7))
            if key not in ids:
                ids[key] = len(nx)
                nx.append(px)
                ny.append(py)
            cur = ids[key]
            if prev is not None and prev != cur:
                ends.add((min(prev, cur), max(prev, cur)))
            prev = cur
    nx, ny = np.array(nx), np.array(ny)
    ends = np.array(sorted(ends), int).reshape(-1, 2)
    length = np.hypot(nx[ends[:, 0]] - nx[ends[:, 1]],
                      ny[ends[:, 0]] - ny[ends[:, 1]])
    return nx, ny, ends, length


def _straighten(px, py, tol, min_len):
    """A street path with its effectively straight stretches drawn as
    straight lines. Returns (x, y, metres made straight, which of the
    points given were kept).

    A map draws a street as a chain of short pieces, and a divided street as
    two chains that merge and part; a line that follows them waves about a
    road that runs straight (Max, 2026-12-09, of Beacon Street at mile 24.9:
    "the problem is when a track that claims to snap to a road waves around
    its real shape ... road segments that are effectively straight should
    get an actual straight line"). So the path is cut at the fewest of its
    own points that leave every piece within ``tol`` of the straight line
    between its ends, and each piece ``min_len`` or longer IS that straight
    line. The shorter pieces are corners and real curves, and keep the
    mapped shape."""
    cut = np.zeros(len(px), bool)
    cut[[0, -1]] = True
    stack = [(0, len(px) - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1:
            continue
        dx, dy = px[b] - px[a], py[b] - py[a]
        qx, qy = px[a + 1:b] - px[a], py[a + 1:b] - py[a]
        t = np.clip((qx * dx + qy * dy) / max(dx * dx + dy * dy, 1e-9), 0.0, 1.0)
        off = np.hypot(qx - t * dx, qy - t * dy)
        k = int(off.argmax())
        if off[k] > tol:
            cut[a + 1 + k] = True
            stack += [(a, a + 1 + k), (a + 1 + k, b)]
    v = np.flatnonzero(cut)
    keep, straight = cut.copy(), 0.0
    for a, b in zip(v[:-1], v[1:]):
        ln = float(np.hypot(px[b] - px[a], py[b] - py[a]))
        if ln >= min_len:
            straight += ln
        else:
            keep[a:b + 1] = True
    return px[keep], py[keep], straight, keep


def _hairpins(x, y):
    """The hairpins and turnarounds of a line: [(from, to)] in metres along
    it. A place where the line turns more than ``HAIRPIN_DEG`` in all
    within ``HAIRPIN_WINDOW_M`` (its heading taken over ``HAIRPIN_BASE_M``
    either side), with the window about it."""
    s = np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))))
    e = np.arange(0.0, s[-1], LINE_STEP_M)
    px, py = np.interp(e, s, x), np.interp(e, s, y)
    b = max(int(HAIRPIN_BASE_M / LINE_STEP_M), 1)
    n = max(int(HAIRPIN_WINDOW_M / LINE_STEP_M / 2.0), 1)
    if len(e) <= 2 * (b + n):
        return []
    head = np.unwrap(np.arctan2(py[2 * b:] - py[:-2 * b],
                                px[2 * b:] - px[:-2 * b]))
    turn = np.degrees(np.abs(head[2 * n:] - head[:-2 * n]))
    mid = e[b + n:len(e) - b - n]
    return [(float(mid[i] - HAIRPIN_WINDOW_M / 2.0),
             float(mid[j - 1] + HAIRPIN_WINDOW_M / 2.0))
            for i, j in _runs(turn > HAIRPIN_DEG)]


def _off_street(x, y, lat0, tracks, px, py, arc, agreed=None):
    """Where a snapped line (px, py) runs where no recording did: [(from,
    to)] in metres along the line it was snapped from (x, y), the aggregate
    of ``tracks``. ``arc`` says how far along (x, y) each snapped point
    stands.

    Max, 2026-12-09: "street snapping cannot add distance or create a
    corner that wasn't measured, it can only smooth out wavy lines or
    corners that the aggregate doesn't actually support." A snap that
    straightens a line through the middle of wavy recordings stays among
    them; one that bulges on to another mapped way, or cuts a corner they
    all ran round, leaves every one of them behind. So: sideways from the
    aggregate, a stretch where the snapped line lies outside EVERY
    recording, and gets more than ``UNRECORDED_M`` beyond the outermost
    one, is not snapped. (Measured on his Chicago examples: added length
    and added turning do not tell the snaps he accepted from the ones he
    did not; this does.) Judged only where a majority of the recordings
    are on the line — and, given ``agreed`` (the points of the line the
    recordings form a consensus on), only within ``SNAP_WITNESS_M`` of one
    of those: under a roof two failing watches are both "on the line", 40 m
    apart, and a street between them is outside neither's error."""
    f = 111320.0 * np.cos(np.radians(lat0))
    ref = Course(y / 110540.0, x / f, lat0=lat0)
    u = np.arange(0.0, ref.s[-1], LINE_STEP_M)
    lx, ly = np.interp(u, ref.s, ref.x), np.interp(u, ref.s, ref.y)
    tx, ty = np.gradient(lx), np.gradient(ly)
    norm = np.maximum(np.hypot(tx, ty), 1e-9)
    nx, ny = -ty / norm, tx / norm                   # to the left of the line
    side = np.vstack([(qx - lx) * nx + (qy - ly) * ny for qx, qy in
                      (_on_line(ref, tr, u) for tr in tracks)])
    there = np.isfinite(side).sum(0) >= len(tracks) // 2 + 1
    if agreed is not None:
        from scipy.spatial import cKDTree
        there &= (cKDTree(np.column_stack(agreed)).query(
            np.column_stack((lx, ly)))[0] <= SNAP_WITNESS_M
                  if len(agreed[0]) else False)
    # The snapped line at the same steps along the line given.
    ps = np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(px), np.diff(py)))))
    pu = np.interp(u, arc, ps)
    snap = ((np.interp(pu, ps, px) - lx) * nx
            + (np.interp(pu, ps, py) - ly) * ny)
    beyond = np.full(len(u), -np.inf)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning)
        lo, hi = np.nanmin(side[:, there], 0), np.nanmax(side[:, there], 0)
    beyond[there] = np.where(snap[there] >= 0.0, snap[there] - hi,
                             lo - snap[there])
    return [(float(u[i]), float(u[j - 1])) for i, j in _runs(beyond > 0.0)
            if beyond[i:j].max() > UNRECORDED_M]


def _keep_recorded(x, y, px, py, arc, turns):
    """A street-snapped line (px, py) with stretches of the line it was
    snapped from (x, y) put back as they were: its hairpins
    (``_hairpins``) and where the snap runs where no recording did
    (``_off_street``). ``arc`` says how far along (x, y) each
    snapped point stands; ``turns`` are the stretches, in metres along it.

    Max, 2026-12-09: "For hairpins and turnarounds, reject street snapping
    and follow the aggregate with a handover when the angle of its total
    turn is more than 120 degrees. These are cases where street snapping
    doesn't help measure a corner, and the aggregate gives us more
    fidelity." A street map draws a turnaround as two centrelines meeting
    at a point somewhere past, or short of, where the runners turned.
    Through each stretch the line is the recordings', point for point; it
    hands over to the snapped line across ``HAIRPIN_BLEND_M`` either side."""
    s = np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))))

    def share(v):
        """How much of the line at v metres along is the recordings'."""
        away = np.min([np.maximum(np.maximum(a - v, v - b), 0.0)
                       for a, b in turns], axis=0)
        return np.clip(1.0 - away / HAIRPIN_BLEND_M, 0.0, 1.0)

    w = share(arc)
    bx = (1.0 - w) * px + w * np.interp(arc, s, x)
    by = (1.0 - w) * py + w * np.interp(arc, s, y)
    own, snapped = share(s) >= 1.0, w < 1.0
    order = np.argsort(np.concatenate((arc[snapped], s[own])), kind='stable')
    return (np.concatenate((bx[snapped], x[own]))[order],
            np.concatenate((by[snapped], y[own]))[order])


def _snap_to_streets(x, y, lat0, cache, witness=None, straight_tol=None,
                     tracks=None, roads_only=False, gaps=None, agreed=None):
    """A recorded line moved on to the streets it ran (Max, Dec 2026: one
    runner's recording wanders tens of metres beside a straight street
    downtown, and nothing outvotes it). Returns (x, y, diagnostics).

    Every ``SNAP_STEP_M`` along the recording the course is on one of the
    nearby street segments, or off the streets altogether. The sequence
    chosen is the one that stays near the recording AND whose distance along
    the streets, step by step, is the distance the recording covered — so
    it cannot hop to the parallel street a block over, and it resolves loops
    and out-and-backs in the order they were run. Where no street within
    ``SNAP_OFF_M`` fits, the recording itself is kept: the course left the
    streets there.

    ``witness`` is Max's own track (x, y). Where one of his fixes sits on
    the recording, two watches that never met agree on where the course
    went, and the recording is held much more tightly: a street
    ``SNAP_WITNESS_OFF_M`` away is not the course, however well it would
    otherwise fit (the Nashville ballpark: the course goes through the
    concourse and round the warning track, both watches show it, and the
    streets outside are 30 m away and parallel).

    ``straight_tol`` (metres) draws the effectively straight streets as
    straight lines — see ``_straighten``. Off by default: only the pooled
    Boston line has it (Max approved it there alone, 2026-12-09).

    ``roads_only`` (a race in ``ROADS_ONLY``; Max, 2026-12-09, of Chicago:
    "Chicago took place entirely on roads and should never leave a road. No
    one's route is trusted at all here because it's all in dense buildings.
    Every place I see recordings kept is wrong. For this course, we must use
    only the roads"): only carriageways are candidates (``ROAD_KINDS`` — no
    footways, paths or service ways), the recording is kept only where no
    road at all can carry the line, no witness holds it, and no stretch
    outside every recording is handed back. Down State Street through the
    Loop (miles 1.55-2.05) all eight recordings sit 6-16 m east of the
    street, 29 m beside Macy's — inside the block. A hairpin is still the
    recordings' ("the recordings can handle that one turnaround": Canalport
    Avenue on to Cermak Road, mile 20.4, where the mapped centrelines meet
    20 m past where all eight turn, +40 m).

    ``gaps`` [(from, to) in metres along the line given] are the stretches
    of it nobody recorded (``_sweep``: a straight run across a tunnel or an
    underpass, between the last place the recordings agreed and the next).
    The straight run is no measurement, so nothing is fitted to it: one
    decision is taken at each end, and between the two the line follows the
    mapped ways — the shortest way along them, while that is no longer than
    ``SWEEP_GAP_STRETCH`` times the straight run; otherwise the straight
    run stays. No hairpin and no hand-back is read off a gap.

    ``agreed`` (points): where the recordings form a consensus. Only there
    is a stretch handed back to them (``_off_street``) or a hairpin kept
    as they drew it."""
    gaps = [(a, b) for a, b in (gaps or []) if b > a]
    nx, ny, ends, length = _streets(x, y, lat0, cache, roads_only)
    if roads_only:
        witness = None
    if len(ends) == 0:
        return x, y, {'snapped_pct': 0.0}
    adj = [[] for _ in range(len(nx))]
    for (u, v), w in zip(ends, length):
        adj[u].append((v, w))
        adj[v].append((u, w))
    reach_memo = {}

    def reach(src, cutoff=SNAP_CUTOFF_M):
        """Street distance (and the way back) from a node, out to the cutoff."""
        memo_key = (src, cutoff)
        if memo_key not in reach_memo:
            dist, prev, heap = {src: 0.0}, {}, [(0.0, src)]
            while heap:
                d, u = heapq.heappop(heap)
                if d > dist.get(u, np.inf):
                    continue
                for v, w in adj[u]:
                    nd = d + w
                    if nd <= cutoff and nd < dist.get(v, np.inf):
                        dist[v], prev[v] = nd, u
                        heapq.heappush(heap, (nd, v))
            reach_memo[memo_key] = (dist, prev)
        return reach_memo[memo_key]

    s = np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))))
    g = np.append(np.arange(0.0, s[-1], SNAP_STEP_M), s[-1])
    for a, b in gaps:
        g = np.concatenate((g[(g <= a) | (g >= b)], [a, b]))
    g = np.unique(g)
    # (the decision after which a gap lies, and how far the streets may run
    # across it)
    span = {int(np.searchsorted(g, b)): SWEEP_GAP_STRETCH * (b - a) + SNAP_JUMP_M
            for a, b in gaps}
    ox, oy = np.interp(g, s, x), np.interp(g, s, y)
    ax, ay = nx[ends[:, 0]], ny[ends[:, 0]]
    ex, ey = nx[ends[:, 1]] - ax, ny[ends[:, 1]] - ay
    l2 = np.maximum(length ** 2, 1e-9)
    # Which way the recording is heading at each step, and each street runs.
    g0, g1 = g - SNAP_HEAD_M, g + SNAP_HEAD_M
    for a, b in gaps:               # ... never read off a gap
        g1 = np.where((g <= a) & (g1 > a), np.maximum(a, g + 1.0), g1)
        g0 = np.where((g >= b) & (g0 < b), np.minimum(b, g - 1.0), g0)
    hx = np.interp(g1, s, x) - np.interp(g0, s, x)
    hy = np.interp(g1, s, y) - np.interp(g0, s, y)
    head = np.arctan2(hy, hx)
    bearing = np.arctan2(ey, ex)
    seen = np.zeros(len(g), bool)
    if witness is not None and len(witness[0]):
        from scipy.spatial import cKDTree
        near_w, _i = cKDTree(np.column_stack(witness)).query(
            np.column_stack((ox, oy)))
        seen = near_w <= SNAP_WITNESS_M
    cands = []          # per step: [(edge, offset m, x, y, emission cost)]
    for px, py, h, two in zip(ox, oy, head, seen):
        sigma = SNAP_WITNESS_SIGMA_M if two else SNAP_SIGMA_M
        off = SNAP_WITNESS_OFF_M if two else SNAP_OFF_M
        if roads_only:
            off = SNAP_ROADS_ONLY_OFF_M
        t = np.clip(((px - ax) * ex + (py - ay) * ey) / l2, 0.0, 1.0)
        qx, qy = ax + t * ex, ay + t * ey
        d = np.hypot(qx - px, qy - py)
        # A street is the same street run either way: the angle is mod 180.
        turn = np.degrees(np.abs(np.arcsin(np.sin(bearing - h))))
        fit = (0.5 * (d / sigma) ** 2
               + 0.5 * (turn / SNAP_TURN_DEG) ** 2)
        near = np.nonzero(d <= SNAP_REACH_M)[0]
        near = near[np.argsort(fit[near])][:SNAP_K]
        c = [(int(e), float(t[e] * length[e]), float(qx[e]), float(qy[e]),
              float(fit[e])) for e in near]
        # Off the streets: where the recording itself is.
        c.append((-1, 0.0, float(px), float(py), 0.5 * (off / sigma) ** 2))
        cands.append(c)

    def street_m(a, b, cutoff=SNAP_CUTOFF_M):
        """(street distance, node path) between two candidates."""
        if a[0] < 0 or b[0] < 0:
            return float(np.hypot(a[2] - b[2], a[3] - b[3])), None
        if a[0] == b[0]:
            return abs(a[1] - b[1]), []
        best, path = np.inf, None
        for na, da in ((ends[a[0], 0], a[1]), (ends[a[0], 1], length[a[0]] - a[1])):
            dist, _prev = reach(int(na), cutoff)
            for nb, db in ((ends[b[0], 0], b[1]), (ends[b[0], 1], length[b[0]] - b[1])):
                m = da + dist.get(int(nb), np.inf) + db
                if m < best:
                    best, path = m, (int(na), int(nb))
        return best, path

    cost = [np.array([c[4] for c in cands[0]])]
    back = []
    for k in range(1, len(cands)):
        step = float(g[k] - g[k - 1])
        prev_c, cur_c = cands[k - 1], cands[k]
        tr = np.empty((len(prev_c), len(cur_c)))
        for i, a in enumerate(prev_c):
            for j, b in enumerate(cur_c):
                if k in span:
                    # Across a gap: along the mapped ways if they join the
                    # two, else straight; no distance was measured to fit.
                    m, _p = street_m(a, b, span[k])
                    tr[i, j] = (np.inf if m > span[k] else
                                SNAP_SWITCH if (a[0] < 0) != (b[0] < 0) else 0.0)
                    continue
                m, _p = street_m(a, b)
                if abs(m - step) > SNAP_JUMP_M:
                    # No detour round the block to join two segments: if the
                    # streets do not connect them directly, the course is
                    # off the streets between the two.
                    tr[i, j] = np.inf
                    continue
                tr[i, j] = (abs(m - step) / SNAP_BETA_M
                            + (SNAP_SWITCH if (a[0] < 0) != (b[0] < 0) else 0.0))
        tot = cost[-1][:, None] + tr
        back.append(np.argmin(tot, axis=0))
        cost.append(tot.min(axis=0) + np.array([c[4] for c in cur_c]))
    pick = [int(np.argmin(cost[-1]))]
    for b in back[::-1]:
        pick.append(int(b[pick[-1]]))
    pick = pick[::-1]
    chosen = [cands[k][j] for k, j in enumerate(pick)]

    def lay(chosen):
        """The chosen sequence as points, one list per step."""
        steps = [([chosen[0][2]], [chosen[0][3]])]
        for k in range(1, len(chosen)):
            a, b = chosen[k - 1], chosen[k]
            qx, qy = [], []
            if b[0] < 0:
                # Off the streets: the recording, point for point.
                m = (s > g[k - 1]) & (s < g[k])
                qx += list(x[m])
                qy += list(y[m])
            elif a[0] >= 0 and a[0] != b[0]:
                cut = span.get(k, SNAP_CUTOFF_M)
                _m, ends_ab = street_m(a, b, cut)
                if ends_ab is not None:
                    na, nb = ends_ab
                    _dist, prev = reach(na, cut)
                    nodes = [nb]
                    while nodes[-1] != na:
                        nodes.append(prev[nodes[-1]])
                    qx += [float(nx[n]) for n in nodes[::-1]]
                    qy += [float(ny[n]) for n in nodes[::-1]]
            steps.append((qx + [b[2]], qy + [b[3]]))
        return steps

    steps = lay(chosen)
    rec = np.diff(g, prepend=g[0])
    px = [v for qx, _qy in steps for v in qx]
    py = [v for _qx, qy in steps for v in qy]
    # (how far along the line given each laid point stands)
    arc = [g[0]] + [v for k in range(1, len(steps)) for v in
                    np.linspace(g[k - 1], g[k], len(steps[k][0]) + 1)[1:]]
    off_m = float(sum(rec[k] for k, c in enumerate(chosen) if c[0] < 0))
    px, py = np.array(px), np.array(py)
    keep = np.concatenate(([True], np.hypot(np.diff(px), np.diff(py)) > 0.01))
    px, py, arc = px[keep], py[keep], np.array(arc)[keep]
    straight_m = np.nan
    if straight_tol is not None:
        px, py, straight_m, kept_pts = _straighten(px, py, straight_tol,
                                                   SNAP_STRAIGHT_M)
        arc = arc[kept_pts]
    # Centrelines meet at a point; nobody runs the point. Each corner is
    # rounded over ``SNAP_CORNER_M``, about the tangent a runner takes —
    # left square, every turn adds some metres and a mile with many turns
    # reads fast (the Nashville ballpark mile, 12 turns: 15 s).
    ps = np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(px), np.diff(py)))))
    even = np.append(np.arange(0.0, ps[-1], LINE_STEP_M), ps[-1])
    arc = np.interp(even, ps, arc)
    px, py = _smooth_xy(np.interp(even, ps, px), np.interp(even, ps, py),
                        LINE_STEP_M, SNAP_CORNER_M)
    # Not snapped: hairpins and turnarounds, and (``tracks``: the several
    # recordings the line given is the aggregate of) where the snap runs
    # outside every one of those. See ``_keep_recorded``.
    turns = _hairpins(x, y)
    off_st = ([] if roads_only or tracks is None or len(tracks) < 2
              else _off_street(x, y, lat0, tracks, px, py, arc, agreed))
    in_gap = lambda a, b: any(a < gb and b > ga for ga, gb in gaps)
    turns = [t for t in turns if not in_gap(*t)]
    if agreed is not None and turns:
        # A hairpin is the recordings' only where they form a consensus on
        # it: failing watches under a roof draw hairpins of their own.
        from scipy.spatial import cKDTree
        near_a = (cKDTree(np.column_stack(agreed)).query(
            np.column_stack((x, y)))[0] <= SNAP_WITNESS_M
                  if len(agreed[0]) else np.zeros(len(x), bool))
        turns = [(a, b) for a, b in turns
                 if near_a[(s >= a) & (s <= b)].mean() >= 0.5]
    off_st = [t for t in off_st if not in_gap(*t)]
    if turns or off_st:
        px, py = _keep_recorded(x, y, px, py, arc, turns + off_st)
    keep = np.ones(len(px), bool)
    moved = np.array([np.hypot(c[2] - a, c[3] - b)
                      for c, a, b in zip(chosen, ox, oy)])
    kept = ';'.join(f'{g[i] / MI:.2f}-{g[j - 1] / MI:.2f}'
                    for i, j in _runs([c[0] < 0 for c in chosen]))
    diag = {'snapped_pct': round(100.0 * (1.0 - off_m / max(s[-1], 1.0)), 1),
            'snap_kept_mi': kept,
            'snap_median_m': round(float(np.median(moved)), 1),
            'snap_max_m': round(float(moved.max()), 0),
            'snap_len_ratio': round(_path_len(px[keep], py[keep]) / s[-1], 4),
            'gap_kept_mi': ';'.join(
                f'{g[k - 1] / MI:.2f}-{g[k] / MI:.2f}' for k in sorted(span)
                if chosen[k][0] < 0 or chosen[k - 1][0] < 0),
            'hairpin_mi': ';'.join(f'{a / MI:.2f}' for a, _b in turns),
            'offstreet_mi': ';'.join(f'{a / MI:.2f}-{b / MI:.2f}'
                                     for a, b in off_st)}
    if straight_tol is not None:
        diag['straight_pct'] = round(
            100.0 * straight_m / max(_path_len(px[keep], py[keep]), 1.0), 1)
    return px[keep], py[keep], diag


def _runners():
    """(id, data folder, watch detail folder) of every runner a line is built
    for: the profiles of the dashboard. Max's watch cache is the test
    profile's."""
    out = []
    for p in PROFILES:
        if not p.prod:
            continue
        home = get_profile('coros').data_dir if p.default else p.data_dir
        out.append((p.id, p.data_dir, home / 'details'))
    return out


@functools.lru_cache(maxsize=None)
def _watch_days(runner):
    """date -> the detail files of a runner's watch activities that day. From
    the activity index where the profile has one, else from the files' own
    start times (local, by the timezone the watch recorded)."""
    data, details = next((d, w) for r, d, w in _runners() if r == runner)
    days = {}
    if (data / 'watch_activities.csv').exists():
        idx = pd.read_csv(data / 'watch_activities.csv',
                          dtype={'labelId': str, 'date': str})
        for day, lid in zip(idx['date'], idx['labelId']):
            days.setdefault(day, []).append(details / f'{lid}.json')
        return days
    for path in sorted(details.glob('*.json')):
        summ = json.loads(path.read_text()).get('summary') or {}
        if not summ.get('startTimestamp'):
            continue
        local = (pd.Timestamp(summ['startTimestamp'] / 100.0, unit='s')
                 + pd.Timedelta(minutes=15 * (summ.get('timezone') or 0)))
        days.setdefault(local.strftime('%Y-%m-%d'), []).append(path)
    return days


def watch_track(date, runner=OWN_RUNNER, near_m=None):
    """A runner's own race activity of ``date`` (Max's unless told): (t from
    the first sample, lat, lon) of its fixes, pauses stripped. The day's
    longest activity — or, given the race's distance ``near_m``, the one the
    watch measured nearest it: round a 10K the warm-up and the cool-down
    together or apart can outlast the race (Soldier Field 2026: a 37-minute
    cool-down after a 33-minute race)."""
    best = None
    for path in _watch_days(runner).get(date, []):
        if not path.exists():
            continue
        rec = json.loads(path.read_text())
        n = len(rec.get('freq') or [])
        if near_m is not None:
            watch_m = ((rec.get('summary') or {}).get('distance') or 0) / 100.0
            n = -abs(watch_m - near_m)
        if best is None or n > best[0]:
            best = (n, rec)
    if best is None:
        return None
    rows = [f for f in strip_paused(best[1]).get('freq') or []
            if len(f) >= 5 and f[1] is not None]
    if len(rows) < 60:
        return None
    t = np.array([f[0] / 100.0 for f in rows])
    lat = np.array([(f[3] or 0) / 1e7 for f in rows])
    lon = np.array([(f[4] or 0) / 1e7 for f in rows])
    has = lat != 0
    return (t - t[0])[has], lat[has], lon[has]


# ── building a line ─────────────────────────────────────────────────────

def _on_line(ref, track, u):
    """Where one recording is at each course distance ``u`` of ``ref``: its
    own path, read between the two fixes either side. NaN where it has no
    fix near the line there or the two are too far apart to join."""
    t, la, lo = track
    s, xt = ref.match(t, la, lo, tol=CONSENSUS_REACH_M)
    fx, fy = _xy(la, lo, ref.lat0)
    ok = xt <= CONSENSUS_REACH_M
    nan = np.full(len(u), np.nan)
    if ok.sum() < 10:
        return nan, nan
    s, fx, fy = np.maximum.accumulate(s[ok]), fx[ok], fy[ok]
    keep = np.concatenate(([True], np.diff(s) > 0))
    s, fx, fy = s[keep], fx[keep], fy[keep]
    if len(s) < 2:
        return nan, nan
    px = np.interp(u, s, fx, left=np.nan, right=np.nan)
    py = np.interp(u, s, fy, left=np.nan, right=np.nan)
    k = np.clip(np.searchsorted(s, u), 1, len(s) - 1)
    apart = np.hypot(fx[k] - fx[k - 1], fy[k] - fy[k - 1])
    far = apart > CONSENSUS_REACH_M
    px[far], py[far] = np.nan, np.nan
    return px, py


def _consensus(tracks, seed=None):
    """The consensus of several recordings of one course: at every step
    along it, the median of where each of them is. Returns the points and,
    per point, whether the recordings agree there — a majority of them
    present and their scatter tight.

    "The same step along it" needs a reference to count along. One
    recording serves first (the seed), then the consensus it produced: a
    recording has knots of its own (a stop at an aid station, a stray fix),
    and counted along a knotted reference they tie the consensus in knots
    too. The medians are of positions, so one recording's stray stretch is
    simply outvoted.

    The seed still matters where it went somewhere the others did not (two
    of the five 2024 Seattle recordings took the wrong turn): nothing can
    be matched to it there. So every recording is tried as the seed and
    the one a majority follows for the largest share of its length is
    kept.

    (The pooled line of Max's own tracks and the excursion test still use
    this; a race's line is drawn by ``_sweep``, which counts along no
    recording at all.)"""
    if seed is None:
        best = None
        for i in range(len(tracks)):
            res = _consensus_pass(tracks, Course(tracks[i][1], tracks[i][2]))
            share = float(res[2].mean())
            if best is None or share > best[0] + 1e-9:
                best = (share, res)
        x, y, agree, lat0 = best[1]
    else:
        x, y, agree, lat0 = _consensus_pass(
            tracks, Course(tracks[seed][1], tracks[seed][2]))
    f = 111320.0 * np.cos(np.radians(lat0))
    return _consensus_pass(tracks, Course(y / 110540.0, x / f, lat0=lat0))


def _consensus_pass(tracks, ref):
    u = np.arange(0.0, ref.s[-1], LINE_STEP_M)
    pts = [_on_line(ref, tr, u) for tr in tracks]
    px, py = np.vstack([p[0] for p in pts]), np.vstack([p[1] for p in pts])
    n = np.isfinite(px).sum(0)
    j = np.clip(np.searchsorted(ref.s, u), 0, len(ref.s) - 1)
    with np.errstate(all='ignore'), warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning)
        x, y = np.nanmedian(px, axis=0), np.nanmedian(py, axis=0)
        spread = np.nanmedian(np.hypot(px - x, py - y), axis=0) * 1.4826
    none = n == 0                       # nobody there: the reference's own
    x[none], y[none] = ref.x[j][none], ref.y[j][none]
    need = len(tracks) // 2 + 1
    agree = (n >= need) & (spread <= AGREE_SPREAD_M)
    x, y = _smooth_xy(x, y, LINE_STEP_M, LINE_SMOOTH_M)
    return x, y, agree, ref.lat0


# ── the middle of several recordings: a sweep ───────────────────────────
#
# Max, 2026-12-09, of a line built by counting along one recording (then of
# one counted along itself, round after round, to get rid of that): "The
# build should not 'pick a watch', ever, for anything. The input from all
# recordings must always be aggregated by some average that disregards
# outliers" ... "Why do we have to choose which recording we are 'counting
# along'??? The line should just be perpendicular to the average heading of
# all valid paths. And what happened to disregarding invalid stretches of
# recordings".
#
# So: no recording is counted along, nothing is repeated, no clock is read.
# A cross-line is stepped along the bundle of paths, perpendicular to their
# average heading, and each point of the line is the middle of where the
# paths cross it. Given the same recordings in any order the line is the
# same to the last digit.

class _Path:
    """One recording as the sweep follows it: forward only, in its own
    order, and counted only where it has fixes."""

    def __init__(self, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        keep = np.concatenate(([True], np.hypot(np.diff(x), np.diff(y)) > 1e-6))
        self.x, self.y = x[keep], y[keep]
        seg = np.hypot(np.diff(self.x), np.diff(self.y))
        self.arc = np.concatenate(([0.0], np.cumsum(seg)))
        self.hole = seg > SWEEP_HOLE_M      # fix i -> i + 1: not recorded
        self.a = 0.0                        # how far along itself it has been followed
        self.joined = False
        self.missed = 0                     # cross-lines since it was last counted

    def at(self, a):
        a = float(np.clip(a, 0.0, self.arc[-1]))
        return (float(np.interp(a, self.arc, self.x)),
                float(np.interp(a, self.arc, self.y)))

    def heading(self, a, ahead=False):
        """Its unit heading at ``a``: from ``SWEEP_HEAD_M`` before to as far
        after (``ahead``: over twice that after it only). None across a
        hole or where it has not moved."""
        a0 = a if ahead else max(a - SWEEP_HEAD_M, 0.0)
        a1 = min(a + (2.0 if ahead else 1.0) * SWEEP_HEAD_M, self.arc[-1])
        i = int(np.searchsorted(self.arc, a0, 'right')) - 1
        j = int(np.searchsorted(self.arc, a1, 'left'))
        if a1 - a0 < 1.0 or self.hole[max(i, 0):max(j, 1)].any():
            return None
        (x0, y0), (x1, y1) = self.at(a0), self.at(a1)
        d = float(np.hypot(x1 - x0, y1 - y0))
        return None if d < 1.0 else np.array([(x1 - x0) / d, (y1 - y0) / d])

    def ended(self):
        return self.joined and self.arc[-1] - self.a < LINE_STEP_M

    def _window(self):
        # From where it is to SWEEP_AHEAD_M further along itself: further,
        # the longer since it was last counted (it is catching the sweep up
        # from a hole, a stop, a stretch off to one side).
        far = self.a + SWEEP_AHEAD_M + 2.0 * LINE_STEP_M * self.missed
        i = max(int(np.searchsorted(self.arc, self.a, 'right')) - 1, 0)
        # ... and the first fix beyond that: the far side of a hole that
        # begins inside the window is 100 m and more further on, and without
        # it the hole is not seen for one (the tunnel into Soldier Field:
        # two watches at their last fix before it read as "not crossing",
        # which is a turn).
        j = int(np.searchsorted(self.arc, far, 'right')) + 1
        return i, min(max(j, i + 2), len(self.arc))

    def cross(self, q, h):
        """Where it next crosses the line through ``q`` across heading
        ``h``, going the way of ``h``: (metres along itself, metres to the
        left of ``q``); 'hole' where it crosses in a hole of its own;
        'ahead' where it is already beyond the line, waiting for it; None
        where it does not cross. Going the way of ``h``: on an out-and-back
        the other leg crosses the same line the other way and is not
        taken."""
        i, j = self._window()
        px, py = self.at(self.a)
        g0 = (px - q[0]) * h[0] + (py - q[1]) * h[1]
        if g0 >= 0.0:
            # Already past the line (the inside of a bend, where the
            # cross-lines fan): counted where it is, for a short way.
            c = float(-(px - q[0]) * h[1] + (py - q[1]) * h[0])
            if (self.joined and g0 <= SWEEP_HOLD_M
                    and abs(c) <= CONSENSUS_REACH_M):
                return self.a, c
            # Further ahead than that: the line has yet to come to it (it
            # waits at its last fix before a hole the line has just been
            # taken across). Waiting is not turning away.
            return 'ahead' if self.joined else None
        xs = np.concatenate(([px], self.x[i + 1:j]))
        ys = np.concatenate(([py], self.y[i + 1:j]))
        ar = np.concatenate(([self.a], self.arc[i + 1:j]))
        gs = (xs - q[0]) * h[0] + (ys - q[1]) * h[1]
        up = np.nonzero((gs[:-1] < 0.0) & (gs[1:] >= 0.0))[0]
        if not len(up):
            return 'hole' if self.joined and self.hole[i:j - 1].any() else None
        k = int(up[0])
        if self.hole[i + k]:
            return 'hole'
        f = -gs[k] / (gs[k + 1] - gs[k])
        cx, cy = xs[k] + f * (xs[k + 1] - xs[k]), ys[k] + f * (ys[k + 1] - ys[k])
        c = float(-(cx - q[0]) * h[1] + (cy - q[1]) * h[0])
        if abs(c) > CONSENSUS_REACH_M:
            return None                     # not this passage of the course
        return float(ar[k] + f * (ar[k + 1] - ar[k])), c

    def furthest(self, p, h):
        """The fix furthest the way of ``h`` from where it is: (metres
        along itself, x, y)."""
        i, j = self._window()
        across = np.nonzero(self.hole[i:j - 1])[0]
        if len(across):                     # (not beyond a hole)
            j = i + int(across[0]) + 1
        g = (self.x[i:j] - p[0]) * h[0] + (self.y[i:j] - p[1]) * h[1]
        g[self.arc[i:j] < self.a] = -np.inf
        if not np.isfinite(g).any():
            return (self.a,) + self.at(self.a)
        k = i + int(np.argmax(g))
        return float(self.arc[k]), float(self.x[k]), float(self.y[k])


def _mean_heading(vs):
    vs = [v for v in vs if v is not None]
    if not vs:
        return None
    v = np.median(np.array(vs), axis=0)
    d = float(np.hypot(v[0], v[1]))
    return v / d if d > 1e-6 else None


def _sustained(mask, n, first=False, last=False):
    """``mask`` with its runs of True shorter than ``n`` points cleared —
    but for one that starts at the very beginning (``first``) or runs to the
    very end (``last``): it is cut short by the recording, not by the
    recordings parting."""
    out = np.zeros(len(mask), bool)
    for i, j in _runs(mask):
        if j - i >= n or (first and i == 0) or (last and j == len(mask)):
            out[i:j] = True
    return out


def _rejoin(paths):
    """Where the paths next form a consensus, each looked along from where
    it has been followed: (point, heading, {path index: metres along
    itself}), or None. A path is running with the others from its first
    fix, in a recorded stretch of it, that a majority of all the paths pass
    within ``AGREE_SPREAD_M`` of, going the same way, and go on passing
    for ``SWEEP_RUN_M``; the point is the middle of those. (Going the same
    way: the other leg of an out-and-back is not the paths running
    together.)"""
    from scipy.spatial import cKDTree
    need = len(paths) // 2 + 1
    dense = []
    for p in paths:
        u = np.arange(p.a, min(p.a + SWEEP_LOOK_M, p.arc[-1]), LINE_STEP_M)
        if p.joined and p.ended() or len(u) < 2:
            dense.append(None)
            continue
        k = np.clip(np.searchsorted(p.arc, u, 'right') - 1, 0, len(p.hole) - 1)
        u = u[~p.hole[k]]
        if len(u) < 2:
            dense.append(None)
            continue
        pts = np.column_stack((np.interp(u, p.arc, p.x),
                               np.interp(u, p.arc, p.y)))
        way = np.gradient(pts, axis=0)
        dense.append((u, pts, way, cKDTree(pts)))
    n_run = max(int(SWEEP_RUN_M / LINE_STEP_M), 1)
    at = {}
    for i, d in enumerate(dense):
        if d is None:
            continue
        u, pts, way, _t = d
        n = np.ones(len(u), int)
        for j, e in enumerate(dense):
            if j == i or e is None:
                continue
            k = min(16, len(e[0]))
            dist, idx = e[3].query(pts, k=k,
                                   distance_upper_bound=AGREE_SPREAD_M)
            dist, idx = dist.reshape(len(u), k), idx.reshape(len(u), k)
            near = np.isfinite(dist)
            w = e[2][np.where(near, idx, 0)]
            same = (w * way[:, None, :]).sum(2) > 0.0
            n += (near & same).any(1)
        ok = n >= need
        ok[1:] &= np.diff(u) < 1.5 * LINE_STEP_M    # (a run ends at a hole)
        # (... or with the recording: on the field after the stadium tunnel
        # the watches run together for the 75 m that is left)
        run = _sustained(ok, n_run,
                         last=paths[i].arc[-1] - u[-1] < 2.0 * LINE_STEP_M)
        if run.any():
            at[i] = float(u[int(np.argmax(run))])
    if len(at) < need:
        return None
    pts = np.array([paths[i].at(a) for i, a in at.items()])
    h = _mean_heading([paths[i].heading(a, ahead=True) for i, a in at.items()])
    return (None if h is None else (np.median(pts, axis=0), h, at))


def _end_points(xy):
    """The start and the end of a course from its recordings alone:
    [(point, counted, radius)] for the two. The point is the middle of where
    the recordings start (stop): the median east and the median north, taken
    again without those further than ``ENDS_M`` from it (a watch started
    late, one left running). The radius is how far from the point the
    furthest of the recordings near it (within ``TOL_M``) starts (stops):
    outside that circle every one of them is running."""
    out = []
    for e in (0, -1):
        p = np.array([[fx[e], fy[e]] for fx, fy in xy])
        m = np.median(p, axis=0)
        near = np.hypot(p[:, 0] - m[0], p[:, 1] - m[1]) <= ENDS_M
        if not near.any():
            near[:] = True
        m = np.median(p[near], axis=0)
        d = np.hypot(p[:, 0] - m[0], p[:, 1] - m[1])
        close = d <= TOL_M
        out.append((m, near, float(d[close].max()) if close.any() else TOL_M))
    return out


def _sweep(xy):
    """The middle of several recorded paths ``xy`` [(x, y) in metres]:
    (x, y, agreed per point, diagnostics).

    - It starts at the middle of where the paths start.
    - It steps ``LINE_STEP_M`` in the average heading of the paths, draws a
      line across (perpendicular to that heading) and puts the next point at
      the middle of where the paths cross it. The heading is then the
      average of theirs where they crossed.
    - A path is counted only where it has fixes: not before its first, not
      after its last, not across a hole in it (consecutive fixes more than
      ``SWEEP_HOLE_M`` apart: a hole is never drawn across), and not where
      it crosses more than ``CONSENSUS_REACH_M`` from the middle.
    - When the paths no longer cross the line ahead they have turned: the
      point goes at the middle of how far each of them got that way, and
      the sweep takes the heading they leave it with. (A turnaround's tip
      is therefore the middle of the recordings' tips, not one's.)
    - It ends at the middle of where the paths stop.

    Two places have no line of the paths' own, and get a straight run
    nobody recorded — a GAP, returned as such, for the street map to fill
    (Max, 2026-12-09: "if recordings don't form a consensus, it snaps to
    the streets"):

    - where no path has a fix (every watch is in a hole of its own: the
      tunnel into a stadium): straight to the nearest fix any of them has
      beyond its hole;
    - where the sweep cannot go on (the paths left are failing watches — a
      tunnel, an underpass — and "turn" after "turn" comes of following
      them): the line goes back to the last place the paths agreed and
      straight to where they next run together (``_rejoin``).

    A consensus is a majority of the paths running together for
    ``SWEEP_RUN_M``: two failing watches that cross each other for 30 m in
    the middle of an underpass are not one.

    Close to the start and the end some watches are not yet on, or already
    off, and the middle of whoever is left jumps across the road as they
    come and go (Boston's finish: six of his own watches in two groups 25 m
    apart across Boylston Street, stopping over 18 m). So the line runs
    straight from the start point to where it leaves the circle about it
    (``_end_points``), and straight to the end point from where it enters
    the circle about that.

    "Middle" is the median throughout: one path's stray stretch is outvoted,
    which takes three paths — of two, the middle is half-way between them.
    A point is agreed where a majority of the paths were counted and their
    scatter across the line is tight (as ``_consensus`` has it), for
    ``SWEEP_RUN_M`` on end.

    Returns (x, y, agreed per point, gaps [(from, to) in metres along the
    line], diagnostics)."""
    paths = [_Path(x, y) for x, y in xy]
    (S, cs, rs), (E, ce, re_) = _end_points(xy)
    for p, c in zip(paths, cs):
        p.joined = bool(c)
    need = len(paths) // 2 + 1
    h = _mean_heading([p.heading(0.0, ahead=True) for p in paths if p.joined])
    P = np.array(S, float)
    X, Y, N, A, turns, stuck = [P[0]], [P[1]], [int(cs.sum())], [True], [], 0
    gaps = []
    n_run = max(int(SWEEP_RUN_M / LINE_STEP_M), 1)

    def bridge():
        """Back to the last place the paths agreed, and straight from there
        to where they next run together. False: they never do again."""
        nonlocal P, h, stuck
        ok = _sustained(np.array(A), min(n_run, len(A)))
        k = int(np.nonzero(ok)[0][-1]) if ok.any() else 0
        del X[k + 1:], Y[k + 1:], N[k + 1:], A[k + 1:]
        turns[:] = [t for t in turns if t <= k]
        gaps[:] = [g for g in gaps if g[1] <= k]
        to = _rejoin(paths)
        if to is None:
            return False
        Q, h, at = to
        for i, a in at.items():
            paths[i].a, paths[i].joined, paths[i].missed = a, True, 0
        n = max(int(np.hypot(Q[0] - X[k], Q[1] - Y[k]) / LINE_STEP_M), 1)
        for f in np.arange(1, n) / n:
            X.append(X[k] + f * (Q[0] - X[k]))
            Y.append(Y[k] + f * (Q[1] - Y[k]))
            N.append(0)
            A.append(False)
        P, stuck = np.array(Q, float), 0
        X.append(P[0]); Y.append(P[1]); N.append(len(at)); A.append(False)
        gaps.append((k, len(X) - 1))
        return True

    def across():
        """Straight to the nearest fix beyond the holes the paths are in.
        False: none of them has another."""
        nonlocal P, h, stuck
        out = []
        for p in running:
            i = max(int(np.searchsorted(p.arc, p.a, 'right')) - 1, 0)
            ks = np.nonzero(p.hole[i:])[0]
            if dark.get(id(p)) == 'ahead':      # (it is at its next fix)
                qx, qy = p.at(p.a)
                out.append((float(np.hypot(qx - P[0], qy - P[1])),
                            qx, qy, id(p), p, None))
            elif len(ks):
                k = i + int(ks[0]) + 1
                out.append((float(np.hypot(p.x[k] - P[0], p.y[k] - P[1])),
                            float(p.x[k]), float(p.y[k]), id(p), p, k))
        if not out:
            return False
        _d, qx, qy, _id, p, k = min(out, key=lambda e: e[:3])
        p.a, p.missed = (p.a if k is None else float(p.arc[k])), 0
        k0_, d = len(X) - 1, float(np.hypot(qx - P[0], qy - P[1]))
        nh = p.heading(p.a, ahead=True)
        h = nh if nh is not None else (np.array([qx, qy]) - P) / max(d, 1e-9)
        n = max(int(d / LINE_STEP_M), 1)
        for f in np.arange(1, n) / n:
            X.append(P[0] + f * (qx - P[0]))
            Y.append(P[1] + f * (qy - P[1]))
            N.append(0)
            A.append(False)
        P, stuck = np.array([qx, qy]), 0
        X.append(qx); Y.append(qy); N.append(1); A.append(False)
        gaps.append((k0_, len(X) - 1))
        return True

    steps = int(3.0 * max(p.arc[-1] for p in paths) / LINE_STEP_M)
    for _ in range(steps if h is not None else 0):
        done = sum(p.ended() for p, c in zip(paths, ce) if c)
        running = [p for p in paths if p.joined and not p.ended()]
        if 2 * done >= int(ce.sum()) or not running:
            break                           # the watches have stopped
        q = P + LINE_STEP_M * h
        got = [(p, p.cross(q, h)) for p in paths if not p.ended()]
        dark = {id(p): r for p, r in got if isinstance(r, str)}
        got = [(p, None if isinstance(r, str) else r) for p, r in got]
        hit = [(p, r) for p, r in got if r is not None]
        here = [p for p in running if id(p) not in dark]
        if not here:
            # No watch has a fix here: straight on to the next fix any of
            # them has.
            if across():
                continue
            break
        if not hit or 2 * sum(p.joined for p, _r in hit) < len(here):
            # The paths do not cross the line ahead: they have turned.
            far = [p.furthest(P, h) for p in here]
            for p, (a, _x, _y) in zip(here, far):
                p.a, p.missed = a, 0
            nh = _mean_heading([p.heading(p.a, ahead=True) for p in here])
            stuck += 1
            if nh is None or stuck > 3:
                # Not a turn: there is no following these paths.
                if bridge():
                    continue
                break
            P = np.array([np.median([f[1] for f in far]),
                          np.median([f[2] for f in far])])
            h = nh
            turns.append(len(X))
            X.append(P[0]); Y.append(P[1]); N.append(len(far))
            A.append(len(far) >= need)
            continue
        for p, r in got:
            if r is None:
                p.missed += int(p.joined)
            else:
                p.a, p.joined, p.missed = r[0], True, 0
        c = np.array([r[1] for _p, r in hit])
        mid = float(np.median(c))
        spread = 1.4826 * float(np.median(np.abs(c - mid)))
        P = q + mid * np.array([-h[1], h[0]])
        nh = _mean_heading([p.heading(p.a) for p, _r in hit])
        h = h if nh is None else nh
        stuck = 0
        X.append(P[0]); Y.append(P[1]); N.append(len(hit))
        A.append(len(hit) >= need and spread <= AGREE_SPREAD_M)
    X, Y, N, A = np.array(X), np.array(Y), np.array(N), np.array(A)
    A = _sustained(A, n_run, first=True, last=True)
    # Smoothed as lightly as the consensus was (over LINE_SMOOTH_M), the
    # turn points left where they are.
    sx, sy = X.copy(), Y.copy()
    sx[1:-1] = 0.25 * X[:-2] + 0.5 * X[1:-1] + 0.25 * X[2:]
    sy[1:-1] = 0.25 * Y[:-2] + 0.5 * Y[1:-1] + 0.25 * Y[2:]
    tk = np.array(turns + [k for g in gaps for k in g], int)
    sx[tk], sy[tk] = X[tk], Y[tk]
    X, Y = sx, sy
    k0 = 1
    while k0 < len(X) - 1 and np.hypot(X[k0] - S[0], Y[k0] - S[1]) < rs:
        k0 += 1
    k1 = len(X) - 1
    while k1 > k0 and np.hypot(X[k1] - E[0], Y[k1] - E[1]) < re_:
        k1 -= 1

    def straight(p, q_):
        n = max(int(np.hypot(q_[0] - p[0], q_[1] - p[1]) / LINE_STEP_M), 1)
        f = np.arange(n) / n                # p and on, short of q_
        return p[0] + f * (q_[0] - p[0]), p[1] + f * (q_[1] - p[1])

    ax, ay = straight(S, (X[k0], Y[k0]))
    bx, by = straight((X[k1], Y[k1]), E)
    x = np.concatenate((ax, X[k0:k1], bx, [E[0]]))
    y = np.concatenate((ay, Y[k0:k1], by, [E[1]]))
    agree = np.concatenate((np.repeat(A[k0], len(ax)), A[k0:k1],
                            np.repeat(A[k1], len(bx) + 1)))
    s = np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))))
    at = len(ax) + np.array([k for k in turns if k0 <= k < k1], int) - k0
    thin = N[k0:k1] < min(need, len(paths))
    # The gaps, in metres along the line returned. The straight run from
    # (to) an end is one as well where it is longer than a hole: the watches
    # were not recording there.
    off = len(ax) - k0
    gap_m = [(float(s[max(a, k0) + off]), float(s[min(b, k1) + off]))
             for a, b in gaps if b > k0 and a < k1]
    if s[len(ax)] > SWEEP_HOLE_M:
        gap_m.insert(0, (0.0, float(s[len(ax)])))
    if s[-1] - s[len(ax) + k1 - k0] > SWEEP_HOLE_M:
        gap_m.append((float(s[len(ax) + k1 - k0]), float(s[-1])))
    for a, b in gap_m:
        agree[(s >= a) & (s <= b)] = False
    info = {
        'start_n': int(cs.sum()), 'end_n': int(ce.sum()),
        'start_straight_m': round(float(np.hypot(X[k0] - S[0], Y[k0] - S[1])), 1),
        'end_straight_m': round(float(np.hypot(X[k1] - E[0], Y[k1] - E[1])), 1),
        'turn_mi': ';'.join(f'{s[k] / MI:.2f}' for k in at),
        'thin_m': round(float(thin.sum()) * LINE_STEP_M, 0),
        'gap_mi': ';'.join(f'{a / MI:.2f}-{b / MI:.2f}' for a, b in gap_m),
        'swept_m': round(float(s[-1]), 0)}
    return x, y, agree, gap_m, info


def _turn_in(x, y):
    """The most a path turns within ``HAIRPIN_WINDOW_M`` (degrees), its
    heading taken over ``HAIRPIN_BASE_M`` either side as ``_hairpins``
    takes a line's."""
    s = np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))))
    if s[-1] < 2.0 * HAIRPIN_BASE_M + LINE_STEP_M:
        return 0.0
    e = np.arange(0.0, s[-1], LINE_STEP_M)
    px, py = np.interp(e, s, x), np.interp(e, s, y)
    b = max(int(HAIRPIN_BASE_M / LINE_STEP_M), 1)
    n = max(int(HAIRPIN_WINDOW_M / LINE_STEP_M / 2.0), 1)
    if len(e) <= 2 * b + 1:
        return 0.0
    head = np.unwrap(np.arctan2(py[2 * b:] - py[:-2 * b],
                                px[2 * b:] - px[:-2 * b]))
    w = min(2 * n, len(head) - 1)
    if w < 1:
        return 0.0
    return float(np.degrees(np.abs(head[w:] - head[:-w])).max())


def _unrecorded_turns(x, y, xy):
    """The hairpins of a built line that none of its recordings ``xy`` has:
    [metres along the line]. Max, 2026-12-09, of a Soldier Field finish
    with "a hairpin where no track has one, which should also never
    happen". A recording has the turn when its own path, where it passes
    within ``CONSENSUS_REACH_M`` of the hairpin, turns more than
    ``TURN_SEEN_DEG`` within the same window (less than the line's
    ``HAIRPIN_DEG``: a watch rounds a corner the streets draw sharp)."""
    s = np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))))
    out = []
    for a, b in _hairpins(x, y):
        m = 0.5 * (a + b)
        cx, cy = float(np.interp(m, s, x)), float(np.interp(m, s, y))
        seen = False
        for fx, fy in xy:
            near = np.hypot(fx - cx, fy - cy) <= CONSENSUS_REACH_M
            for i, j in _runs(near):
                i, j = max(i - 5, 0), min(j + 5, len(fx))
                if _turn_in(fx[i:j], fy[i:j]) >= TURN_SEEN_DEG:
                    seen = True
                    break
            if seen:
                break
        if not seen:
            out.append(m)
    return out


def _splice(x, y, agree, lat0, routes):
    """Replace each stretch the recordings disagree on with the same stretch
    of the drawn route that best matches the rest of the line. Returns the
    new points, the route used (or None) and the metres replaced."""
    bad = ~agree
    k = max(int(BAD_WINDOW_M / LINE_STEP_M), 1)
    share = np.convolve(bad.astype(float), np.ones(k) / k, 'same')
    dense = share > BAD_SHARE
    spans = []
    for i, j in _runs(dense):
        # Out to the agreed points either side of the dense region.
        while i > 0 and bad[i - 1]:
            i -= 1
        while j < len(bad) and bad[j]:
            j += 1
        if spans and i <= spans[-1][1]:
            spans[-1][1] = max(j, spans[-1][1])
        else:
            spans.append([i, j])
    spans = [(i, j) for i, j in spans if (j - i) * LINE_STEP_M >= BAD_MIN_M]
    if not spans or not routes:
        return x, y, None, 0.0
    best = None
    for ident, (_t, la, lo) in routes:
        f = np.cos(np.radians(lat0))
        rx = np.asarray(lo) * 111320.0 * f
        ry = np.asarray(la) * 110540.0
        rs = np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(rx),
                                                       np.diff(ry)))))
        g = np.arange(0.0, rs[-1], 2.0)
        rx, ry = np.interp(g, rs, rx), np.interp(g, rs, ry)
        # How well the route follows the agreed line (sampled every 50 m).
        idx = np.nonzero(agree)[0][::10]
        lo_i = 0
        dist, at = [], []
        for i in idx:
            a = max(lo_i - 200, 0)
            b = min(lo_i + 4000, len(rx))
            d = np.hypot(rx[a:b] - x[i], ry[a:b] - y[i])
            jj = int(np.argmin(d))
            dist.append(d[jj])
            if d[jj] <= TOL_M:
                lo_i = a + jj
            at.append(lo_i)
        score = float(np.mean(np.array(dist) <= TOL_M)) if dist else 0.0
        if best is None or score > best[0]:
            best = (score, ident, rx, ry, idx, np.array(at))
    score, ident, rx, ry, idx, at = best
    if score < 0.8:
        return x, y, None, 0.0

    def near(i_line, lo, hi):
        # The route point nearest a line point, searched only where the
        # route is known to be at that stage of the course (loops and
        # out-and-backs pass the same ground twice).
        lo, hi = max(lo, 0), min(max(hi, lo + 2), len(rx))
        d = np.hypot(rx[lo:hi] - x[i_line], ry[lo:hi] - y[i_line])
        jj = int(np.argmin(d))
        return lo + jj, float(d[jj])

    px, py, replaced, pos = [], [], 0.0, 0
    for i, j in spans:
        i0, j0 = max(i - 1, 0), min(j, len(x) - 1)
        if i0 < pos:
            continue

        def start_at(i_line):
            k0 = int(np.searchsorted(idx, i_line, side='right')) - 1
            guess = int(at[k0]) if k0 >= 0 else 0
            return near(i_line, guess - 150, guess + 150 + int(BAD_WINDOW_M))

        def end_at(j_line, a_route):
            pts = int((j_line - i0) * LINE_STEP_M / 2.0)
            return near(j_line, a_route + 1, a_route + 2 * pts + 500)

        # Walk each end outward to where the line and the route coincide:
        # next to a stretch where every watch failed, the recordings can
        # agree with each other and still all sit off the road.
        reach = int(1000.0 / LINE_STEP_M)
        a, da = start_at(i0)
        n = 0
        while da > TOL_M / 2 and n < reach and i0 - 4 >= pos:
            i0, n = i0 - 4, n + 4
            a, da = start_at(i0)
        b, db = end_at(j0, a)
        n = 0
        while db > TOL_M / 2 and n < reach and j0 + 4 < len(x):
            j0, n = j0 + 4, n + 4
            b, db = end_at(j0, a)
        ok = b > a and da <= TOL_M and db <= TOL_M
        if not ok:
            continue
        px += [x[pos:i0], rx[a:b + 1]]
        py += [y[pos:i0], ry[a:b + 1]]
        replaced += _path_len(rx[a:b + 1], ry[a:b + 1])
        pos = j0 + 1
    px.append(x[pos:])
    py.append(y[pos:])
    return np.concatenate(px), np.concatenate(py), ident, replaced


def _to_finish(line, finish):
    """``line`` (a Course from where the recordings began to where they
    stopped) and where along it a finish defined in ``FINISH_AT`` lies:
    (line, finish m). A finish beyond the end of the line is reached by
    running the line straight on."""
    fx, fy = _xy([finish[0]], [finish[1]], line.lat0)
    k = int(np.searchsorted(line.s, line.s[-1] - FINISH_HEAD_M))
    ux, uy = line.x[-1] - line.x[k], line.y[-1] - line.y[k]
    n = float(np.hypot(ux, uy))
    ux, uy = ux / n, uy / n
    ahead = float((fx[0] - line.x[-1]) * ux + (fy[0] - line.y[-1]) * uy)
    if abs(ahead) > FINISH_REACH_M:
        raise SystemExit(f'[course_lines] the finish defined for this course '
                         f'is {ahead:+.0f} m from the end of the line built')
    if ahead <= 0.0:
        # Already passed: the point of the line's end stretch abeam of it.
        tail = line.s >= line.s[-1] - FINISH_REACH_M
        along = (line.x[tail] - fx[0]) * ux + (line.y[tail] - fy[0]) * uy
        return line, float(line.s[tail][int(np.argmin(np.abs(along)))])
    # ... and a step or two past it: a Course drops the end of its last step.
    more = np.arange(LINE_STEP_M, ahead + 3.0 * LINE_STEP_M, LINE_STEP_M)
    f = 111320.0 * np.cos(np.radians(line.lat0))
    x = np.concatenate((line.x, line.x[-1] + more * ux))
    y = np.concatenate((line.y, line.y[-1] + more * uy))
    out = Course(y / 110540.0, x / f, lat0=line.lat0)
    return out, float(line.s[-1]) + ahead


def _excursions(line, own, others):
    """Stretches where Max's own track leaves the marked course for real:
    [(s_leave, s_back, x[], y[], extra_m, companions)], each path starting
    and ending ON the line.

    Two kinds of proof. Other runners left it with him (the 2024 Seattle
    wrong turn): the excursion is their shared path. Or nobody did, and the
    CLOCK says so: between the on-line fix before and the one after, the
    time he took fits the length of his own path at the pace he was running
    either side, and does not fit the line's (Seattle 2025, mile 15: the
    line's distance in his 62 s would be 3:02/mi). A GPS error cannot
    change how long he took between two good fixes.

    The shared proof also works at a finer scale, where the clock cannot
    (Max, Dec 2026, of a corner of the Seattle 2025 park loop: "I and some
    other runners took an extra loop there... it should be part of the wrong
    turn"): a few tens of metres off the line, but with other runners off it
    too and nearer his path than the line, he nearer theirs, their tracks
    agreeing — and everyone else on the line. The field
    split there; he went with the part of it the marked course does not
    follow. Without that last condition it also fired where every watch
    wandered at once (measured: Berlin 2023 mile 22, downtown Seattle 2023
    mile 1).

    Each end is taken out to where his track comes closest to the line, and
    the path is slid on to the line there, so the course he ran is one
    unbroken line with no jog at the join."""
    t, la, lo = own
    s, xt = line.match(t, la, lo, t0=0.0)
    fx, fy = _xy(la, lo, line.lat0)
    seen = [line.match(ot, ola, olo) + _xy(ola, olo, line.lat0)
            for ot, ola, olo in others]

    def ends(i, j):
        """The fixes either side of a run off the line, each walked out to
        where the track is nearest the line."""
        a, b = i - 1, j
        while (a > 0 and xt[a - 1] < xt[a]
               and t[i] - t[a - 1] <= EXCURSION_JOIN_S):
            a -= 1
        while (b < len(t) - 1 and xt[b + 1] < xt[b]
               and t[b + 1] - t[j - 1] <= EXCURSION_JOIN_S):
            b += 1
        return a, b

    def shared(a, b, ex, ey, off_m, near_m, fixes):
        """His stretch and that of every runner on the same path off the
        line, as tracks; and which of the others those are. "The same
        path": within ``near_m`` of his (median), or — ``near_m`` None, the
        finer scale — nearer his path than the line, fix after fix."""
        group, who = [(t[a:b + 1], la[a:b + 1], lo[a:b + 1])], []
        for n, ((ot, ola, olo), (os_, oxt, ox, oy)) in enumerate(
                zip(others, seen)):
            # This runner's fixes while off the line inside the same span.
            m = (os_ >= s[a] - 50) & (os_ <= s[b] + 50) & (oxt > off_m)
            if m.sum() < fixes:
                continue
            near = np.array([np.hypot(ex - px_, ey - py_).min()
                             for px_, py_ in zip(ox[m], oy[m])])
            if (np.median(near) <= near_m if near_m is not None
                    else np.mean(near < oxt[m]) >= EXCURSION_SHARED_SHARE):
                who.append(n)
                # Their whole passage, from the course before to the course
                # after: slices that stop at each runner's last off-line fix
                # run out one by one short of the rejoin, and the path's
                # last metres are then Max's fixes alone (Seattle 2024: his
                # drift 40 m beside the street, a jog in the line).
                w = np.nonzero((os_ >= s[a] - 50) & (os_ <= s[b] + 50))[0]
                k0 = min(int(w[0]), int(np.nonzero(m)[0][0]) - 1)
                k1 = max(int(w[-1]), int(np.nonzero(m)[0][-1]) + 1)
                k0, k1 = max(k0, 0), min(k1, len(ot) - 1)
                group.append((ot[k0:k1 + 1], ola[k0:k1 + 1],
                              olo[k0:k1 + 1]))
        return group, who

    def joined(a, b, px, py):
        """(s_leave, s_back, path): the path brought on to the line at both
        ends — each end slid to the line point nearest it, the slide fading
        out over ``EXCURSION_TAPER_M`` of path, so it leaves and meets the
        course without a jog."""
        px, py = np.array(px, float), np.array(py, float)
        d = np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(px),
                                                      np.diff(py)))))
        at = []
        for s0, k, along in ((s[a], 0, d), (s[b], -1, d[-1] - d)):
            near = np.nonzero((line.s >= s0 - 60) & (line.s <= s0 + 60))[0]
            n = int(near[np.argmin(np.hypot(line.x[near] - px[k],
                                            line.y[near] - py[k]))])
            w = np.clip(1.0 - along / EXCURSION_TAPER_M, 0.0, 1.0)
            px = px + w * (line.x[n] - px[k])
            py = py + w * (line.y[n] - py[k])
            at.append(n)
        return float(line.s[at[0]]), float(line.s[at[1]]), px, py

    def group_path(group):
        gx, gy, g_agree, glat0 = _consensus(group, seed=0)
        if float(g_agree.mean()) < EXCURSION_AGREED:
            return None                 # they scatter: a shared GPS failure
        return gx * np.cos(np.radians(line.lat0)) / np.cos(np.radians(glat0)), gy

    found, big = [], []
    for i, j in _runs(xt > TOL_M):
        if i == 0 or j >= len(t) or xt[i:j].max() < EXCURSION_MIN_OFF_M:
            continue
        a, b = ends(i, j)
        big.append((a, b))
        course = s[b] - s[a]
        ex, ey = _smooth_xy(fx[a:b + 1], fy[a:b + 1], 1.0, 3.0)
        ex[[0, -1]], ey[[0, -1]] = fx[[a, b]], fy[[a, b]]
        extra = _path_len(ex, ey) - course
        if course < 0 or abs(extra) < EXCURSION_MIN_EXTRA_M:
            continue
        group, _who = shared(a, b, ex, ey, TOL_M, EXCURSION_COMPANION_M, 10)
        if len(group) >= 1 + EXCURSION_COMPANIONS:
            path = group_path(group)
            if path is not None:
                found.append((a, b, path[0], path[1], len(group) - 1))
            continue
        # Nobody shares it. The clock: his speed along the line over the
        # on-line minutes either side, against each reading of the stretch.
        ctx = []
        for k0, k1 in ((np.searchsorted(t, t[a] - EXCURSION_CONTEXT_S), a),
                       (b, np.searchsorted(t, t[b] + EXCURSION_CONTEXT_S) - 1)):
            k0, k1 = int(max(k0, 0)), int(min(k1, len(t) - 1))
            if (t[k1] - t[k0] >= EXCURSION_CONTEXT_S / 2
                    and (xt[k0:k1 + 1] <= TOL_M).mean() > 0.9):
                ctx.append((s[k1] - s[k0]) / (t[k1] - t[k0]))
        dt = t[b] - t[a]
        if len(ctx) < 2 or dt <= 0 or course <= 0:
            continue
        v = float(np.mean(ctx))
        if v <= 0:
            continue
        miss_own = abs(np.log(max(_path_len(ex, ey), 1.0) / dt / v))
        miss_line = abs(np.log(course / dt / v))
        if miss_own < miss_line:
            found.append((a, b, ex, ey, 0))
    # The finer scale: shared, or not at all.
    for i, j in _runs(xt > EXCURSION_SHARED_OFF_M):
        if (i == 0 or j >= len(t)
                or xt[i:j].max() < EXCURSION_SHARED_PEAK_M
                or xt[i:j].max() >= EXCURSION_MIN_OFF_M):
            continue
        a, b = ends(i, j)
        if any(a <= b0 and b >= a0 for a0, b0 in big) or s[b] <= s[a]:
            continue
        ex, ey = _smooth_xy(fx[a:b + 1], fy[a:b + 1], 1.0, 3.0)
        ex[[0, -1]], ey[[0, -1]] = fx[[a, b]], fy[[a, b]]
        group, who = shared(a, b, ex, ey, EXCURSION_SHARED_OFF_M, None,
                            EXCURSION_SHARED_FIXES)
        if len(group) < 1 + EXCURSION_COMPANIONS:
            continue
        # A clean split, or it is every watch in trouble at once (Berlin
        # mile 22, downtown Seattle): everyone not with him holds the line,
        rest = 0
        for n, (os_, oxt, _ox, _oy) in enumerate(seen):
            m = (os_ >= s[a]) & (os_ <= s[b])
            if n in who or not m.any():
                continue
            if oxt[m].max() > EXCURSION_SHARED_OFF_M:
                rest = -1
                break
            rest += 1
        if rest < EXCURSION_COMPANIONS:
            continue
        path = group_path(group)
        if path is None:
            continue
        # ... and his own track holds the path of those with him.
        off = xt[a:b + 1] > EXCURSION_SHARED_OFF_M
        away = np.array([np.hypot(path[0] - qx, path[1] - qy).min()
                         for qx, qy in zip(ex[off], ey[off])])
        if np.mean(away < xt[a:b + 1][off]) < EXCURSION_SHARED_SHARE:
            continue
        if abs(_path_len(*path) - (s[b] - s[a])) >= EXCURSION_SHARED_EXTRA_M:
            found.append((a, b, path[0], path[1], len(group) - 1))
    # Departures a short way apart are one: he did not come back to the
    # course to leave it again (Max, of Seattle 2025: "the wrong turn
    # shouldn't rejoin the track in the middle of it, because that creates
    # hooks too"). His own track carries the path across the gap.
    found.sort(key=lambda c: c[0])
    pieces = []
    for a, b, px, py, with_n in found:
        if pieces and s[a] - s[pieces[-1][1]] <= EXCURSION_MERGE_M:
            a0, b0, qx, qy, n0 = pieces[-1]
            mx, my = _smooth_xy(fx[b0:a + 1], fy[b0:a + 1], 1.0, 3.0)
            pieces[-1] = (a0, max(b, b0),
                          np.concatenate((qx, mx[1:-1], px)),
                          np.concatenate((qy, my[1:-1], py)), max(n0, with_n))
        else:
            pieces.append((a, b, px, py, with_n))
    out = []
    for a, b, px, py, with_n in pieces:
        s_a, s_b, gx, gy = joined(a, b, px, py)
        if s_b > s_a:
            out.append((s_a, s_b, gx, gy,
                        _path_len(gx, gy) - (s_b - s_a), with_n))
    return out


def _with_departures(line, cuts):
    """A runner's own course: the marked course ``line`` with each real
    departure ``(s_leave, s_back, x[], y[], ...)`` in place of the stretch
    it replaces, longer or shorter by exactly the difference. Returns (the
    course, metres added, departures applied)."""
    extra_total, n_exc = 0.0, 0
    if not cuts:
        return line, extra_total, n_exc
    f2 = 111320.0 * np.cos(np.radians(line.lat0))
    xs, ys, ss, pos, shift = [], [], [], 0, 0.0
    for cut in sorted(cuts, key=lambda c: c[0]):
        s_a, s_b, gx, gy = cut[:4]
        i = int(np.searchsorted(line.s, s_a))
        j = int(np.searchsorted(line.s, s_b))
        if i < pos or j <= i:
            continue
        gs = np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(gx),
                                                       np.diff(gy)))))
        xs += [line.x[pos:i], gx]
        ys += [line.y[pos:i], gy]
        ss += [line.s[pos:i] + shift, s_a + shift + gs]
        shift += gs[-1] - (s_b - s_a)
        pos = j + 1
        extra_total += gs[-1] - (s_b - s_a)
        n_exc += 1
    if not n_exc:
        return line, extra_total, n_exc
    xs.append(line.x[pos:])
    ys.append(line.y[pos:])
    ss.append(line.s[pos:] + shift)
    cx, cy, cs = np.concatenate(xs), np.concatenate(ys), np.concatenate(ss)
    keep = np.concatenate(([True], np.diff(cs) > 0))
    return (Course(cy[keep] / 110540.0, cx[keep] / f2, s=cs[keep]),
            extra_total, n_exc)


def _recordings(date, event, place, total_m, own):
    """The public race-day recordings of a race that are whole and on the
    same ground as Max's own track: [(wobble, id, track)], best first."""
    lat_c, lon_c = float(np.median(own[1])), float(np.median(own[2]))
    # Other runners name the race their own way, so the event's name is
    # searched and the bare words for its distance as well.
    found = _search(event, place, trips=True)
    if abs(total_m - 42195.0) < 500.0:
        found = found + _search('marathon', place, trips=True)
    elif total_m < MIN_RACE_M:
        for word in (('half marathon', 'half') if total_m > 15000.0
                     else ('10k',)) + ('race',):
            found = found + _search(word, place, trips=True)
    cand, seen = [], set()
    for res in found:
        o = res.get(res.get('type') or '', {})
        if res.get('type') != 'trip' or o.get('id') in seen:
            continue
        seen.add(o.get('id'))
        if str(o.get('departed_at') or '')[:10] != date:
            continue
        if not 0.97 * total_m <= float(o.get('distance') or 0) <= 1.06 * total_m:
            continue
        cand.append(int(o['id']))
    got = []
    for ident in cand[:MAX_TRIP_FETCH]:
        tr = _track('trip', ident)
        if tr is None or len(tr[0]) < MIN_TRIP_POINTS * min(
                1.0, total_m / 42195.0):
            continue
        # On the same ground as Max's race.
        tx, ty = _xy(tr[1], tr[2], lat_c)
        cx, cy = _xy([lat_c], [lon_c], lat_c)
        if np.hypot(np.median(tx) - cx[0], np.median(ty) - cy[0]) > 8000:
            continue
        got.append((ident, tr, tx, ty))
    trips = []
    if got:
        # Whole recordings only: a late lock or an early stop shows as a
        # start / end away from where the others have theirs.
        sx = np.median([g[2][0] for g in got])
        sy = np.median([g[3][0] for g in got])
        ex = np.median([g[2][-1] for g in got])
        ey = np.median([g[3][-1] for g in got])
        for ident, tr, tx, ty in got:
            if (np.hypot(tx[0] - sx, ty[0] - sy) > ENDS_M
                    or np.hypot(tx[-1] - ex, ty[-1] - ey) > ENDS_M):
                continue
            wob = _path_len(tx, ty) / max(total_m, 1.0)
            if not 0.99 <= wob <= 1.10:
                continue
            # Densest sampling first, then least wobble: the cleanest seed.
            rate = len(tr[0]) / max(tr[0][-1], 1.0)
            trips.append((-round(min(rate, 1.0), 1), wob, ident, tr))
    trips.sort(key=lambda r: (r[0], r[1]))
    return [(w, i, tr) for _r, w, i, tr in trips[:MAX_TRIPS]]


def build_line(date, event, place, total_m, runners=(OWN_RUNNER,)):
    """Build and write the line of one race, run by ``runners``. Returns its
    index row.

    Every recording of the race is one path through the sweep, and none has
    a role of its own: the public race-day recordings and the watch of each
    of the dashboard's runners who ran it alike (Max, 2026-12-09: "We are
    building authoritative course maps that are followed by both profiles.
    There is no reason why one profile or the other should get more weight
    when it comes to the map, or why one profile should be ignored"). The
    start and the finish are the middle of where they all start and stop."""
    watches = [(r, tr) for r, tr in ((r, watch_track(date, r, total_m))
                                     for r in runners) if tr is not None]
    row = {'date': date, 'event': event, 'trips': 0, 'watches': '', 'route': '',
           'route_m': 0.0, 'agreed_pct': np.nan, 'excursions': 0,
           'solo': 0, 'extra_m': 0.0, 'total_m': np.nan,
           'watch_on_line_pct': '', 'snapped_pct': np.nan,
           'snap_median_m': np.nan, 'snap_max_m': np.nan,
           'snap_len_ratio': np.nan, 'snap_kept_mi': '',
           'straight_pct': np.nan, 'hairpin_mi': '', 'offstreet_mi': '',
           'official': '',
           'official_pct': np.nan, 'hooks': 0, 'start_n': 0, 'end_n': 0,
           'start_straight_m': np.nan, 'end_straight_m': np.nan,
           'turn_mi': '', 'thin_m': np.nan, 'gap_mi': '', 'gap_kept_mi': '',
           'swept_m': np.nan, 'end_by': '',
           'status': ''}
    if not watches or not event or not place:
        row['status'] = 'no watch track / event / place'
        return row
    # (A watch track only tells the search where the race was.)
    trips = _recordings(date, event, place, total_m, watches[0][1])
    recs = [tr for _w, _i, tr in trips] + [tr for _r, tr in watches]
    row['trips'] = len(trips)
    row['watches'] = ';'.join(r for r, _tr in watches)
    if len(recs) < 2:
        # One recording is a witness, not a line: nothing outvotes its errors.
        row['status'] = 'fewer than two recordings'
        return row
    lat0 = float(np.median(np.concatenate([tr[1] for tr in recs])))
    x, y, agree, gaps, swept = _sweep([_xy(tr[1], tr[2], lat0) for tr in recs])
    row.update(swept)
    s0 = np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))))
    gap_ends = [[(float(np.interp(v, s0, x)), float(np.interp(v, s0, y)))
                 for v in g] for g in gaps]
    row['agreed_pct'] = round(100.0 * float(agree.mean()), 1)
    held = (x[agree], y[agree])     # where the recordings vouch for the line
    if not (SWEEP_LEN[0] * total_m <= swept['swept_m']
            <= SWEEP_LEN[1] * total_m):
        row['status'] = (f"the sweep lost the course: {swept['swept_m']:.0f} m"
                         f" of {total_m:.0f}")
        return row
    roads = _event_key(event) in ROADS_ONLY
    lean = _event_key(event) in LEAN_ON_ROADS
    official = _official(date)
    if official is not None:
        row['official'] = official[0]
        x, y, share = _follow_official(x, y, agree, lat0,
                                       official[1], official[2])
        row['official_pct'] = round(100.0 * share, 1)
    routes = []
    if not agree.all() and official is not None:
        # ... and it is the drawn route for what the recordings disagree on.
        routes = [(official[0], (None, official[1], official[2]))]
    elif not agree.all():
        # Drawn routes of about the right length, the ones drawn nearest the
        # race date first (courses change between editions).
        day = pd.Timestamp(date)
        cands = []
        for res in _search(event, place, trips=False):
            o = res.get(res.get('type') or '', {})
            if res.get('type') != 'route':
                continue
            if not 0.985 * total_m <= float(o.get('distance') or 0) <= 1.03 * total_m:
                continue
            made = pd.Timestamp(str(o.get('created_at') or date)[:10])
            cands.append((abs((made - day).days), int(o['id'])))
        for _age, ident in sorted(cands)[:MAX_ROUTES]:
            tr = _track('route', ident)
            if tr is not None:
                routes.append((ident, tr))
    x, y, route, replaced = _splice(x, y, agree, lat0, routes)
    row['route'] = '' if route is None else str(route)
    row['route_m'] = round(replaced, 0)
    # Every line takes the street's shape (Max, 2026-12-09: "We need to
    # apply the same street snapping we just put on Boston. It should
    # be the default for every course. Aloha St at Mile 1.1 is wavy").
    # Where the recordings agree (a majority of them counted, their scatter
    # tight) they vouch for the line and it is held tightly: a street 25 m
    # off is not the course and a park path stays a path. Where they do not
    # — two watches 40 m apart between towers — nothing vouches for the
    # middle of them and the street map has the say, out to ``SNAP_OFF_M``.
    # (What a second watch did for a lone recording as its "witness", keyed
    # now to the recordings agreeing and not to whose watch it is.)
    # Only where they agree, too, is a hairpin kept as they drew it or a
    # snapped stretch that lies outside every one of them handed back —
    # under a roof failing watches draw hairpins of their own, and two of
    # them 40 m apart have a street between them "outside" neither's error
    # (Soldier Field 2026 under McCormick Place; Chicago 2025 under the
    # decks on Columbus Drive). The hand-back needs three or more of them:
    # two downtown watches agree with each other and sit 20 m off the
    # avenue together (Run Mag Mile 2025, miles 0.7-0.9), and two cannot
    # outvote the street map.
    # A stretch nobody recorded (a gap of the sweep) is the street map's to
    # fill — unless a drawn route (the track) has already taken its place.
    s1 = np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))))
    gaps = []
    for (ax_, ay_), (bx_, by_) in gap_ends:
        da, db = np.hypot(x - ax_, y - ay_), np.hypot(x - bx_, y - by_)
        i = int(np.argmin(da))
        j = i + int(np.argmin(db[i:]))
        if da[i] <= 1.0 and db[j] <= 1.0 and j > i:
            gaps.append((float(s1[i]), float(s1[j])))
    x, y, snap = _snap_to_streets(x, y, lat0, RAW_DIR / f'osm_{date}.json',
                                  witness=None if lean else held,
                                  straight_tol=POOL_STRAIGHT_TOL_M,
                                  tracks=recs if len(recs) > 2 else None,
                                  roads_only=roads, gaps=gaps, agreed=held)
    row.update(snap)
    x, y, row['hooks'] = _despur(x, y)
    f = 111320.0 * np.cos(np.radians(lat0))
    # The swept line runs from the middle of where the recordings start to
    # the middle of where they stop: those are the start and the finish,
    # unless Max has defined a finish for the course.
    full = Course(y / 110540.0, x / f)
    b_m = float(full.s[-1])
    finish = FINISH_AT.get(_event_key(event))
    if finish is not None:
        full, b_m = _to_finish(full, finish)
        row['end_by'] = 'defined finish'
    keep = full.s <= b_m
    wlat, wlon = full.latlon()
    line = Course(wlat[keep], wlon[keep], total=total_m)
    # A line never has a turn none of its recordings has: the build stops.
    odd = _unrecorded_turns(line.x, line.y,
                            [_xy(tr[1], tr[2], line.lat0) for tr in recs])
    if odd:
        row['status'] = ('a turn no recording has at mile '
                         + ', '.join(f'{m / MI:.2f}' for m in odd))
        return row
    # What follows only describes the line: where the first of the runners
    # left it (real excursions — shared with other runners, or proved by the
    # clock; stored per runner by ``measure_departures``, never built into
    # the line), and how much of each runner's watch track lies on it.
    who, own = watches[0]
    cuts = _excursions(line, own, [tr for tr in recs if tr is not own])
    ran, extra_total, n_exc = _with_departures(line, cuts)
    row['solo'] = sum(int(c[5] == 0) for c in cuts)
    row['excursions'] = n_exc
    row['extra_m'] = round(extra_total, 0)
    row['total_m'] = round(ran.total, 0)
    on = []
    for r, tr in watches:
        _s, xt = (ran if r == who else line).match(tr[0], tr[1], tr[2], t0=0.0)
        on.append(f'{r} {100.0 * float((xt <= TOL_M).mean()):.1f}')
    row['watch_on_line_pct'] = ';'.join(on)
    lat, lon = line.latlon()
    LINE_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({'s_m': np.round(line.s, 2), 'lat': np.round(lat, 7),
                  'lon': np.round(lon, 7)}).to_csv(
        LINE_DIR / f'{date}.csv', index=False)
    row['status'] = 'ok'
    return row


def load_built(date):
    """The line last BUILT for a race date (working area), or None — for
    review and for ``adopt``; the pipeline reads the store."""
    path = LINE_DIR / f'{date}.csv'
    if not path.exists():
        return None
    df = pd.read_csv(path)
    if len(df) < 100:
        return None
    return Course(df['lat'].values, df['lon'].values, s=df['s_m'].values)


def _event_key(event):
    return ' '.join(str(event).lower().split())


def _years(text):
    """(first, last) year of an index ``years`` cell; None for every year."""
    text = '' if pd.isna(text) else str(text).strip()
    if not text:
        return None
    lo, _dash, hi = text.partition('-')
    return int(float(lo)), int(float(hi or lo))


def _store_index():
    cols = ['event', 'years', 'file', 'total_m', 'built_from']
    if not COURSE_INDEX.exists():
        return pd.DataFrame(columns=cols)
    return pd.read_csv(COURSE_INDEX, dtype=str, keep_default_na=False)


def course_file(date, event):
    """The stored line file for a race, or None: the index row for this race
    name whose years hold the race's year — the narrowest such range, a row
    for every year last."""
    year, best, width = int(str(date)[:4]), None, None
    for row in _store_index().itertuples():
        if _event_key(row.event) != _event_key(event):
            continue
        span = _years(row.years)
        if span is not None and not span[0] <= year <= span[1]:
            continue
        w = float('inf') if span is None else span[1] - span[0]
        if width is None or w < width:
            best, width = COURSE_DIR / row.file, w
    return best


def load_course(date, event, runner=None):
    """The STORED line of a race (by race name and year), or None: the
    marked course, or — given a ``runner`` — that runner's own course on
    the day, the marked course with the runner's stored departures."""
    path = course_file(date, event)
    if path is None or not path.exists():
        return None
    df = pd.read_csv(path)
    if len(df) < 2:
        return None
    course = Course(df['lat'].values, df['lon'].values, s=df['s_m'].values)
    if runner:
        course = _with_departures(
            course, load_departures(course, runner, date, path.name))[0]
    return course


def departure_file(runner, date):
    return DEPART_DIR / runner / f'{date}.csv'


def load_departures(course, runner, date, course_name):
    """A runner's stored departures from ``course`` in one race, as
    ``_with_departures`` takes them. They are measured against one stored
    course file and mean nothing on another: a mismatch stops the run."""
    path = departure_file(runner, date)
    if not path.exists():
        return []
    df = pd.read_csv(path)
    if set(df['course']) != {course_name}:
        raise SystemExit(
            f'[course_lines] {path} was measured against '
            f'{sorted(set(df["course"]))}, not {course_name}: run '
            f'`python -m src.coros.course_lines departures {date}`')
    cuts = []
    for _part, g in df.groupby('part', sort=True):
        x, y = _xy(g['lat'].values, g['lon'].values, course.lat0)
        cuts.append((float(g['leave_m'].iloc[0]), float(g['rejoin_m'].iloc[0]),
                     x, y))
    return cuts


def measure_departures(date, define=True):
    """Measure where Max's own track left the STORED course of his race on
    ``date`` for real (``_excursions``: shared with other runners, or proved
    by the clock) and store that, or clear what was stored. Needs the race's
    recordings (cached, or fetched and announced).

    A departure is DEFINED by Max, never by the detector (Max, 2026-12-09:
    "We explicitly define where departures are. If we didn't define one, it
    doesn't get added as a committed course variant ... Departures should
    never be written automatically"). ``define`` is the `departures DATE`
    command, run once he has reviewed one. Without it — a course being
    stored — only a race that already has a departure is measured again on
    its new line; for any other race what the detector finds is printed and
    nothing is written, and a defined departure the detector no longer finds
    is left as it is, with a warning. (Berlin 2023, mile 8.95: the field
    split four and four round a traffic circle, the snapped line took one
    side, he the other; the detector called it +65 m on a path that folded
    back on itself.)"""
    info = {d: (ev, pl, tot) for d, ev, pl, tot in races()}
    if date not in info:
        raise SystemExit(f'[course_lines] {date} is not one of the races')
    event, place, total_m = info[date]
    path = course_file(date, event)
    course = load_course(date, event)
    own = watch_track(date, near_m=total_m)
    if own is None and not define:
        return                      # not a race of his: nothing to measure
    if course is None or own is None:
        raise SystemExit(f'[course_lines] no stored course / track: {date}')
    trips = _recordings(date, event, place, total_m, own)
    cuts = sorted(_excursions(course, own, [tr for _w, _i, tr in trips]),
                  key=lambda c: c[0])
    ran, extra, n = _with_departures(course, cuts)
    out = departure_file(OWN_RUNNER, date)
    if not define and not out.exists():
        for s_a, s_b, _gx, _gy, more, with_n in cuts:
            print(f'[course_lines] {date} {event}: NOT STORED, no departure '
                  f'is defined for this race — the detector reads '
                  f'{s_a / MI:.2f}-{s_b / MI:.2f} mi as one ({more:+.0f} m, '
                  f'{with_n} other runners with him)')
        return
    if not n and not define:
        print(f'[course_lines] {date} {event}: WARNING, the departure '
              f'defined for this race is not found on the course as stored '
              f'now; courses/{out.relative_to(COURSE_DIR)} is left as it '
              f'was — review it (`departures {date}` measures it again)')
        return
    if not n:
        out.unlink(missing_ok=True)
        print(f'[course_lines] {date} {event}: on the course throughout')
        return
    f = 111320.0 * np.cos(np.radians(course.lat0))
    parts = []
    for k, (s_a, s_b, gx, gy, more, with_n) in enumerate(cuts, 1):
        parts.append(pd.DataFrame({
            'part': k, 'course': path.name, 'leave_m': round(s_a, 1),
            'rejoin_m': round(s_b, 1), 'runners_with': with_n,
            'lat': np.round(gy / 110540.0, 7), 'lon': np.round(gx / f, 7)}))
        print(f'[course_lines] {date} {event}: left the course at '
              f'{s_a / MI:.2f} mi, back at {s_b / MI:.2f} mi, {more:+.0f} m '
              f'({with_n} other runners with him)')
    out.parent.mkdir(parents=True, exist_ok=True)
    pd.concat(parts).to_csv(out, index=False)
    print(f'[course_lines] {date}: {ran.total:.0f} m as run -> '
          f'courses/{out.relative_to(COURSE_DIR)}')


def _remeasure(event):
    """Departures are measured against a stored course, so they are measured
    again for every race of a name whenever one of its courses changes."""
    for d, ev, _pl, _tot in races():
        if _event_key(ev) != _event_key(event):
            continue
        if course_file(d, ev) is None:
            departure_file(OWN_RUNNER, d).unlink(missing_ok=True)
        else:
            measure_departures(d, define=False)


def drop(event, years=''):
    """Take a course out of the store (its index row and its file) — a
    per-year line a pooled one replaces."""
    years = '' if str(years).lower() == 'all' else str(years).strip()
    idx = _store_index()
    same = ((idx['event'].map(_event_key) == _event_key(event))
            & (idx['years'] == years))
    if not same.any():
        raise SystemExit(f'[course_lines] no stored {event} ({years})')
    for name in idx.loc[same, 'file']:
        (COURSE_DIR / name).unlink(missing_ok=True)
        print(f'[course_lines] dropped courses/{name}')
    idx[~same].to_csv(COURSE_INDEX, index=False)
    _remeasure(event)


def _prune(s, x, y, tol):
    """Indices of the points to keep so that position, read as piecewise-
    linear in ``s`` between kept points, stays within ``tol`` of every
    point dropped (the point furthest out is kept, then each side again)."""
    keep = np.zeros(len(s), bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(s) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        f = (s[a + 1:b] - s[a]) / (s[b] - s[a])
        err = np.hypot(x[a] + f * (x[b] - x[a]) - x[a + 1:b],
                       y[a] + f * (y[b] - y[a]) - y[a + 1:b])
        k = int(np.argmax(err))
        if err[k] > tol:
            k += a + 1
            keep[k] = True
            stack += [(a, k), (k, b)]
    return np.flatnonzero(keep)


def _pooled_path(event, years):
    name = _slug(event).replace('_', '-') + (f'-{years}' if years else '')
    return LINE_DIR / f'pooled-{name}.csv'


def _pool_dates(event, years):
    span = _years(years)
    return [(d, tot) for d, ev, _pl, tot in races()
            if _event_key(ev) == _event_key(event)
            and (span is None or span[0] <= int(d[:4]) <= span[1])]


def pool(event, years=None):
    """Build ONE line for a course run in several years (``years`` as in
    the index; default every year) and write it to the working area. Returns
    its diagnostics. See POOLED LINES in the module docstring."""
    years = '' if years is None or str(years).lower() == 'all' else str(years)
    found = _pool_dates(event, years)
    if not found:
        raise SystemExit(f'[course_lines] no races named {event!r}')
    total_m = found[0][1]
    if any(abs(tot - total_m) > 1.0 for _d, tot in found):
        raise SystemExit('[course_lines] not one course: distances differ')
    owns = [(d, tr) for d, tr in ((d, watch_track(d, near_m=tot))
                                  for d, tot in found)
            if tr is not None]
    recs = []
    for d, _tot in found:
        built = load_built(d)
        if built is not None:
            la, lo = built.latlon()
            recs.append((d, (np.arange(len(la), dtype=float), la, lo)))
    if len(owns) < POOL_MIN_OWN:
        raise SystemExit(
            f'[course_lines] {len(owns)} own tracks of {event}: pooling '
            f'with fewer than {POOL_MIN_OWN} is not settled')
    own_tr, rec_tr = [tr for _d, tr in owns], [tr for _d, tr in recs]
    x, y, _agree, lat0 = _consensus(own_tr)
    f = 111320.0 * np.cos(np.radians(lat0))
    ref = Course(y / 110540.0, x / f, lat0=lat0)
    # His tracks and the recordings, at the same steps along the same line.
    ox, oy, agree, _ = _consensus_pass(own_tr, ref)
    u = np.arange(len(ox)) * LINE_STEP_M
    x, y, handed = ox.copy(), oy.copy(), np.zeros(len(ox), bool)
    if rec_tr:
        rx, ry, ragree, _ = _consensus_pass(rec_tr, ref)
        # Where his own tracks disagree with each other the recordings'
        # line stands in (the stretches joined up, the hand-over gradual:
        # a sideways step would add length that is not there).
        k = max(int(POOL_JOIN_M / LINE_STEP_M), 1)
        handed = _closed(~agree, k) & ragree
        sure = np.flatnonzero(agree | ragree)
        # (whichever leads at the last vouched-for point leads to the end)
        mix = handed.astype(float)
        mix[:sure[0]], mix[sure[-1] + 1:] = mix[sure[0]], mix[sure[-1]]
        b = max(int(POOL_BLEND_M / LINE_STEP_M), 1)
        w = np.convolve(np.pad(mix, b, mode='edge'),
                        np.ones(b) / b, 'same')[b:-b]
        x, y = (1.0 - w) * ox + w * rx, (1.0 - w) * oy + w * ry
    else:
        sure = np.flatnonzero(agree)
    # The ends. Tracks stop one by one over the last metres, and a median of
    # those left steps sideways as each goes: past the last point the pool
    # vouches for (and before the first) the line runs straight on.
    b = max(int(POOL_END_M / LINE_STEP_M), 1)
    i0, i1, n = int(sure[0]), int(sure[-1]), len(x)
    if i1 < n - 1 and i1 >= b:
        k = np.arange(1, n - i1)
        x[i1 + 1:] = x[i1] + (x[i1] - x[i1 - b]) / b * k
        y[i1 + 1:] = y[i1] + (y[i1] - y[i1 - b]) / b * k
    if 0 < i0 < n - b:
        k = np.arange(i0, 0, -1)
        x[:i0] = x[i0] - (x[i0 + b] - x[i0]) / b * k
        y[:i0] = y[i0] - (y[i0 + b] - y[i0]) / b * k
    # The road's own shape (Max, 2026-12-09, of the pooled Boston line:
    # "Can't we follow the road shape...? The line is still wavy"): the line
    # is moved on to the street map, held as tightly as a recording Max's
    # own fixes confirm — it IS his fixes — and the streets that are
    # effectively straight are drawn straight.
    path = _pooled_path(event, years)
    x, y, snap = _snap_to_streets(x, y, lat0, RAW_DIR / f'osm_{path.stem}.json',
                                  witness=(x, y),
                                  straight_tol=POOL_STRAIGHT_TOL_M,
                                  tracks=own_tr)
    whole = Course(y / 110540.0, x / f, lat0=lat0)
    # Start and finish: the median of his own first and last fixes.
    firsts, lasts = [], []
    for _d, (t, la, lo) in owns:
        s, xt = whole.match(t, la, lo, t0=0.0)
        on = np.nonzero(xt <= TOL_M)[0]
        if len(on) and t[on[0]] <= START_LOCK_S:
            firsts.append(float(s[on[0]]))
        if len(on) and t[-1] - t[on[-1]] <= START_LOCK_S:
            lasts.append(float(s[on[-1]]))
    a_m = float(np.median(firsts)) if firsts else 0.0
    b_m = float(np.median(lasts)) if lasts else float(whole.s[-1])
    keep = (whole.s >= a_m) & (whole.s <= b_m)
    wlat, wlon = whole.latlon()
    line = Course(wlat[keep], wlon[keep], total=total_m)
    lat, lon = line.latlon()
    LINE_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({'s_m': np.round(line.s, 2), 'lat': np.round(lat, 7),
                  'lon': np.round(lon, 7)}).to_csv(path, index=False)
    row = {'event': event, 'years': years, 'own': len(owns),
           'recordings': len(recs), 'file': path.name,
           'measured_m': round(b_m - a_m, 0),
           'own_agreed_pct': round(100.0 * float(agree.mean()), 1),
           'handed_m': round(float(handed.sum()) * LINE_STEP_M, 0),
           'start_spread_m': round(float(np.ptp(firsts)), 0) if firsts else np.nan,
           'end_spread_m': round(float(np.ptp(lasts)), 0) if lasts else np.nan}
    row.update(snap)
    row.update(_pool_sides(line, own_tr, rec_tr))
    return row


def _closed(mask, k):
    """``mask`` with the gaps shorter than ``k`` points between its runs
    filled in."""
    out = np.asarray(mask, bool).copy()
    runs = _runs(out)
    for (_a, b), (c, _d) in zip(runs[:-1], runs[1:]):
        if c - b <= k:
            out[b:c] = True
    return out


def _pool_sides(line, owns, recs):
    """Does Max run a pooled course to one side of where the others do?
    Year by year (the same day, the same barriers), his track's signed
    distance from that year's recordings, along the pooled line."""
    if not recs or len(recs) != len(owns):
        return {}
    u = np.arange(0.0, line.s[-1], LINE_STEP_M)
    j = np.clip(np.searchsorted(line.s, u), 1, len(line.s) - 1)
    tx, ty = line.x[j] - line.x[j - 1], line.y[j] - line.y[j - 1]
    n = np.maximum(np.hypot(tx, ty), 1e-9)
    px, py = np.interp(u, line.s, line.x), np.interp(u, line.s, line.y)

    def side(track):                    # metres left (+) of the line
        qx, qy = _on_line(line, track, u)
        return ((qx - px) * -ty + (qy - py) * tx) / n

    d = np.vstack([side(o) - side(r) for o, r in zip(owns, recs)])
    with np.errstate(all='ignore'), warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning)
        med = np.nanmedian(d, axis=0)
    have = np.isfinite(d).sum(0)
    same = (np.sign(d) == np.sign(med)).sum(0)
    aside = ((np.abs(med) >= POOL_SIDE_M) & (have >= POOL_MIN_OWN)
             & (same >= have - 1))
    runs = [(a, b) for a, b in _runs(aside)
            if (b - a) * LINE_STEP_M >= POOL_SIDE_RUN_M]
    far = max((float(np.max(np.abs(med[a:b]))) for a, b in runs), default=0.0)
    return {'side_median_m': round(float(np.nanmedian(med)), 1),
            'side_p95_m': round(float(np.nanpercentile(np.abs(med), 95)), 1),
            'aside_m': round(sum(b - a for a, b in runs) * LINE_STEP_M, 0),
            'aside_max_m': round(far, 1)}


def adopt(date, years=None):
    """Put the line built for ``date`` into the store as its race's course
    for ``years`` — 'all', one year, 'first-last'; default the date's own
    year — replacing the row for the same race and years. A race NAME in
    place of the date stores that race's POOLED line (``years`` as given to
    ``pool``; default every year). The line must have been reviewed: nothing
    here checks it."""
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(date)):
        # A pooled line, named by its race: stored for the years pooled.
        event = str(date).strip()
        years = '' if years is None or str(years).lower() == 'all' \
            else str(years).strip()
        path = _pooled_path(event, years)
        if not path.exists():
            raise SystemExit(f'[course_lines] no pooled line for {event}')
        found = [d for d, _t in _pool_dates(event, years)]
        event = next(ev for d, ev, _p, _t in races() if d == found[0])
        source = f'pooled {found[0]}..{found[-1]}'
    else:
        built = pd.read_csv(INDEX, dtype={'date': str})
        row = built[built['date'] == date]
        if row.empty or row.iloc[0]['status'] != 'ok':
            raise SystemExit(f'[course_lines] no built line for {date}')
        event = str(row.iloc[0]['event']).strip()
        years = str(date)[:4] if years is None else str(years).strip()
        years = '' if years.lower() == 'all' else years
        path, source = LINE_DIR / f'{date}.csv', date
    _years(years)                                   # must parse
    df = pd.read_csv(path)
    x, y = _xy(df['lat'].values, df['lon'].values, float(df['lat'].mean()))
    kept = df.iloc[_prune(df['s_m'].values, x, y, PRUNE_TOL_M)]
    name = _slug(event).replace('_', '-') + (f'-{years}' if years else '')
    COURSE_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({'s_m': kept['s_m'].round(1), 'lat': kept['lat'].round(6),
                  'lon': kept['lon'].round(6)}).to_csv(
        COURSE_DIR / f'{name}.csv', index=False)
    idx = _store_index()
    same = ((idx['event'].map(_event_key) == _event_key(event))
            & (idx['years'] == years))
    idx = pd.concat([idx[~same], pd.DataFrame([{
        'event': event, 'years': years, 'file': f'{name}.csv',
        'total_m': f"{float(df['s_m'].iloc[-1]):.1f}",
        'built_from': source}])])
    idx.sort_values(['event', 'years']).to_csv(COURSE_INDEX, index=False)
    print(f'[course_lines] stored {event} ({years or "every year"}) from '
          f'{source}: {len(kept)} of {len(df)} points -> courses/{name}.csv')
    _remeasure(event)


# ── pinning the watch's distance to the line ────────────────────────────

def _trusted(tf, xt):
    """Fixes whose place ALONG the line can be trusted: on it, or beside it
    by a distance that is holding steady (the far side of a wide road, a
    street-canyon offset — Berlin 2023 sits 58 m off for three minutes,
    walk included). A fix that wanders does neither."""
    lo = np.searchsorted(tf, tf - STEADY_S)
    hi = np.searchsorted(tf, tf + STEADY_S, side='right')
    steady = np.zeros(len(tf), bool)
    for k in range(len(tf)):
        w = xt[lo[k]:hi[k]]
        steady[k] = (tf[hi[k] - 1] - tf[lo[k]] >= STEADY_S
                     and w.max() - w.min() <= STEADY_M)
    return (xt <= TOL_M) | ((xt <= STEADY_REACH_M) & steady)


def pin(course, t, d, tf, lat, lon, result_s=None):
    """Course distance at each stream sample.

    ``t``/``d`` are the stream (clock s, the watch's non-decreasing distance
    m), ``tf``/``lat``/``lon`` its fixes on the same clock. Returns ``(pos,
    gaps, lead_s, span)``: the course distance per sample; the ``[(t0, t1)]``
    stretches covered at one even pace because nothing inside them could be
    trusted; how long the race had been running at the first sample (0 for a
    watch started by the gun); and the race on the watch's clock, ``(start,
    finish)``. None when no stretch of the track holds the line.

    THE RACE RUNS FROM THE LINE'S START POINT TO ITS FINISH POINT (Max,
    2026-12-09: the page must conform to the official time). ``span`` is the
    clock at which the watch's own fixes cross each of the two
    (``_line_ends``) — a watch started in the corral, or left running past
    the mat, is cut there — and, where they cross neither, the recording's
    own end: its first sample, the last one that moved. The caller cuts the
    stream at ``span`` and scales the clock between the two onto the
    official time.

    The finish is a place as good as any trusted fix, as the start always
    was: a recording whose last trusted fix comes more than ``HOLE_S``
    before it (the tunnel into Soldier Field: no fix for a minute, and the
    watch's own distance 13 m and 73 m past the line's end at the finish in
    the two recordings of it) has that last stretch returned as a gap, from
    the fix to the finish point. Without this the stretch ran on the watch's
    own increments, which is what the line exists to replace.

    A WATCH STARTED AFTER THE GUN (Max, 2026-12-09: "check the time at which
    Maddy crosses the finish point, count back to the watch's start time and
    place on the course, and fill in the missing start of the course with
    the missing time"). ``result_s`` is the official time on this clock.
    What it has beyond the watch's own time over ``span`` is how long before
    the first sample the gun went. Past ``LATE_START_S``, for a watch whose
    fixes never cross the start (it came on down the course), the gun is put
    there: ``lead_s`` is that time, ``span`` starts at the gun, the first
    sample sits down the course — where its fixes put it, or, when the first
    trusted fix comes later, on one even pace from the gun to that fix — and
    the stretch from the gun is returned as a gap (it begins before
    ``t[0]``; the caller adds the gun as a sample). Any smaller difference
    is the scaling's.

    The fixes are then matched to the line a second time, from that gun. The
    first match takes the first sample for the gun and looks for the opening
    fixes only as far along as could have been run since, so a watch that
    came on down the course has its first fixes off the line it is standing
    on until the search reaches them (North Shore 2026: real fixes from 2 s,
    1-3 m off the line at 298 m, not matched before 28 s). The time counted
    back does not depend on them: it is read at the finish."""
    t, d = np.asarray(t, float), np.asarray(d, float)
    tf = np.asarray(tf, float)
    if len(tf) < 60:
        return None
    out = _pin_from(course, t, d, tf, lat, lon, float(t[0]))
    if out is None:
        return None
    pos, gaps, first, last, ends = out
    lead, span = _missing_start(t, pos, first, ends, result_s)
    if lead > 0.0:
        again = _pin_from(course, t, d, tf, lat, lon, float(t[0]) - lead)
        if again is not None:
            lead2, span2 = _missing_start(t, again[0], again[2], again[4],
                                          result_s)
            if lead2 > 0.0:
                (pos, gaps, first, last, ends) = again
                lead, span = lead2, span2
        if first > 0:
            # No trusted fix at the first sample: one even pace from the gun
            # to the first trusted fix.
            head = slice(0, first + 1)
            pos[head] = (pos[first] * (t[head] - t[0] + lead)
                         / (t[first] - t[0] + lead))
        gaps.append((float(t[0]) - lead, float(t[first])))
        span = (float(t[0]) - lead, span[1])
    if span[1] - t[last] > HOLE_S:
        # Nothing trusted up to the finish: one even pace to the finish
        # point from the last fix that was.
        tail = t > t[last]
        pos[tail] = np.interp(t[tail], [t[last], span[1]],
                              [min(pos[last], course.total), course.total])
        gaps.append((float(t[last]), span[1]))
    return pos, gaps, lead, span


def _line_ends(course, tf, lat, lon, s, ok):
    """(start, finish): the clock at which the fixes cross the line's start
    point and its finish point, None for one they never cross — a first fix
    already down the course, a last one short of the finish.

    Only the fixes ``ok`` that the match ``s`` puts on the line's first /
    last ``FINISH_HEAD_M`` are read, each by how far along the line's own
    direction there it is from the end point. The start is crossed between
    the LAST of them behind it and the fix that follows (a watch started
    early stands in the corral, and wanders, before it goes); the finish
    between the FIRST of them past it and the fix before."""
    fx, fy = _xy(lat, lon, course.lat0)
    n = max(int(np.searchsorted(course.s, FINISH_HEAD_M)), 1)

    def along(a, b, o, past):
        ux, uy = course.x[b] - course.x[a], course.y[b] - course.y[a]
        return (((fx - course.x[o]) * ux + (fy - course.y[o]) * uy)
                / max(float(np.hypot(ux, uy)), 1e-9) - past)

    start = finish = None
    a0 = along(0, n, 0, 0.0)
    behind = np.flatnonzero(ok & (s <= FINISH_HEAD_M) & (a0 < 0))
    if len(behind) and behind[-1] + 1 < len(tf):
        i = int(behind[-1])
        start = float(tf[i] + (0.0 - a0[i]) / max(a0[i + 1] - a0[i], 1e-9)
                      * (tf[i + 1] - tf[i]))
        start = min(start, float(tf[i + 1]))
    # The line's last vertex stops a step short of its whole length.
    a1 = along(-1 - n, -1, -1, course.total - float(course.s[-1]))
    over = np.flatnonzero(ok & (s >= course.total - FINISH_HEAD_M)
                          & (a1 >= 0))
    if len(over) and over[0] > 0:
        j = int(over[0])
        finish = float(tf[j] - a1[j] / max(a1[j] - a1[j - 1], 1e-9)
                       * (tf[j] - tf[j - 1]))
        finish = max(finish, float(tf[j - 1]))
    return start, finish


def _missing_start(t, pos, first, ends, result_s):
    """(lead, span). ``span`` is the race on the watch's clock: the line's
    start point to its finish point where the fixes cross them (``ends``),
    the recording's own end where they do not — its first sample, the last
    one that moved. ``lead`` is how long before the first sample the gun
    went, by the result: the official time less the watch's own time over
    ``span`` — 0 unless that is past ``LATE_START_S`` and the fixes never
    cross the start, the first sample placed down the course."""
    start, finish = ends
    moved = np.flatnonzero(np.diff(pos) > 0)
    last = float(t[moved[-1] + 1]) if len(moved) else float(t[-1])
    span = (float(t[0]) if start is None else start,
            last if finish is None else min(finish, float(t[-1])))
    if result_s is None or start is not None or not pos[first] > 0:
        return 0.0, span
    missing = float(result_s) - (span[1] - span[0])
    return (missing if missing > LATE_START_S else 0.0), span


def _pin_from(course, t, d, tf, lat, lon, gun):
    """``pin`` for a gun at clock ``gun``: (pos, gaps, index of the first
    sample placed by a trusted fix, of the last, the fixes' crossings of the
    line's two ends — ``_line_ends``), the stretch before the first run from
    distance 0 at ``t[0]``. None when no stretch of the track holds the
    line."""
    s, xt = course.match(tf, lat, lon, t0=gun, tol=STEADY_REACH_M)
    ok = _trusted(tf, xt)
    dw = np.interp(tf, t, d)
    # Runs of valid fixes: unbroken but for short holes, long enough, and
    # with the watch and the line agreeing that Max moved (a stale fix can
    # sit on the line while the watch dead-reckons past it).
    idx = np.nonzero(ok)[0]
    if len(idx) < 30:
        return None
    breaks = np.nonzero(np.diff(tf[idx]) > HOLE_S)[0]
    starts = np.concatenate(([0], breaks + 1))
    ends = np.concatenate((breaks, [len(idx) - 1]))
    runs = []
    for a, b in zip(starts, ends):
        i, j = idx[a], idx[b]
        if tf[j] - tf[i] < MIN_SEG_S:
            continue
        ds_, dd_ = s[j] - s[i], dw[j] - dw[i]
        if abs(ds_ - dd_) > max(30.0, 0.2 * max(ds_, dd_)):
            continue
        runs.append(idx[a:b + 1])
    if not runs:
        return None
    pos = np.full(len(t), np.nan)
    for r in runs:
        tr, c = tf[r], s[r] - dw[r]
        m = (t >= tr[0]) & (t <= tr[-1])
        tm = t[m]
        # Gaussian-weighted mean of the correction around each sample.
        lo_i = np.searchsorted(tr, tm - 4 * CORR_SMOOTH_S)
        hi_i = np.searchsorted(tr, tm + 4 * CORR_SMOOTH_S)
        cs = np.empty(len(tm))
        for k in range(len(tm)):
            # A local line, not a local mean: at the two ends of a run the
            # mean lags whatever trend the correction has.
            dt = tr[lo_i[k]:hi_i[k]] - tm[k]
            ck = c[lo_i[k]:hi_i[k]]
            w = np.exp(-0.5 * (dt / CORR_SMOOTH_S) ** 2)
            s0, s1, s2 = w.sum(), (w * dt).sum(), (w * dt * dt).sum()
            t0_, t1_ = (w * ck).sum(), (w * ck * dt).sum()
            den = s0 * s2 - s1 * s1
            cs[k] = float((s2 * t0_ - s1 * t1_) / den
                          if den > 1e-6 * s0 * s0 else t0_ / s0)
        pos[m] = d[m] + cs
    # Before the first run: from the gun. After the last: the watch's own
    # increments, carried from where the line left off.
    known = np.isfinite(pos)
    first, last = int(np.argmax(known)), len(t) - 1 - int(np.argmax(known[::-1]))
    gaps = []
    if first > 0:
        pos[0] = 0.0
        known[0] = True
    pos[last:] = pos[last] + (d[last:] - d[last])
    known[last:] = True
    for i, j in _runs(~known):
        gaps.append((float(t[i - 1]), float(t[j])))
    pos = np.interp(t, t[known], pos[known])        # one even pace per gap
    pos = np.maximum.accumulate(np.maximum(pos, 0.0))
    return pos, gaps, first, last, _line_ends(course, tf, lat, lon, s, ok)


# ── driver ──────────────────────────────────────────────────────────────

def _race_runners():
    """{date: (event, place, official distance m, [runners])} of every race
    that gets a line: long enough to be an effort, or a half marathon or a
    10K off the track — and with a watch activity of its runner to pin. A
    race two runners of the dashboard ran is one race."""
    out = {}
    for runner, data, _details in _runners():
        if not (data / 'races.csv').exists():
            continue
        rc = pd.read_csv(data / 'races.csv', dtype={'date': str})
        rc['date'] = rc['date'].str[:10]
        dist = rc['distance_m'].astype(float)
        short = np.zeros(len(rc), bool)
        for d in SHORT_RACES_M:
            short |= ((dist - d).abs() <= SHORT_RACE_TOL * d).values
        short &= (rc['surface'] != 'Track').values
        rc = rc[(dist >= MIN_RACE_M).values | short].drop_duplicates('date')
        daily = pd.read_csv(data / 'daily.csv', dtype={'date': str})
        place = daily.drop_duplicates('date').set_index('date')['city_state']
        have = _watch_days(runner)
        for r in rc.itertuples():
            if r.date not in have:
                continue
            ev = r.event.strip() if isinstance(r.event, str) else ''
            pl = place.get(r.date)
            tot = float(r.distance_m)
            if r.date not in out:
                out[r.date] = (ev, pl if isinstance(pl, str) else '', tot,
                               [runner])
                continue
            ev0, _pl0, tot0, who = out[r.date]
            if (_event_key(ev0) != _event_key(ev)
                    or abs(tot0 - tot) > SHORT_RACE_TOL * tot0):
                # Lines are filed by date: two different races on one date
                # (a marathon and its half, say) cannot both be built yet.
                raise SystemExit(
                    f'[course_lines] {r.date}: two different races — '
                    f'{ev0} ({tot0:.0f} m) and {ev} ({tot:.0f} m, {runner})')
            who.append(runner)
    return dict(sorted(out.items()))


def races():
    """(date, event, place, official distance m) of every race that gets a
    line (``_race_runners``)."""
    return [(d, ev, pl, tot)
            for d, (ev, pl, tot, _who) in _race_runners().items()]


def main(only=()):
    """Build every race's line, or just the dates given (the other rows of
    the index are kept)."""
    rows = []
    if only and INDEX.exists():
        old = pd.read_csv(INDEX, dtype={'date': str})
        rows = old[~old['date'].isin(only)].to_dict('records')
    for date, (event, place, total, who) in _race_runners().items():
        if only and date not in only:
            continue
        try:
            row = build_line(date, event, place, total, who)
        except Exception as exc:                      # one race must not
            row = {'date': date, 'event': event,      # stop the others
                   'status': f'failed: {type(exc).__name__}: {exc}'}
        rows.append(row)
        print(f"[course_lines] {date} {event[:28]:28s} "
              f"{row.get('status')}  trips={row.get('trips')} "
              f"agreed={row.get('agreed_pct')}% route={row.get('route') or '-'}"
              f" ({row.get('route_m')} m) excursions={row.get('excursions')} "
              f"(solo {row.get('solo')}, {row.get('extra_m')} m) "
              f"total={row.get('total_m')} "
              f"watches on line={row.get('watch_on_line_pct')} % "
              f"start: {row.get('start_n')} recordings, straight for "
              f"{row.get('start_straight_m')} m; end: {row.get('end_n')}, "
              f"{row.get('end_straight_m')} m; turns at mile "
              f"{row.get('turn_mi') or '-'}; fewer than a majority counted "
              f"on {row.get('thin_m')} m")
    LINE_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).sort_values('date').to_csv(INDEX, index=False)


if __name__ == '__main__':
    if sys.argv[1:2] == ['adopt']:
        adopt(*sys.argv[2:4])
    elif sys.argv[1:2] == ['drop']:
        drop(*sys.argv[2:4])
    elif sys.argv[1:2] == ['departures']:
        for day in sys.argv[2:]:
            measure_departures(day)
    elif sys.argv[1:2] == ['pool']:
        for key, val in pool(*sys.argv[2:4]).items():
            print(f'[course_lines] {key:16s} {val}')
    else:
        main(tuple(sys.argv[1:]))
