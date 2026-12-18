// Regression net for the Recovery view switch
// (src/plots/make_recovery_plots.{py,js,css}).
//
// Recovery is one panel with two views, switched by the "5K fitness"
// checkbox in the sidebar's Baseline group: unchecked (default) = absolute
// pace against the 5K-fitness curve, checked = residual against a flat zero.
//
// Drives the REAL built page, so it needs
// `python src/plots/make_recovery_plots.py` to have run; it skips (not
// fails) when output/recovery_pace.html is absent.
//
// Invariants:
//   1. First paint is the absolute view, and its y axis is AXIS_ABS; checking
//      5K fitness swaps the points, the trend, the gold line (to a flat
//      zero) and the y axis (to AXIS_RESID); unchecking restores all four.
//   2. Era trend is the last Baseline row, is hidden in the absolute view,
//      and does nothing there — but keeps its checked state, so the residual
//      view comes back with it applied.
//   3. All / None act on the per-run factors only. The Baseline rows (5K
//      fitness, Era trend) are a different category: neither button changes
//      them, so neither changes the view.
//   4. A hide filter survives a view switch.
//   5. Double-click resets the y axis to the home range OF THE VIEW SHOWN:
//      the view switch declares its range to _scaffold/zoom_home.js
//      (window.rpHome.set). zoom_home.spec.ts covers the mechanism on every
//      page; this is the round trip through both Recovery views.

import { test, expect, Page } from '@playwright/test';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

const here = path.dirname(fileURLToPath(import.meta.url));
const PAGE = path.resolve(here, '../../output/recovery_pace.html');

const FITNESS = '#norm-filter input[data-factor="fitness"]';
const ERA = '#norm-filter input[data-factor="era"]';

async function ready(page: Page) {
  await page.goto('file://' + PAGE);
  await page.waitForFunction(() => {
    const gd = document.querySelector('.plotly-graph-div') as any;
    return gd && gd._fullLayout && gd._fullLayout._size
        && gd.data.some((t: any) => t.meta && t.meta.role === 'points');
  });
}

// Everything a view switch is supposed to move, read fresh each call.
function state(page: Page) {
  return page.evaluate(() => {
    const gd = document.querySelector('.plotly-graph-div') as any;
    const W = window as any;
    const by = (role: string) =>
      gd.data.find((t: any) => t.meta && t.meta.role === role);
    const arr = (y: any) => Array.from(y._inputArray || y) as (number | null)[];
    const pts = by('points');
    const y = arr(pts.y);
    const ya = gd._fullLayout.yaxis;
    const era = document.querySelector(
      '#norm-filter input[data-factor="era"]') as HTMLInputElement | null;
    const same = (a: number[], b: number[]) =>
      a.length === b.length && a.every((v, i) => Math.abs(v - b[i]) < 1e-9);
    const sum = (a: (number | null)[]) =>
      a.reduce((s: number, v) => s + (v == null ? 0 : v), 0);
    return {
      nTraces: gd.data.length,
      title: ya.title.text as string,
      isAbsAxis: same(ya.range, W.__PLOT_AXIS_ABS.range),
      isResidAxis: same(ya.range, W.__PLOT_AXIS_RESID.range),
      range: ya.range.slice() as number[],
      xRange: gd._fullLayout.xaxis.range.join('|') as string,
      ySum: sum(y),
      nNull: y.filter(v => v == null).length,
      isRawPace: y.every((v, i) => v === pts.meta.raw_pace[i]),
      isRawResid: y.every((v, i) => v === pts.meta.raw_resid[i]),
      refFlatZero: arr(by('reference').y).every(v => v === 0),
      refIsCs: same(arr(by('reference').y) as number[],
                    by('reference').meta.cs_y),
      trendSum: sum(arr(by('trend').y)),
      factors: [...document.querySelectorAll(
        '#norm-filter input[data-mode="norm"]')]
        .map(c => (c as HTMLInputElement).dataset.factor),
      factorsChecked: [...document.querySelectorAll(
        '#norm-filter input[data-mode="norm"]')]
        .filter(c => (c as HTMLInputElement).checked).length,
      baseline: [...document.querySelectorAll(
        '#norm-filter input[data-mode="baseline"]')]
        .map(c => (c as HTMLInputElement).dataset.factor),
      eraDisplay: era ? getComputedStyle(era.closest('label')!).display : null,
      eraChecked: era ? era.checked : null,
      ttResidSum: W.__TT_DATA.sessions.reduce(
        (s: number, r: any) => s + (r.resid == null ? 0 : r.resid), 0),
    };
  });
}

async function plotCentre(page: Page) {
  return page.evaluate(() => {
    const gd = document.querySelector('.plotly-graph-div') as any;
    const s = gd._fullLayout._size;
    const r = gd.getBoundingClientRect();
    return { x: r.left + s.l + s.w / 2, y: r.top + s.t + s.h / 2 };
  });
}

async function dragZoom(page: Page) {
  const c = await plotCentre(page);
  await page.mouse.move(c.x - 150, c.y - 80);
  await page.mouse.down();
  await page.mouse.move(c.x + 100, c.y + 60, { steps: 8 });
  await page.mouse.up();
  await page.waitForTimeout(400);
}

test.describe('recovery view switch', () => {
  test.skip(!fs.existsSync(PAGE),
    'output/recovery_pace.html not built — run make_recovery_plots.py first');

  test('5K fitness swaps points, trend, gold line and y axis', async ({ page }) => {
    await ready(page);
    const abs = await state(page);
    expect(abs.nTraces).toBe(3);                   // reference, trend, points
    expect(abs.baseline[0]).toBe('fitness');
    // Baseline rows are not per-run factors: they sit outside the All/None group.
    expect(abs.factors).not.toContain('fitness');
    expect(abs.factors).not.toContain('era');
    expect(await page.isChecked(FITNESS)).toBe(false);
    expect(abs.isAbsAxis).toBe(true);
    expect(abs.title).toContain('pace');
    expect(abs.isRawPace).toBe(true);
    expect(abs.refIsCs).toBe(true);

    await page.check(FITNESS);
    await page.waitForTimeout(400);
    const res = await state(page);
    expect(res.isResidAxis).toBe(true);
    expect(res.title).toContain('Residual');
    expect(res.isRawResid).toBe(true);
    expect(res.refFlatZero).toBe(true);
    expect(res.trendSum).not.toBe(abs.trendSum);
    expect(res.xRange).toBe(abs.xRange);           // x untouched by the switch

    await page.uncheck(FITNESS);
    await page.waitForTimeout(400);
    const back = await state(page);
    expect(back.isAbsAxis).toBe(true);
    expect(back.isRawPace).toBe(true);
    expect(back.refIsCs).toBe(true);
    expect(back.trendSum).toBeCloseTo(abs.trendSum, 6);
  });

  test('Era trend: last row, hidden and inert in absolute view, state retained',
      async ({ page }) => {
    await ready(page);
    const abs = await state(page);
    test.skip(abs.eraChecked === null, 'no Era trend factor on this profile');
    expect(abs.baseline[abs.baseline.length - 1]).toBe('era');
    expect(abs.eraDisplay).toBe('none');

    await page.check(FITNESS);
    await page.waitForTimeout(400);
    const res = await state(page);
    expect(res.eraDisplay).not.toBe('none');
    await page.check(ERA);
    await page.waitForTimeout(400);
    const resEra = await state(page);
    expect(resEra.ySum).not.toBe(res.ySum);        // era moved the residuals

    // Back to absolute: row hidden, still checked, and nothing it touches
    // moved — the points and the tooltip's residual rows match a page where
    // era was never on.
    await page.uncheck(FITNESS);
    await page.waitForTimeout(400);
    const absEra = await state(page);
    expect(absEra.eraDisplay).toBe('none');
    expect(absEra.eraChecked).toBe(true);
    expect(absEra.isRawPace).toBe(true);
    expect(absEra.ttResidSum).toBeCloseTo(abs.ttResidSum, 6);

    // And the setting returns with the residual view.
    await page.check(FITNESS);
    await page.waitForTimeout(400);
    const again = await state(page);
    expect(again.eraDisplay).not.toBe('none');
    expect(again.eraChecked).toBe(true);
    expect(again.ySum).toBeCloseTo(resEra.ySum, 6);
  });

  test('All / None move the per-run factors only, never the Baseline rows',
      async ({ page }) => {
    await ready(page);
    const start = await state(page);
    test.skip(start.factors.length === 0, 'no per-run factors on this profile');

    // Absolute view: All checks every factor and moves the points, but
    // leaves 5K fitness (and the hidden Era trend) alone — still absolute.
    await page.click('#nf-norm-all');
    await page.waitForTimeout(400);
    const all = await state(page);
    expect(all.factorsChecked).toBe(all.factors.length);
    expect(all.ySum).not.toBe(start.ySum);
    expect(await page.isChecked(FITNESS)).toBe(false);
    expect(all.isAbsAxis).toBe(true);
    if (all.eraChecked !== null) expect(all.eraChecked).toBe(false);

    // Residual view with Era trend on: None clears the factors and nothing
    // else — the view and the era setting both stay.
    await page.check(FITNESS);
    await page.waitForTimeout(400);
    if (all.eraChecked !== null) await page.check(ERA);
    await page.waitForTimeout(400);
    await page.click('#nf-norm-none');
    await page.waitForTimeout(400);
    const none = await state(page);
    expect(none.factorsChecked).toBe(0);
    expect(await page.isChecked(FITNESS)).toBe(true);
    expect(none.isResidAxis).toBe(true);
    if (none.eraChecked !== null) {
      expect(none.eraChecked).toBe(true);
      expect(none.eraDisplay).not.toBe('none');
    }
  });

  test('a hide filter survives the view switch', async ({ page }) => {
    await ready(page);
    const filter = page.locator('#norm-filter input[data-mode="filter"]').first();
    test.skip(await filter.count() === 0, 'no hide filters on this profile');
    await filter.check();
    await page.waitForTimeout(400);
    const abs = await state(page);
    expect(abs.nNull).toBeGreaterThan(0);

    await page.check(FITNESS);
    await page.waitForTimeout(400);
    const res = await state(page);
    expect(res.nNull).toBe(abs.nNull);
    expect(res.isResidAxis).toBe(true);
  });

  test('double-click resets y to the home range of the view shown', async ({ page }) => {
    await ready(page);
    const c = await plotCentre(page);

    await page.check(FITNESS);
    await page.waitForTimeout(400);
    await dragZoom(page);
    expect((await state(page)).isResidAxis).toBe(false);   // zoomed
    await page.mouse.dblclick(c.x, c.y);
    await page.waitForTimeout(600);
    expect((await state(page)).isResidAxis).toBe(true);

    await page.uncheck(FITNESS);
    await page.waitForTimeout(400);
    await dragZoom(page);
    expect((await state(page)).isAbsAxis).toBe(false);     // zoomed
    await page.mouse.dblclick(c.x, c.y);
    await page.waitForTimeout(600);
    expect((await state(page)).isAbsAxis).toBe(true);
  });
});
