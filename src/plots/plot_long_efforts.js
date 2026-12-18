// Race Paces: distance switch (marathon / half marathon / 10K), view switch
// (mile splits / 5K splits / continuous curve), elevation normalization,
// cumulative time, colour-by, nearest-line hover.
//
// window.__PLOT_LE = {
//   events: [{ title, date, cls, city, time, stated_mi, time_s, flat_s,
//              colors: {recency, location}, temp, mtemp[], ktemp[], ctemp[],
//              mile[], mlen[], raw[], flat[], gain[], loss[], walk[],
//              mel[], mfel[], mwhole, kwhole,
//              kx[], klen[], kraw[], kflat[], kgain[], kloss[], kwalk[],
//              kel[], kfel[],
//              cx[], craw[], cflat[], cwalk[], cel[], cfel[] }],
//   classes: { <cls>: { label,
//                       axis:   { mile, k5, curve },  // pace axis per view:
//                                                     // {range, tickvals, ticktext}
//                                                     // (min/mi; k5: min/5K)
//                       cum:    the time axis of Cumulative time, likewise,
//                       xrange: { mile: [lo, hi], k5: [lo, hi], curve: [lo, hi] },
//                       k5ticks: { vals[], text[] },  // 5K, 10K, ... (in mi)
//                       ticks:  [[0, text], [1, text]] } },  // recency strip
//   klass:  the distance the page opens on,
//   k5mi:   miles in 5 km (the 5K view draws its paces per 5K),
//   style:  { width, lift, halo },   // px: line; hovered line's extra width
//                                    // and white outline either side
//   color:  { default, temp: { t0, step, colors[], nodata } }
// }
// DISTANCE (#le-class, the shared top-right pill bar as on the Annual tab;
// absent when there is one distance): each distance is its own plot. Every
// race's traces are in the figure throughout; a race of another distance
// simply draws nothing (empty x/y), so its shown/hidden state survives the
// switch. The current distance decides the axes, which legend part shows
// ([data-leclass]), the races the hover and "show only" consider, and the
// recency strip's end dates.
// Each race has two fixed traces, meta.idx mapping both to events[idx]: its
// line (meta.role 'effort') and, for the curve view, its walks (role 'walks',
// dotted). Lines only — no markers in any view. Paces are SECONDS per mile
// (measured / flat-equivalent); the traces plot minutes. Mile view: mile[]
// (each split's END, mi — the last one may be what was left to the finish,
// mlen[] its length; mwhole counts the whole ones, the only ones drawn as a
// pace) against raw[]/flat[], walk[] the seconds of each split spent
// walking. 5K view: the same arrays under k (kx[] ...), cut every 5 km. Curve
// view: cx[] (position, mi) against craw[]/cflat[] (smoothed running pace),
// cwalk[] a 0-1 flag: 1 where Max was slower than twice the race's average
// pace, a walk or stop. The line is broken there and the walks trace bridges
// it with a dotted L: across the gap at the slower of the two running ends, then up to
// the other. A walk cell (cwalk) carries that level as its pace, so the hover
// finds the bridge where it is drawn. stated_mi is the race's distance, time
// its result as entered (already formatted).
//
// CUMULATIVE TIME (input[data-lecum]): the y-axis is the time since the start
// (minutes on the axis, labelled h:mm) and every view draws it against the
// same x: mel[]/kel[]/cel[] are the clock (s) at each split's end / each
// curve cell, mfel[]/kfel[]/cfel[] its flat-equivalent (Normalize elevation).
// Each line starts at (0, 0) and ends at the finish: the last split's end,
// and for the curve — whose cells stop short of it — a point added at the
// race's distance and time_s (flat_s when normalized). The curve is drawn
// unbroken there: a walk is a steeper stretch, not a gap.
//
// COLOUR (the select[data-colorby] dropdown; the shared color_by.js keeps the
// strip above it in step). 'recency' and 'location' are one colour per race
// (colors{}). 'temp' colours ALONG each line: mtemp[]/ctemp[] are °C per mile
// / per curve cell (null arrays for a race with no series, which takes its
// day value temp throughout), and color.temp maps a temperature to its ramp
// colour in steps of color.temp.step. A Plotly line has one colour, so in
// that mode each race is drawn as PIECES — extra traces (role 'piece'), one
// per run of points in the same step — rebuilt on every update.
//
// LEGEND: #le-legend, the shared .rp-legend tree (as on the Locations tab),
// not Plotly's. Its rows carry data-trace-idx (the race's line) and come in
// two arrangements, [data-lelegend="location"] (races under their city) and
// [data-lelegend="date"]; the colour mode picks which shows. A row shows or
// hides its race, a city's title all of its races; a double-click shows only
// that row's or title's races (again: everything). Rows are painted FROM the
// figure — box colour, struck through when hidden — so they cannot disagree
// with it.
//
// Hover is a hit-test against the payload, not the traces, so it always
// agrees with whichever view is on screen: the race whose drawn LINE (not its
// nearest point — mile points are far apart) passes closest within reach
// wins. Once a race is hovered it KEEPS the tooltip while the cursor stays
// within reach of its line, even where another race runs closer (mouse only;
// a tap picks afresh). The hovered race is outlined in white: copies of its
// drawn SVG (solid lines only, not the dotted walk bridges) are put on top of
// the other races, a white one with a wider stroke under one in its own
// colours. No Plotly redraw is involved, so moving between lines costs a few
// node copies; the copies are remade after each redraw (zoom, toggles).
(function () {
  var S = window.__PLOT_LE;
  if (!S) return;
  // Reach: how far from a race's drawn line the cursor may be (px).
  var REACH_PX = 14, TOUCH_REACH_PX = 32;
  var SVG_NS = 'http://www.w3.org/2000/svg';
  var OUTLINE = '#ffffff';
  var normCb = document.querySelector('#le-controls input[data-lenorm]');
  var cumCb = document.querySelector('#le-controls input[data-lecum]');
  var colorSel = document.querySelector('#le-controls select[data-colorby]');
  var viewBtns = document.querySelectorAll('#le-controls button[data-leview]');
  var classBtns = document.querySelectorAll('#le-class .rp-btn-pill');
  var legend = document.getElementById('le-legend');
  var view = 'mile';
  var klass = S.klass;      // the distance on screen
  var active = -1;          // event index of the outlined race
  var busy = false;         // inside our own restyles

  function gd() { return document.querySelector('.plotly-graph-div'); }
  function normOn() { return !!(normCb && normCb.checked); }
  function cumOn() { return !!(cumCb && cumCb.checked); }
  function colorMode() { return colorSel ? colorSel.value : S.color.default; }

  // [[traceIndex, eventIndex], ...] for the traces of one role.
  function traces(g, role) {
    var out = [];
    for (var i = 0; i < g.data.length; i++) {
      var m = g.data[i].meta;
      if (m && m.role === role) out.push([i, m.idx]);
    }
    return out;
  }
  // The race lines of the distance on screen.
  function efforts(g) {
    return traces(g, 'effort').filter(function (t) {
      return S.events[t[1]].cls === klass;
    });
  }

  function vis(g, ti) {
    var v = g.data[ti].visible;
    return v === undefined ? true : v;
  }
  function shown(g, ti) { return vis(g, ti) === true; }

  // One race's arrays in the current view: position, pace and its
  // flat-equivalent, the two clocks, temperature.
  function V(ev) {
    if (view === 'curve') {
      return { x: ev.cx, raw: ev.craw, flat: ev.cflat, el: ev.cel,
               fel: ev.cfel, temp: ev.ctemp };
    }
    if (view === 'k5') {
      return { x: ev.kx, raw: ev.kraw, flat: ev.kflat, el: ev.kel,
               fel: ev.kfel, temp: ev.ktemp };
    }
    return { x: ev.mile, raw: ev.raw, flat: ev.flat, el: ev.mel,
             fel: ev.mfel, temp: ev.mtemp };
  }
  function paces(ev) { var v = V(ev); return normOn() ? v.flat : v.raw; }

  // The line one race draws, point by point: x (mi), y (minutes — pace, or
  // the time since the start with Cumulative time on) and j, the index of
  // each point's data (START / FINISH for the points only the cumulative
  // view has). Kept until a control changes: the hover asks on every move.
  var START = -1, FINISH = -2;
  function line(ev) {
    var norm = normOn(), cum = cumOn();
    var key = view + (norm ? 'n' : '') + (cum ? 'c' : '');
    if (ev._lineKey === key) return ev._line;
    var v = V(ev), n = v.x.length, x = [], y = [], j = [], k;
    var src = cum ? (norm ? v.fel : v.el) : (norm ? v.flat : v.raw);
    // As a pace, whole splits only: the stretch left to the finish is drawn
    // (and hovered) only on the cumulative line, which it takes to the
    // official time.
    if (!cum && view === 'mile') n = ev.mwhole;
    if (!cum && view === 'k5') n = ev.kwhole;
    // Paces are drawn per mile; the 5K view's per 5K.
    var per = !cum && view === 'k5' ? S.k5mi : 1;
    if (cum) { x.push(0); y.push(0); j.push(START); }
    for (k = 0; k < n; k++) {
      x.push(v.x[k]); y.push(src[k] * per / 60); j.push(k);
    }
    if (cum && view === 'curve') {
      // The cells stop short of the finish.
      x.push(ev.mile[ev.mile.length - 1]);
      y.push((norm ? ev.flat_s : ev.time_s) / 60);
      j.push(FINISH);
    }
    ev._lineKey = key;
    ev._line = { x: x, y: y, j: j };
    return ev._line;
  }

  // °C at data point j of the current view (the race's first / last for the
  // two points the cumulative view adds); the day's value where the race has
  // no series (or the cell none). null when neither is known.
  function tempAt(ev, j) {
    var a = V(ev).temp;
    if (a && j === START) j = 0;
    if (a && j === FINISH) j = a.length - 1;
    var t = a ? a[j] : null;
    return t === null || t === undefined ? ev.temp : t;
  }
  function tempColor(t) {
    var T = S.color.temp;
    if (t === null || t === undefined) return T.nodata;
    var k = Math.round((t - T.t0) / T.step);
    return T.colors[Math.max(0, Math.min(T.colors.length - 1, k))];
  }
  // One colour for the whole race: its legend box, and its line in the
  // per-race encodings.
  function raceColor(ev, mode) {
    return mode === 'temp' ? tempColor(ev.temp) : ev.colors[mode];
  }

  // One race's walks in the curve view: for each run of walk cells, an L
  // from the running point before it to the one after — level across the gap
  // at the slower of the two (the pace the walk cells carry), vertical at the
  // faster end. [{ j, x[4], y[4] }], j the run's first cell.
  function walkBridges(ev) {
    var src = paces(ev), out = [], n = ev.cx.length;
    for (var j = 0; j < n; j++) {
      if (!ev.cwalk[j]) continue;
      var j1 = j;
      while (j1 + 1 < n && ev.cwalk[j1 + 1]) j1++;
      var a = Math.max(j - 1, 0), b = Math.min(j1 + 1, n - 1);
      var level = src[j] / 60;
      out.push({
        j: j,
        x: [ev.cx[a], ev.cx[a], ev.cx[b], ev.cx[b]],
        y: [a < j ? src[a] / 60 : level, level, level,
            b > j1 ? src[b] / 60 : level]
      });
      j = j1;
    }
    return out;
  }

  // What one race draws in the current view: its line (null through a walk
  // in the curve view's pace) and its walk bridges, joined with nulls.
  function shape(ev) {
    var d = line(ev), y = d.y, wx = [], wy = [], bridges = [];
    if (view === 'curve' && !cumOn()) {
      y = d.y.map(function (v, k) { return ev.cwalk[k] ? null : v; });
      bridges = walkBridges(ev);
    }
    for (var k = 0; k < bridges.length; k++) {
      wx = wx.concat(bridges[k].x, [null]);
      wy = wy.concat(bridges[k].y, [null]);
    }
    return { x: d.x, y: y, j: d.j, wx: wx, wy: wy, bridges: bridges };
  }

  // The temperature pieces of one race: its line cut into runs of segments
  // whose mean temperature falls in the same colour step, and each walk
  // bridge in the colour where the walk began.
  function pieces(g, ti, ei, d) {
    var ev = S.events[ei], out = [], cur = null;
    function trace(x, y, color, dash) {
      return {
        x: x, y: y, mode: 'lines', hoverinfo: 'skip', showlegend: false,
        visible: vis(g, ti),
        line: { color: color, width: S.style.width, dash: dash },
        meta: { role: 'piece', idx: ei }
      };
    }
    for (var j = 0; j + 1 < d.x.length; j++) {
      if (d.y[j] === null || d.y[j + 1] === null) { cur = null; continue; }
      var t0 = tempAt(ev, d.j[j]), t1 = tempAt(ev, d.j[j + 1]);
      var color = tempColor(t0 === null || t1 === null ? (t0 === null ? t1 : t0)
                                                       : (t0 + t1) / 2);
      if (cur && cur.line.color === color) {
        cur.x.push(d.x[j + 1]);
        cur.y.push(d.y[j + 1]);
      } else {
        cur = trace([d.x[j], d.x[j + 1]], [d.y[j], d.y[j + 1]], color, 'solid');
        out.push(cur);
      }
    }
    for (var k = 0; k < d.bridges.length; k++) {
      var b = d.bridges[k];
      out.push(trace(b.x, b.y, tempColor(tempAt(ev, b.j)), 'dot'));
    }
    return out;
  }

  function update() {
    var g = gd();
    if (!g || !g.data || !window.Plotly) { setTimeout(update, 100); return; }
    var b, n;
    for (b = 0; b < viewBtns.length; b++) {
      viewBtns[b].classList.toggle(
        'is-active', viewBtns[b].getAttribute('data-leview') === view);
    }
    var mode = colorMode(), along = mode === 'temp';
    busy = true;
    var old = traces(g, 'piece').map(function (t) { return t[0]; });
    if (old.length) Plotly.deleteTraces(g, old);

    var ef = traces(g, 'effort'), idx = [];
    var up = { x: [], y: [], 'line.color': [] };
    var wk = traces(g, 'walks'), walkOf = {}, widx = [];
    var wup = { x: [], y: [], 'line.color': [] };
    for (n = 0; n < wk.length; n++) walkOf[wk[n][1]] = wk[n][0];
    var extra = [];
    for (var k = 0; k < ef.length; k++) {
      var ti = ef[k][0], ei = ef[k][1], ev = S.events[ei];
      var d = shape(ev), color = raceColor(ev, mode);
      // A race of another distance draws nothing. Along-the-line colour: the
      // pieces draw the line, this trace nothing.
      var here = ev.cls === klass, blank = along || !here;
      idx.push(ti);
      up.x.push(blank ? [] : d.x);
      up.y.push(blank ? [] : d.y);
      up['line.color'].push(color);
      if (walkOf[ei] !== undefined) {
        widx.push(walkOf[ei]);
        wup.x.push(blank ? [] : d.wx);
        wup.y.push(blank ? [] : d.wy);
        wup['line.color'].push(color);
      }
      if (along && here) extra = extra.concat(pieces(g, ti, ei, d));
    }
    Plotly.restyle(g, up, idx);
    if (widx.length) Plotly.restyle(g, wup, widx);
    if (extra.length) Plotly.addTraces(g, extra);
    // Axes. Pace: each view's own range. Cumulative time: one time axis and
    // one x-range, from the start, for the three views. The 5K view's
    // gridlines are the 5 km marks.
    var C = S.classes[klass], cum = cumOn(), k5 = view === 'k5';
    var ax = cum ? C.cum : C.axis[view];
    var xr = cum ? [0, C.xrange.curve[1]] : C.xrange[view];
    var axes = {
      'xaxis.range': xr.slice(),
      'xaxis.title.text': k5 ? 'Distance' : 'Mile',
      'xaxis.tickmode': k5 ? 'array' : 'linear',
      'xaxis.tickvals': k5 ? C.k5ticks.vals : null,
      'xaxis.ticktext': k5 ? C.k5ticks.text : null,
      'yaxis.range': ax.range.slice(),
      'yaxis.tickvals': ax.tickvals,
      'yaxis.ticktext': ax.ticktext,
      'yaxis.title.text': cum ? 'Time (h:mm)'
        : k5 ? 'Pace (min/5K)' : 'Pace (min/mi)'
    };
    // Each distance / view has its own ranges; whichever is shown is the
    // home a double-click returns to (see _scaffold/zoom_home.js).
    if (window.rpHome) window.rpHome.set(axes);
    Plotly.relayout(g, axes);
    busy = false;
    paintLegend(g);
    outline(g);
  }

  // A race's walks and pieces are hidden and shown with its line (the legend
  // only knows the line).
  function syncVisible(g) {
    var ef = traces(g, 'effort'), want = {}, idx = [], val = [];
    for (var k = 0; k < ef.length; k++) want[ef[k][1]] = vis(g, ef[k][0]);
    var rest = traces(g, 'walks').concat(traces(g, 'piece'));
    for (var r = 0; r < rest.length; r++) {
      var w = want[rest[r][1]];
      if (w !== undefined && vis(g, rest[r][0]) !== w) {
        idx.push(rest[r][0]);
        val.push(w);
      }
    }
    if (!idx.length) return;
    busy = true;
    Plotly.restyle(g, { visible: val }, idx);
    busy = false;
  }

  // ----- Legend -----
  function rowTrace(el) {
    return parseInt(el.getAttribute('data-trace-idx'), 10);
  }
  function rows(root) {
    return Array.prototype.slice.call(
      root.querySelectorAll('.legend-item, .legend-singleton'));
  }

  // Bring the legend in line with the figure: the distance on screen in the
  // arrangement the colour mode calls for, each row's box in its race's
  // colour, hidden races struck.
  function paintLegend(g) {
    if (!legend) return;
    var mode = colorMode();
    var want = mode === 'location' ? 'location' : 'date';
    var parts = legend.querySelectorAll('[data-lelegend]');
    for (var p = 0; p < parts.length; p++) {
      parts[p].style.display =
        parts[p].getAttribute('data-lelegend') === want &&
        parts[p].getAttribute('data-leclass') === klass ? '' : 'none';
    }
    rows(legend).forEach(function (el) {
      var ti = rowTrace(el), tr = g.data[ti];
      if (!tr || !tr.meta) return;
      el.classList.toggle('hidden', !shown(g, ti));
      var box = el.querySelector('.legend-box');
      if (box) box.style.background = raceColor(S.events[tr.meta.idx], mode);
    });
  }

  function setVisible(g, idx, on) {
    if (idx.length) Plotly.restyle(g, { visible: on ? true : 'legendonly' }, idx);
  }

  // Show only these races of the distance on screen — or, when they already
  // are the only ones showing, every one of its races again.
  function showOnly(g, idx) {
    var ef = efforts(g), all = [], val = [], alone = true, k, inSet;
    for (k = 0; k < ef.length; k++) {
      inSet = idx.indexOf(ef[k][0]) >= 0;
      if (shown(g, ef[k][0]) !== inSet) alone = false;
    }
    for (k = 0; k < ef.length; k++) {
      inSet = idx.indexOf(ef[k][0]) >= 0;
      all.push(ef[k][0]);
      val.push(alone || inSet ? true : 'legendonly');
    }
    Plotly.restyle(g, { visible: val }, all);
  }

  // A double-click is also two clicks, which cancel out (hide, show) before
  // the double-click handler runs.
  function bindLegend() {
    if (!legend) return;
    rows(legend).forEach(function (el) {
      el.addEventListener('click', function () {
        var g = gd(), ti = rowTrace(el);
        setVisible(g, [ti], !shown(g, ti));
      });
      el.addEventListener('dblclick', function () {
        showOnly(gd(), [rowTrace(el)]);
      });
    });
    var titles = legend.querySelectorAll('.legend-title');
    Array.prototype.forEach.call(titles, function (el) {
      function own() { return rows(el.parentElement).map(rowTrace); }
      el.addEventListener('click', function () {
        var g = gd(), idx = own();
        var allHidden = idx.every(function (ti) { return !shown(g, ti); });
        setVisible(g, idx, allHidden);
      });
      el.addEventListener('dblclick', function () { showOnly(gd(), own()); });
    });
  }

  // ----- Hover outline -----
  // Copies of the active race's SOLID drawn traces (its line or its pieces;
  // never the dotted walk bridges, which stay as they are), appended to the
  // scatter layer so they sit above every race: a set in its own
  // colours, strokes a little wider (style.lift) so the colour carries, over
  // a white set wider again by style.halo either side. The copies' root
  // class is not `trace`, so Plotly's own selections skip them.
  function outline(g) {
    var layer = g.querySelector('.scatterlayer');
    if (!layer) return;
    var prev = layer.querySelector('.le-outline');
    if (prev) layer.removeChild(prev);
    if (active < 0) return;
    var box = document.createElementNS(SVG_NS, 'g');
    var rim = document.createElementNS(SVG_NS, 'g');
    var top = document.createElementNS(SVG_NS, 'g');
    box.setAttribute('class', 'le-outline');
    box.style.pointerEvents = 'none';
    var nodes = layer.querySelectorAll('g.trace');
    var lift = S.style.lift, grow = lift + 2 * S.style.halo;
    function widen(root, by, white) {
      var paths = root.querySelectorAll('path');
      for (var p = 0; p < paths.length; p++) {
        var st = paths[p].style;
        st.strokeWidth = ((parseFloat(st.strokeWidth) || 0) + by) + 'px';
        if (!white) {
          // A marker drawn without an edge gets one in its own fill.
          if (!st.stroke || st.stroke === 'none') st.stroke = st.fill;
          continue;
        }
        st.stroke = OUTLINE;
        st.strokeOpacity = 1;
        if (st.fill && st.fill !== 'none') {
          st.fill = OUTLINE;
          st.fillOpacity = 1;
        }
      }
    }
    for (var i = 0; i < nodes.length; i++) {
      var cd = nodes[i].__data__, tr = cd && cd[0] && cd[0].trace;
      if (!tr || !tr.meta || tr.meta.idx !== active) continue;
      if (tr.line && tr.line.dash && tr.line.dash !== 'solid') continue;
      var under = nodes[i].cloneNode(true), over = nodes[i].cloneNode(true);
      under.setAttribute('class', 'le-outline-part');
      over.setAttribute('class', 'le-outline-part');
      widen(under, grow, true);
      widen(over, lift, false);
      rim.appendChild(under);
      top.appendChild(over);
    }
    box.appendChild(rim);
    box.appendChild(top);
    layer.appendChild(box);
  }

  // Outline one race (event index; -1 for none).
  function setActive(g, ei) {
    if (ei === active) return;
    active = ei;
    outline(g);
  }

  function mss(sec) {
    var s = Math.round(sec), m = Math.floor(s / 60), r = s % 60;
    return m + ':' + (r < 10 ? '0' : '') + r;
  }
  function row(label, value) {
    return '<div class="tt-row"><span>' + label + '</span><b>' + value + '</b></div>';
  }
  function degrees(t) {
    return (t < 0 ? '−' : '') + Math.abs(t).toFixed(1) + ' °C';
  }
  // The temperature at a point; for a race with no series along it, the
  // day's one value.
  function tempRow(ev, j) {
    var t = tempAt(ev, j);
    return t === null || t === undefined ? '' : row('Temperature', degrees(t));
  }
  function head(ev) {
    return '<div class="tt-date">' + ev.title + '</div>' +
      '<div class="tt-mute">' + ev.date + (ev.city ? ' · ' + ev.city : '') + '</div>';
  }
  function tail(ev) {
    return '<div class="tt-section">' +
      row('Distance', ev.stated_mi.toFixed(2) + ' mi') +
      row('Time', ev.time) + '</div>';
  }

  // A time since the start: h:mm:ss, or m:ss under an hour. The finish reads
  // as the result was entered.
  function clock(ev, sec) {
    if (Math.abs(sec - ev.time_s) < 0.01) return ev.time;
    var t = Math.round(sec), h = Math.floor(t / 3600);
    if (!h) return mss(t);
    var m = Math.floor((t % 3600) / 60), r = t % 60;
    return h + ':' + (m < 10 ? '0' : '') + m + ':' + (r < 10 ? '0' : '') + r;
  }
  function clockRows(ev, el, fel) {
    return row('Elapsed', clock(ev, el)) +
      row('Elapsed (flat)', clock(ev, fel));
  }

  // One split of the mile or the 5K view. ``what`` names it.
  function splitTooltip(ev, what, pace, flat, gain, loss, walk, j, extra) {
    var html = head(ev) + '<div class="tt-section">' + what + (extra || '') +
      row('Pace', mss(pace) + '/mi') +
      row('Flat-equivalent', mss(flat) + '/mi') +
      row('Gain / loss', '+' + gain + ' / −' + loss + ' ft') +
      tempRow(ev, j);
    if (walk > 0) html += row('Walking', mss(walk));
    var v = V(ev);
    return html + clockRows(ev, v.el[j], v.fel[j]) + '</div>' + tail(ev);
  }

  function mileTooltip(ev, j) {
    return splitTooltip(
      ev, row('Mile', String(Math.round(ev.mile[j]))),
      ev.raw[j], ev.flat[j], ev.gain[j], ev.loss[j], ev.walk[j], j);
  }

  function k5Tooltip(ev, j) {
    var what = (j ? 5 * j + 'K' : 'Start') + '–' + 5 * (j + 1) + 'K';
    return splitTooltip(
      ev, row('Split', what), ev.kraw[j], ev.kflat[j], ev.kgain[j],
      ev.kloss[j], ev.kwalk[j], j,
      // What the 5K view's axis shows (min/5K), measured and flat.
      row('Split time', mss(ev.kraw[j] * ev.klen[j])) +
      row('Split time (flat)', mss(ev.kflat[j] * ev.klen[j])));
  }

  function curveTooltip(ev, j) {
    var html = head(ev) + '<div class="tt-section">' +
      row('At mile', ev.cx[j].toFixed(2));
    if (ev.cwalk[j]) {
      // A walk has no drawn pace (the dotted bridge is not one).
      html += row('Pace', 'Walking');
    } else {
      html += row('Pace', mss(ev.craw[j]) + '/mi') +
        row('Flat-equivalent', mss(ev.cflat[j]) + '/mi');
    }
    return html + tempRow(ev, j) + clockRows(ev, ev.cel[j], ev.cfel[j]) +
      '</div>' + tail(ev);
  }

  // A point that is a place and a time, not a pace: where it is and the two
  // clocks there.
  function pointTooltip(ev, mile, el, fel) {
    return head(ev) + '<div class="tt-section">' +
      row('At mile', mile.toFixed(2)) + clockRows(ev, el, fel) +
      '</div>' + tail(ev);
  }

  // The two points only the cumulative view has: the start, and the curve's
  // finish.
  function endTooltip(ev, which) {
    var end = which === FINISH;
    return pointTooltip(ev, end ? ev.mile[ev.mile.length - 1] : 0,
                        end ? ev.time_s : 0, end ? ev.flat_s : 0);
  }

  function tooltip(ev, j) {
    if (j < 0) return endTooltip(ev, j);
    if (view === 'curve') return curveTooltip(ev, j);
    // The stretch left to the finish (on the cumulative line only): the
    // finish and its clocks — its pace is shown nowhere.
    if (j >= (view === 'k5' ? ev.kwhole : ev.mwhole)) {
      var v = V(ev);
      return pointTooltip(ev, v.x[j], v.el[j], v.fel[j]);
    }
    return view === 'k5' ? k5Tooltip(ev, j) : mileTooltip(ev, j);
  }

  // How close one race's drawn line passes to a point (px, plot-area
  // coordinates): [squared distance, index into line(ev) of the point at the
  // nearer end of the closest segment].
  function nearest(ev, xa, ya, px, py) {
    var d = line(ev), xv = d.x, yv = d.y, bestD2 = Infinity, bestJ = -1;
    var x0, y0, x1 = xa.c2p(xv[0]), y1 = ya.c2p(yv[0]);
    if (yv.length === 1) {
      return [(x1 - px) * (x1 - px) + (y1 - py) * (y1 - py), 0];
    }
    for (var j = 1; j < yv.length; j++) {
      x0 = x1; y0 = y1;
      x1 = xa.c2p(xv[j]); y1 = ya.c2p(yv[j]);
      var dx = x1 - x0, dy = y1 - y0, len2 = dx * dx + dy * dy;
      var t = len2 ? ((px - x0) * dx + (py - y0) * dy) / len2 : 0;
      t = t < 0 ? 0 : (t > 1 ? 1 : t);
      var ex = x0 + t * dx - px, ey = y0 + t * dy - py;
      var d2 = ex * ex + ey * ey;
      if (d2 < bestD2) { bestD2 = d2; bestJ = t < 0.5 ? j - 1 : j; }
    }
    return [bestD2, bestJ];
  }

  window.__TT_HIT_TEST = function (pdiv, clientX, clientY, isTouch) {
    var fl = pdiv._fullLayout, xa = fl.xaxis, ya = fl.yaxis;
    var rect = pdiv.getBoundingClientRect();
    var px = clientX - rect.left - xa._offset;
    var py = clientY - rect.top - ya._offset;
    var reach = isTouch ? TOUCH_REACH_PX : REACH_PX, reach2 = reach * reach;
    var ef = efforts(pdiv), best = null, bestD2 = Infinity, k, hit;
    // The race already hovered keeps the tooltip while still in reach.
    if (!isTouch && active >= 0) {
      for (k = 0; k < ef.length; k++) {
        if (ef[k][1] !== active || !shown(pdiv, ef[k][0])) continue;
        hit = nearest(S.events[active], xa, ya, px, py);
        if (hit[0] <= reach2) { best = [active, hit[1]]; bestD2 = hit[0]; }
      }
    }
    if (!best) {
      for (k = 0; k < ef.length; k++) {
        if (!shown(pdiv, ef[k][0])) continue;
        hit = nearest(S.events[ef[k][1]], xa, ya, px, py);
        if (hit[0] < bestD2) { bestD2 = hit[0]; best = [ef[k][1], hit[1]]; }
      }
    }
    if (!best || bestD2 > reach2) { setActive(pdiv, -1); return null; }
    setActive(pdiv, best[0]);
    var ev = S.events[best[0]];
    return { html: tooltip(ev, line(ev).j[best[1]]) };
  };
  window.__TT_ON_HIDE = function () {
    var g = gd();
    if (g && g.data) setActive(g, -1);
  };

  // Another distance: its races, axes and legend (update), and the recency
  // strip's end dates — handed to the shared strip handler, which redraws the
  // strip on the dropdown's change event.
  function setClass(next) {
    if (next === klass || !S.classes[next]) return;
    klass = next;
    for (var b = 0; b < classBtns.length; b++) {
      classBtns[b].classList.toggle(
        'is-active', classBtns[b].getAttribute('data-value') === klass);
    }
    var g = gd();
    if (g && g.data) setActive(g, -1);
    var CB = window.__PLOT_COLOR_BY;
    if (CB && CB.vars && CB.vars.recency) {
      CB.vars.recency.ticks = S.classes[klass].ticks;
    }
    if (colorSel) colorSel.dispatchEvent(new Event('change'));
    else update();
  }
  for (var c = 0; c < classBtns.length; c++) {
    classBtns[c].addEventListener('click', function () {
      setClass(this.getAttribute('data-value'));
    });
  }

  if (normCb) normCb.addEventListener('change', update);
  if (cumCb) cumCb.addEventListener('change', update);
  if (colorSel) colorSel.addEventListener('change', update);
  for (var b = 0; b < viewBtns.length; b++) {
    viewBtns[b].addEventListener('click', function () {
      view = this.getAttribute('data-leview');
      update();
    });
  }
  // Re-apply after a mobile reshape: mobile.js re-renders the figure from the
  // original spec, which drops the pieces and restores the load-time colours.
  document.addEventListener('rp-layout-mode', function () {
    setTimeout(update, 0);
  });
  bindLegend();
  (function bind() {
    var g = gd();
    if (!g || !g.data || !g.on) { setTimeout(bind, 100); return; }
    g.on('plotly_restyle', function () {
      if (busy) return;
      syncVisible(g);
      paintLegend(g);
      // A hidden race cannot stay outlined.
      var ef = efforts(g);
      for (var k = 0; k < ef.length; k++) {
        if (ef[k][1] === active && !shown(g, ef[k][0])) setActive(g, -1);
      }
    });
    // Every redraw rebuilds the traces' SVG: remake the outline from it.
    g.on('plotly_afterplot', function () { outline(g); });
    update();
  })();
})();
