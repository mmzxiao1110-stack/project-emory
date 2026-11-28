// Makes normal maps for sprites with Moonfell's Pixel Art Lighter "Create Normal"
// (https://www.moonfell-rpg.com/pixel-lighter). The sprite itself is never changed: the normal
// map is saved next to it as <name>_n.png, and the game uses it to light the sprite.
//
//   node tools/pixel_lighter/make_normals.js                       every character sheet
//   node tools/pixel_lighter/make_normals.js path/to/sprite.png    just these (your own sprites)
//   PRESET=object node tools/pixel_lighter/make_normals.js ...     Character (default), Object,
//                                                                  Terrain or Architecture
// Needs Playwright and access to moonfell-rpg.com. You can do the same by hand: open the tool,
// Albedo > Browse your sprite, Normal > Create > Apply, Normal > Export, save as <name>_n.png.
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const ROOT = path.resolve(__dirname, '..', '..');
const URL = 'https://www.moonfell-rpg.com/pixel-lighter?v=cd8f56af83f8';
const PRESET = (process.env.PRESET || 'character').toLowerCase();

function defaultSprites() {
  const dir = path.join(ROOT, 'assets', 'sprites');
  const out = [];
  for (const who of fs.readdirSync(dir)) {
    for (const f of fs.readdirSync(path.join(dir, who))) {
      if (f.endsWith('.png') && !f.endsWith('_n.png')) out.push(path.join(dir, who, f));
    }
  }
  return out;
}

(async () => {
  const files = process.argv.slice(2).length ? process.argv.slice(2).map(f => path.resolve(f)) : defaultSprites();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1100 } });
  await page.goto(URL, { waitUntil: 'networkidle', timeout: 90000 });
  const confirm = async () => {
    const c = page.getByRole('button', { name: 'Continue' });
    if (await c.isVisible().catch(() => false)) await c.click();
    await page.waitForTimeout(400);
  };
  for (const file of files) {
    await page.selectOption('#view', 'final').catch(() => {});
    await page.setInputFiles('#albedo-file', file);
    await page.waitForTimeout(600);
    await confirm();
    await page.click('#generate-normal');
    await page.waitForTimeout(600);
    await page.selectOption('#gen-preset', PRESET);
    await page.waitForTimeout(300);
    await page.click('#generator-apply');
    await page.waitForTimeout(700);
    await page.selectOption('#view', { label: 'Normal' });
    await page.waitForTimeout(400);
    const url = await page.evaluate(() => document.getElementById('canvas').toDataURL('image/png'));
    const out = file.replace(/\.png$/, '_n.png');
    fs.writeFileSync(out, Buffer.from(url.split(',')[1], 'base64'));
    console.log('wrote', path.relative(ROOT, out));
  }
  await browser.close();
})();
