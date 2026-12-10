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
// The distance switch (#le-class, the shared top-right pill bar) makes the
// page three plots: only the chosen distance's races are drawn, listed and
// hoverable, its axes fit its own races, and a race hidden at one distance is
// still hidden on coming back to it.
//
// Three views (mile splits / 5K splits / continuous), each with its own pace
// axis; Cumulative time puts all three on one time axis, every line running
// from the start to the race's official time, the hover reading the line
// that is drawn.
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

// The distances the page has, in switch order (one, and no switch, for a
// page with a single distance).
const distances = (page: Page) => page.evaluate(() => {
  const btns = Array.from(document.querySelectorAll('#le-class .rp-btn-pill'));
  return btns.length ? btns.map((b) => b.getAttribute('data-value')!)
                     : [(window as any).__PLOT_LE.klass as string];
});

async function pick(page: Page, cls: string) {
  const btn = page.locator(`#le-class [data-value="${cls}"]`);
  if (await btn.count()) await btn.click();
  await page.waitForTimeout(600);
}

// What is on screen: the dates of the races whose lines have points, the
// dates the legend lists, and the x-axis's right end.
const onScreen = (page: Page) => page.evaluate(() => {
  const gd = document.querySelector('.plotly-graph-div') as any;
  const E = (window as any).__PLOT_LE.events;
  const drawn = gd.data
    .filter((t: any) => t.meta && t.meta.role === 'effort' && t.x.length)
    .map((t: any) => E[t.meta.idx].date).sort();
  const listed = Array.from(document.querySelectorAll(
    '#le-legend .legend-item, #le-legend .legend-singleton'))
    .filter((el) => (el as HTMLElement).offsetParent)
    .map((el) => E[gd.data[+el.getAttribute('data-trace-idx')!].meta.idx].date)
    .sort();
  return { drawn, listed, xmax: gd._fullLayout.xaxis.range[1] as number };
});

for (const height of [900, 560]) {
  test(`legend rows show in full, both arrangements (window ${height}px tall)`,
       async ({ page }) => {
    await ready(page, height);
    for (const cls of await distances(page)) {
      await page.selectOption('#cb-select', 'location');
      await pick(page, cls);
      expect(await cutOff(page)).toEqual({ bad: [], sideways: false });
      await page.selectOption('#cb-select', 'recency');
      await page.waitForTimeout(500);
      expect(await cutOff(page)).toEqual({ bad: [], sideways: false });
    }
  });
}

test('the distance switch shows one distance at a time', async ({ page }) => {
  await ready(page);
  const all = await distances(page);
  test.skip(all.length < 2, 'one distance: no switch');
  const E = await page.evaluate(() => (window as any).__PLOT_LE.events.map(
    (e: any) => ({ date: e.date, cls: e.cls,
                   // The last point each view draws: a whole split's end, or
                   // the curve's finish.
                   last: { mile: e.mile[e.mwhole - 1], k5: e.kx[e.kwhole - 1],
                           curve: e.mile[e.mile.length - 1] } })));
  for (const view of ['mile', 'k5', 'curve']) {
    await page.click(`#le-view-${view}`);
    for (const cls of all) {
      await pick(page, cls);
      await expect(page.locator('#le-class .is-active')).toHaveAttribute('data-value', cls);
      const own = E.filter((e: any) => e.cls === cls);
      const want = own.map((e: any) => e.date).sort();
      const got = await onScreen(page);
      expect(got.drawn).toEqual(want);
      expect(got.listed).toEqual(want);
      // The axis fits this distance's races, not the longest on the page.
      const far = Math.max(...own.map((e: any) => e.last[view]));
      expect(got.xmax).toBeGreaterThan(far);
      expect(got.xmax).toBeLessThan(far + (view === 'k5' ? 2 : 1));
    }
  }
  // The recency strip carries the distance's own dates.
  await page.selectOption('#cb-select', 'recency');
  const ends = async () => (await page.locator('#cb-strip-ticks span').allInnerTexts()).join('|');
  const seen = new Set<string>();
  for (const cls of all) {
    await pick(page, cls);
    seen.add(await ends());
  }
  expect(seen.size).toBeGreaterThan(1);
});

test('nothing drawn is off the pace axis, at any distance or view', async ({ page }) => {
  await ready(page);
  for (const cls of await distances(page)) {
    await pick(page, cls);
    for (const view of ['mile', 'k5', 'curve']) {
      await page.click(`#le-view-${view}`);
      await page.waitForTimeout(500);
      // Both the measured and the flat-equivalent values, in seconds per
      // mile; a walk's cells carry the level of its bridge. The 5K view's
      // axis is per 5K (Max, 2026-12-09).
      expect(await page.evaluate(() => (document.querySelector('.plotly-graph-div') as any)
        ._fullLayout.yaxis.title.text)).toBe(view === 'k5' ? 'Pace (min/5K)' : 'Pace (min/mi)');
      const off = await page.evaluate(([c, v]) => {
        const gd = document.querySelector('.plotly-graph-div') as any;
        const per = v === 'k5' ? (window as any).__PLOT_LE.k5mi : 1;
        const [a, b] = gd._fullLayout.yaxis.range.map((m: number) => m * 60 / per);
        const lo = Math.min(a, b), hi = Math.max(a, b);
        const bad: string[] = [];
        for (const e of (window as any).__PLOT_LE.events) {
          if (e.cls !== c) continue;
          // Whole splits only: the stretch left to the finish is not drawn
          // as a pace.
          const all = v === 'curve' ? e.craw.concat(e.cflat)
            : v === 'k5' ? e.kraw.slice(0, e.kwhole).concat(e.kflat.slice(0, e.kwhole))
            : e.raw.slice(0, e.mwhole).concat(e.flat.slice(0, e.mwhole));
          if (all.some((s: number) => s < lo - 1e-6 || s > hi + 1e-6)) bad.push(e.date);
        }
        return bad;
      }, [cls, view]);
      expect(off, `${cls} ${view}`).toEqual([]);
    }
  }
});

test('the three view buttons fit the controls box on one row', async ({ page }) => {
  await ready(page);
  const fit = await page.evaluate(() => {
    const row = document.querySelector('#le-controls .rp-btn-row') as HTMLElement;
    const btns = Array.from(row.querySelectorAll('button')) as HTMLElement[];
    const box = document.getElementById('le-controls')!.getBoundingClientRect();
    return { n: btns.length,
             oneRow: new Set(btns.map((b) => Math.round(b.getBoundingClientRect().top))).size,
             cut: btns.filter((b) => b.scrollWidth > b.clientWidth
                                     || b.getBoundingClientRect().height > 30).length,
             inside: btns.every((b) => b.getBoundingClientRect().right <= box.right + 0.5) };
  });
  expect(fit).toEqual({ n: 3, oneRow: 1, cut: 0, inside: true });
});

test('the split tables run to the finish; as a pace only whole splits are drawn',
     async ({ page }) => {
  await ready(page);
  // The stretch left to the finish, shorter than a split, is not drawn as a
  // pace in either split view (Max, 2026-12-09): a half marathon's line ends
  // at mile 13 and at 20K.
  for (const cls of await distances(page)) {
    await pick(page, cls);
    for (const view of ['mile', 'k5']) {
      await page.click(`#le-view-${view}`);
      await page.waitForTimeout(500);
      const off = await page.evaluate(([c, v]) => {
        const gd = document.querySelector('.plotly-graph-div') as any;
        const S = (window as any).__PLOT_LE;
        const step = v === 'k5' ? 5000 / 1609.344 : 1;
        const out: string[] = [];
        for (const t of gd.data) {
          if (!t.meta || t.meta.role !== 'effort') continue;
          const e = S.events[t.meta.idx];
          if (e.cls !== c) continue;
          const [x, len, whole] = v === 'k5' ? [e.kx, e.klen, e.kwhole]
                                             : [e.mile, e.mlen, e.mwhole];
          if (t.x.length !== whole) out.push(e.date + ' points');
          if (whole < x.length - 1) out.push(e.date + ' more than one short split');
          if (len.slice(0, whole).some((l: number) => l < step - 0.001)) out.push(e.date + ' short split drawn');
          // Drawn per mile; the 5K view per 5K: a 5K split sits at its own time.
          const raw = v === 'k5' ? e.kraw : e.raw, per = v === 'k5' ? S.k5mi : 1;
          if (t.y.some((y: number, j: number) => Math.abs(y * 60 - raw[j] * per) > 0.05)) out.push(e.date + ' y');
          if (whole < x.length && !(len[whole] < step - 0.001)) out.push(e.date + ' whole split left out');
        }
        return out;
      }, [cls, view]);
      expect(off, `${cls} ${view}`).toEqual([]);
    }
  }
  const bad = await page.evaluate(() => {
    const out: string[] = [];
    for (const e of (window as any).__PLOT_LE.events) {
      for (const [x, len, raw, el] of [[e.mile, e.mlen, e.raw, e.mel],
                                       [e.kx, e.klen, e.kraw, e.kel]]) {
        const n = x.length;
        // Ends at the race's distance and official time; the split lengths
        // add up to it; each split's time is the step of the clock.
        if (Math.abs(x[n - 1] - e.stated_mi) > 0.006) out.push(e.date + ' end');
        if (Math.abs(el[n - 1] - e.time_s) > 0.011) out.push(e.date + ' time');
        const sum = len.reduce((a: number, b: number) => a + b, 0);
        if (Math.abs(sum - x[n - 1]) > 0.002) out.push(e.date + ' lengths');
        for (let j = 0; j < n; j++) {
          const step = el[j] - (j ? el[j - 1] : 0);
          if (Math.abs(step - raw[j] * len[j]) > 0.5) out.push(e.date + ' split ' + j);
        }
      }
    }
    return out;
  });
  expect(bad).toEqual([]);
});

test('cumulative time: every line runs from the start to the official time, in every view',
     async ({ page }) => {
  await ready(page);
  await page.check('#le-controls input[data-lecum]');
  for (const cls of await distances(page)) {
    await pick(page, cls);
    for (const norm of [false, true]) {
      await page.setChecked('#le-controls input[data-lenorm]', norm);
      for (const view of ['mile', 'k5', 'curve']) {
        await page.click(`#le-view-${view}`);
        await page.waitForTimeout(500);
        const got = await page.evaluate(([c, flat]) => {
          const gd = document.querySelector('.plotly-graph-div') as any;
          const S = (window as any).__PLOT_LE;
          const [lo, hi] = gd._fullLayout.yaxis.range;
          const bad: string[] = [];
          for (const t of gd.data) {
            if (!t.meta || t.meta.role !== 'effort') continue;
            const e = S.events[t.meta.idx];
            if (e.cls !== c) { if (t.x.length) bad.push(e.date + ' drawn'); continue; }
            const n = t.y.length;
            if (t.x[0] !== 0 || t.y[0] !== 0) bad.push(e.date + ' start');
            if (Math.abs(t.x[n - 1] - e.stated_mi) > 0.006) bad.push(e.date + ' end');
            // Measured: the official time exactly. Flat-equivalent: within
            // a few percent of it.
            const end = t.y[n - 1] * 60;
            if (flat ? Math.abs(end / e.time_s - 1) > 0.05
                     : Math.abs(end - e.time_s) > 0.011) bad.push(e.date + ' time');
            for (let j = 1; j < n; j++) {
              if (t.y[j] === null || !(t.y[j] > t.y[j - 1])) { bad.push(e.date + ' falls'); break; }
            }
            if (t.y.some((v: number) => v < lo || v > hi)) bad.push(e.date + ' off axis');
          }
          // No dotted walk bridges: a walk is a steeper stretch of the line.
          const bridges = gd.data.filter((t: any) => t.meta && t.meta.role === 'walks'
                                                     && t.x.length).length;
          return { bad, bridges, up: lo < hi, title: gd._fullLayout.yaxis.title.text };
        }, [cls, norm] as [string, boolean]);
        expect(got, `${cls} ${view} norm=${norm}`).toEqual(
          { bad: [], bridges: 0, up: true, title: 'Time (h:mm)' });
      }
    }
  }
  // Off again: pace, faster at the top.
  await page.uncheck('#le-controls input[data-lecum]');
  await page.waitForTimeout(500);
  const back = await page.evaluate(() => {
    const fl = (document.querySelector('.plotly-graph-div') as any)._fullLayout;
    return { down: fl.yaxis.range[0] > fl.yaxis.range[1], title: fl.yaxis.title.text };
  });
  expect(back).toEqual({ down: true, title: 'Pace (min/mi)' });
});

test('the hover reads the split under it: 5K splits, and the cumulative line',
     async ({ page }) => {
  await ready(page);
  await page.click('#le-view-k5');
  await page.waitForTimeout(600);
  const tip = page.locator('.rp-tooltip').first();
  // The second 5K split of the first race on screen, alone on the plot.
  await page.locator('#le-legend .legend-item:visible').first().dblclick();
  await page.waitForTimeout(500);
  const spot = (cum: boolean) => page.evaluate((c) => {
    const gd = document.querySelector('.plotly-graph-div') as any;
    const S = (window as any).__PLOT_LE;
    const t = gd.data.find((d: any) => d.meta && d.meta.role === 'effort'
                                       && d.x.length && d.visible !== 'legendonly');
    const e = S.events[t.meta.idx];
    const fl = gd._fullLayout, r = gd.getBoundingClientRect();
    return { x: r.left + fl.xaxis._offset + fl.xaxis.c2p(e.kx[1]),
             y: r.top + fl.yaxis._offset + fl.yaxis.c2p((c ? e.kel[1] : e.kraw[1] * S.k5mi) / 60),
             date: e.date };
  }, cum);
  let at = await spot(false);
  await page.mouse.move(at.x, at.y);
  await page.waitForTimeout(300);
  await expect(tip).toContainText(at.date);
  await expect(tip).toContainText('5K–10K');
  await expect(tip).toContainText('Split time');
  await expect(tip).toContainText('Split time (flat)');
  await expect(tip).toContainText('Elapsed (flat)');
  await page.mouse.move(5, 5);
  await page.check('#le-controls input[data-lecum]');
  await page.waitForTimeout(600);
  at = await spot(true);
  await page.mouse.move(at.x, at.y);
  await page.waitForTimeout(300);
  await expect(tip).toContainText('5K–10K');
  // The stretch left to the finish, on the cumulative line only: the hover
  // reads the finish and its clocks, never a pace.
  const fin = await page.evaluate(() => {
    const gd = document.querySelector('.plotly-graph-div') as any;
    const S = (window as any).__PLOT_LE;
    const t = gd.data.find((d: any) => d.meta && d.meta.role === 'effort'
                                       && d.x.length && d.visible !== 'legendonly');
    const e = S.events[t.meta.idx], n = e.kx.length - 1;
    const fl = gd._fullLayout, r = gd.getBoundingClientRect();
    return { x: r.left + fl.xaxis._offset + fl.xaxis.c2p(e.kx[n]),
             y: r.top + fl.yaxis._offset + fl.yaxis.c2p(e.kel[n] / 60),
             short: e.kwhole < e.kx.length };
  });
  if (fin.short) {
    await page.mouse.move(5, 5);
    await page.mouse.move(fin.x, fin.y);
    await page.waitForTimeout(300);
    await expect(tip).toContainText('At mile');
    await expect(tip).not.toContainText('Pace');
  }
});

test('a hidden race stays hidden across the switch; hover reads the distance on screen',
     async ({ page }) => {
  await ready(page);
  const all = await distances(page);
  test.skip(all.length < 2, 'one distance: no switch');
  const hiddenDates = () => page.evaluate(() => {
    const gd = document.querySelector('.plotly-graph-div') as any;
    const E = (window as any).__PLOT_LE.events;
    return gd.data.filter((t: any) => t.meta && t.meta.role === 'effort'
                                      && t.visible === 'legendonly')
      .map((t: any) => E[t.meta.idx].date);
  });
  const first = page.locator('#le-legend .legend-item:visible').first();
  await first.click();
  await page.waitForTimeout(400);
  const gone = await hiddenDates();
  expect(gone).toHaveLength(1);
  await pick(page, all[1]);
  // Hover a race of the second distance: the tooltip names it, not a
  // (blank) race of the first.
  await page.click('#le-view-curve');
  await page.waitForTimeout(700);
  const ev = await page.evaluate((cls) => {
    const e = (window as any).__PLOT_LE.events.find((x: any) => x.cls === cls);
    return { date: e.date, mid: e.cx[Math.floor(e.cx.length / 2)] };
  }, all[1]);
  const at = await curvePoint(page, ev.date, ev.mid);
  await page.mouse.move(at.x, at.y);
  await page.waitForTimeout(300);
  const tip = await page.locator('.rp-tooltip').first().innerText();
  const dates = await page.evaluate((cls) => (window as any).__PLOT_LE.events
    .filter((x: any) => x.cls === cls).map((x: any) => x.date), all[1]);
  expect(dates.some((d: string) => tip.includes(d))).toBe(true);
  await page.mouse.move(5, 5);
  // "Show only" at this distance leaves the first distance's races alone.
  await page.locator('#le-legend .legend-item:visible').first().dblclick();
  await page.waitForTimeout(400);
  await pick(page, all[0]);
  expect(await hiddenDates().then((h) => h.filter(
    (d: string) => !dates.includes(d)))).toEqual(gone);
  await expect(page.locator('#le-legend .legend-item.hidden:visible')).toHaveCount(1);
});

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
    const S = (window as any).__PLOT_LE;
    // The races on screen: those of the distance the page opens on.
    const E = S.events.filter((e: any) => e.cls === S.klass);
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
