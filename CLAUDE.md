# CLAUDE.md

Operational guidance for Claude Code working in this repo. For project-level context — how the analysis layers fit together, where the data comes from — see `docs/ARCHITECTURE.md`.

This is a personal running-data pipeline: parsers and transformations turning daily training logs into analysis-ready CSVs and HTML plots. Owner: Max.

**Feature detail belongs in `docs/`, not in this file.** This file is read at the start of every session regardless of the task; a reference doc is read when you are working on that feature. If you are about to add more than a few lines here about one plot, model or subsystem, put it in that feature's doc and leave a pointer. Read the relevant doc *before* touching its area:

| doc | read before touching |
|---|---|
| `cs-model-reference.md` | the Bayesian CS fit |
| `training-quality-reference.md` | TQ gates, tau decay, hill/fartlek corrections |
| `long-run-pause-uncertainty-reference.md` | long-run pauses |
| `recovery-runs-reference.md` | the recovery model, its colour-by dropdown, its tooltip |
| `route-normalization-reference.md` | the locations sheet, the elevation/grade engine |
| `qualitative-trends-reference.md` | Misc. Trends panels |
| `location-colour-reference.md` | location-group colours (Locations, World Map) |
| `watch-derived-cache-spec.md` | the watch-derived cache |
| `weather-source-reference.md` | watch-era temp/wind/humidity (HRRR run-window sidecars, Coros fallback) |
| `shoes-reference.md` | shoe roles, physical pairs, spike/warm-up mileage, the current-shoe dashboard row, the Shoes tab |
| `race-paces-reference.md` | the Race Paces tab: long-race pace tables, the tracked course lines in `courses/` (new lines need Max's approval), its legend/hover/tooltip |


> **People — pronouns (non-negotiable):** **Maddy uses they/them.** Maddy is Max's partner and the second dashboard runner (the `maddy` profile).
>
> Refer to Maddy as "Maddy", "Maddy's", or they/them/their. **Never she/her/hers or he/him/his.** One is a clean failure, including when discussing this rule itself.
>
> **This covers every line you emit, not only the reply:**
> - the reply to Max;
> - **thinking updates and progress notes**: the short one-line summaries shown while working. These are the easiest to miss: a reply can say "Maddy's" while its one-line paraphrase slips;
> - tool-call descriptions (the description on a shell command, an agent's short title);
> - briefs and messages to subagents, and anything relayed from their reports;
> - code comments, docstrings, docs, commit messages;
> - memory files and conversation summaries.
>
> The lapse happens when attention is on the substance: a dense technical sentence, or a quick restatement of something already written correctly. A paraphrase is new text and gets the same check as the original. State the rule in any subagent brief that mentions Maddy.
>
> A `UserPromptSubmit` hook (`.claude/hooks/maddy_pronoun_reminder.sh`) restates this at the start of any turn where Maddy is in play. It is a reminder, not a guard: nothing checks the output, so correctness is on the generation.

## Working agreements

**Zero tolerance for unsupported facts.** Before stating any date, number, count, or quote, verify it against current tool output or a current-context file. Memory of earlier-in-session content is not a valid source. Voice uncertainty explicitly ("I think X, let me check") rather than asserting. When the request is ambiguous (numbered lists, references like "do 1 and 3"), ask before guessing — the cost of being wrong is higher than the cost of one clarifying exchange.

**Absolute dates beat relative.** When estimating dates from input, prefer absolute ("2026-04-20", "late March 2026") over relative ("28 days ago"). Documents persist; relative dates rot.

**Plan first.** For any non-trivial change, lay out the plan and wait for confirmation before executing. Plan mode handles much of this, but the discipline applies even outside plan mode.

**Scratch files go in `scratch/` (non-negotiable, repeat offense).** Every throwaway artifact — one-off verification/experiment scripts, audit reports, findings docs, summaries, scratch HTML/CSVs/plots — goes in the gitignored `scratch/` folder. NEVER write them to the repo root or any tracked directory (`scripts/`, `src/`, `output/`). The moment you're about to create a file that isn't a deliberate, reusable part of the project, `mkdir -p scratch` and put it there; delete when done. Don't write reports "for visibility" into the tree — surface findings in the chat response. This has been flagged repeatedly (e.g. `audit_report.txt`/`audit_findings.html` committed from root) — treat it as a hard rule.

**Output discipline.** Batch expensive operations (Drive fetches especially) at the start of a turn. Synthesize in focused passes rather than fetch-then-chart-then-write-then-artifact in one go. If a task would require many sequential reads, propose splitting across turns.

**Rule-addition threshold.** Worth adding a hardcoded or event-normalization rule if it would save 10+ manual adjustment entries. Not worth it for ≤3. Don't propose low-volume rules; suggest manual adjustments for those cases.

**"Continue" protocol.** If a message is strictly the single word "Continue", it was auto-sent by a tool-use limit warning. Finish whatever was in progress and present any files; don't treat it as a fresh prompt.

## Data conventions

- **Sleep:** 1.5-hr cycles since 2018; raw hours in 2017.
- **Temperature:** Celsius.
- **Paces:** per-mile, always — both recovery and quality.
- **Race distances:** meters, always (21097 = HM, 42195 = marathon).
- **Asterisk on shoe name:** marks a distinct physical pair. From Oct 2026, consecutive pairs of a model alternate asterisk / no asterisk, even across years; earlier same-label re-buys are hardcoded (`LEGACY_PAIR_STARTS`, see `docs/shoes-reference.md`).
- **Workout jog segments (`Nj`):** N is **minutes**, not miles.
- **Quality distances (`Nt@`/`Ni@`/`Nr@`/`Nf@`):** N is **meters**.
- **Daily Miles column** is always the authoritative total — don't recompute from segments.
- **Race time precision:** `races.csv` carries `time_dec` — the decimal places of the time exactly as entered, trailing zeros included (parsed from log literals; the snapshot `additions` section reads `time_sec` as text to preserve it). Display entered times and same-distance conversions (course corrections) with `sec_to_mss_prec(t, time_dec)` — never more or fewer decimals. Cross-distance conversions (5K-equivalents) round to the nearest second. `time_decimals()` value-inference is only a fallback; it cannot recover trailing zeros.

## Workout string coding

Quality letters: `t`=tempo, `i`=intervals, `r`=repetitions, `f`=fartlek.

| Pattern | Format |
|---|---|
| Quality block | `xj, xn@t:tt, xj` (e.g. `20j, 10000i@4:56, 21j`) |
| Recovery pace | `n@t:tt[/x<st/sp>]` where n is rec / long / trail |
| Continuous hills | `xj, tthc-yx location[/xsp], xj` |
| Hill reps | `xj, t:tthr-yx location[/xsp], xj` |
| Race | `xj, xrec/t, x race@t:tt, xj` |

Suffixes: `j`=jog, `st`=strides, `sp`=sprints, `hc`=hill continuous, `hr`=hill reps.

## Workout classification rules

1. Unclassifiable entries: 0 miles → rest; positive mileage → recovery.
2. Quality shorthand without `@pace` is **not** a quality workout (e.g. bare `24f` = recovery).
3. Multi-race days: races after the first get `race_seq >= 2` and `fatigued = True`. That flag is provenance, NOT an exclusion — as of Aug 2026 Fitness/CS/frontier admit the day's **best 5K-equivalent** race via `cs_projection.admit_best_per_day` (applied after the hard filters), so a `race_seq >= 2` race can and does represent its day. Filter or caveat when analyzing raw `races.csv`.
4. Pre-2018 data is less consistent — don't preserve 2016 quirks beyond race-data needs.

## `daily.csv` is running-only

As of April 2026, zero-mile days are pruned and `is_rest` is dropped. Schema:

`date, year, month, day_of_year, dow, miles, minutes, pace_sec_per_mi, temp_c, sleep_cycles, weather, conditions, wind, time_of_day, shoes, location, weight_lbs, surface, partners, workout_raw, run_type, recovery_pace_sec_per_mi, quality_distance_m, quality_pace_sec_per_mi, quality_segment_type, num_races, schema_year_era, source_file` + join cols `display_name, city_state, elev_per_mile, altitude, terrain_type`.

Pre-2016 race additions also produce stub daily rows (`source_file=snapshot:additions`, mileage from `distance_m / 1609.344`) so cities Max only ever raced at — Maple Valley, Carnation 2008-2015 — surface on the world map.

Plot date floors are **data-derived per profile**, not hardcoded (see `src/shared/plot_window.py`): daily-centric plots start at the first non-race daily entry (`daily_floor()`), race/fitness plots ~1 month before the first race (`race_floor()`). For Max this lands daily plots at 2016 (his only pre-2016 rows are race stubs) and race plots at ~2008; for a watch profile starting 2020 the axes begin in 2020. The world map is the only consumer of pre-2016 data. Two **Max-specific carve-outs stay hardcoded** because they encode a hand-estimated early-career fitness curve, not data: the Fitness/`cs_timeline` 2013-06 cutoff, and the race plots' `handdrawn_start=2008-04-01` dotted CS curve (both harmlessly clip off-screen for later-starting profiles).

`races.csv` is the post-adjustment truth for race rows. `race_seq=1` rows back-propagate `city_state` and `surface` into the corresponding daily row.

## `build_dataset.py` pipeline order

```
load + combine
  → build_race_segments
  → append_additions
  → apply_race_rules
  → apply_adjustments
  → apply_autopop
  → surface refresh        (re-call surface_from_location after autopop)
  → join_location_metadata
  → apply_historical       (city_state always; location last-wins among historical entries, never over parser routes)
  → race city_state/surface back-prop into daily race rows
  → synthesize_daily_from_additions  (pre-2016 race-only daily stubs)
```

Additions land **before** the race rules, whose preserve list (`Road/Track/XC/Offroad/Downhill`) keeps an addition's explicit surface from being rewritten by the distance rules. Autopop runs **after** adjustments so event-normalization can match events that were set via the changes sheet. Adjustment- and addition-sourced surfaces are preserved during the surface refresh. The historical override fills `location` where it's blank OR where an earlier historical entry set it (last-wins among historical entries, so a narrow trip entry like `Nashville`/`Geneva` overrides the broad `2016-17 → education hill` catch-all within its window) — but never over a parser-set route, so freeze-time hill-loop synthesis (`powerline west`, `rollercoaster`, …) survives. Synthesize runs last so its rows pick up the same canonical city_state/surface as `races.csv`.

## Race surfaces

**Taxonomy (Max, Aug 2026):** `Track` = rubber track; `Road` = paved for the vast majority of the course; `Offroad` = unpaved for a significant portion (dark blue diamond); `XC` = unpaved for the vast majority; `Downhill` = aided descent (PR-excluded). There's a deliberate case-by-case component beyond these lines — Max assigns; don't sharpen the boundary algorithmically.

**Surface is the ONLY terrain source for races** (`recovery_model.SURFACE_TERRAIN`): Track/Road/Downhill ⇒ paved, Offroad ⇒ mixed, XC ⇒ trail — no location-lookup terrain for races. Training runs still bucket by locations-sheet `terrain_type`.

**Classification rules** (fill only where the surface is blank):

- 5K within the XC date window → XC.
- 5K otherwise → Road.
- Distance < 3218m → Track.

Offroad is never auto-assigned by distance — it comes from additions/changes sheets or the carnation rule.

## Location and event normalization

**Three hardcoded location substrings** (case-insensitive, on raw log location):

| substring | event | city_state | chains? |
|---|---|---|---|
| `carnation` | `Run for the Pies` | `Carnation, WA` | → `surface=Offroad` |
| `shoreline` | `Club Northwest All Comers` | `Shoreline, WA` | → `surface=Track` |
| `boston` | `Boston Marathon` | `Boston, MA` | — |

`city_state` always overwrites; event is set only when blank. A rule's surface chain overrides parser/rule surfaces but never a changes-sheet adjustment, and it doesn't reach rows that short-circuit autopop as `noop` (city-state location + event already set — e.g. pre-2016 Pies additions carry their own surface).

**Six event-normalization rules** (case-insensitive):

| match | type | target |
|---|---|---|
| `All-Comers` / `All Comers` | contains | `infer_location=shoreline` (chains) |
| `Run for the Pies` / `Pies and Pints` | contains | `infer_location=carnation` (chains) |
| `Winter Grand Prix` | contains | `city_state=Seattle, WA` (direct) |
| `\bRedmond\b(?!\s*@)` | regex | `city_state=Redmond, WA` (direct) |

The Redmond regex catches `Eastlake @ Redmond` and `Redmond Invite` but **not** `Redmond @ Eastlake` (Max's HS was Redmond — these were home meets, location handled differently).

Matchers: `event_contains`, `event_endswith`, `event_regex`. Targets: `infer_location` (re-runs the location chain) or `city_state` (sets directly).

## Snapshot bundle format

Single CSV with `# section: NAME key=val` markers between eight blocks: `current_log` (year=YYYY), `changes`, `additions`, `locations`, `hills`, `coordinates`, `historical`, `training`. Read with `snapshot.read_snapshot()`.

`historical` schema: `city_state, min_hist, max_hist, log_location` (last column optional). Two roles: (a) seed cities on the world map that have no daily rows (Sapporo, JP); (b) override `city_state` (always) and `location` (where blank, or where a prior historical entry set it — never over a parser-set route) on non-race daily rows whose dates fall in the range. Multiple rows per city express disjoint visit windows; entries are applied in row order with last-wins on overlapping ranges (for both `city_state` and `log_location`). This replaces the legacy date-range branch of `infer_2016_2017_location`.

`coordinates` schema: `city_state, latitude, longitude` — overrides applied on top of the Nominatim cache so geocoding fixes are reproducible from source.

`training` schema: `date, location, type, decomp` — hand-verified legacy workouts (2014-15), trusted at the watch tier. Decomp blocks are `[Nx]DIST@TIME` (bare distance = meters, `mi` = miles; `@M:SS`/`@SS` = time **per rep**, `@Nmin`/`@H:MM:SS` = total; optional `/REST r` reserved). Grammar lives in `src/parsers/legacy_training.py`; build_dataset writes `data/training_legacy.csv` — **never daily rows**, so zero mileage impact (2014-15 volume is the dashboard `UNLOGGED_MILES` constants). Quality days join `workout_decomposed.csv` via `parse_workouts`; long runs are injected inside `project_long_runs` only (never the route-beta fits). Legacy days pass both TQ gates, feed the corpus/frontier, and wear a lavender halo; Workouts/Training/Long Runs floor their x-axis at `training_floor()` while all other daily plots keep `daily_floor()`. XC correction fires natively (fall windows 2014-16 + the 5K-tempo rule via backfilled `quality_distance_m`/`terrain_type`). Hill types are stored, not yet plotted.

`build_dataset` resolution order: `--snapshot` flag → `data/drive_snapshot.csv` → Drive auto-fetch (last resort). Flags: `--refresh-snapshot`, `--no-fetch`.

The 2016 schema special-case: `split_2016_notes` peels trailing `[Event]` markers before doing the `w/` / `solo` split, then reattaches. Keep the peel-then-reattach pattern.

## Plot conventions

The plotting layer separates four concerns. **Never embed `<style>` or `<script>` blocks in Python f-strings** — every shape below has a home for its concern.

```
src/plotting/
  tokens.py            design tokens (colors, sizes) — single re-skin point
  layout.py axes.py markers.py formatters.py smoothing.py
                       Plotly helpers
  render.py            single rendering authority — render_plot()
  widgets.py           HTML primitives (sidebar, button_row, select,
                       gradient_strip, …)
  gradients.py         anchor gradients + the solar ramp — gradient_at(),
                       css_gradient(), solar_ramp_from_anchors()
  color_by.py          the 8 selectable marker encodings (Recovery / Long Runs)
  location_palette.py  location-group colours (Locations + World Map) —
                       derived, never hand-picked; see below
  brand_palette.py     shoe-brand colours (Shoes) — same derivation, pinnable
  _scaffold/           shared CSS/JS loaded by every plot
    base.css           dark-theme chrome + .rp-* design system
    cursor_tooltip.js  smart spikeline + smooth/snap tooltip (+ opt-in
                       __TT_HIT_TEST / __TT_ON_HIDE hooks)
    zoom_home.js       double-click zoom reset — window.rpHome (see below)
    overlay_anchor.js  positions overlays below the legend
    color_by.js        generic colour-by dropdown handler (opt-in)
    shell.css shell.js tab shell — loaded by build_shell.py

src/plots/
  <plot>.py            data prep + Plotly figure construction
  <plot>.js            plot-specific JS (event handlers, restyle logic)
  <plot>.css           plot-specific CSS (only when rules don't generalize)
```

**`render_plot()` is the only thing that writes a plot HTML.** Each plot calls it with the figure plus, optionally, `overlay_html` (structural HTML), `overlay_js_files` (sibling `.js` paths), `extra_head_css_files` (sibling `.css` paths), and `cursor_tooltip` (the smart spikeline scaffold).

**Python ↔ JS handoff:** plots pass values to their sibling JS via `widgets.js_globals({KEY: value})`, which serializes as `window.__PLOT_<KEY>`. The `.js` file reads those globals at startup. Don't interpolate values into JS source — keep `.js` files static.

**Shared CSS classes (`_scaffold/base.css`):** `.rp-sidebar`, `.rp-sidebar-title`, `.rp-sidebar-sub`, `.rp-sidebar-stats`, `.rp-sidebar-noteworthy`, `.rp-sidebar-divider`, `.rp-detail-row`, `.rp-toggle-bar`, `.rp-btn-row`, `.rp-btn`, `.rp-btn-pill`, `.rp-row`, `.rp-row-meta`, `.rp-select`, `.rp-gradient` (`-bar`, `-ticks`), `.rp-table` (`.num` for right-align), `.rp-legend` (the grouped HTML legend tree — `widgets.legend_*`; Locations, Race Paces). Active state is the `is-active` modifier. Use `widgets.*` helpers to compose these — don't hand-write the markup.

**When to use plot-specific `.css` vs. extending `_scaffold/base.css`:** generalize into `base.css` if two or more plots would share the rule; keep co-located when the rules are inherently plot-specific (geography's multi-section tooltip, long-runs' gradient strip).

**Plot-domain knobs:**
- `pr_marker(base_size)` — white-ringed diamonds for PR markers (line=1.5px, ring=base+1 tight hug).
- `PR_EXCLUDED_SURFACES = {'Downhill'}` — plotted but PR-ineligible.
- `GAP_BREAK_DAYS` — 90 for the TQ smoother; preserves the 2020–21 labrum gap.

**Colour has three owners, all documented elsewhere.** Categorical location
colours (Locations, World Map) → `docs/location-colour-reference.md`. The
selectable marker encodings (Recovery, Long Runs) → the colour-by section of
`docs/recovery-runs-reference.md`. Shoe-brand colours (Shoes) → the Shoes tab
section of `docs/shoes-reference.md`. Don't restate them here.

**Plotly numeric-array gotcha:** numeric arrays in figure JSON serialize as `{dtype, bdata, _inputArray}`. `_inputArray` is a `Float64Array`, so `Array.isArray(...)` returns false. Use length checks. PR recompute via the `plotly_restyle` listener; skip when `indices == [prIdx]`.

**Double-click zoom reset:** Plotly's own double-click is off (`render_plot` ships `doubleClick: false`) — it restores the first-paint range and, when already there, autoranges onto everything a plot keeps off-screen. `_scaffold/zoom_home.js` owns the reset: each axis returns to the range it shipped with, unless a later one was declared. **Any JS that relayouts an axis range on purpose (a view switch, a padding pass) must hand the same patch to `window.rpHome.set(patch)`**, or double-click will pull the axis back to the old range. Guarded per page by `tests/tooltip/zoom_home.spec.ts` — add new plots and new range-moving controls there. Misc. Trends (staticPlot) and the World Map keep their own handling.

**Plotly hover suppression:** plots with `cursor_tooltip` should set `hoverinfo='skip'` on every trace so Plotly's native hover label never renders. If a plot has `hoverlabel=` on any trace (e.g. recovery), pair it with `extra_head_css='.hovertext { display: none !important; }'`. The rule is **not** in `base.css` because `make_world_map.py` relies on Plotly's native `hovertemplate` hover.

**Tooltip width is content-driven and self-correcting.** `.tt-inner` wraps by default; `cursor_tooltip.js` `measure()` sizes the box to the *actual post-wrap* widest line, so plots never need a `tt-wrap`-style wrapper and the box always hugs its content (no clipped lines, no dead space right of the rows). Label/value pairs stay on one line via `.tt-row` (`white-space: nowrap`). The layout invariants — no clip, box hugs, within min/max — are guarded by `tests/tooltip/` (Playwright): run it after touching tooltip CSS/JS or any hover-builder, and add a fixture for any new tooltip shape.


## Hosting / auth model

The site at `running.maxrandalmusic.com` is **gated by default**. The Edge Function at `site/netlify/edge-functions/gate.ts` fires on every path (`/**`); only paths in its `EXEMPT_PATHS` set or `EXEMPT_PREFIXES` list bypass the gate. Plot HTMLs, the shell, and the admin page all live at the **root** of `site/dist/` — there is no `/plots/` namespace. Visitors hit `running.maxrandalmusic.com` and the gate either lets them through (if their session cookie is valid and their email is on the allowlist) or 302s them to `/login.html`.

**When adding a new file or route, the safe failure mode is "stays gated."** Adding a new HTML to `site/dist/`, a new plot script, or a new function endpoint requires no extra step to be auth-protected — that's the default. **To make something public, you must add it to the gate's exempt list.** Forgetting to gate something is what this design prevents; forgetting to exempt something just means a public page becomes login-walled until you fix it.

The exempt list (in `gate.ts`) currently covers: `/login.html`, `/plotly.min.js`, `/favicon.ico`, `/robots.txt`, plus the prefixes `/api/` and `/.netlify/` (each `/api/*` function does its own auth check; `auth-config` and `auth-exchange` are intentionally public, the rest verify a session or admin status server-side).
