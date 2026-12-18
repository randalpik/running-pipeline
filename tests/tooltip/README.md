# Tooltip layout tests

Headless regression net for the shared cursor tooltip
(`src/plotting/_scaffold/base.css` + `cursor_tooltip.js`). Catches the recurring
width bugs — lines clipped by the box edge, and the box sitting wider than its
content — in a real CSS layout engine, so they fail here instead of shipping.

The test loads the **real** scaffold files (no copies) into a blank page, calls
the exposed `window.__RP_TT_MEASURE(html)` for a battery of payloads, renders
the result exactly as the live tooltip does, and asserts three invariants per
payload: **no clip**, **box hugs its widest line**, **within [min, max] width**.
Add a payload to `FIXTURES` in `tooltip.spec.ts` whenever a new tooltip shape
appears.

## Run

```bash
cd tests/tooltip
npm install
npx playwright install chromium   # first run only
npm test
```

## What "verifiable" means here

Tooltip layout depends on real text wrapping and flexbox sizing — jsdom has no
layout engine, so only a browser can validate it. These tests are the contract:
if `measure()` in `cursor_tooltip.js` or the `.tt-inner` rules in `base.css`
regress, a fixture fails. To confirm the net actually works, revert the
`measure()` change to the old `ghost.getBoundingClientRect()` and watch the
long-decomposition / wrapped-list fixtures fail.

## recovery_view.spec.ts

Regression net for the Recovery tab's view switch — the "5K fitness"
checkbox in the sidebar's Baseline group, which flips the single panel between
absolute pace and residual (points, trend, gold line and y axis all swap; Era
trend hides but keeps its state; All/None move the per-run factors only;
double-click resets to the home range of the view shown). Drives the REAL built page, so it needs
`python src/plots/make_recovery_plots.py` to have run first; the spec skips
(not fails) when `output/recovery_pace.html` is absent.

## zoom_home.spec.ts

Regression net for the shared double-click zoom reset
(`_scaffold/zoom_home.js`; Plotly's own is switched off in `render.py`). Walks
every cartesian page: two double-clicks at the default range move nothing,
and drag-zoom then double-click lands back on it. Then the same after each
control that moves an axis on purpose (Training's normalize box, Recovery's
5K fitness, Race Paces' distance and view switches, Annual, Locations), and
once under the mobile re-render. **Add a row to `PAGES` for a new plot, and to
`SWITCHES` for any new control that relayouts an axis range.** Drives the REAL
built pages; a page's tests skip when its HTML is absent.

## zoom.spec.ts

Regression net for the Misc Trends drag-to-zoom (the `__rpZoomDragging`
tooltip-suppression guard + the drag/relayout/reset flow). Drives the REAL
built page, so it needs `python src/plots/plot_qualitative_trends.py` to have
run first; the spec skips (not fails) when `output/qualitative_trends.html`
is absent.
