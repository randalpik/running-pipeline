// Race Paces tab: legend and hover outline on the REAL built page.
//
// The legend is the shared .rp-legend tree and must show every event's name
// in full — the rail is sized for the longest row, never an ellipsis, also
// when a short window gives the legend a scrollbar. The hover outline is made
// of copies of the hovered race's drawn SVG: solid lines only (the dotted
// walk bridges are not outlined), gone again when the cursor leaves. A hovered
// race keeps the tooltip while the cursor stays within reach of its line,
// even with another race's line closer; neither view draws markers.
//
// Needs `python -m src.coros.long_efforts && python src/plots/plot_long_efforts.py`
// first; skips when the page is absent.

import { test, expect, Page } from '@playwright/test';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

const here = path.dirname(fileURLToPath(import.meta.url));
const PAGE = path.resolve(here, '../../output/race_paces.html');

test.skip(!fs.existsSync(PAGE), 'output/race_paces.html not built');

async function ready(page: Page, height = 900) {
  await page.setViewportSize({ width: 1600, height });
  await page.goto('file://' + PAGE);
  await page.waitForFunction(() => {
    const gd = document.querySelector('.plotly-graph-div') as any;
    return gd && gd._fullLayout && gd._fullLayout._size && gd.data;
  });
  await page.waitForTimeout(700);
}

// Visible legend rows whose content runs past the legend's usable width.
const cutOff = (page: Page) => page.evaluate(() => {
  const legend = document.getElementById('le-legend')!;
  const box = legend.getBoundingClientRect();
  const edge = box.left + legend.clientLeft + legend.clientWidth;
  const bad: string[] = [];
  legend.querySelectorAll('.legend-item, .legend-title').forEach((row) => {
    const el = row as HTMLElement;
    if (!el.offsetParent) return;
    const last = (el.lastElementChild as HTMLElement).getBoundingClientRect();
    const life = el.querySelector('.legend-life') as HTMLElement;
    if (last.right > edge + 0.5 || life.scrollWidth > life.clientWidth) {
      bad.push(el.innerText.replace(/\n/g, ' '));
    }
  });
  return { bad, sideways: legend.scrollWidth > legend.clientWidth };
});

// Screen position of a race's drawn curve point at a mile.
const curvePoint = (page: Page, date: string, mile: number) =>
  page.evaluate(([d, mi]) => {
    const gd = document.querySelector('.plotly-graph-div') as any;
    const ev = (window as any).__PLOT_LE.events.find((e: any) => e.date === d);
    const j = ev.cx.findIndex((v: number) => v >= (mi as number));
    const fl = gd._fullLayout, r = gd.getBoundingClientRect();
    return { x: r.left + fl.xaxis._offset + fl.xaxis.c2p(ev.cx[j]),
             y: r.top + fl.yaxis._offset + fl.yaxis.c2p(ev.craw[j] / 60) };
  }, [date, mile] as [string, number]);

for (const height of [900, 560]) {
  test(`legend rows show in full, both arrangements (window ${height}px tall)`,
       async ({ page }) => {
    await ready(page, height);
    expect(await cutOff(page)).toEqual({ bad: [], sideways: false });
    await page.selectOption('#cb-select', 'recency');
    await page.waitForTimeout(500);
    expect(await cutOff(page)).toEqual({ bad: [], sideways: false });
  });
}

test('a city with one race is a plain row; a title toggles its city', async ({ page }) => {
  await ready(page);
  await expect(page.locator('#le-legend .legend-singleton')).toHaveCount(0);
  const hidden = () => page.evaluate(() => {
    const gd = document.querySelector('.plotly-graph-div') as any;
    return gd.data.filter((t: any) => t.meta && t.meta.role === 'effort'
                                      && t.visible === 'legendonly').length;
  });
  const title = page.locator('#le-legend .legend-title').first();
  const size = await title.locator('xpath=..').locator('.legend-item').count();
  expect(size).toBeGreaterThan(1);
  await title.click();
  await page.waitForTimeout(400);
  expect(await hidden()).toBe(size);
  await expect(title.locator('xpath=..').locator('.legend-item.hidden')).toHaveCount(size);
  await title.click();
  await page.waitForTimeout(400);
  expect(await hidden()).toBe(0);
});

for (const mode of ['location', 'temp']) {
  test(`hover outlines the solid line only, and clears (${mode})`, async ({ page }) => {
    await ready(page);
    await page.selectOption('#cb-select', mode);
    await page.click('#le-view-curve');
    await page.waitForTimeout(900);
    // A race with walks: its dotted bridges must stay out of the outline.
    const date = await page.evaluate(() =>
      (window as any).__PLOT_LE.events.find(
        (e: any) => e.cwalk.some((v: number) => v)).date);
    const at = await curvePoint(page, date, 10);
    await page.mouse.move(at.x, at.y);
    await page.waitForTimeout(300);
    const parts = await page.evaluate(() => {
      const paths = Array.from(document.querySelectorAll('.le-outline path')) as SVGPathElement[];
      return { lines: paths.length,
               dotted: paths.filter((p) => p.style.strokeDasharray
                                           && p.style.strokeDasharray !== 'none').length };
    });
    expect(parts.lines).toBeGreaterThan(0);
    expect(parts.dotted).toBe(0);
    await page.mouse.move(5, 5);
    await page.waitForTimeout(300);
    await expect(page.locator('.le-outline')).toHaveCount(0);
  });
}

test('a hovered line keeps the tooltip until the cursor leaves its reach', async ({ page }) => {
  await ready(page);
  await page.click('#le-view-curve');
  await page.waitForTimeout(700);
  await expect(page.locator('.scatterlayer .point')).toHaveCount(0);
  // Two races whose curves run 5-9 px apart somewhere, with no third race
  // nearer to the second one there: on A, then onto B, then well clear of A.
  const spot = await page.evaluate(() => {
    const gd = document.querySelector('.plotly-graph-div') as any;
    const E = (window as any).__PLOT_LE.events;
    const fl = gd._fullLayout, r = gd.getBoundingClientRect();
    const X = (v: number) => r.left + fl.xaxis._offset + fl.xaxis.c2p(v);
    const Y = (s: number) => r.top + fl.yaxis._offset + fl.yaxis.c2p(s / 60);
    for (let j = 100; j < 900; j += 5) {
      for (let a = 0; a < E.length; a++) {
        for (let b = 0; b < E.length; b++) {
          if (a === b || E[a].cwalk[j] || E[b].cwalk[j]) continue;
          const gap = Math.abs(Y(E[a].craw[j]) - Y(E[b].craw[j]));
          if (gap < 5 || gap > 9) continue;
          return { x: X(E[a].cx[j]), ya: Y(E[a].craw[j]), yb: Y(E[b].craw[j]),
                   a: E[a].date, b: E[b].date };
        }
      }
    }
    return null;
  });
  expect(spot).not.toBeNull();
  const tip = page.locator('.rp-tooltip').first();
  await page.mouse.move(spot!.x, spot!.ya);
  await page.waitForTimeout(300);
  await expect(tip).toContainText(spot!.a);
  // Exactly on B's line, still within A's reach: A keeps it.
  await page.mouse.move(spot!.x, spot!.yb, { steps: 3 });
  await page.waitForTimeout(300);
  await expect(tip).toContainText(spot!.a);
  // Out and back in on B's line: now B takes it.
  await page.mouse.move(5, 5);
  await page.waitForTimeout(300);
  await page.mouse.move(spot!.x, spot!.yb);
  await page.waitForTimeout(300);
  await expect(tip).toContainText(spot!.b);
});
