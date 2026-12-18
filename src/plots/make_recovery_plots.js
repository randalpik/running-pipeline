// Normalization sidebar for the recovery plot.
//
// One panel, two views. The sidebar's Baseline group holds the view switch,
// "5K fitness" (data-factor="fitness"): unchecked plots absolute pace against
// the 5K-fitness curve, checked plots the residual against a flat zero. Its
// other row is Era trend. The Normalize group above it toggles the six
// per-run factors (temp, elevation, terrain, altitude, recent_effort,
// time_of_day), and the Hide group 3 visibility filters (bad conditions,
// partner runs, outliers).
//
// On each change, update() walks every recovery point's customdata, subtracts
// the selected factor contributions from BOTH the pace and the residual, and
// restyles the marker trace with whichever the view shows. Both trends are
// recomputed via a Gaussian rolling smoother that mirrors the Python-side
// trend exactly (σ provided via window.__PLOT_TREND_SIGMA_DAYS): one is
// drawn, both feed the cursor tooltip's payload (see syncTooltip).
//
// Era trend only exists in the residual view. Its row is hidden by
// make_recovery_plots.css while 5K fitness is unchecked, and here it
// counts as off in that view whatever its (retained) checked state.
//
// Hidden points get y=null + opacity=0 so hover hit-testing skips them
// AND the rolling-mean trend ignores them.
(function () {
  // ORDER MUST MATCH customdata channel order in Python (channels 0-6)
  var FACTOR_ORDER = ['temp', 'elevation', 'terrain', 'altitude',
                      'recent_effort', 'time_of_day', 'era'];
  var ERA_INDEX = FACTOR_ORDER.indexOf('era');
  // Channel after the factors: mixed/trail descent-braking refund — an
  // elevation×terrain interaction with no checkbox of its own. Applied only
  // when BOTH the Elevation and Terrain toggles are on (it exists only because
  // a route both descends and is rough, so normalizing it requires removing
  // both). Derived, so adding/removing a factor can't misalign it.
  var TERRAIN_DESCENT_INDEX = FACTOR_ORDER.length;

  var TREND_SIGMA_MS = window.__PLOT_TREND_SIGMA_DAYS * 86400000;
  var TREND_TRUNC_MS = 4 * TREND_SIGMA_MS;  // truncate kernel at 4σ
  var TREND_STEP_MS = 1 * 86400000;          // daily step
  var TREND_TWO_SIGSQ = 2 * TREND_SIGMA_MS * TREND_SIGMA_MS;
  // Restored on every un-hidden point by update(); comes from Python
  // (MARKER_OPACITY) so the two can't drift.
  var BASE_OPACITY = window.__PLOT_MARKER_OPACITY;

  function getPlot() { return document.querySelector('.plotly-graph-div'); }

  function findTraces(plot) {
    var idx = { points: -1, trend: -1, reference: -1 };
    plot.data.forEach(function (t, i) {
      if (!t.meta) return;
      if (t.meta.role === 'points') idx.points = i;
      else if (t.meta.role === 'trend') idx.trend = i;
      else if (t.meta.role === 'reference') idx.reference = i;
    });
    return idx;
  }

  // The view the chart is currently DRAWN in (false = absolute pace, which is
  // what Python paints). update() compares it with the checkbox to decide
  // whether the reference line and the y axis need swapping too.
  var shownResidual = false;

  // Swap the gold reference line and the y axis to the given view. The axis
  // configs come from Python (AXIS_ABS / AXIS_RESID): the two views are in
  // different units, so the y range always resets to the view's home range.
  // The x range is not touched, so an x zoom survives the switch.
  function applyView(plot, idx, residual) {
    if (idx.reference >= 0) {
      var csY = plot.data[idx.reference].meta.cs_y;
      var refY = csY;
      if (residual) {
        refY = new Array(csY.length);
        for (var i = 0; i < csY.length; i++) refY[i] = 0;
      }
      Plotly.restyle(plot, { y: [refY] }, [idx.reference]);
    }
    var ax = residual ? window.__PLOT_AXIS_RESID : window.__PLOT_AXIS_ABS;
    var done = Plotly.relayout(plot, {
      'yaxis.range': ax.range.slice(),
      'yaxis.tickvals': ax.tickvals,
      'yaxis.ticktext': ax.ticktext,
      'yaxis.title.text': ax.title,
    });
    // Plotly's double-click zoom reset restores the range it saved at first
    // paint (_rangeInitial0/1), and relayout does not re-save it — so without
    // this a double-click in the residual view would restore the pace range
    // onto a sec/mi axis. There is no public setter and plotly_doubleclick
    // cannot cancel the reset (checked against plotly.js v3.5.0); guarded by
    // tests/tooltip/recovery_view.spec.ts.
    function saveHome() {
      var ya = plot._fullLayout && plot._fullLayout.yaxis;
      if (!ya) return;
      ya._rangeInitial0 = ax.range[0];
      ya._rangeInitial1 = ax.range[1];
    }
    if (done && done.then) done.then(saveHome); else saveHome();
    shownResidual = residual;
  }

  function rollingTrend(dateMs, ys, mask) {
    // Gaussian-kernel smoother, σ = TREND_SIGMA_MS, truncated at ±4σ.
    // mask: optional boolean array. True = include this point in the trend.
    if (dateMs.length === 0) return { x: [], y: [] };
    var t0 = dateMs[0], t1 = dateMs[dateMs.length - 1];
    var trendX = [], trendY = [];
    var lo = 0, hi = 0;
    for (var t = t0; t <= t1; t += TREND_STEP_MS) {
      var lo_target = t - TREND_TRUNC_MS, hi_target = t + TREND_TRUNC_MS;
      while (lo < dateMs.length && dateMs[lo] < lo_target) lo++;
      while (hi < dateMs.length && dateMs[hi] <= hi_target) hi++;
      var sumWY = 0, sumW = 0, count = 0;
      for (var k = lo; k < hi; k++) {
        if (mask && !mask[k]) continue;
        if (ys[k] == null || isNaN(ys[k])) continue;
        var dt = dateMs[k] - t;
        var w = Math.exp(-(dt * dt) / TREND_TWO_SIGSQ);
        sumWY += ys[k] * w;
        sumW += w;
        count++;
      }
      if (count >= 5) {
        trendX.push(new Date(t));
        trendY.push(sumWY / sumW);
      }
    }
    return { x: trendX, y: trendY };
  }

  function update() {
    var plot = getPlot();
    if (!plot || !plot.data || !window.Plotly) { setTimeout(update, 100); return; }
    var idx = findTraces(plot);
    if (idx.points < 0) return;

    // Keyed by data-factor: the normalization factors, the three hide_*
    // filters, and 'fitness' (the view switch).
    var checked = {};
    document.querySelectorAll('#norm-filter input[data-factor]').forEach(function (cb) {
      checked[cb.dataset.factor] = cb.checked;
    });
    var residual = !!checked['fitness'];

    var points = plot.data[idx.points];
    var rawPace = points.meta.raw_pace;
    var rawResid = points.meta.raw_resid;
    var dateMs = points.meta.date_ms;
    var isBadCond = points.meta.is_bad_cond;
    var isPartner = points.meta.is_partner_run;
    var isOutlier = points.meta.is_outlier;
    var custom = points.customdata;

    var hideBadCond = !!checked['hide_bad_cond'];
    var hidePartner = !!checked['hide_partner'];
    var hideOutlier = !!checked['hide_outlier'];

    var n = rawPace.length;
    var newPace = new Array(n);
    var newResid = new Array(n);
    var newOpacity = new Array(n);
    var visibleMask = new Array(n);
    for (var i = 0; i < n; i++) {
      var hidden = (hideBadCond && isBadCond[i]) ||
                   (hidePartner && isPartner[i]) ||
                   (hideOutlier && isOutlier[i]);
      if (hidden) {
        // null y suppresses both rendering AND hover hit-testing
        newPace[i] = null;
        newResid[i] = null;
        newOpacity[i] = 0;
        visibleMask[i] = false;
        continue;
      }
      var adjPace = 0, adjResid = 0;
      var c = custom[i];
      for (var j = 0; j < FACTOR_ORDER.length; j++) {
        if (!checked[FACTOR_ORDER[j]]) continue;
        if (j === ERA_INDEX) {
          // Residual-only, and only in the residual view: in the absolute
          // view the row is hidden and must do nothing, the tooltip's
          // residual rows included.
          if (residual) adjResid += c[j];
        } else {
          adjPace += c[j];
          adjResid += c[j];
        }
      }
      // Descent-braking refund: gated on Elevation AND Terrain both on.
      if (checked['elevation'] && checked['terrain']) {
        adjPace += c[TERRAIN_DESCENT_INDEX];
        adjResid += c[TERRAIN_DESCENT_INDEX];
      }
      newPace[i] = rawPace[i] - adjPace;
      newResid[i] = rawResid[i] - adjResid;
      newOpacity[i] = BASE_OPACITY;
      visibleMask[i] = true;
    }

    Plotly.restyle(plot,
                   { y: [residual ? newResid : newPace],
                     'marker.opacity': [newOpacity] },
                   [idx.points]);

    // Both trends every time: one is drawn, both feed the tooltip (its
    // "Trend pace" and residual rows read the same in either view).
    var tp = rollingTrend(dateMs, newPace, visibleMask);
    var tr = rollingTrend(dateMs, newResid, visibleMask);
    if (idx.trend >= 0) {
      var shown = residual ? tr : tp;
      Plotly.restyle(plot, { x: [shown.x], y: [shown.y] }, [idx.trend]);
    }
    syncTooltip(tp, tr, newResid, dateMs);

    if (residual !== shownResidual) applyView(plot, idx, residual);
  }

  // The cursor tooltip reads its rows from window.__TT_DATA, which Python bakes
  // once at first paint. Everything above moves the points and both trends,
  // so the payload has to move with them — otherwise the tooltip keeps reporting
  // the un-normalized, all-points numbers against a normalized chart (measured
  // drift with every factor on: median 7.5, max 66 sec/mi on the trend rows and
  // mean 11.2, max 68 on the per-run residual).
  //
  // Trend arrays are placed by DATE, not by position: rollingTrend emits only
  // the days whose window held >= 5 visible points, so a filter that thins a
  // stretch leaves real holes, and those days should read '—' in the tooltip
  // exactly as the line breaks on the chart.
  function syncTooltip(tp, tr, newResid, dateMs) {
    var P = window.__TT_DATA;
    if (!P) return;
    function toGrid(t, len) {
      var out = new Array(len);
      for (var i = 0; i < len; i++) out[i] = null;
      for (var k = 0; k < t.x.length; k++) {
        var g = Math.round(t.x[k].getTime() / 86400000) - P.first_day;
        if (g >= 0 && g < len) out[g] = t.y[k];
      }
      return out;
    }
    P.trend_pace = toGrid(tp, P.trend_pace.length);
    P.trend_resid = toGrid(tr, P.trend_resid.length);
    // Sessions are matched to trace points by day (recovery has at most one
    // run per day) rather than by index, so the two orderings can't silently
    // drift apart. A hidden point carries a null residual, which the tooltip
    // renders as '—'.
    var byDay = {};
    for (var i = 0; i < dateMs.length; i++) {
      byDay[Math.round(dateMs[i] / 86400000)] = i;
    }
    for (var j = 0; j < P.sessions.length; j++) {
      var pi = byDay[P.sessions[j].day];
      if (pi === undefined) continue;
      var v = newResid[pi];
      P.sessions[j].resid = (v == null || isNaN(v)) ? null : v;
    }
  }

  function setGroup(mode, on) {
    var sel = '#norm-filter input[data-mode="' + mode + '"]';
    document.querySelectorAll(sel).forEach(function (cb) { cb.checked = on; });
    update();
  }

  // Initial paint shows the no-normalization-applied absolute-pace scatter
  // and trend exactly as Python wrote them — no JS recompute needed. update()
  // only fires from now on when the user toggles a checkbox or button.
  // setGroup('norm', …) reaches the six per-run factors only. The Baseline
  // rows are data-mode="baseline" and have no All/None: they choose what
  // pace is measured against, so All/None never change the view.

  document.querySelectorAll('#norm-filter input[data-factor]').forEach(function (cb) {
    cb.addEventListener('change', update);
  });
  // null-safe: a data-aware profile may omit the norm or filter section
  // entirely, so the corresponding All/None buttons won't exist.
  function bindClick(id, fn) {
    var el = document.getElementById(id);
    if (el) el.addEventListener('click', fn);
  }
  bindClick('nf-norm-all', function () { setGroup('norm', true); });
  bindClick('nf-norm-none', function () { setGroup('norm', false); });
  bindClick('nf-hide-all', function () { setGroup('filter', true); });
  bindClick('nf-hide-none', function () { setGroup('filter', false); });

  // Tooltip rendering is handled by the smart spikeline scaffold (see
  // src/plotting/_scaffold/cursor_tooltip.js); this overlay only owns the
  // normalization sidebar and the plotly_restyle recompute loop.
})();
