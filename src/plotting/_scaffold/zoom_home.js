// Double-click zoom reset: one owner for every plot's "home" range.
//
// Plotly's own double-click is switched off (render.py ships
// config.doubleClick = false). Its default, 'reset+autosize', restores the
// range each axis had at FIRST PAINT and, when the plot is already there,
// autoranges every axis instead. Both halves were wrong for these pages:
//
//   - autorange fits ALL the data, including what a plot deliberately keeps
//     off-screen (Long Runs' legend sentinels at 1900, the Race Distances
//     lines beyond their default window, every plot's hand-picked padding);
//   - the first-paint range is not the home range once anything has moved it
//     on purpose: axis_pad.js widens the x-range by half a marker after
//     first paint, and a view switch (Training, Recovery, Race Paces) puts
//     the y-axis in other units altogether.
//
// Plotly still fires plotly_doubleclick with its handler off, so this file
// listens for that and relayouts every zoomable cartesian axis to its home:
//
//   home = the range (or autorange) the axis shipped with,
//          unless something has since declared another one via rpHome.set.
//
// window.rpHome.set(patch) — call it with the SAME object you hand to
// Plotly.relayout whenever you move an axis on purpose. Only its
// '<axis>.range' / '<axis>.autorange' keys are read; the rest is ignored, so
// a whole relayout patch can be passed as it is. Anything that changes a
// range programmatically and does not call it leaves double-click returning
// to the old range (tests/tooltip/zoom_home.spec.ts walks every page).
//
// window.rpHome.reset() — what double-click runs; callable directly.
//
// Not involved: Misc. Trends (staticPlot — Plotly fires no double-click
// there; the page owns its own zoom) and the World Map (no cartesian axes,
// so reset() has nothing to do).
(function () {
  var AXIS_KEY = /^[xy]axis\d*$/;
  var SET_KEY = /^([xy]axis\d*)\.(range|autorange)$/;

  var base = null;       // axis -> home as shipped, captured once at load
  var declared = {};     // axis -> home declared later through set()

  function pdiv() { return document.querySelector('.plotly-graph-div'); }

  function capture(gd) {
    var fl = gd._fullLayout, out = {};
    Object.keys(fl).forEach(function (k) {
      if (!AXIS_KEY.test(k)) return;
      var a = fl[k];
      if (!a || !a.range) return;
      // autorange keeps its exact value (true / 'reversed' / 'min' / ...).
      out[k] = a.autorange ? { autorange: a.autorange }
                           : { range: a.range.slice() };
    });
    return out;
  }

  function set(patch) {
    if (!patch) return;
    Object.keys(patch).forEach(function (key) {
      var m = SET_KEY.exec(key);
      if (!m) return;
      var v = patch[key];
      if (m[2] === 'range') {
        if (v && v.length === 2) declared[m[1]] = { range: [v[0], v[1]] };
      } else if (v) {
        declared[m[1]] = { autorange: v };
      }
      // '<axis>.autorange': false says nothing about where home is.
    });
  }

  function reset() {
    var gd = pdiv();
    if (!gd || !gd._fullLayout || !window.Plotly) return;
    var fl = gd._fullLayout, patch = {};
    Object.keys(fl).forEach(function (k) {
      if (!AXIS_KEY.test(k) || !fl[k] || fl[k].fixedrange) return;
      var h = declared[k] || (base && base[k]);
      if (!h) return;
      if (h.range) patch[k + '.range'] = h.range.slice();
      else patch[k + '.autorange'] = h.autorange;
    });
    if (Object.keys(patch).length) Plotly.relayout(gd, patch);
  }

  window.rpHome = { set: set, reset: reset };

  function bind() {
    var gd = pdiv();
    // Wait for Plotly's first layout pass: the shipped ranges are read off
    // _fullLayout, which is also where autoranged axes get their flag.
    if (!gd || !gd._fullLayout || typeof gd.on !== 'function') {
      setTimeout(bind, 50);
      return;
    }
    if (!base) base = capture(gd);
    if (gd.removeListener) gd.removeListener('plotly_doubleclick', reset);
    gd.on('plotly_doubleclick', reset);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bind);
  } else {
    bind();
  }
  // The mobile layout engine's Plotly.newPlot clears gd.on bindings. The
  // shipped ranges are the same in both layouts (it only moves domains,
  // margins and heights), so `base` is kept.
  window.addEventListener('rp-layout-mode', bind);
})();
