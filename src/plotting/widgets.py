"""Tiny HTML primitives for plot overlay UIs.

Each function returns plain HTML built from the shared ``.rp-*`` classes
in ``_scaffold/base.css``. There is **no inline ``<style>``, no inline
``<script>``, no f-string brace soup**. Plot scripts use these to build
the structural skeleton; live behavior comes from the co-located
``<plot>.js`` file picking up the well-known ``id`` and ``data-*``
attributes.

Convention: helpers do not escape values. Plot scripts must pre-escape
any user-derived content (today there is none — every label is a
hardcoded constant or a number formatted in Python).
"""
from __future__ import annotations

from html import escape
from typing import Iterable, Optional, Sequence


def sidebar(
    overlay_id: str,
    *,
    body: str,
    anchor: str = 'below-legend',
    compact: bool = False,
    width_px: Optional[int] = None,
    top_px: Optional[int] = None,
    right_px: Optional[int] = None,
    extra_attrs: str = '',
) -> str:
    """Fixed-position right-rail panel.

    ``overlay_id`` becomes the element ``id`` (used by the plot's JS to
    bind handlers). ``body`` is the inner HTML — typically built from
    other widget helpers + small plot-specific bits.

    ``anchor='below-legend'`` opts the panel into the
    ``overlay_anchor.js`` flow that positions it just below the Plotly
    legend; pass ``anchor=''`` to disable. ``compact`` swaps to the
    smaller-padding variant used for secondary panels (e.g.,
    training_quality's route-offset table).

    ``width_px`` pins the sidebar's width via an inline style. The
    same value is what plots pass to ``right_margin_for_anchored_box``
    so the plot reserves matching room — keeping width as a single
    Python int avoids drift between the two.

    ``top_px`` / ``right_px`` set static positioning for sidebars that
    are NOT legend-anchored (pass ``anchor=''`` together with these).
    """
    classes = 'rp-sidebar'
    if compact:
        classes += ' rp-sidebar-compact'
    anchor_attr = f' data-rp-anchor="{anchor}"' if anchor else ''
    style_parts = []
    if width_px is not None:
        style_parts.append(f'width: {width_px}px')
    if top_px is not None:
        style_parts.append(f'top: {top_px}px')
    if right_px is not None:
        style_parts.append(f'right: {right_px}px')
    style = f' style="{"; ".join(style_parts)}"' if style_parts else ''
    extra = f' {extra_attrs}' if extra_attrs else ''
    return (
        f'<div id="{overlay_id}" class="{classes}"{anchor_attr}{style}{extra}>\n'
        f'{body}\n'
        f'</div>'
    )


def title(text: str) -> str:
    return f'<div class="rp-sidebar-title">{text}</div>'


def subtitle(text: str) -> str:
    return f'<div class="rp-sidebar-sub">{text}</div>'


def divider() -> str:
    return '<div class="rp-sidebar-divider"></div>'


def button_row(
    buttons: Sequence[tuple],
    *,
    pill: bool = False,
) -> str:
    """Row of buttons.

    ``buttons`` is a sequence of ``(button_id, label)`` or
    ``(button_id, label, attrs_dict)`` tuples. Each button gets the
    ``rp-btn`` class (default, outlined) or ``rp-btn-pill`` (set
    ``pill=True`` for borderless toggle bars).

    Active state is set client-side by the plot's JS adding the
    ``is-active`` class — keep it out of static HTML so the CSS class
    system stays the single source of truth.
    """
    btn_class = 'rp-btn-pill' if pill else 'rp-btn'
    parts = []
    for entry in buttons:
        if len(entry) == 2:
            bid, label = entry
            extra = ''
        else:
            bid, label, attrs = entry
            extra = ''.join(f' {k}="{v}"' for k, v in attrs.items())
        parts.append(
            f'<button id="{bid}" class="{btn_class}"{extra}>{label}</button>'
        )
    return '<div class="rp-btn-row">\n  ' + '\n  '.join(parts) + '\n</div>'


def toggle_bar(
    overlay_id: str,
    buttons: Sequence[tuple],
    *,
    default_id: Optional[str] = None,
) -> str:
    """Top-right pill toggle group (scope/mode selector).

    Differs from ``button_row(pill=True)`` only in the outer wrapper:
    a ``.rp-toggle-bar`` panel positioned fixed top-right.

    ``buttons`` entries are ``(value, label)`` — ``value`` is what
    handlers read via ``data-value=...``. ``default_id`` is the
    ``value`` of the initially-active button.
    """
    parts = []
    for value, label in buttons:
        active = ' is-active' if value == default_id else ''
        parts.append(
            f'<button class="rp-btn-pill{active}" '
            f'data-value="{value}">{label}</button>'
        )
    inner = '\n  '.join(parts)
    return (
        f'<div id="{overlay_id}" class="rp-toggle-bar">\n  '
        f'{inner}\n</div>'
    )


def search_box(
    overlay_id: str,
    *,
    placeholder: str = '',
    count_id: Optional[str] = None,
) -> str:
    """Fixed top-right free-text search field.

    Same screen position as ``toggle_bar`` (``.rp-search`` shares the
    top-right chrome). ``type="search"`` gives the native clear (✕)
    control. The plot's JS binds an ``input`` listener via the
    ``overlay_id``.

    ``count_id`` adds a ``.rp-search-count`` span left of the input —
    an empty slot the plot's JS fills with a live result count.
    """
    ph = f' placeholder="{escape(placeholder)}"' if placeholder else ''
    count = (f'  <span id="{count_id}" class="rp-search-count"></span>\n'
             if count_id else '')
    return (
        f'<div id="{overlay_id}" class="rp-search">\n'
        f'{count}'
        f'  <input type="search"{ph} autocomplete="off" spellcheck="false">\n'
        f'</div>'
    )


def select(
    select_id: str,
    options: Sequence[tuple],
    *,
    data_attr: str,
    selected: Optional[str] = None,
    label: Optional[str] = None,
) -> str:
    """Dropdown (``<select class="rp-select">``).

    ``options`` entries are ``(value, label)``. ``data_attr`` becomes
    ``data-<data_attr>`` on the element so JS can route the change event
    without depending on the id. ``selected`` is the initially-chosen
    value.

    Used where a pill ``toggle_bar`` would be too wide — eight mutually
    exclusive choices inside a narrow sidebar. ``label`` puts a caption to
    the left of the dropdown on the same line (a box wide enough for both).
    """
    opts = []
    for value, text in options:
        sel = ' selected' if value == selected else ''
        opts.append(f'  <option value="{value}"{sel}>{text}</option>')
    body = '\n'.join(opts)
    control = (
        f'<select id="{select_id}" class="rp-select" data-{data_attr}>\n'
        f'{body}\n'
        f'</select>'
    )
    if label is None:
        return control
    return (f'<label class="rp-select-row"><span>{label}</span>\n'
            f'{control}\n</label>')


def _tick_marks(ticks: Sequence[tuple]) -> str:
    # End labels carry data-at instead of an inline `left`: the CSS pins them
    # to the bar's edges, and an inline `left: 100%` would win over that
    # stylesheet rule (inline beats selector) and push the label off the
    # sidebar's clipped right edge.
    marks = []
    for pos, label in ticks:
        pos = float(pos)
        if pos <= 0.0:
            marks.append(f'<span data-at="0">{label}</span>')
        elif pos >= 1.0:
            marks.append(f'<span data-at="1">{label}</span>')
        else:
            marks.append(f'<span style="left: {100.0 * pos:.4g}%">{label}</span>')
    return "".join(marks)


def gradient_rows(strips: Sequence[dict]) -> str:
    """Stacked labelled gradient bars (one per ``{title, gradient, ticks}``
    dict) for a legend that superimposes several ramps. Mirrored by
    ``renderStack`` in ``_scaffold/color_by.js``."""
    return "".join(
        f'<div class="rp-gradient-row">'
        f'<span class="rp-gradient-label">{st["title"]}</span>'
        f'<div><div class="rp-gradient-bar" style="background: {st["gradient"]}"></div>'
        f'<div class="rp-gradient-ticks">{_tick_marks(st["ticks"])}</div></div>'
        f'</div>'
        for st in strips)


def gradient_strip(
    strip_id: str,
    *,
    title_text: str,
    gradient: str,
    ticks: Sequence[tuple],
    stack_id: str | None = None,
    stack_html: str = '',
    stacked: bool = False,
    hidden: bool = False,
) -> str:
    """Horizontal colour-gradient legend with labels along it.

    ``gradient`` is a CSS ``linear-gradient(...)`` value (build it with
    ``plotting.gradients.css_gradient`` so the stop positions come from
    the anchor values). ``ticks`` are ``(position_fraction, label)``
    pairs, 0.0 = left edge, 1.0 = right edge; positions between the ends
    are what lets the solar strip mark Dawn and Dusk at 25% / 75%.

    The ids on the three parts let a plot's JS re-point all of them when
    the encoded variable changes. ``stack_id`` adds a container for a
    multi-ramp legend (``gradient_rows``) under the same title; ``stacked``
    shows it instead of the single bar at load. ``hidden`` ships the whole
    strip undisplayed, for a default encoding that has nothing to key
    (a categorical one the plot's legend already names).
    """
    single = ' style="display:none"' if stacked else ''
    stack = ''
    if stack_id:
        hide = '' if stacked else ' style="display:none"'
        stack = f'  <div id="{stack_id}"{hide}>{stack_html}</div>\n'
    gone = ' style="display:none"' if hidden else ''
    bar_style = f'background: {gradient}' + ('; display:none' if stacked else '')
    return (
        f'<div id="{strip_id}" class="rp-gradient"{gone}>\n'
        f'  <div class="rp-sidebar-title" id="{strip_id}-title"'
        f' style="font-size:11px; margin-bottom:5px">{title_text}</div>\n'
        f'  <div class="rp-gradient-bar" id="{strip_id}-bar"'
        f' style="{bar_style}"></div>\n'
        f'  <div class="rp-gradient-ticks" id="{strip_id}-ticks"{single}>'
        f'{_tick_marks(ticks)}</div>\n'
        f'{stack}'
        f'</div>'
    )


def checkbox_rows(
    items: Iterable[tuple],
    *,
    data_attr: str,
    checked: bool = True,
) -> str:
    """Stack of labeled checkbox rows.

    ``items`` is an iterable of ``(value, label)`` or
    ``(value, label, meta)`` tuples. ``meta``, if present, is rendered
    as a small grey suffix (e.g., a count or β value).

    ``data_attr`` becomes ``data-<data_attr>="<value>"`` on each
    checkbox so JS can route the toggle. ``checked`` sets the initial
    state of every row.
    """
    rows = []
    chk = ' checked' if checked else ''
    for entry in items:
        if len(entry) == 2:
            value, label = entry
            meta_html = ''
        else:
            value, label, meta = entry
            meta_html = f' <span class="rp-row-meta">{meta}</span>'
        rows.append(
            f'<label class="rp-row">'
            f'<input type="checkbox" data-{data_attr}="{value}"{chk}>'
            f' {label}{meta_html}</label>'
        )
    return '\n'.join(rows)


def table(
    headers: Sequence[str],
    rows: Sequence[Sequence],
    *,
    align: Optional[Sequence[Optional[str]]] = None,
) -> str:
    """Compact zebra-striped coefficient table.

    ``align`` is a per-column list of ``'left'`` / ``'right'`` /
    ``'center'`` / ``None``. ``'right'``-aligned columns get the
    ``num`` class so the CSS handles the alignment (and the
    monospace-friendly padding).
    """
    align_cols: list[Optional[str]] = list(align) if align else [None] * len(headers)

    def _cell_class(a):
        return ' class="num"' if a == 'right' else ''

    def _th_style(a):
        return ' style="text-align:right"' if a == 'right' else ''

    head = '<tr>' + ''.join(
        f'<th{_th_style(a)}>{h}</th>' for h, a in zip(headers, align_cols)
    ) + '</tr>'
    body_rows = []
    for row in rows:
        if len(row) == 1:
            # Single-cell row spans every column — for entries whose value is
            # an expression rendered inside the cell (e.g. a rate formula on
            # its own right-aligned line) rather than a separate column.
            cells = f'<td colspan="{len(headers)}">{row[0]}</td>'
        else:
            cells = ''.join(
                f'<td{_cell_class(a)}>{c}</td>'
                for c, a in zip(row, align_cols)
            )
        body_rows.append(f'<tr>{cells}</tr>')
    return (
        '<table class="rp-table">\n'
        f'  <thead>{head}</thead>\n'
        f'  <tbody>{"".join(body_rows)}</tbody>\n'
        '</table>'
    )


def stats_footer(lines: Sequence[str]) -> str:
    """Small footer block at the bottom of a sidebar.

    ``lines`` is rendered with ``<br>`` separators inside a single
    ``.rp-sidebar-stats`` div.
    """
    return (
        '<div class="rp-sidebar-stats">\n'
        + '<br>\n'.join(lines)
        + '\n</div>'
    )


# ---------- Legend tree (.rp-legend) ----------
# The custom HTML legend of the Locations tab, shared: a bold group title
# with indented children, one-line singletons, a colour box per row. Rows
# carry ``data-trace-idx`` (the Plotly trace they show and hide); the plot's
# own JS binds the clicks. Position and size are the plot's (its own CSS, on
# the legend's id); everything else is ``.rp-legend`` in base.css.

def _legend_lead(text: str) -> str:
    return (f'<span class="legend-singleton-prefix">'
            f'<b class="legend-singleton-state">{text}</b>'
            f'<span class="legend-singleton-dot">·</span>'
            f'</span>')


def _legend_box(color: str) -> str:
    return f'<span class="legend-box" style="background:{color}"></span>'


def _attrs(attrs: str) -> str:
    return f' {attrs}' if attrs else ''


def legend_tree(legend_id: str, body: str) -> str:
    """The legend panel around ``legend_group`` / ``legend_block`` /
    ``legend_singleton`` rows."""
    return (f'<div id="{legend_id}" class="rp-legend">'
            f'<div class="legend-inner">{body}</div></div>')


def legend_group(key: str, lead: str, meta: str, rows: str, *,
                 attrs: str = '') -> str:
    """A titled group: bold ``lead``, muted ``meta``, then its
    ``legend_item(grouped=True)`` rows. The title toggles all of them."""
    return (f'<div class="legend-group" data-group-key="{key}"{_attrs(attrs)}>'
            f'<div class="legend-title">{_legend_lead(lead)}'
            f'<span class="legend-life">{meta}</span></div>'
            f'{rows}</div>')


def legend_block(rows: str, *, attrs: str = '') -> str:
    """Untitled rows (``legend_item`` without ``grouped``)."""
    return f'<div class="legend-block"{_attrs(attrs)}>{rows}</div>'


def legend_item(trace_idx: int, color: str, name: str, meta: str, *,
                grouped: bool = False, chevron: Optional[bool] = False) -> str:
    """One row: colour box, name, muted ``meta``. ``chevron`` True draws the
    expand arrow, False an empty spacer of the same width (rows with and
    without a sub-list stay aligned), None nothing."""
    cls = 'legend-item' + (' grouped' if grouped else '')
    chev = ('' if chevron is None
            else '<span class="chev expandable">▶</span>' if chevron
            else '<span class="chev"></span>')
    return (f'<div class="{cls}" data-trace-idx="{trace_idx}">'
            f'{chev}{_legend_box(color)}'
            f'<span class="legend-name">{name}</span>'
            f'<span class="legend-life">{meta}</span></div>')


def legend_singleton(trace_idx: int, lead: str, color: str, name: str,
                     meta: str, *, attrs: str = '') -> str:
    """A group of one, compressed to a line: the group's bold ``lead``, then
    the row itself."""
    return (f'<div class="legend-singleton" data-trace-idx="{trace_idx}"'
            f'{_attrs(attrs)}>'
            f'{_legend_lead(lead)}{_legend_box(color)}'
            f'<span class="legend-name">{name}</span>'
            f'<span class="legend-life">{meta}</span></div>')


def detail_row(label: str, value: str) -> str:
    """Label/value pair inside a sidebar ``<details>`` block.

    Renders ``<b>{label}</b> {value}`` — both passed through as HTML
    so callers can include subscripts, math symbols, etc.
    """
    return f'<div class="rp-detail-row"><b>{label}</b>{value}</div>'


def noteworthy(text: str) -> str:
    return f'<div class="rp-sidebar-noteworthy">{text}</div>'


def js_globals(values: dict) -> str:
    """Serialize Python values as ``window.__PLOT_*`` globals.

    Keys map to JS global names without the ``__PLOT_`` prefix:
    ``js_globals({'BINS': [...]})`` produces
    ``window.__PLOT_BINS = [...];``. The plot's sibling .js file reads
    these at startup. Use this instead of interpolating values into
    the JS source.
    """
    import json as _json
    parts = []
    for key, value in values.items():
        payload = _json.dumps(value, separators=(',', ':'), default=str)
        parts.append(f'window.__PLOT_{key} = {payload};')
    return '<script>\n' + '\n'.join(parts) + '\n</script>'
