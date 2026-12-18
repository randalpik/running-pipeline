"""make_recovery_plots.py - Recovery runs analyzed against CS pace.

One panel, two views, switched by the "5K fitness" checkbox in the sidebar's
Baseline group:
  - unchecked (default): absolute recovery pace + CS gold reference curve
  - checked: residual (pace - CS) + flat zero gold reference

Both views are anchored to the watch/route-corrected pace (``pace_for_fit``
in recovery_model — calibrated watch measurement where one exists, route-era
deflation for over-measured pre-watch routes, logged pace otherwise), the same
canonical source of truth the fit and the Long Runs plot use. Corrected pace is
the only pace shown; the originally-logged value lives in the raw logs. The
residual view therefore equals (absolute corrected pace − CS) point-for-point.

The sidebar's Normalize group applies the model's per-run factors. They adjust
BOTH views (subtracting β × x from each point's y-value). "Era trend" is
special and applies ONLY to the residual view — absolute pace always shows the
corrected pace minus only the cross-sectional factor adjustments. This lets
you ask "how did my absolute pace compare to CS over time, controlling for
these factors?" without the chart's baseline shifting underneath you. Era
trend therefore sits with 5K fitness in the Baseline group, as its last row,
and is hidden while 5K fitness is off (make_recovery_plots.css); it keeps its
checked state while hidden, so the setting comes back with the residual view.

Era trend is a centered ±182-day rolling mean of residual. Toggling it
on subtracts (era_trend − global_mean_residual) from each residual,
which centers the points around the global mean rather than collapsing
them toward zero. The gold zero line of the residual view remains the
CS reference.

Per-day factors are fit via OLS on the era-detrended residual:

  residual_detrended ~ β_temp · temp_heat_hinge
                     + β_marathon · fatigue_marathon
                     + β_race    · fatigue_race_short
                     + β_tod     · tod_is_pm
                     + (pinned) footing + altitude + grade-aware elevation

The temperature term is a one-sided heat hinge, max(0, air_temp − 6°C): cold
contributes zero, only heat above ~6°C slows recovery (see
recovery_model.temp_centered_feature; long runs reuse the same shape with a
free slope). It replaced a symmetric apparent-temp term whose sub-12°C arm
credited a phantom cold speedup. Humidity was tested as a separate regressor
and dropped (weak; the heat index never beat plain air temp). Wind was a
pinned per-mph cost until Oct 2026, when it was removed (not identified on the
HRRR wind; wrong-signed within cities). See the model module for the
pooled/pinned mechanics.

Sleep cycles and recovery distance were tested in earlier model versions
and produced near-zero coefficients with no useful explanatory power. They
are excluded.

Hill workouts (continuous + reps) and tempo/interval/rep/fartlek workouts
were also tested as fatigue features and showed near-zero or noise-level
βs. Only races and long runs leave detectable next-day pace effects.

Training-quality residual (the smoothed training-derived deviation from CS
that plot_training_quality.py produces) was tested as a feature and found
to be redundant with era trend — the two are highly collinear over their
shared range, since both are smoothed long-term tracks of fitness vs CS.
Era trend wins because it's data-driven from recovery itself.

Three classes of rows are pruned from BOTH the era-trend window contents
AND the OLS fit, but remain on the chart with hover notes. **A single row
can fall into multiple classes** — the three flags are independent.

  1. Bad conditions — conditions ∈ {snow, icy}, OR the workout string
     contains "snow" (catches "[2" snow]" annotations the conditions
     field missed). HAND-LOGGED inside/treadmill/indoor-track runs are
     kept (still valid pace data on a stable surface); WATCH-derived
     indoor runs are dropped from the corpus upstream, before this plot
     sees them — their distance is the watch's uncalibrated stride
     estimate (recovery_model.is_watch_indoor).
  2. Partner runs — any partners entry outside ADMITTED_PARTNERS
     (blank/solo/none/varsity). Varsity is admitted (June 2026): in the
     2016-17 era the varsity group's recovery pace WAS Max's own pace
     strategy. Individual named partners remain a different population.
  3. Outliers — |residual from leave-one-out 28-day local mean| > 45
     sec/mi, where the local mean is computed against the *clean*
     neighbor pool (rows that are neither bad-cond nor partner-run).
     Removes "clearly something happened" days (travel, illness,
     extreme post-marathon fatigue). Computed for every recovery row,
     so a partner-run or bad-cond day can also be flagged outlier if
     its pace is anomalous against the clean local mean.

The visibility section has three independent toggles ("Hide bad
conditions", "Hide partner runs", "Hide outliers"), each with its own count
and an All/None group. Because flags can overlap, the counts may sum
to more than the unique pruned total.

Hidden points have y=null on the trace (not just opacity=0) so hover
events don't fire on them.

Hover annotates each point with display_name and city_state read directly
from columns on daily.csv (populated by build_dataset.py from the locations
sheet of the adjustments doc). These are purely informational — they don't
feed the model. Daily rows whose location isn't in the locations sheet
fall back to the raw log_location string.

Workflow:
  python src/plots/make_recovery_plots.py

Defaults read CS fit outputs, daily.csv, and races.csv from data/ and write
the HTML into output/. Override with --in-dir, --daily, --races, --out-dir.

Dependencies: pandas, numpy, plotly.
"""
import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.shared.paths import DATA_DIR, OUTPUT_DIR
from src.shared.plot_window import clip_to_daily_floor, axis_pad_entry
from src.plotting import (render_plot, CursorTooltip,
                            apply_default_layout,
                            sec_to_mss, FG, route_label, marker_half_px,
                            CS_LINE, CS_LINE_WIDTH, TREND_LINE, TREND_WIDTH,
                            GRID, gaussian_rolling_trend,
                            yearly_x_axis_kwargs, nice_time_ticks,
                            nice_time_interval, time_ticks_at_interval, tt_kv,
                            long_run_lines, context_lines, location_line)
from src.plotting import widgets
from src.plotting import color_by as cb
from src.shared.paths import DEBUG_DIR
from src.shared.cs_projection import load_cs_outputs
from src.shared.recovery_model import (fit_recovery_model, TEMP_HEAT_ONSET_C,
                                       FATIGUE_TAU_DAYS, MIN_ROUTE_N,
                                       LONG_FATIGUE_REF_MI, ALTITUDE_THRESHOLD_KFT)

_PLOTS_DIR = Path(__file__).resolve().parent
_RECOVERY_JS = _PLOTS_DIR / 'make_recovery_plots.js'
_RECOVERY_CSS = _PLOTS_DIR / 'make_recovery_plots.css'


DEFAULT_IN_DIR = str(DATA_DIR)
DEFAULT_DAILY  = str(DATA_DIR / 'daily.csv')
DEFAULT_RACES  = str(DATA_DIR / 'races.csv')
DEFAULT_OUT    = str(OUTPUT_DIR)


# Model constants and the fit itself live in src/shared/recovery_model.py
# (shared with the Long Runs plot's normalization toggle). What stays here
# is presentation-only.

# Marker opacity. Shipped to make_recovery_plots.js via js_globals because the
# hide-filter restyles marker.opacity per point (0 to hide) and has to restore
# this exact value — two copies of the number would drift.
MARKER_OPACITY = 0.9

TREND_SMOOTH_SIGMA_DAYS = 28  # Gaussian σ; FWHM ≈ 66d, ~95% mass within ±56d


# ---------- helpers ----------

def signed_sec(s):
    """Plot-local signed-seconds formatter — emits ``+30`` / ``-30`` (no
    M:SS conversion). Differs from formatters.signed_sec, which emits
    ``+0:30`` / ``-0:30``. Recovery's residual ticks and hover already
    carry the ``sec/mi`` label so a count is clearer than a duration."""
    if s is None or pd.isna(s):
        return ''
    s = int(round(float(s)))
    return f'{"+" if s >= 0 else "−"}{abs(s)}'


# ---------- main ----------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tag', default='')
    ap.add_argument('--in-dir', default=DEFAULT_IN_DIR)
    ap.add_argument('--daily', default=DEFAULT_DAILY)
    ap.add_argument('--races', default=DEFAULT_RACES)
    ap.add_argument('--out-dir', default=DEFAULT_OUT)
    ap.add_argument('--diagnostics', action='store_true',
                    help='Also write route_betas.csv (per-route pace '
                         'coefficients) into output/debug/. Off by default '
                         '— the file is informational and not consumed by '
                         'anything downstream.')
    args = ap.parse_args()

    print(f'Loading daily.csv from {args.daily}...')
    daily = pd.read_csv(args.daily, parse_dates=['date'])
    daily = daily.sort_values('date').reset_index(drop=True)
    # Drop the pre-2016 race-addition stubs the world map uses; recovery
    # plots stay anchored to the 2016+ logging era.
    daily = clip_to_daily_floor(daily).reset_index(drop=True)

    print(f'Loading races.csv from {args.races}...')
    races = pd.read_csv(args.races, parse_dates=['date'])

    print(f'Loading CS outputs (tag={args.tag}) from {args.in_dir}...')
    cs_summary, beta_long, d_thresh, xc = load_cs_outputs(args.in_dir, args.tag)
    cs_summary['cs_pace_sec'] = cs_summary['cs_pace_med'] * 60.0

    res = fit_recovery_model(daily, races, cs_summary)
    if res is None:
        raise SystemExit('Not enough recovery data to fit the model; '
                         'no recovery plot written.')
    rec = res.rec
    betas, intercept = res.betas, res.intercept
    r2_detrended, r2_raw = res.r2_detrended, res.r2_raw
    qualifying_routes = res.qualifying_routes
    route_col_map, route_counts = res.route_col_map, res.route_counts
    global_mean_residual = res.global_mean_residual
    _epoch = pd.Timestamp('1970-01-01')

    # Colour-by: the eight selectable marker encodings (plotting/color_by.py).
    # Distance on load — the Sept 2026 re-test put its recovery beta at ~0, but
    # the qualitative structure is still worth seeing. rec already carries
    # dsq_* from the fit; attach_hover_columns adds weekly volume + altitude.
    rec = cb.attach_hover_columns(rec, DATA_DIR, daily=daily, races=races)
    colorby = cb.build_color_by(rec, DATA_DIR, daily=daily, races=races)

    # ---------- build figure ----------
    # Daily CS reference series across the full recovery range, hold-last
    # extrapolated past the summary's end (np.interp) so the CS line and the JS
    # per-day grid cover recent runs even if the fit ended before the last run.
    cs_grid = pd.date_range(rec['date'].min(), rec['date'].max(), freq='D')
    cs_for_plot = pd.DataFrame({
        'date': cs_grid,
        'cs_pace_sec': np.interp((cs_grid - _epoch).days.to_numpy(),
                                 (cs_summary['date'] - _epoch).dt.days.to_numpy(),
                                 cs_summary['cs_pace_sec'].values),
    })

    def build_hover(row):
        # Per-run HTML for the smart-spikeline scaffold's snap mode and the
        # smooth-mode "Nearest run" section. The cursor scaffold renders the
        # date and the CS-pace/Trend-pace/CS-residual/Trend-residual rows
        # itself, so this content focuses on what's run-specific.
        #
        # Header + context come from the shared builders in plotting/hover.py
        # so this tab and Long Runs stay in sync on both content and order:
        # location, then distance @ pace, then the context rows in the same
        # canonical order as the colour-by dropdown. The provenance/exclusion
        # italics below are recovery-only and stay at the bottom.
        #
        # Watch/route corrected pace is the displayed source of truth and the
        # only pace shown; corr_pace_sec_per_mi is the value the FIT used and
        # what the marker is plotted at (pace_for_fit). The originally-logged
        # pace is recoverable from the raw logs and is intentionally not shown
        # (show_logged=False). A [watch-measured] / [corrected route] tag flags
        # the source when the correction meaningfully differs (>= 1 s/mi); the
        # distance bracket pins many under-logged days to corr_pace ~ logged,
        # where no tag is warranted. A corrected day on a strides route carries
        # pace only (corr_miles NaN — distance polluted by both the route
        # over-estimate and the strides).
        logged_pace = row['recovery_pace_sec_per_mi']
        corr_p = row.get('corr_pace_sec_per_mi')
        has_corr = pd.notna(corr_p)
        meaningful = has_corr and abs(float(corr_p) - logged_pace) >= 1.0

        tag = ''
        if meaningful:
            if row.get('rec_watch'):
                tag = ' <span style="color:#888">[watch-measured]</span>'
            elif row.get('rec_rule'):
                tag = ' <span style="color:#888">[corrected route]</span>'

        strides_only = bool(has_corr and pd.isna(row.get('corr_miles'))
                            and row.get('has_strides'))

        parts = [location_line(row)]
        parts += long_run_lines(row, show_logged=False, show_elevation=False,
                                source_tag=tag, strides_pace_only=strides_only)
        # Elevation is gated on the modelled pace contribution rather than on
        # grade_cost_s_per_mi (which recovery rows don't carry) — the same gate
        # this tab has always used, now applied inside the shared builder.
        parts += context_lines(row, elev_gate_value=row.get('contrib_elevation'))

        if row.get('is_bad_cond'):
            if row.get('workout_snow_only'):
                parts.append(f"<i>Snow noted in workout (excluded from fit)</i>")
            else:
                parts.append(f"<i>Conditions: {row['conditions_clean']} "
                             f"(excluded from fit)</i>")
        elif (pd.notna(row.get('conditions_clean'))
              and str(row['conditions_clean']) not in ('nan', '')):
            parts.append(tt_kv('Conditions', row['conditions_clean']))
        if row.get('is_partner_run'):
            parts.append(f"<i>Partners: {row['partners']} "
                         f"(excluded from fit)</i>")
        elif pd.notna(row.get('partners')) and str(row['partners']) != 'nan':
            parts.append(tt_kv('With', row['partners']))
        if row.get('is_outlier_loo'):
            parts.append(f"<i>Outlier (excluded from fit)</i>")
        return '<br>'.join(p for p in parts if p)

    rec['_hover'] = rec.apply(build_hover, axis=1)

    # One panel, two views (see the module docstring). Every trace is drawn in
    # the DEFAULT view — absolute pace, "5K fitness" unchecked — so the
    # first paint needs no JS. make_recovery_plots.js finds the traces by
    # meta.role and swaps their y when the checkbox flips.
    fig = go.Figure()

    # Gold reference: the 5K-fitness curve in absolute view, a flat zero on the
    # same x grid in residual view (JS swaps y between meta.cs_y and zeros).
    # First paint draws the SAME rounded values meta carries, so the curve is
    # identical before and after a round trip through the residual view.
    cs_y = [round(float(v), 2) for v in cs_for_plot['cs_pace_sec']]
    fig.add_trace(go.Scatter(
        x=cs_for_plot['date'], y=cs_y,
        mode='lines', line=dict(color=CS_LINE, width=CS_LINE_WIDTH),
        name='5K fitness', hoverinfo='skip', showlegend=True,
        meta={'role': 'reference', 'cs_y': cs_y},
    ))

    # Pre-compute the initial (no-normalization-applied, no-hides-applied)
    # trends so the line renders on first paint and the tooltip payload has
    # both. The JS rollingTrend reruns with the same algorithm whenever the
    # user toggles a factor or filter.
    rec_dates_ms = np.array([d.value // 10**6 for d in rec['date']],
                            dtype=np.int64)
    init_pace_x, init_pace_y = gaussian_rolling_trend(
        rec_dates_ms, rec['pace_for_fit'].values,
        sigma_days=TREND_SMOOTH_SIGMA_DAYS)
    init_resid_x, init_resid_y = gaussian_rolling_trend(
        rec_dates_ms, rec['residual_raw'].values,
        sigma_days=TREND_SMOOTH_SIGMA_DAYS)
    init_pace_dates = pd.to_datetime(init_pace_x, unit='ms')

    fig.add_trace(go.Scatter(
        x=init_pace_dates, y=init_pace_y, mode='lines',
        line=dict(color=TREND_LINE, width=TREND_WIDTH),
        name='Trend', hoverinfo='skip', showlegend=True,
        meta={'role': 'trend'},
    ))

    # Customdata channels — channels 0-6 ORDER MUST MATCH FACTOR_ORDER in JS:
    # 0=temp, 1=elevation, 2=terrain, 3=altitude, 4=recent_effort, 5=tod,
    # 6=era. Channel 7 (terrain_descent, the last) is NOT a FACTOR_ORDER entry
    # and has no checkbox: it's the mixed/trail descent-braking refund, an
    # elevation×terrain interaction the JS applies only when BOTH the Elevation
    # and Terrain toggles are on. (Wind was channel 7 until it was removed from
    # the model, Oct 2026.)
    contrib_arr = np.stack([
        rec['contrib_temp'].to_numpy(),
        rec['contrib_elevation'].to_numpy(),
        rec['contrib_terrain'].to_numpy(),
        rec['contrib_altitude'].to_numpy(),
        rec['contrib_quality'].to_numpy(),
        rec['contrib_tod'].to_numpy(),
        rec['contrib_era'].to_numpy(),
        rec['contrib_terrain_descent'].to_numpy(),
    ], axis=1).tolist()

    # Snap HTML lives on the trace's text field. (The per-trace hover html
    # lookup falls back to text when customdata is a structured array, which
    # is the case here — customdata holds the factor-contribution vector used
    # by update().) meta carries BOTH views' un-normalized y so the JS can
    # re-derive either one from scratch on every toggle.
    fig.add_trace(go.Scatter(
        x=rec['date'],
        y=rec['pace_for_fit'],
        mode='markers',
        marker=dict(
            size=4.5,
            # Per-point CSS colours driven by the colour-by dropdown. No
            # coloraxis: one of the eight encodings (time of day) has a
            # gradient whose anchors move per day, which no 1-D colorscale can
            # express. See plotting/color_by.py.
            color=cb.default_colors(colorby),
            opacity=MARKER_OPACITY,
            line=dict(width=0),
        ),
        customdata=contrib_arr,
        text=rec['_hover'].tolist(),
        hoverinfo='skip',
        name='Recovery',
        showlegend=False,
        meta={'role': 'points',
              'snap_eligible': True,
              'color_by': True,
              'raw_pace': rec['pace_for_fit'].tolist(),
              'raw_resid': rec['residual_raw'].tolist(),
              'date_ms': [int(d.value // 10**6) for d in rec['date']],
              'is_bad_cond': rec['is_bad_cond'].astype(bool).tolist(),
              'is_partner_run': rec['is_partner_run'].astype(bool).tolist(),
              'is_outlier': rec['is_outlier_loo'].astype(bool).tolist()},
    ))

    # ---------- axes ----------
    # Tight data range; the half-marker pixel gutter (so edge dots aren't
    # clipped) is added at render time by axis_pad.js and re-applied on resize.
    x_lo, x_hi = rec['date'].min(), rec['date'].max()
    _rec_half_px = marker_half_px(4.5, symbol='circle')
    axis_pad_rec = [axis_pad_entry(x_lo, x_hi, _rec_half_px, axis='xaxis')]

    # Absolute-pace axis: nice ticks over the central 99.8% of recovery paces,
    # clamped to a sane [3:00, 12:00] window. target=7 → the former 30s spacing
    # over Max's span, adapting the interval to any profile's range. The fast
    # bound also takes in the 5K-fitness line's peak (faster than any recovery
    # run) so that reference curve never clips off the top of the plot.
    _llo = max(180.0, min(float(rec['pace_for_fit'].quantile(0.001)),
                          float(cs_for_plot['cs_pace_sec'].min())))
    _lhi = min(720.0, float(rec['pace_for_fit'].quantile(0.999)))
    abs_ticks, _ = nice_time_ticks(_llo, _lhi, target=7)

    # Residual axis (signed): same density via the shared interval picker.
    res_lo = float(rec['residual_raw'].quantile(0.005))
    res_hi = float(rec['residual_raw'].quantile(0.995))
    _riv = nice_time_interval(res_lo, res_hi, target=7)
    resid_ticks, _ = time_ticks_at_interval(res_lo, res_hi, _riv)
    resid_ticks = [int(round(t)) for t in resid_ticks]

    # One y-axis config per view, same shape as the Training tab's
    # AXIS_RAW / AXIS_NORM. The figure is laid out with axis_abs (the default
    # view); the JS relayouts to the other on a "5K fitness" flip. Both
    # ranges are reversed (faster = up).
    axis_abs = {
        'range': [abs_ticks[-1], abs_ticks[0]],
        'tickvals': list(abs_ticks),
        'ticktext': [sec_to_mss(t) for t in abs_ticks],
        'title': 'Recovery pace (per mile)',
    }
    axis_resid = {
        'range': [resid_ticks[-1], resid_ticks[0]],
        'tickvals': resid_ticks,
        'ticktext': [signed_sec(t) if t != 0 else '0' for t in resid_ticks],
        'title': 'Residual (sec/mi above 5K fitness)',
    }

    fig.update_xaxes(**yearly_x_axis_kwargs(x_lo, x_hi))
    # zeroline off in both views: the gold line IS the zero of the residual
    # view, and 0 is never in range in the absolute one.
    fig.update_yaxes(tickvals=axis_abs['tickvals'],
                     ticktext=axis_abs['ticktext'],
                     range=axis_abs['range'],
                     title_text=axis_abs['title'],
                     gridcolor=GRID,
                     zeroline=False)

    apply_default_layout(
        fig,
        font=dict(color=FG, size=12),
        margin=dict(l=70, r=300, t=20, b=28),
        hoverlabel=dict(bgcolor='#222', bordercolor='#555',
                        font=dict(color=FG, size=12)),
        hovermode='closest',
        showlegend=True,
        legend=dict(
            x=1.005, xanchor='left',
            # Bottom of the right margin. The #norm-filter sidebar overlays the
            # margin from the top down, so the legend stays low to clear it;
            # the vertical temperature colorbar that used to occupy the middle
            # of this margin is gone (the colour key now lives in the sidebar).
            y=0.10, yanchor='top',
            bgcolor='rgba(26,26,26,0)',
            bordercolor='rgba(0,0,0,0)',
            font=dict(color=FG, size=11),
            itemsizing='constant',
        ),
    )
    # ---------- spikeline tooltip payload ----------
    # Per-day arrays the JS uses for the trend section, plus a sorted list
    # of sessions for nearest-run lookup. Both smooth and snap modes read
    # from the same payload — the only difference is the snap path uses
    # the snapped point's day directly (so trend rows reflect that exact
    # day) and skips the date header + "Nearest run" caption.
    #
    # These are the FIRST-PAINT values. Every normalization toggle and
    # visibility filter recomputes the points and both trends in JS, which
    # writes the new values back here (make_recovery_plots.js syncTooltip) —
    # so anything added to this payload that the sidebar can change must be
    # re-synced there too, or the tooltip will quietly go stale.
    js_epoch = pd.Timestamp('1970-01-01')
    plot_start = x_lo.normalize()
    plot_end   = x_hi.normalize()
    grid_dates = pd.date_range(plot_start, plot_end, freq='D')
    grid_day_idx = ((grid_dates - js_epoch).days).astype(int)

    def _interp_to_grid(xs_ms, ys):
        if len(xs_ms) == 0:
            return [None] * len(grid_day_idx)
        xs_day = xs_ms.astype(np.float64) / 86_400_000.0
        out = np.interp(grid_day_idx.astype(float), xs_day, ys,
                        left=np.nan, right=np.nan)
        return [None if np.isnan(v) else round(float(v), 2) for v in out]

    cs_pace_per_day    = _interp_to_grid(
        np.array([d.value // 10**6 for d in cs_for_plot['date']], dtype=np.int64),
        cs_for_plot['cs_pace_sec'].values)
    trend_pace_per_day = _interp_to_grid(init_pace_x,  init_pace_y)
    trend_resid_per_day = _interp_to_grid(init_resid_x, init_resid_y)

    sessions = []
    for _, r in rec.iterrows():
        sessions.append({
            'day':   int((r['date'] - js_epoch).days),
            'resid': float(r['residual_raw']) if pd.notna(r['residual_raw']) else None,
            'html':  r['_hover'],
        })
    sessions.sort(key=lambda s: s['day'])

    payload = {
        'first_day':   int(grid_day_idx[0]),
        'cs_pace':     cs_pace_per_day,
        'trend_pace':  trend_pace_per_day,
        'trend_resid': trend_resid_per_day,
        'sessions':    sessions,
        'nearest_window_days': 60,
    }
    smooth_build_js = r"""
function buildTooltip(day, isSnap, pointHtml) {
  var P = window.__TT_DATA;
  var idx = day - P.first_day;
  if (idx < 0 || idx >= P.cs_pace.length) return '';

  var DOW = ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
  function paceMSS(s) {
    if (s == null) return '—';
    var x = Math.round(s);
    var mn = Math.floor(x / 60), sc = x % 60;
    return mn + ':' + (sc < 10 ? '0' : '') + sc;
  }
  function signedSec(s) {
    if (s == null) return '—';
    var x = Math.round(s);
    if (x === 0) return '0';
    return (x > 0 ? '+' : '−') + Math.abs(x);
  }
  function dateLabel(d) {
    var dt = new Date(d * 86400000);
    var y = dt.getUTCFullYear();
    var m = String(dt.getUTCMonth() + 1).padStart(2, '0');
    var dd = String(dt.getUTCDate()).padStart(2, '0');
    return y + '-' + m + '-' + dd + ' (' + DOW[dt.getUTCDay()] + ')';
  }

  var html = '';
  // Date header in both modes — in snap mode it identifies the snapped
  // point's day, in smooth mode it identifies the cursor's date.
  html += '<div class="tt-date">' + dateLabel(day) + '</div>';

  // Section 1: fitness + pace trend. Shown in both views — in the residual
  // view it is the only place the absolute numbers stay readable.
  html += '<div class="tt-section">';
  html += '<div class="tt-row"><span>5K fitness</span><b>' + paceMSS(P.cs_pace[idx]) + '/mi</b></div>';
  html += '<div class="tt-row"><span>Trend pace</span><b>' + paceMSS(P.trend_pace[idx]) + '/mi</b></div>';
  html += '</div>';

  // Section 2: residual + run details. In smooth mode, "Nearest run [+/-d]"
  // header points at a run within ±nearest_window_days; in snap mode the
  // section is unlabeled and references the snapped point directly.
  var run = null;
  var s = P.sessions;
  if (isSnap) {
    // Find session at the snapped day (recovery has at most one per day).
    var lo = 0, hi = s.length - 1;
    while (lo < hi) {
      var mid = (lo + hi) >> 1;
      if (s[mid].day < day) lo = mid + 1; else hi = mid;
    }
    if (s[lo] && s[lo].day === day) run = s[lo];
  } else if (s.length) {
    var lo = 0, hi = s.length - 1;
    while (lo < hi) {
      var mid = (lo + hi) >> 1;
      if (s[mid].day < day) lo = mid + 1; else hi = mid;
    }
    var cands = [s[lo]];
    if (lo > 0) cands.push(s[lo - 1]);
    var best = null, bestAbs = 9999;
    for (var k = 0; k < cands.length; k++) {
      var ad = Math.abs(cands[k].day - day);
      if (ad < bestAbs) { bestAbs = ad; best = cands[k]; }
    }
    if (best && bestAbs <= P.nearest_window_days) run = best;
  }
  if (run) {
    var residIdx = run.day - P.first_day;
    var trResid = (residIdx >= 0 && residIdx < P.trend_resid.length)
                  ? P.trend_resid[residIdx] : null;
    html += '<div class="tt-section">';
    if (!isSnap) {
      var dd2 = run.day - day;
      var lbl = dd2 === 0 ? 'same day'
              : (dd2 > 0 ? '+' + dd2 + ' day' + (dd2 === 1 ? '' : 's')
                         :  dd2 + ' day' + (dd2 === -1 ? '' : 's'));
      html += '<div class="tt-section-title">Nearest run [' + lbl + ']</div>';
    }
    // Both rows are distances FROM THIS RUN: to the fitness line (which is
    // y=0 in the residual view, so the run's own residual IS that distance)
    // and to the trend line at the run's date. Reporting the trend line's own
    // value instead would just restate Trend pace − 5K fitness, two rows up.
    var toTrend = (run.resid != null && trResid != null)
                  ? run.resid - trResid : null;
    html += '<div class="tt-row"><span>Fitness residual</span><b>' + signedSec(run.resid) + ' sec/mi</b></div>';
    html += '<div class="tt-row"><span>Trend residual</span><b>' + signedSec(toTrend) + ' sec/mi</b></div>';
    html += (isSnap && pointHtml ? pointHtml : run.html);
    html += '</div>';
  }
  return html;
}
"""

    first_day = int(grid_day_idx[0])
    last_day  = int(grid_day_idx[-1])

    out_path = os.path.join(args.out_dir, 'recovery_pace.html')
    render_plot(
        fig, out_path,
        title_slug='recovery_pace',
        page_title='Recovery',
        title='Recovery runs vs. race fitness',
        subtitle='Absolute pace and relative fitness signal, '
                 'controlling for combinations of factors',
        cursor_tooltip=CursorTooltip(
            payload=payload,
            build_js=smooth_build_js,
            first_day=first_day,
            last_day=last_day,
        ),
        overlay_html=(
            widgets.js_globals({'TREND_SIGMA_DAYS': TREND_SMOOTH_SIGMA_DAYS,
                                'MARKER_OPACITY': MARKER_OPACITY,
                                'COLOR_BY': colorby,
                                'AXIS_ABS': axis_abs,
                                'AXIS_RESID': axis_resid})
            + '\n'
            + build_normalization_ui(
                betas, intercept, r2_detrended, r2_raw, res.n_fit,
                int(rec['is_bad_cond'].sum()),
                int(rec['is_partner_run'].sum()),
                int(rec['is_outlier_loo'].sum()),
                int(rec['is_pruned'].sum()),
                qualifying_routes, route_col_map, route_counts,
                global_mean_residual,
                available_norm=_available_norm_factors(rec, qualifying_routes),
                colorby_ui=cb.color_by_ui(colorby))
        ),
        overlay_js_files=[cb.SCAFFOLD_JS, _RECOVERY_JS],
        axis_pad=axis_pad_rec,
        # No mobile_layout: a single panel fits a phone viewport as it is, so
        # there is nothing to reshape and the page does not scroll.
        extra_head_css=(
            # Suppress Plotly's built-in hover label — recovery has
            # hoverlabel-configured traces that would otherwise double
            # up with the smart spikeline tooltip. NOT global in
            # base.css since world_map relies on native hover.
            '.hovertext { display: none !important; }'
        ),
        # The #norm-filter rules (legend clearance, mobile slot, the hidden
        # Era trend row) live in the sibling stylesheet.
        extra_head_css_files=[_RECOVERY_CSS],
    )
    print(f'\nWrote {out_path}')

    # Export route betas for downstream consumption (e.g. long-run TQ
    # corrections). The route betas are recovery-only, so they're effort-
    # uncontaminated and represent the pace cost of each route at easy
    # effort. The elev/terrain model parameters from the cross-route
    # exploration are NOT exported here since they're a separate analysis.
    # Currently no downstream code reads this file, so it's gated behind
    # --diagnostics and routed to output/debug/.
    if args.diagnostics:
        suffix = f'_{args.tag}' if args.tag else ''
        DEBUG_DIR.mkdir(parents=True, exist_ok=True)
        betas_csv = DEBUG_DIR / f'route_betas{suffix}.csv'
        betas_df = pd.DataFrame([
            {'route': r, 'n': int(route_counts[r]), 'beta_sec_per_mi': betas[route_col_map[r]]}
            for r in qualifying_routes
        ]).sort_values('beta_sec_per_mi')
        betas_df.to_csv(betas_csv, index=False)
        print(f'Wrote {betas_csv} ({len(betas_df)} routes)')


def _available_norm_factors(rec, qualifying_routes):
    """Which normalization factors actually have data to subtract.

    A factor is available when its per-row contribution column carries a finite
    non-zero value somewhere — i.e. toggling it would actually move points. This
    is what drives the data-aware UI: a watch profile with no partners, one
    location, etc. simply doesn't show checkboxes that would do nothing.
    """
    def has_signal(col):
        if col not in rec.columns:
            return False
        v = rec[col].to_numpy(dtype=float)
        v = v[np.isfinite(v)]
        return bool(len(v) and np.any(np.abs(v) > 1e-9))
    return {
        'era':           has_signal('contrib_era'),
        'temp':          has_signal('contrib_temp'),
        'elevation':     has_signal('contrib_elevation'),
        'terrain':       has_signal('contrib_terrain'),
        'altitude':      has_signal('contrib_altitude'),
        'recent_effort': has_signal('contrib_quality'),
        'time_of_day':   has_signal('contrib_tod'),
    }


def build_normalization_ui(betas, intercept, r2_detrended, r2_raw, n_fit,
                            n_bad_cond, n_partner_runs, n_outliers, n_pruned_unique,
                            qualifying_routes, route_col_map,
                            route_counts, global_mean_residual,
                            available_norm=None, colorby_ui=''):
    """Right-sidebar UI: Normalize, Baseline and Hide groups.

    Two kinds of subtraction, kept in separate groups (Max, 2026-12-17):

    * **Normalize** — the per-run factors, intrinsic properties of an
      individual run (weather, route, recent effort, time of day). Its
      All/None buttons act on these rows only (``data-mode="norm"``).
    * **Baseline** — what pace is measured against (``data-mode="baseline"``,
      no All/None). "5K fitness" is the view switch: unchecked (default) plots
      absolute pace, checked plots the residual from 5K fitness. It has no
      customdata channel; the JS reads it by its ``data-factor="fitness"``
      key. "Era trend" applies ONLY to the residual view, so
      make_recovery_plots.css hides its row while 5K fitness is unchecked;
      being the group's last row, it comes and goes without moving anything
      above it. The row keeps its checked state while hidden.

    (Row order is free: the JS maps keys to customdata channels by name
    through FACTOR_ORDER, not by position in these lists.)

    The Hide group has three independent toggles (Hide bad conditions, Hide
    partner runs, Hide outliers) each with its own count and a shared
    All/None. Hidden points have y set to null on the trace so hover events
    don't fire on them; the rolling-mean trend line ignores hidden points.
    """

    # Only show factors/filters that have data — a checkbox that can't change
    # anything (no partners logged, a single location, no bad-condition days)
    # is omitted rather than shown dead.
    av = available_norm or {}
    factors_norm = [(k, label) for (k, label) in (
        ('temp',          'Temperature'),
        ('elevation',     'Elevation (net)'),
        ('terrain',       'Terrain'),
        ('altitude',      'Altitude'),
        ('recent_effort', 'Recent effort'),
        ('time_of_day',   'Time of day'),
    ) if av.get(k, True)]
    norm_rows = widgets.checkbox_rows(
        factors_norm, data_attr='factor', checked=False
    ).replace('data-factor=', 'data-mode="norm" data-factor=')

    # Baseline: the view switch is always there; era only when it has data.
    baseline_items = [('fitness', '5K fitness')]
    if av.get('era', True):
        baseline_items.append(('era', 'Era trend'))   # last: hidden in absolute view
    baseline_rows = widgets.checkbox_rows(
        baseline_items, data_attr='factor', checked=False
    ).replace('data-factor=', 'data-mode="baseline" data-factor=')

    filter_items = [(k, label, f'({c})') for (k, label, c) in (
        ('hide_bad_cond', 'Hide bad conditions', n_bad_cond),
        ('hide_partner',  'Hide partner runs',   n_partner_runs),
        ('hide_outlier',  'Hide outliers',       n_outliers),
    ) if c > 0]
    filter_rows = widgets.checkbox_rows(
        filter_items, data_attr='factor', checked=False
    ).replace('data-factor=', 'data-mode="filter" data-factor=')

    # Coefficient details, only for factors that are actually shown, in the
    # same order as the checkboxes (per-run factors, then the baseline rows).
    detail_rows = []
    if av.get('temp', True):
        detail_rows.append(widgets.detail_row(
            'Temperature',
            f': β = {betas["temp_centered"]:+.2f} s/mi per °C above '
            f'{int(TEMP_HEAT_ONSET_C)}'))
    if av.get('elevation', True):
        from src.shared.elevation_cost import engine_params
        ep = engine_params()

        def _rate(base, slope):
            sign = '+' if slope >= 0 else '−'
            return (f'{base * 100:.4f} {sign} {abs(slope) * 100:.4f} '
                    f'per 1% grade')

        def _slope(v):
            return f'{"+" if v >= 0 else "−"}{abs(v) * 100:.4f} per 1% grade'

        # One inline block, like every other coefficient row here — base
        # value with the grade slope in parentheses, same shape both sides.
        detail_rows.append(widgets.detail_row(
            'Elevation',
            f': β = {ep["c0"] * 100:.4f}% of pace per ft/mi gained '
            f'({_slope(ep["c1"])}), {ep["b0"] * 100:.4f}% per ft/mi lost '
            f'({_slope(ep["b1"])})'))
    if av.get('terrain', True):
        detail_rows.append(widgets.detail_row(
            'Terrain',
            f': β = {betas.get("trail_frac", 0):+.1f} s/mi on unpaved '
            f'terrain'))
    if av.get('altitude', True):
        detail_rows.append(widgets.detail_row(
            'Altitude',
            f': β = {betas.get("alt_kft", 0):+.2f} s/mi per 1000 ft above '
            f'{ALTITUDE_THRESHOLD_KFT:.0f}k'))
    if av.get('recent_effort', True):
        # Day-after sizes (each term is anchored at day 1), fading by 1/e per τ.
        detail_rows.append(widgets.detail_row(
            'Recent effort',
            f': s/mi the next day, fading over τ: marathon '
            f'{betas.get("fat_marathon", 0):+.1f} (τ={FATIGUE_TAU_DAYS["marathon"]:.0f}d), '
            f'short race {betas.get("fat_race_short", 0):+.1f} '
            f'(τ={FATIGUE_TAU_DAYS["race_short"]:.0f}d), long run '
            f'{betas.get("fat_long", 0):+.1f} × (mi/{LONG_FATIGUE_REF_MI:.0f})³ '
            f'(τ={FATIGUE_TAU_DAYS["long"]:.0f}d)'))
    if av.get('time_of_day', True):
        detail_rows.append(widgets.detail_row(
            'Time of day',
            f': β = {betas["tod_is_pm"]:+.2f} s/mi for afternoon/late '
            '(vs early/morning)'))
    detail_rows.append(widgets.detail_row(
        '5K fitness',
        ': subtracts 5K fitness pace, leaving each run\'s residual'))
    if av.get('era', True):
        detail_rows.append(widgets.detail_row(
            'Era trend',
            ': flattens year-over-year changes; applies with 5K fitness on'))

    details_body = (
        ''.join(detail_rows)
        + widgets.noteworthy(
            'Sleep cycles, run distance, shoes, weather, humidity and wind were '
            'tested and excluded as non-factors.')
    )

    parts = []
    if factors_norm:
        parts += [
            widgets.title('Normalize'),
            widgets.subtitle("Subtract each factor's modeled contribution."),
            widgets.button_row([('nf-norm-all', 'All'), ('nf-norm-none', 'None')]),
            norm_rows,
            widgets.divider(),
        ]
    # Baseline is unconditional: the view switch always exists.
    parts += [widgets.title('Baseline'), baseline_rows]
    if filter_items:
        parts.append(widgets.divider())
        parts += [
            widgets.title('Hide from chart'),
            widgets.button_row([('nf-hide-all', 'All'), ('nf-hide-none', 'None')]),
            filter_rows,
        ]
    # Colour-by strip + dropdown lead the panel: it keys what you're looking
    # at, so it reads before the things that change what's plotted.
    head = (colorby_ui + widgets.divider()) if colorby_ui else ''
    body = (
        head
        + ''.join(parts)
        + '\n<details><summary>Coefficient details</summary>\n'
        + details_body
        + '\n</details>\n'
        + widgets.stats_footer([
            f'n={n_fit:,} in fit; {n_pruned_unique} excluded (classes overlap)',
            f'R² = {r2_detrended:.3f} (factors only on detrended)',
            f'R² = {r2_raw:.3f} (era + factors on raw)',
            f'Trend: gaussian kernel, σ={TREND_SMOOTH_SIGMA_DAYS}d',
        ])
    )

    return widgets.sidebar(
        'norm-filter',
        body=body,
        anchor='',
        # 284, not the historical 240: the vertical temperature colorbar used
        # to occupy ~45px of right margin immediately left of this box, and
        # the colour key now lives inside the box instead. margin.r is
        # unchanged, so the reclaimed width goes straight to the panel — which
        # is where it was tightest.
        width_px=284,
        top_px=48,
        right_px=12,
    )


if __name__ == '__main__':
    main()
