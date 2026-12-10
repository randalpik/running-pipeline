# Race Paces tab — reference

Pace along each race, a distance's races superimposed on one mile axis, to see
how and when pace fades. Tab "Race Paces", slug `race_paces`, after Race
Distances. The general name is deliberate (Max, Dec 2026): it holds marathons,
half marathons and 10Ks — three separate plots under one switch (2026-12-09) —
which is also what gives a profile without marathons (maddy) the tab. Each
profile has its own tables and page; the course lines are shared (a line is
filed by race, not by runner).

The detail lives in the module docstrings; this page is the map and the list
of settled decisions.

| piece | file |
|---|---|
| tables (which races, distance, walks, smoothing, grade adjustment) | `src/coros/long_efforts.py` |
| course lines (other runners' recordings, organiser tracks, pinning) | `src/coros/course_lines.py` |
| temperature along a race | `src/coros/weather_hrrr.py` (`ensure_track`), `docs/weather-source-reference.md` |
| page | `src/plots/plot_long_efforts.{py,js,css}` |
| tests | `tests/tooltip/long_efforts.spec.ts`, fixtures in `tooltip.spec.ts` |

## Data flow

```
courses/index.csv + courses/*.csv     TRACKED: the reviewed course lines
courses/departures/<runner>/<date>.csv  TRACKED: where a runner left a course
run_pipeline.sh: race_paces step      python -m src.coros.long_efforts
  (watch profiles: build_profiles.py   -> <data dir>/long_effort_{splits,5k,curve,walks}.csv
   build_coros_data, same command)
run_plots.sh: plot_long_efforts       -> <output dir>/race_paces.html
```

**Per profile (2026-12-09).** The tables step reads whichever profile's data
folder the build points it at (`RP_DATA_DIR`; `long_efforts._profile`) and
takes that runner's races, watch cache and departures. A watch profile has no
`watch_activities.csv` / `watch_daily.csv`: its activities are found from the
detail files themselves (`course_lines._watch_days`) and the GPS gate's inputs
are measured from the day's activities (`_measured_gate`, the same
`long_runs.measure_day` the cache is written from). The page shows only the
distances a profile has raced and opens on the first of them — Maddy's has
Half marathon and 10K, no Marathon. A profile with no such race writes no
tables, and the tab stays hidden.

- **Which races.** A `races.csv` race in one of three classes
  (`long_efforts.race_class`, column `race_class` in the splits table):
  `marathon` — any race of 18+ miles (every one so far is a marathon) —
  `half` and `10k` — the two distances `course_lines.SHORT_RACES_M` names,
  within its 0.5%, road or track — with a watch activity that day, on a day
  with elevation data (not asked of a track race). A race with a course line
  is admitted even when the watch's own GPS gate fails; one without (Tom
  King 2023, Honeywagon 2024, the time trials: fewer than two public
  recordings) is drawn from the watch's distance scaled to the official one.
  Every other rule (walks, smoothing, pace range, grade adjustment) is the
  same for all three. As of 2026-12-09: 16 marathons, 9 half marathons,
  8 10Ks (four of them on the track).
- **Activity time; pauses are ignored** (Max, 2026-12-09: "Remove the
  'unbroken stretch' rule entirely. Mid-race pauses should be ignored, and
  this tracking should use activity time"). The whole activity is the race,
  on the watch's timer: a button pause is taken out of the clock
  (`_activity_clock`) and breaks nothing. Before this a race had to run
  unbroken from the gun for 18 miles; North Shore Classic 2026 (one 1 s
  press) was out for it. There is no minimum length any more: the activity
  nearest the race's distance is the race.
- **Start to finish, on the official time** (Max, 2026-12-09: "It must
  conform to the race's official time"). One rule for every race, naming no
  race and no runner:
  - On a course line the race runs from the line's start point to its
    finish point, read off the watch's own fixes (`course_lines._line_ends`:
    the last fix behind the start and the one after it, the first fix past
    the finish and the one before it). A watch started in the corral or left
    running past the mat is cut there. Where the fixes cross neither, the
    end is the recording's own: its first sample, the last one that moved.
    A race with no line, and a track race, run from the recording's first
    sample to its last that moved (a track race: to the first sample at the
    race's distance).
  - Between those two points the positions are stretched onto the line's
    whole length and the clock is scaled onto the official time, so every
    race starts at 0 and ends at its distance and its result exactly.
    `clock_adj_s` in the splits table is what the scaling added: the
    official time less the watch's own. Over the 33 + 4 races it is 11.1 s
    for Boston 2021 and within 4.6 s for every other (0.25% of the race at
    most). The official time runs through a button pause; the 1 s or so of
    the two races that have one is scaled in with the rest.
  - The stream now includes the watch's closing samples, which carry
    distance but no altitude (1-17 s in every race; they were dropped with
    the elevation stream's, and Craft Classic 2023 ended 78 m short for it).
  - **The finish is a place as good as any trusted fix.** Where the last
    trusted fix comes more than 10 s (`HOLE_S`) before the finish, the
    stretch from it to the finish point is covered at one even
    grade-adjusted pace and counted as bridged, like any other stretch
    without a fix — it used to run on the watch's own distance. The one
    place it acts is the tunnel into Soldier Field (no fix for a minute):
    the watch's own distance was 13 m (Max) and 73 m (Maddy) past the
    line's end at the finish. Their last 0.21 mi now reads 5:46 and 9:17
    per mile.
  - Against the tables before it, a mile's pace moved 8.1 s at most (mile 1
    of Boston 2021 and of Maddy's Soldier Field, both recordings that began
    before the start point), 5.1 s at most otherwise.
  - Not guarded: a recording that stops far short of the finish would be
    stretched onto the whole course. None does (the furthest ends 32 m
    short).
- **A time trial with any pause is out** (Max, 2026-12-09: "A time trial's
  logged time is the watch's, so pauses do make it invalid. Anything labeled
  time trial with any pause should not be on the graph"). Matched on the
  event name (`TIME_TRIAL`, anywhere in it, any case). The 2023-11-02
  marathon time trial (seven pauses, 27 minutes; its logged result is the
  timer) is out by it; the 2024-03-30 one has no pause and stays.
- **A watch started after the gun** (Max, 2026-12-09: "check the time at
  which Maddy crosses the finish point, count back to the watch's start time
  and place on the course, and fill in the missing start of the course with
  the missing time"). `course_lines.pin` reads the clock at which the runner
  reaches the line's finish point (the end of the recording, if it stops
  before it); what the official result has beyond the watch's time to there
  is how long before the first sample the gun went. Past `LATE_START_S`
  (30 s), for a watch whose fixes never cross the start point (it came on
  down the course), the gun is put there: it becomes the first sample at course
  distance 0, the watch's first sample sits down the course, and the missing
  start is covered in the missing time — one even grade-adjusted pace from
  the gun to the first trusted fix, drawn and counted as bridged time like
  any stretch the watch did not cover. The fixes are then matched to the
  line a second time from that gun: the first match takes the first sample
  for the gun and looks for the opening fixes only as far along as could
  have been run since, so a watch that came on down the course has real
  fixes left out until the search reaches them. Only on a course line, and
  only Maddy's North Shore Classic 2026-05-31 so far: 109 s missing, the
  watch came on about 280 m down the course, mile 1 reads 9:21 (it read 7:32
  with those 340 m squeezed into 28 s). Checked 2026-12-09 against the
  race's official split clock times (the watch came on 109 s after Maddy's
  chip start; mile 1 from them is 9:21) and against the barometer, which
  follows the terrain along the line and puts Maddy within about 20 m of
  the pinned positions on the first hill, 450-700 m. Over the 28 other
  races on a line the difference is 11 s at most — start and stop presses,
  a line's last metres — which is why there is a floor; under it the
  difference is the clock scaling's (above).
- **Track races** (surface `Track`; Max, 2026-12-09): the track is one
  400 m loop and the race's own laps lock it (`_track_laps`) — distance =
  400 m × laps run since the first fix, in Track mode or run mode alike;
  flat, so no grade adjustment (flat-equivalent = pace) and no elevation
  data needed. They sit in their distance's plot with the road races. The
  measurements behind it are in the `long_efforts` docstring.
- **Course lines come from the repository, never from a pipeline run** (Max,
  Dec 2026: "we obviously must use the lines we've built ourselves, since
  we've done custom work to some of them and I must approve any new lines").
  `courses/index.csv` defines a course by **race name** and, where it is not
  the same every year, the **years** it holds for (`years` blank = every year,
  `2023`, or `2023-2024`). Boston is one course for all years (a pooled line,
  below); every other race is stored per year for now. Stored lines are
  pruned to the points needed to stay within 0.25 m of the built line (about
  2,000 points instead of 21,000 for a marathon).
- **One course, several years: pool, with Max's own tracks leading** (Max,
  Dec 2026: "pool all recordings when the same course spans multiple years,
  giving the most weight to my own… The error could easily be from people
  running in different parts of the road. The way I run the course is
  probably more consistent."). `python -m src.coros.course_lines pool EVENT
  [YEARS]` builds it: the line is the consensus of his own race tracks; where
  those disagree with each other the consensus of the years' recordings lines
  stands in; the ends are the median of his own first and last fixes. The
  build reports how far he runs to one side of the same-year recordings, for
  the reviewer — it does not act on it. Boston (six races, 2021-2026): his
  tracks agree over 98.1% of the course, 1,090 m is handed to the recordings
  (downtown, miles 24-25.6, and the last 330 m), and he sits a median 2.3 m
  to the right of the recordings, never more than about 10 m over a stretch
  — inside the road, so nothing is taken from the recordings on that account.
  The pooled line is then moved on to the street map (OpenStreetMap, the
  same snapping a single-recording line gets), so it has the road's shape:
  median move 2 m, 14 m at most. Against the line it replaced, Boston miles
  moved 0.5 s on average, 2.8 s at most.
- **Effectively straight streets are drawn straight** (Max, 2026-12-09;
  first on the pooled Boston line, which is "accepted as is" — a code
  change must rebuild it point for point). A street map draws a divided street as two
  lines that merge and part, so a line pinned to them weaves across a road
  that runs straight (Beacon Street, mile 24.9). Any stretch of 100 m or
  more that stays within 4 m of one straight line is drawn as that line;
  corners and real curves keep the mapped shape. 86.7% of the Boston line
  is such stretches, and it sits a median 0.9 m (3.9 m at most) from the
  centreline-snapped line it replaced; mile paces moved 1.4 s at most.
  Start-to-finish length before the total is pinned: 42,290 m unsnapped,
  42,338 m on centrelines, 42,318 m with straight streets. Check a line
  against the same map it was built from: the basemap on a review page is
  not the street data the line was snapped to.
- **Every course gets that street snap, with two exceptions** (Max,
  2026-12-09). The snap exists "to prevent waviness where several recordings
  have a bad fix". Where the map does worse than the recordings, their own
  line is put back, handing over across 40 m either side (`_keep_recorded`):
  - **Hairpins and turnarounds** (`_hairpins`): where the line turns more
    than 120° in all (his figure) within 60 m. A map draws a turnaround as
    centrelines meeting past, or short of, where runners turned. Boston has
    none; Seattle 2024 has 12, Seattle 2025 19.
  - **Outside every recording** (`_off_street`): where the snapped line
    lies on one side of every recording and gets more than 6 m beyond the
    outermost — "the course probably wasn't on a street either"; the snap
    "cannot add distance or create a corner that wasn't measured". Judged
    only where most recordings are on the line; never applied to a lone
    recording. 6 m leaves Boston untouched (its furthest is 5.9 m). It
    replaced a first form (three quarters of the recordings within 5 m, the
    snap more than 8 m outside that bunch) that broke into fragments where
    the bunching hovered around 5 m.
  Stored so far (2026-12-09): with the first form of that rule, Seattle
  2024 and 2025 (mile paces moved 5.6 s at most, 1.4 s / 1.6 s on average),
  Seattle 2023 (2.8 s at most) and Nashville 2021 (a lone recording: only
  its five turnarounds changed; 6.8 s at most); with the current one,
  Nashville 2022 (3.4 s at most; the zigzags between mapped ways around
  miles 4.3-4.9 are gone). A rebuild of the three Seattle lines under the
  current rule would move their most-changed mile by 2.0 / 0.2 / 2.7 s.
  Berlin 2023 is stored with the current rule too (4.2 s at most; its four
  walks unchanged). CIM 2026 is stored with it as well (2026-12-09; mile
  paces 1.8 s at most; six stretches, 6.1 km, handed back to the recordings,
  the longest miles 11.5-13.4 on Fair Oaks Blvd). The street
  fetch retries with doubling waits when the public Overpass server answers
  that it is busy (HTTP 502/429/503/504) — CIM was refused on five single
  tries in a day, by server load and not by its query.
  - **Roads only** (`ROADS_ONLY`, races Max names — Chicago, 2026-12-09:
    "Chicago took place entirely on roads and should never leave a road. No
    one's route is trusted at all here because it's all in dense buildings
    ... we must use only the roads"). Only carriageways are candidates (no
    footways, paths or service ways), no witness holds the line, and no
    stretch outside every recording is handed back. A hairpin still is ("the
    recordings can handle that one turnaround": Canalport on to Cermak, mile
    20.4, where the mapped centrelines meet 20 m past the turn, +40 m). Down State
    Street through the Loop all eight Chicago recordings sit 6-16 m east of
    the street, 29 m beside Macy's (inside the block); the roads-only line
    is never more than 4 m from a mapped road centreline. Chicago 2025 is
    stored this way (2026-12-09): 42,449 m as drawn against 42,444 m for the
    line it replaced, but 57 m shorter through miles 1-4 and 31 m shorter
    through miles 12-14; mile paces moved 8.3 s at most (mile 13), no walk.
  Retracted, do not retry: recordings
  everywhere with only straight streets from the map ("corners must be
  real"). Measured and dropped: "outside all but one recording".
- **Matching never falls back on to a coincident outbound leg**
  (`Course.match`, 2026-12-09): a fix goes behind the furthest point reached
  only when the line ahead fits worse. Before, the return leg of the Seattle
  2025 mile-9.8 turnaround was matched on to the outbound leg and the
  consensus cut straight across it.
- **A stored course is the marked course; a runner's real departures are
  stored apart** (Max, 2026-12-09). `courses/departures/max/` holds his two:
  Seattle 2024 (the wrong turn, 0.22-0.47 mi, +323 m; 42,515 m as run) and
  Seattle 2025 (15.22-15.72 mi, -238 m; 41,954 m as run: the wider way round
  the park loop's south-east corner and, straight after it, the skipped
  loop — one departure, never rejoining the course in between). Each slides
  on to the course line at both ends; pieces within 150 m of each other are
  joined by his own fixes. A departure is real when
  other runners share it or the clock proves it; a small one (15-60 m off)
  only when the field split cleanly — runners with him nearer his path than
  the line, everyone else on the line. `load_course(date, event, runner=)` puts them in place, so the
  tables see his own course while the course file stays the race's. They are
  measured against the stored course, so `adopt` and `drop` measure the
  defined ones again; `courses/README.md` explains the store to a reader of
  the repo. **A departure is defined by Max, never by the detector** (Max,
  2026-12-09: "Departures should never be written automatically"): storing
  a course only prints what the detector reads on a race that has none, and
  a new one is written only by `course_lines departures DATE` once he has
  reviewed it. The detector does misfire — on the snapped Berlin line it
  read the mile-8.95 traffic circle, which the field split around, as +65 m.
- **A hook is taken out of a built line** (`_spurs`, Max 2026-12-09). Where
  part of the field took a wrong turn, the recordings' line runs a few
  metres down their street and comes back; no course does that, and it
  stands for one corner. A hook is the line all but reversing (100° within
  10 m each way) and turning back the other way (45° or more) within 40 m —
  a turnaround turns once. Found in two of sixteen lines, both rebuilt:
  Seattle 2024 at 0.24 mi (26.6 m; his wrong turn there is +323 m for it,
  was +301 m) and a 15 m zigzag in Seattle 2025 before the mile-12.2
  turnaround. Seattle 2024 miles moved 2.1 s at most, Seattle 2025 3.1 s.
- **Seattle 2023 and 2024 are two courses** (measured 2026-12-09): around
  mile 19 the 2024 field ran ~290 m less than the 2023 field between the same
  two points, around mile 22 ~335 m more — all twelve tracks agreeing. They
  stay stored per year.
- **Adding or changing a course** is a hand-run, reviewed job:
  `python -m src.coros.course_lines DATE` builds a line into the gitignored
  working area `data/courses/` (it downloads other runners' public race-day
  recordings from RideWithGPS, street data from OpenStreetMap and, for races
  named in `OFFICIAL_TRACKS`, the organiser's own track); once Max has
  approved it, `python -m src.coros.course_lines adopt DATE [YEARS]` stores
  it (`adopt EVENT [YEARS]` for a pooled line). A build alone changes nothing
  the pipeline sees.
- **Which races the build takes** (`_race_runners`): every race of 18 miles
  or more, and every half marathon and 10K off the track, from either
  runner's `races.csv` (Max's and each production profile's), with a watch
  activity that day. A race two runners ran is one race. Lines are filed by
  date, so two different races on one date stop the build with a message.
  For the shorter races the search also tries the bare words for the
  distance, and the minimum number of points a recording needs is in
  proportion to the distance. The race activity of the day is the one whose
  watch distance is nearest the race's (round a 10K the cool-down can be the
  longest activity).
- **Leaning on the mapped ways** (`LEAN_ON_ROADS`, named by Max: Soldier
  Field 10). The recordings are not treated as their own witness, so a mapped
  way up to `SNAP_OFF_M` from them can still be the course. It exists for
  the tunnel under McCormick Place (mile 0.42-0.51), where every recording
  bends 39 m off the road through it; nothing else on that course moves more
  than 5 m. Not roads-only: the course has parts with no mapped way (the
  stadium finish), which stay as recorded. `SNAP_OFF_M` itself is not the
  lever (raising it changes nothing while the witness limit applies).
- **A race's line is the middle of all its recordings, by a sweep**
  (`_sweep`; Max, 2026-12-09: "We are building authoritative course maps
  that are followed by both profiles. There is no reason why one profile or
  the other should get more weight when it comes to the map, or why one
  profile should be ignored" … "The build should not 'pick a watch', ever,
  for anything" … "The line should just be perpendicular to the average
  heading of all valid paths"). Every recording is one path: the public
  race-day recordings and each dashboard runner's watch alike. No recording
  is counted along, nothing is repeated, no clock is read; the same
  recordings in any order give the same line to the last digit.
  - It starts at the middle of where the paths start, steps 5 m in their
    average heading, draws a line across (perpendicular to that heading) and
    puts the next point at the middle of where the paths cross it. "Middle"
    is the median.
  - A path is counted only where it has fixes: not before its first, not
    after its last, not across a hole (consecutive fixes more than 60 m
    apart — a hole is never drawn across), and not where it crosses more
    than 60 m from the middle.
  - When the paths stop crossing the line ahead they have turned: the point
    goes at the middle of how far each got, and the sweep takes their new
    heading. A turnaround's tip is the middle of the recordings' tips.
  - **Start and finish are the middle of where the recordings start and
    stop** (those more than 150 m from it not counted), unless Max has
    defined a finish. Close to them some watches are not yet on or already
    off, so the line runs straight to the point across the circle that
    holds the nearby watches' first (last) fixes — Boston's six own
    watches sit in two groups 25 m apart across Boylston Street and stop
    over 18 m.
  - Two recordings at least; of two, the middle is half-way between them,
    and nothing is outvoted until there are three.
  - **Where the recordings form no consensus the street map decides** (Max,
    2026-12-09: "There was supposed to be an agreement cutoff, where if
    recordings don't form a consensus, it snaps to the streets" — of
    tunnels and underpasses, where a first version of the sweep failed). A
    consensus is a majority of the recordings running together, their
    scatter within 15 m, for 100 m on end (`SWEEP_RUN_M`): two failing
    watches that cross each other for 30 m under a roof are not one. Only
    on a consensus is the line held tightly by the street snap, a hairpin
    kept as the recordings drew it, or a snapped stretch handed back to
    them (the hand-back needs three recordings or more besides: two
    downtown watches agree with each other 20 m off the avenue — Run Mag
    Mile, miles 0.7-0.9).
  - **A stretch nobody recorded is a gap** (`gap_mi` in the index row), a
    straight run for the street map to fill: the shortest way along the
    mapped ways between its two ends, while that is no longer than 1.5
    times the straight run, else the straight run stays (`gap_kept_mi` —
    the tunnel into Soldier Field has no mapped way). There are two kinds.
    Where no watch has a fix, the line runs straight to the nearest next
    fix any of them has. Where the sweep cannot go on — the watches left
    are failing, and "turn" after "turn" comes of following them — the line
    goes back to the last consensus and on from where a majority next run
    together, going the same way (`_rejoin`). A drawn route (Seattle
    2023/24: the organiser's track) that replaces the stretch takes the
    gap's place.
  - Test cases for the two bullets above (2026-12-09): Soldier Field 2026
    under McCormick Place (mile 0.43-0.70: one recording has a 390 m hole,
    the two watches are 25-80 m apart) and into the stadium (mile
    6.14-6.21: all three have a hole of 108-142 m); Chicago 2025 under the
    decks on Columbus Drive (mile 0.29-0.51); Seattle 2023 and 2024 in the
    express lanes (mile 1.5-3.0, holes up to 670 m). Nashville 2021 — one
    recording and his watch, 150 m apart downtown — is refused by the guard
    below; its stored line stands.
  - **A line never has a turn none of its recordings has**
    (`_unrecorded_turns`; Max, of a Soldier Field finish with "a hairpin
    where no track has one, which should also never happen"): a hairpin of
    the built line where no recording turns 90° or more stops the build of
    that race, with the mile in its status.
  - Tested on Boston's six own tracks (2026-12-09): one pass in 2 s, within
    0.08 m (median) and 1.9 m (furthest) of a line iterated until it stood
    still. Tried first and dropped: counting along one recording (the line
    moved 2.5-12 m with which), counting along each recording's own
    distance (the "same" place 74-111 m apart), and repeating a count along
    the result until it stood still (rounds, half-steps, a start from every
    recording — "way more complex than it needs to be").
  - The pooled build (`pool`, Boston) is NOT this: it still takes the
    consensus of Max's own tracks, as approved.
- **A finish defined by Max** (`FINISH_AT`: Bolder Boulder, the north
  40-yard line of the stadium field, from the official map). For a course
  where the recordings do not mark the finish: in 2024 he stopped his watch
  late, in 2025 it lost position in the stadium, and the other runners stop
  theirs about 11 m past the line. Only the distance along the course
  counts, not the position across it; a line that stops short of the finish
  runs straight on to it. North Shore Classic (approved 2026-12-09): 12 m
  before where its three recordings stop. Maddy's watch ran through the mat
  at an even pace and was stopped 6 s later; at the official finish clock
  time it is 11.6 m before the old end. The line was rebuilt from the same
  recordings with that finish and stored again: same shape to 0.25 m, 12 m
  shorter on the ground, so each mile mark sits up to 12 m earlier along it
  (Max's miles moved 0.6 s at most).
- **Organiser tracks are out** (Max, 2026-12-09). Seattle 2023 and 2024 keep
  the one already built in (the organiser's plotaroute route, approved by
  Max); none is to be looked for or added for any other race.
- **A race with no line** (fewer than two recordings of any kind — a
  runner's watch is one) still appears, on the watch's distance scaled to the
  official one.
- **Temperature along a race** is display-only: hourly HRRR at the runner's
  position every 30 minutes of the clock, one file per race under
  `details/wx_track/` (inside the cached details folder). The tables step
  fetches it once for a new race and says so. A race outside HRRR (Berlin)
  shows the day's one temperature.
- **Race time** in the tooltip is the entered result (`time_sec`, `time_dec`
  from `races.csv`), not the watch's clock.

## Rules that shape the curves (all in `long_efforts.py`)

- **Distance** is pinned to the course line where there is one; stretches
  without a trustworthy fix are covered at one even grade-adjusted pace.
  A fix is trusted within 30 m of the line, or out to 75 m where its distance
  from the line holds steady (within 10 m over 10 s). 75 m, not the earlier
  60 m, since 2026-12-09: his watch sits a steady 42-68 m off the line during
  the Berlin 2023 walk at mile 21.8, and at 60 m a snapped Berlin line turns
  the whole walk into one even-pace stretch. On the stored lines the change
  moves no mile pace and no walk.
- **Pace-range rule** (`_implausible`, course-line races): a 60 s
  grade-adjusted pace more than 14% faster than the running on both sides is
  untrusted; slow only counts beside a fast stretch. Measured Dec 2026: at 20%
  it flags nothing; at 14% it acts in the first 4 miles of downtown starts.
- **Walk or stop** = slower than twice the race's own average pace
  (`WALK_FACTOR`); no hardcoded pace. Each running segment between walks is
  smoothed on its own (sigma 120 s), so a walk's edge behaves like a race's
  start or end.
- **Both drawn curves** (pace, flat-equivalent) use the same smoothing.
- **Splits** (`_effort_rows`): miles (`long_effort_splits.csv`) and 5 km
  (`long_effort_5k.csv`), cut from the start. The last row is the stretch
  left to the finish, shorter than a split — `len_mi` is its length,
  `pace_s` is per mile whatever the length. A remainder under 1% of a split
  (`SPLIT_MIN_FRAC`) is no row of its own: the one before it runs to the
  finish (a 10K line of 9,999 m has two 5K splits, not three).
- **The stretch left to the finish is never drawn as a pace** (Max,
  2026-12-09), in either split view: the pace lines end at the last whole
  split, as they did before Cumulative time (a half marathon's at mile 13
  and at 20K). The row stays in the tables for the cumulative line, which
  it takes to the official time. Why: on its own a half marathon's 0.11 mi
  read 4:15/mi (4:11 flat) for Tom King 2023, a race without a line whose
  recorded course Max checked on a map and found right. It lasts about
  30 s, where one second is 9-10 s/mi. The raw recordings of four of his
  nine half marathons read 4:00-4:32/mi over their last 10 s (distance
  counter; fixes and the watch's pace field agree, all one receiver), which
  Max rules out for himself (nothing faster than 4:30/mi in a race longer
  than a mile), and every recording closes on rows that jump 9-13 m in a
  second. Not checked against a second sensor (cadence is not in the
  cache). A 0.2 mi minimum length (the remainder joined to the mile before
  it) was built and retracted the same day.
- **The two clocks.** `elapsed_s` is the official clock at a split's end or
  a curve cell; `flat_elapsed_s` its flat-equivalent. Each view's flat clock
  is the running sum of what that view shows — the mile splits' own
  flat-equivalent times, the 5K splits' own, and for the curve each second
  over (1 + its grade cost) (`_flat_clock`). The grade engine is not linear
  in the window it is given, so the three totals differ: a median 3 s over
  Max's 33 races, 49 s at most (Boston 2021: 3:09:21 by miles, 3:09:10 by
  5K, 3:08:32 on the curve, for a 3:09:47 race).

## The page

- **Distance switch** (top right; the Annual tab's pill bar,
  `widgets.toggle_bar`, id `le-class`): Marathon / Half marathon / 10K, each
  its own plot (Max, Dec 2026) — its races only, axes fitted to them, its own
  legend, and colour shading read within it (a distance's latest race is its
  brightest; the recency strip shows that distance's dates). Temperature is
  one scale for all. A distance with no race has no button; a page with one
  distance has no switch. A race hidden in the legend stays hidden when the
  switch comes back to its distance. The page opens on the first distance
  that has a race.
- **Views.** Mile splits (default), 5K splits and Continuous (Max,
  2026-12-09; the controls box is 290 px wide to hold the three buttons —
  `CONTROLS_WIDTH`). Lines only, no markers in any: gridlines mark the
  miles and a dip shows a walk. A split is drawn at its END (mile 1 at 1, the
  first 5K at 5K); the stretch left to the finish is not drawn (`mwhole` /
  `kwhole` count each race's whole splits, and the pace axes fit those). The 5K view keeps
  the mile axis underneath and labels it every 5 km; its pace axis is
  min/5K (Max, 2026-12-09 — the one place a pace is not per mile; `k5mi` in
  the payload), so a 5K split sits at its own time. In Continuous a walk is a dotted L bridging the running either side
  (across at the slower end, then up to the other). "Normalize elevation"
  switches to flat-equivalent pace.
- **Cumulative time** (checkbox under Normalize elevation; Max, 2026-12-09).
  The y-axis becomes the time since the start (h:mm, zero at the bottom) in
  all three views, on one time axis and one x-range per distance, so the
  views can be compared. Every line starts at (0, 0) and ends at the race's
  distance and official time; the split views put a point at each split's
  end and at the finish (the only place the stretch left to the finish is
  drawn), the curve at each cell plus the finish. The curve is unbroken there:
  a walk is a steeper stretch, with no dotted bridge. With Normalize
  elevation it is the flat-equivalent clock ("The two clocks" above). At
  full scale the lines are close to straight; it is a view to zoom into.
- **Colour by** (Recovery's dropdown; label "Color by:"). Location (default):
  the city's Locations-tab colour, a city's latest race in that colour and its
  earlier ones darker. Recency: the Dashboard's gold and log-warp, with a much
  darker oldest end (`gradients.recency_shade` — a line is not text).
  Temperature: the usual ramp, applied along each line. Location shows no
  strip in the box.
- **Legend** is the shared `.rp-legend` HTML tree (`widgets.legend_*`), the
  Locations tab's format, not Plotly's. Location mode: races under their city;
  cities by race count, then by whose first race is older; a one-race city is
  a plain row with no city title. Other modes: by date. Event names are never
  cut off — the rail is sized for the longest (`RAIL_WIDTH`). Click a row or a
  city title to hide/show; double-click to show only that.
- **Hover.** The race whose drawn line is nearest within reach; once hovered
  it keeps the tooltip until the cursor leaves its reach, even where another
  line is closer. It is outlined in white by copying its drawn SVG (solid
  lines only) on top — never a Plotly restyle.
- **Tooltip.** Event; date · city-state; mile, pace, flat-equivalent,
  gain/loss (split views), temperature; "Walking" with its duration on a
  split that has some (split views), or Pace = "Walking" inside a walk
  (Continuous); "Elapsed" and "Elapsed (flat)", the two clocks at that
  point, in every view; then distance and race time. A 5K split is named by
  its ends ("15K–20K") and shows "Split time" and "Split time (flat)", the
  two values its min/5K axis draws, above the per-mile paces. The finish's Elapsed is
  the result as it was entered. With Cumulative time on, the start point
  and every view's finish point have a tooltip of their own ("At mile" and
  the two clocks; the stretch left to the finish has no pace anywhere). No
  provenance notes (GPS, course line, distance or grade adjustment,
  barometer).

## Settled — do not re-propose

- A flat line at the walk limit, or drawing the 60 s curve.
- Terrain-resolution detail on the pace curve, or a trailing-only grade
  adjustment (both tried; see the `long_efforts` docstring).
- Decoding certificates or printed maps for course shape; looking for
  organisers' tracks for more races (out, 2026-12-09).
- Closed lists of walks, races or exceptions.
- Markers on the lines; dotted bridges in the hover outline; ellipsis in the
  legend; a location strip in the controls box.

## Open

- Pooling with fewer than three own tracks is not settled (`POOL_MIN_OWN`):
  two do not outvote each other's errors.
