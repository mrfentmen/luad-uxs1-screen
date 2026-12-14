// Click every same-page anchor on the site and check it lands.
//
//   node code/anchor_test.js http://127.0.0.1:8000/
//
// CI serves docs/ over http and runs this after a Playwright Chromium install.
// A static check can prove the id exists; only a browser proves the click moves
// the page, which is what a reader does.
const { chromium } = require('playwright');

const url = process.argv[2] || 'http://127.0.0.1:8000/';

(async () => {
  // BROWSER_CHANNEL=chrome lets a local run reuse an installed browser instead of
  // downloading one; CI leaves it unset and uses the bundled Chromium.
  const browser = await chromium.launch(
    process.env.BROWSER_CHANNEL ? { channel: process.env.BROWSER_CHANNEL } : {});
  const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
  await page.goto(url, { waitUntil: 'load' });

  const links = await page.$$('.links a[href^="#"], .toc a[href^="#"]');
  const results = [];
  const seen = new Set();

  for (const a of links) {
    const id = (await a.getAttribute('href')).slice(1);
    if (seen.has(id)) continue; // same target twice: clicking twice proves nothing new
    seen.add(id);
    await a.click();
    await page.waitForTimeout(120);
    const state = await page.evaluate((target) => {
      const el = document.getElementById(target);
      if (!el) return { exists: false, hash: location.hash, top: null };
      const r = el.getBoundingClientRect();
      return { exists: true, hash: location.hash, top: Math.round(r.top) };
    }, id);
    results.push({ id, ...state });
  }

  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth);
  await browser.close();

  let fails = 0;
  for (const r of results) {
    const okHash = r.hash === '#' + r.id;
    const okTop = r.exists && r.top > -10 && r.top < 140;
    if (!okHash || !okTop) {
      console.log(`FAIL #${r.id}: hash=${r.hash} exists=${r.exists} top=${r.top}`);
      fails += 1;
    }
  }
  if (overflow) {
    console.log('FAIL horizontal overflow at 390px');
    fails += 1;
  }
  console.log(`anchors: ${results.length} targets clicked, ${fails} failure(s), `
    + `overflow=${overflow}`);
  process.exit(fails ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
