// Regression net for the double-click zoom reset
// (src/plotting/_scaffold/zoom_home.js + config.doubleClick=false in
// src/plotting/render.py).
//
// Plotly's own double-click is off on every page; zoom_home.js restores each
// axis's HOME range instead — the range it shipped with, unless something
// declared another through window.rpHome.set (axis_pad.js's padded x-range,
// a view switch's y-range). Before this, a double-click at the default range
// moved nearly every page: a few px on the padded ones, the whole data
// extent on the rest (Long Runs' 1900 legend sentinel, the Race Distances
// lines beyond their window), and the wrong view's units on Training.
//
// Drives the REAL built pages, so each needs its plot script to have run; a
// page's tests skip (not fail) when its HTML is absent.
//
// Invariants, per page:
//   1. Two double-clicks at the default range move no axis.
//   2. Drag-zoom, then double-click, lands back on the default range.
// and for every control that moves an axis on purpose:
//   3. After the switch, 1 and 2 hold for the NEW view's range.
// plus:
//   4. The reset survives the mobile layout engine's Plotly.newPlot, which
//      clears gd.on bindings.
//
// Misc. Trends (staticPlot, its own zoom — see zoom.spec.ts) and the World
// Map (no cartesian axes) are outside this mechanism.

import { test, expect, Page } from '@playwright/test';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

const here = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(here, '../../output');
const file = (slug: string) => path.join(OUT, slug + '.html');

// `drag: false` = the plot area does not drag-zoom both axes the plain way
// (Locations pins y and snaps x to whole bars), so only invariant 1 applies.
const PAGES: { slug: string; drag?: boolean }[] = [
  { slug: 'race_pace_all' },
  { slug: 'race_pace_by_distance' },
  { slug: 'race_paces' },
  { slug: 'cs_timeline' },
  { slug: 'training_quality' },
  { slug: 'workouts' },
  { slug: 'long_runs' },
  { slug: 'recovery_pace' },
  { slug: 'annual' },
  { slug: 'shoes' },
  { slug: 'mileage_by_geography', drag: false },
];

// Controls that move an axis on purpose. Each must leave double-click
// returning to the range the control itself just set.
const SWITCHES: { slug: string; name: string; click: string; drag?: boolean }[] = [
  { slug: 'training_quality', name: 'Normalize off', click: '#tq-norm-cb' },
  { slug: 'recovery_pace', name: '5K fitness on',
    click: '#norm-filter input[data-factor="fitness"]' },
  { slug: 'race_paces', name: 'Half marathon',
    click: '#le-class .rp-btn-pill[data-value="half"]' },
  { slug: 'race_paces', name: '5K-split view',
    click: '#le-controls button[data-leview="k5"]' },
  { slug: 'annual', name: 'Average',
    click: '#annual-toggle .rp-btn-pill[data-value="avg"]' },
  { slug: 'mileage_by_geography', name: 'Monthly',
    click: '#geo-toggle .rp-btn-pill[data-value="month"]', drag: false },
];

async function ready(page: Page, slug: string) {
  await page.goto('file://' + file(slug));
  await page.waitForFunction(() => {
    const gd = document.querySelector('.plotly-graph-div') as any;
    return gd && gd._fullLayout && gd._fullLayout._size
        && (window as any).rpHome;
  });
  await page.waitForTimeout(700);   // axis_pad + any load-time relayout
}

type Axes = Record<string, { lo: number; hi: number; len: number }>;

// Every cartesian axis's range as numbers (dates -> epoch ms).
function axes(page: Page): Promise<Axes> {
  return page.evaluate(() => {
    const fl = (document.querySelector('.plotly-graph-div') as any)._fullLayout;
    const out: Record<string, { lo: number; hi: number; len: number }> = {};
    for (const k of Object.keys(fl)) {
      if (!/^[xy]axis\d*$/.test(k) || !fl[k] || !fl[k].range) continue;
      const a = fl[k];
      const num = (v: any) => a.type === 'date' ? +new Date(v) : +v;
      out[k] = { lo: num(a.range[0]), hi: num(a.range[1]), len: a._length };
    }
    return out;
  });
}

// Axes whose range differs between two snapshots by more than half a pixel.
function moved(a: Axes, b: Axes): string[] {
  const out: string[] = [];
  for (const k of Object.keys(a)) {
    if (!b[k]) { out.push(k + ' (gone)'); continue; }
    const span = Math.abs(a[k].hi - a[k].lo) || 1;
    const px = Math.max(Math.abs(b[k].lo - a[k].lo),
                        Math.abs(b[k].hi - a[k].hi)) / span * (a[k].len || 1);
    if (px > 0.5) out.push(`${k} (${px.toFixed(1)}px)`);
  }
  return out;
}

// Pixel rect of the first cartesian subplot.
function plotRect(page: Page) {
  return page.evaluate(() => {
    const gd = document.querySelector('.plotly-graph-div') as any;
    const fl = gd._fullLayout;
    const pi = fl._plots[fl._subplots.cartesian[0]];
    const r = gd.getBoundingClientRect();
    return { x: r.left + pi.xaxis._offset, y: r.top + pi.yaxis._offset,
             w: pi.xaxis._length, h: pi.yaxis._length };
  });
}

async function doubleClick(page: Page) {
  const r = await plotRect(page);
  await page.mouse.dblclick(r.x + r.w / 2, r.y + r.h / 2);
  await page.waitForTimeout(500);
}

async function dragZoom(page: Page) {
  const r = await plotRect(page);
  await page.mouse.move(r.x + r.w * 0.30, r.y + r.h * 0.30);
  await page.mouse.down();
  await page.mouse.move(r.x + r.w * 0.55, r.y + r.h * 0.60, { steps: 8 });
  await page.mouse.up();
  await page.waitForTimeout(500);
}

// Invariants 1 + 2 against whatever range the page is showing now.
async function expectHome(page: Page, drag: boolean) {
  const home = await axes(page);
  await doubleClick(page);
  expect(moved(home, await axes(page)), 'first double-click at home').toEqual([]);
  await doubleClick(page);
  expect(moved(home, await axes(page)), 'second double-click at home').toEqual([]);
  if (!drag) return;
  await dragZoom(page);
  expect(moved(home, await axes(page)).length, 'the drag must zoom')
    .toBeGreaterThan(0);
  await doubleClick(page);
  expect(moved(home, await axes(page)), 'double-click after a zoom').toEqual([]);
}

test.describe('double-click returns to the home range', () => {
  for (const { slug, drag } of PAGES) {
    test(slug, async ({ page }) => {
      test.skip(!fs.existsSync(file(slug)), `${slug}.html not built`);
      await ready(page, slug);
      await expectHome(page, drag !== false);
    });
  }
});

test.describe('a view switch moves the home range with it', () => {
  for (const { slug, name, click, drag } of SWITCHES) {
    test(`${slug} — ${name}`, async ({ page }) => {
      test.skip(!fs.existsSync(file(slug)), `${slug}.html not built`);
      await ready(page, slug);
      const before = await axes(page);
      const control = page.locator(click);
      test.skip(await control.count() === 0, `${click} not on this profile`);
      await control.click();
      await page.waitForTimeout(700);
      // A stale home fails here at the first double-click: it would pull the
      // axis back to the range of the view just left.
      const after = await axes(page);
      await expectHome(page, drag !== false);
      // The control really is one that moves an axis — otherwise this case
      // tests nothing the per-page loop doesn't.
      expect(moved(before, after).length, `${name} should move an axis`)
        .toBeGreaterThan(0);
    });
  }
});

test.describe('reset survives the mobile re-render', () => {
  // The landscape-phone envelope the shell gives a plot iframe: the mobile
  // layout engine re-renders the figure with Plotly.newPlot, which drops
  // every gd.on binding. A mouse works there too, which is all this needs.
  test.use({ viewport: { width: 880, height: 400 } });
  const slug = 'race_pace_by_distance';

  test(slug, async ({ page }) => {
    test.skip(!fs.existsSync(file(slug)), `${slug}.html not built`);
    await ready(page, slug);
    expect(await page.evaluate(() =>
      document.documentElement.classList.contains('rp-mobile'))).toBe(true);
    await expectHome(page, true);
  });
});
