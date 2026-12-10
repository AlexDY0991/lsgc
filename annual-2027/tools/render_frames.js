// node tools/render_frames.js [outdir]  -> renders frames/index.html?f=1..6 at 1920x1080
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const out = process.argv[2] || path.join(__dirname, '../frames/out');
  require('fs').mkdirSync(out, { recursive: true });
  const b = await chromium.launch(process.env.HFT_BROWSER ? { executablePath: process.env.HFT_BROWSER } : {});
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  p.on('console', m => m.type() === 'error' && console.log('console:', m.text()));
  p.on('pageerror', e => console.log('pageerror:', e.message));
  for (let f = 1; f <= 6; f++) {
    await p.goto('file://' + path.join(__dirname, '../frames/index.html') + '?f=' + f, { waitUntil: 'networkidle' });
    await p.waitForFunction('window.__ready === true', null, { timeout: 30000 });
    await p.waitForTimeout(300);
    await p.locator('#stage').screenshot({ path: path.join(out, `F${f}.jpg`), type: "jpeg", quality: 93 });
    console.log('F' + f);
  }
  await b.close();
})();
