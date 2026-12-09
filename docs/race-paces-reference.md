# Race Paces tab — reference

Pace along each long race, all races superimposed on one mile axis, to see how
and when pace fades. Tab "Race Paces", slug `race_paces`, after Race Distances.
The general name is deliberate (Max, Dec 2026): the plan is to extend it to
half marathons and shorter road races wherever a course can be found, which is
also what will give a profile without marathons (maddy) the tab. Today it
holds races of 18+ miles only.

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
                                      -> data/long_effort_{splits,curve,walks}.csv
run_plots.sh: plot_long_efforts       -> output/race_paces.html
```

- **Which races.** A `races.csv` race of 18+ miles whose watch activity has no
  button pause, on a day with elevation data. A race with a course line is
  admitted even when the watch's own GPS gate fails.
- **Course lines come from the repository, never from a pipeline run** (Max,
  Dec 2026: "we obviously must use the lines we've built ourselves, since
  we've done custom work to some of them and I must approve any new lines").
  `courses/index.csv` defines a course by **race name** and, where it is not
  the same every year, the **years** it holds for (`years` blank = every year,
  `2023`, or `2023-2024`). Boston is one course for all years (a pooled line,
  below); every other race is stored per year for now. Stored lines are
  pruned to the points needed to stay within 0.25 m of the built line (about
  2,000 points instead of 21,000; 580 KB for the nine courses).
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
- **Organiser tracks are out** (Max, 2026-12-09). Seattle 2023 and 2024 keep
  the one already built in (the organiser's plotaroute route, approved by
  Max); none is to be looked for or added for any other race.
- **A race with no line** (fewer than two public recordings: the 2024 time
  trial, Boulderthon) still appears, on the watch's distance scaled to the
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

## The page

- **Views.** Mile splits (default) and Continuous. Lines only, no markers in
  either: gridlines mark the miles and a dip shows a walk. In Continuous a
  walk is a dotted L bridging the running either side (across at the slower
  end, then up to the other). "Normalize elevation" switches to
  flat-equivalent pace.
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
  gain/loss (mile view), temperature; "Walking" with its duration on a mile
  that has some (mile view), or Pace = "Walking" inside a walk (Continuous);
  then distance and race time. No provenance notes (GPS, course line,
  distance or grade adjustment, barometer).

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

- **Shorter races / other profiles.** `MIN_MILES`, the course search and the
  tables step (Max's pipeline only) all assume marathons today.
- Pooling with fewer than three own tracks is not settled (`POOL_MIN_OWN`):
  two do not outvote each other's errors.
