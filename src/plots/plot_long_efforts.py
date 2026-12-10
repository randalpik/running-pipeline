"""Race Paces tab — pace along every marathon, half marathon and 10K.

One line per race the watch recorded, superimposed on a shared mile
axis, to look at how and when pace fades late in a race. THREE PLOTS under
one switch, top right (the Annual tab's pill switch, ``widgets.toggle_bar``):
Marathon, Half marathon, 10K (Max, Dec 2026) — each with its own races, axes,
legend and colour shading; a distance with no race has no button, and a page
with one distance has no switch. Two views of the same races: MILE SPLITS (default; lines only, no markers — the mile gridlines
mark the miles and a dip in pace shows a walk) and the CONTINUOUS curve —
running pace smoothed over a few minutes, each running segment on its own,
with every walk or stop (slower than twice the race's own average pace) drawn
as a dotted L bridging the running either side: across the gap at the slower
of the two ends, then up to the other (Max, Dec 2026 — a walk has a duration,
not a drawn pace, and a line down to the limit only added clutter).
"Normalize elevation" switches either view to its flat-equivalent. The pace
axis encloses everything drawn — there is no range toggle. Reads the tables
written by ``src/coros/long_efforts.py`` — run that first; this plot does no
stream work.

COLOUR is a dropdown modelled on Recovery's (same strip + select widgets, the
shared ``color_by.js`` keeps the strip in step), three encodings:

* Location (default) — each race in its city's hue as the Locations tab
  draws that city (``make_geography_plot.city_colors``), shaded by recency
  within that hue: a city's latest race is the city's colour itself, its
  earlier ones darker. No strip in the box — the legend names the cities.
* Recency — the Dashboard's PR gold and its log-warp over the races' dates,
  most recent brightest; the oldest much darker than the Dashboard's text
  (``gradients.recency_shade`` — a line need not stay legible as text).
* Temperature — the usual ramp (``color_by.TEMP_ANCHORS``), applied ALONG
  each line from the HRRR series at Max's position (``temp_c`` per mile and
  per curve cell). A race without a series (Berlin: outside HRRR) is one
  colour, the day's temperature.

LEGEND: the Locations tab's HTML legend tree (``widgets.legend_*``,
``.rp-legend``), not Plotly's. In Location mode races sit under their city —
cities by race count, most first, ties by whose first race is older; a city
with one race is a plain row with no city title — and a city's title shows or
hides all of its races. Every row shows its event's full name: the rail is as
wide as that takes, never an ellipsis. The other modes list the races by
date. A row shows or hides its race; double-click a row or title to show only
that.

The hovered race is raised to the top and outlined in white (as the Shoes
tab outlines a pair) — its own colour stays; nothing is dimmed. Once a line
is hovered it keeps the tooltip until the cursor leaves its reach, even where
another line runs closer. The tooltip is the race (event, date, city), the
point (mile, pace, flat-equivalent, climb, temperature, walking) and the
race's distance and result — no provenance notes.

The tab is "Race Paces" (slug ``race_paces``, after Race Distances): the
general name is deliberate — it holds half marathons and 10Ks as well as
marathons (Dec 2026), which is also what will give a profile without
marathons the tab. With no tables, or no
qualifying race, nothing is written and a stale page is removed, so the shell
hides the tab. Reference: docs/race-paces-reference.md.

    python -m src.coros.long_efforts && python src/plots/plot_long_efforts.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.coros.long_efforts import (OUT as SPLITS, OUT_CURVE, OUT_WALKS,
                                    CLASSES)
from src.plotting import widgets
from src.plotting import (render_plot, CursorTooltip, apply_default_layout,
                          right_margin_for_anchored_box, nice_time_ticks,
                          GRID)
from src.plotting.formatters import sec_to_mss_prec
from src.plotting import color_by
from src.plotting.gradients import (gradient_at, rgb_to_hex, css_gradient,
                                    recency_shade, RECENCY_GOLD_BRIGHT,
                                    NO_DATA_GRAY)
from src.plots.make_geography_plot import city_colors
from src.shared.paths import OUTPUT_DIR

OUT_HTML = OUTPUT_DIR / 'race_paces.html'
_JS = Path(__file__).resolve().parent / 'plot_long_efforts.js'
_CSS = Path(__file__).resolve().parent / 'plot_long_efforts.css'

# The right rail: the legend, with the controls box under it. Wide enough for
# the longest legend row in full (tests/tooltip checks none is cut off).
RAIL_WIDTH = 320
# The controls box is only as wide as its own controls need (the view switch,
# the labelled dropdown) and sits at the rail's right edge.
CONTROLS_WIDTH = 220
LINE_WIDTH = 1.6
# The hovered race: its line this much (px) wider, so its colour carries, and
# a white outline this much either side of that.
LIFT_PX = 1.2
HALO_PX = 1.0
# Colour-by: dropdown order, default, and the temperature step one line piece
# spans (°C) — far below what the ramp can show, so the pieces read as a
# continuous gradient.
COLOR_ORDER = ['recency', 'location', 'temp']
COLOR_DEFAULT = 'location'
TEMP_STEP_C = 0.5
# The distance switch: ``long_efforts.CLASSES`` in order, labelled. The page
# opens on the first one that has a race.
CLASS_LABEL = {'marathon': 'Marathon', 'half': 'Half marathon', '10k': '10K'}
# The curve view's x-axis runs this share of the longest race past its end.
CURVE_PAD = 0.0075


def _events(splits):
    """[(meta, miles_frame)] ordered by date — one per effort."""
    out = []
    for _key, g in splits.groupby(['date', 'label_id'], sort=True):
        g = g.sort_values('mile')
        out.append((g.iloc[0], g))
    return out


def _title(meta):
    return str(meta['event']) if meta['event'] else 'Race'


def _axis(lo, hi, target=14):
    ticks, text = nice_time_ticks(lo, hi, target=target)
    return {'range': [ticks[-1] / 60.0, ticks[0] / 60.0],
            'tickvals': [t / 60.0 for t in ticks], 'ticktext': text}


def _bridged(pace, walk):
    """``pace`` (s/mi per curve cell) with each run of walk cells set to the
    level its dotted bridge is drawn at: the slower of the running cells
    either side of it (the one there is, at either end of the race)."""
    out = pace.to_numpy(dtype=float).copy()
    n, j = len(out), 0
    while j < n:
        if not walk[j]:
            j += 1
            continue
        k = j
        while k < n and walk[k]:
            k += 1
        ends = [out[i] for i in (j - 1, k) if 0 <= i < n]
        if ends:
            out[j:k] = max(ends)
        j = k
    return pd.Series(out)


def _nullable(values, digits):
    """A float column as a JSON list — None where blank — or None when it is
    blank throughout."""
    v = pd.to_numeric(values, errors='coerce').to_numpy(dtype=float)
    if not np.isfinite(v).any():
        return None
    return [round(float(x), digits) if np.isfinite(x) else None for x in v]


def _city(meta):
    return meta['city'] or 'Unknown'


def _city_order(events):
    """Cities for the legend: most races first; among cities with as many,
    the one whose first race is older."""
    count, first = {}, {}
    for meta, _g in events:          # events are in date order
        c = _city(meta)
        count[c] = count.get(c, 0) + 1
        first.setdefault(c, meta['date'])
    return sorted(count, key=lambda c: (-count[c], first[c]))


def _class(meta):
    return meta['race_class']


def _color_payload(events, curve, default):
    """(per-event colour dicts, the ``__PLOT_COLOR_BY`` payload the shared
    strip reads, the temperature lookup the plot's JS colours lines with,
    each distance's recency strip ticks). Recency and the location shade are
    read WITHIN a distance — each plot's latest race is its brightest; the
    strip ships with ``default``'s dates and plot_long_efforts.js swaps them
    with the distance. Temperature is one scale for all."""
    dates = [pd.Timestamp(m['date']) for m, _g in events]
    cities = city_colors()
    gold = rgb_to_hex(RECENCY_GOLD_BRIGHT)

    def frac(d, among):
        """Where ``d`` falls from the oldest (0) to the newest (1) of
        ``among``; 1 when there is only the one date."""
        lo, span = min(among).value, max(among).value - min(among).value
        return (d.value - lo) / span if span else 1.0

    per_event = []
    for (meta, _g), d in zip(events, dates):
        # Recency: over the distance's races. Location: within the city's own
        # races at that distance, so every city's latest race is the city's
        # colour itself (a city with one race is simply that colour) and its
        # earlier ones darker.
        peers = [(m, x) for (m, _), x in zip(events, dates)
                 if _class(m) == _class(meta)]
        own = [x for m, x in peers if _city(m) == _city(meta)]
        _label, hue = cities.get(meta['city'], (None, rgb_to_hex(NO_DATA_GRAY)))
        per_event.append({
            'recency': recency_shade(gold, frac(d, [x for _m, x in peers])),
            'location': recency_shade(hue, frac(d, own))})

    # Temperature: one colour per TEMP_STEP_C over the range these races span.
    temps = np.concatenate([curve['temp_c'].to_numpy(float),
                            [m['day_temp_c'] for m, _g in events]])
    temps = temps[np.isfinite(temps)]
    t0 = (np.floor(temps.min() / TEMP_STEP_C) * TEMP_STEP_C
          if len(temps) else 0.0)
    n = int(np.ceil((temps.max() - t0) / TEMP_STEP_C)) + 1 if len(temps) else 1
    lookup = {'t0': float(t0), 'step': TEMP_STEP_C,
              'colors': [rgb_to_hex(gradient_at(float(t0 + k * TEMP_STEP_C),
                                                color_by.TEMP_ANCHORS))
                         for k in range(n)],
              'nodata': rgb_to_hex(NO_DATA_GRAY)}

    fmt = '%b %Y'
    ticks = {}
    for (meta, _g), d in zip(events, dates):
        ticks.setdefault(_class(meta), []).append(d)
    ticks = {k: [(0.0, min(v).strftime(fmt)), (1.0, max(v).strftime(fmt))]
             for k, v in ticks.items()}
    stops = np.linspace(0.0, 1.0, 9)
    strip = {
        'default': COLOR_DEFAULT, 'order': COLOR_ORDER,
        'vars': {
            'recency': dict(
                label='Recency', title='Recency',
                gradient=css_gradient([(float(f), recency_shade(gold, f))
                                       for f in stops]),
                ticks=ticks[default], colors=[]),
            # Categorical, and the legend names the cities: no strip.
            'location': dict(
                label='Location', title='Location', gradient='none',
                ticks=[], colors=[], hidden=True),
            'temp': dict(
                label='Temperature', title='Temperature (°C)',
                gradient=css_gradient(color_by.TEMP_ANCHORS),
                ticks=[(0.0, '−10'), (1.0, '40')], colors=[]),
        },
    }
    return per_event, strip, lookup, ticks


def _legend(events, colors, classes, default):
    """The legend of every distance in both arrangements — by city for
    Location, by date for the rest; plot_long_efforts.js shows the one the
    distance switch and the colour mode call for (``data-leclass`` /
    ``data-lelegend``) and recolours the boxes. A row's ``data-trace-idx`` is
    its race's line: trace 2·i, the traces being added as (line, walks)
    pairs."""
    def row(i):
        meta = events[i][0]
        return 2 * i, meta['date'], f'  ·  {_title(meta)}'

    body = ''
    for cls in classes:
        mine = [i for i, (m, _g) in enumerate(events) if _class(m) == cls]

        def part(kind):
            on = cls == default and (COLOR_DEFAULT == 'location') == (
                kind == 'location')
            return (f'data-lelegend="{kind}" data-leclass="{cls}"'
                    + ('' if on else ' style="display:none"'))

        by_city, singles = [], ''
        for city in _city_order([events[i] for i in mine]):
            own = [i for i in mine if _city(events[i][0]) == city]
            if len(own) == 1:
                # A city's only race is a plain row, no city title: the room
                # goes to the event's full name (Max, Dec 2026). These cities
                # sort last, so their rows form one block.
                ti, name, meta = row(own[0])
                singles += widgets.legend_item(ti, colors[own[0]]['location'],
                                               name, meta, chevron=None)
                continue
            rows = ''
            for i in own:
                ti, name, meta = row(i)
                rows += widgets.legend_item(ti, colors[i]['location'], name,
                                            meta, grouped=True, chevron=None)
            by_city.append(widgets.legend_group(
                city, city, f'{len(own)} races', rows,
                attrs=part('location')))
        if singles:
            by_city.append(widgets.legend_block(singles,
                                                attrs=part('location')))
        flat = ''
        for i in mine:
            ti, name, meta = row(i)
            flat += widgets.legend_item(ti, colors[i]['recency'], name, meta,
                                        chevron=None)
        body += ''.join(by_city) + widgets.legend_block(flat,
                                                        attrs=part('date'))
    return widgets.legend_tree('le-legend', body)


def main():
    missing = [p.name for p in (SPLITS, OUT_CURVE, OUT_WALKS) if not p.exists()]
    if missing:
        # No page (and no stale one): the shell hides the tab.
        OUT_HTML.unlink(missing_ok=True)
        print(f'[race_paces] {", ".join(missing)} missing — run '
              f'`python -m src.coros.long_efforts` first; no page written')
        return
    ids = {'date': str, 'label_id': str}
    splits = pd.read_csv(SPLITS, dtype=ids)
    splits['event'] = splits['event'].fillna('')
    splits['location'] = splits['location'].fillna('')
    splits['city'] = splits['city'].fillna('')
    if 'race_class' not in splits:      # a table from before the switch
        splits['race_class'] = CLASSES[0]
    curve = pd.read_csv(OUT_CURVE, dtype=ids)
    walks = pd.read_csv(OUT_WALKS, dtype=ids)
    events = _events(splits)
    if not events:
        OUT_HTML.unlink(missing_ok=True)
        print('[race_paces] no qualifying races — no page written')
        return

    classes = [c for c in CLASSES
               if any(_class(m) == c for m, _g in events)]
    default = classes[0]
    colors, strip, temp_lookup, ticks = _color_payload(events, curve, default)

    fig = go.Figure()
    payload = []
    for i, (meta, g) in enumerate(events):
        # The figure ships in the default encoding; plot_long_efforts.js
        # re-colours on a dropdown change.
        color = colors[i][COLOR_DEFAULT]
        city = _city(meta)
        first = _class(meta) == default
        walk = g['walk_s'].to_numpy(dtype=float)
        key = (curve['date'] == meta['date']) & (curve['label_id'] == meta['label_id'])
        c = curve[key].sort_values('mi')
        cw = c['walk'].to_numpy(dtype=bool)
        fig.add_trace(go.Scatter(
            # Only the distance the page opens on is drawn; the script fills
            # the others in when the switch asks for them.
            x=g['mile'].tolist() if first else [],
            y=(g['pace_s'] / 60.0).round(4).tolist() if first else [],
            mode='lines',
            name=f"{meta['date']} · {_title(meta)}",
            line=dict(color=color, width=LINE_WIDTH),
            hoverinfo='skip', meta={'role': 'effort', 'idx': i},
        ))
        # The race's walks and stops in the continuous view: a dotted
        # bridge. Filled in by plot_long_efforts.js, which also hides it
        # with its race.
        fig.add_trace(go.Scatter(
            x=[], y=[], mode='lines',
            line=dict(color=color, width=LINE_WIDTH, dash='dot'),
            hoverinfo='skip', meta={'role': 'walks', 'idx': i},
        ))
        payload.append({
            'title': _title(meta),
            'date': meta['date'],
            'cls': _class(meta),
            'city': city,
            # The result as entered, to the decimals it was entered with.
            'time': sec_to_mss_prec(meta['time_s'], meta['time_dec']),
            'colors': colors[i],
            # Temperature (°C): the day's one value, and along the race per
            # mile / per curve cell (None for a race without a series).
            'temp': (round(float(meta['day_temp_c']), 1)
                     if pd.notna(meta['day_temp_c']) else None),
            'mtemp': _nullable(g['temp_c'], 1),
            'ctemp': _nullable(c['temp_c'], 1),
            'stated_mi': round(float(meta['stated_mi']), 2),
            'mile': g['mile'].tolist(),
            'raw': g['pace_s'].round(1).tolist(),
            'flat': g['flat_pace_s'].round(1).tolist(),
            'gain': g['gain_ft'].round(0).tolist(),
            'loss': g['loss_ft'].round(0).tolist(),
            'walk': walk.tolist(),
            # The continuous curve: position (mi), drawn pace and its
            # flat-equivalent (s/mi; through a walk, the level of its dotted
            # bridge), walking flags.
            # Hundredths of a second: coarser rounding draws as stair-steps
            # once the pace axis is zoomed.
            'cx': c['mi'].round(2).tolist(),
            'craw': _bridged(c['pace_s'], cw).round(2).tolist(),
            'cflat': _bridged(c['flat_pace_s'], cw).round(2).tolist(),
            'cwalk': cw.astype(int).tolist(),
        })
    # Per distance: one y-range per view, enclosing everything it draws —
    # BOTH the measured and the flat-equivalent values, so the Normalize
    # toggle never pushes a point off-axis. The curve's is its running cells,
    # all of them (until 2026-12-09 the fastest 0.5% were left off the top,
    # which hid up to 0.8 mi of a fast start): a walk's bridge never leaves
    # the range of the running it joins.
    per_class = {}
    for cls in classes:
        own = splits[splits['race_class'] == cls]
        keys = own[['date', 'label_id']].drop_duplicates()
        crv = curve.merge(keys, on=['date', 'label_id'])
        mile_both = np.concatenate([own['pace_s'].to_numpy(float),
                                    own['flat_pace_s'].to_numpy(float)])
        running = crv[crv['walk'] == 0]
        curve_both = np.concatenate([running['pace_s'].to_numpy(float),
                                     running['flat_pace_s'].to_numpy(float)])
        far = float(crv['mi'].max())
        per_class[cls] = {
            'label': CLASS_LABEL[cls],
            'axis': {
                'mile': _axis(float(mile_both.min()), float(mile_both.max())),
                'curve': _axis(float(curve_both.min()),
                               float(curve_both.max()))},
            'xrange': {'mile': [0.5, int(own['mile'].max()) + 0.5],
                       'curve': [0.0, round(far * (1.0 + CURVE_PAD), 2)]},
            # The recency strip's end labels.
            'ticks': ticks[cls],
        }
    x_range = per_class[default]['xrange']
    focus = per_class[default]['axis']['mile']

    apply_default_layout(
        fig,
        margin=dict(t=20, l=70, b=44,
                    r=right_margin_for_anchored_box(RAIL_WIDTH)),
        hovermode=False,
        # The legend is the HTML tree in the rail, not Plotly's.
        showlegend=False,
        xaxis=dict(title='Mile', range=x_range['mile'],
                   tickmode='linear', tick0=1, dtick=1,
                   showgrid=True, gridcolor=GRID, zeroline=False),
        yaxis=dict(title='Pace (min/mi)', range=focus['range'],
                   tickmode='array', tickvals=focus['tickvals'],
                   ticktext=focus['ticktext'],
                   showgrid=True, gridcolor=GRID, zeroline=False),
    )

    controls = widgets.sidebar(
        'le-controls',
        body=(
            color_by.color_by_ui(strip, label='Color by:')
            + widgets.divider()
            + widgets.button_row([
                ('le-view-mile', 'Mile splits', {'data-leview': 'mile'}),
                ('le-view-curve', 'Continuous', {'data-leview': 'curve'})])
            + widgets.subtitle(
                'Continuous: running pace smoothed over a few minutes. '
                "A dotted line bridges each walk or stop (slower than twice "
                "the race's average pace).")
            + widgets.divider()
            + widgets.checkbox_rows([('elev', 'Normalize elevation')],
                                    data_attr='lenorm', checked=False)
            + widgets.subtitle(
                'Flat-equivalent pace: the grade cost of climbs and descents '
                'removed.')
        ),
        compact=True, anchor='', width_px=CONTROLS_WIDTH,
    )
    # The distance switch: the Annual tab's pill bar, in the same place
    # (under the title bar; the rail starts below it). None for one distance.
    switch, rail_class = '', ''
    if len(classes) > 1:
        switch = widgets.toggle_bar(
            'le-class', [(c, CLASS_LABEL[c]) for c in classes],
            default_id=default,
        ).replace('class="rp-toggle-bar"',
                  'class="rp-toggle-bar" style="top: 56px"') + '\n'
        rail_class = ' class="le-under-switch"'
    overlay_html = (
        widgets.js_globals({
            'COLOR_BY': strip,
            'LE': {'events': payload, 'classes': per_class, 'klass': default,
                   'style': {'width': LINE_WIDTH, 'lift': LIFT_PX,
                             'halo': HALO_PX},
                   'color': {'default': COLOR_DEFAULT, 'temp': temp_lookup}},
        })
        + '\n' + switch
        + f'<div id="le-rail"{rail_class} style="width: {RAIL_WIDTH}px">\n'
        + _legend(events, colors, classes, default) + '\n'
        + controls + '\n</div>')

    render_plot(
        fig, OUT_HTML,
        title_slug='race_paces',
        page_title='Race Paces',
        title='Race pace over time',
        subtitle='Races with pace data, compared per mile',
        # The scaffold supplies the tooltip box; the hit-test and its content
        # live in plot_long_efforts.js (window.__TT_HIT_TEST).
        cursor_tooltip=CursorTooltip(spike=False),
        overlay_html=overlay_html,
        # The shared handler keeps the colour strip in step with the dropdown;
        # the lines themselves are re-coloured by this plot's own script.
        overlay_js_files=[color_by.SCAFFOLD_JS, _JS],
        extra_head_css_files=[_CSS],
    )
    count = ', '.join(
        f"{sum(_class(m) == c for m, _g in events)} {CLASS_LABEL[c].lower()}"
        for c in classes)
    print(f'Wrote {OUT_HTML}  ({len(events)} races: {count}; '
          f'{int((walks.groupby("date").size() > 0).sum())} with walks)')


if __name__ == '__main__':
    main()
