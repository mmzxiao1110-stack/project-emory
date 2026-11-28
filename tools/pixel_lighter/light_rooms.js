// Lights each room's lamps with Moonfell's Pixel Art Lighter (https://www.moonfell-rpg.com/pixel-lighter).
//
//   python tools/placeholder_art/rooms.py         (writes build/lighting/<room>/: albedo, normal map, lamps)
//   node tools/pixel_lighter/light_rooms.js        (this: one lit picture per lamp, build/lighting/<room>/pass_*)
//   python tools/pixel_lighter/combine.py          (adds them up into assets/rooms/<room>/lamplight_d*.png)
//
// For every lamp it uploads the room's albedo and normal map, sets the light's colour, reach and
// height, puts the light where the lamp is, and saves the lit picture. Needs Playwright and access
// to moonfell-rpg.com.
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const ROOT = path.resolve(__dirname, '..', '..');
const URL = 'https://www.moonfell-rpg.com/pixel-lighter?v=cd8f56af83f8';

(async () => {
  const base = path.join(ROOT, 'build', 'lighting');
  const rooms = process.argv.slice(2).length ? process.argv.slice(2) : fs.readdirSync(base);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1100 } });
  await page.goto(URL, { waitUntil: 'networkidle', timeout: 90000 });
  const confirm = async () => {
    const c = page.getByRole('button', { name: 'Continue' });
    if (await c.isVisible().catch(() => false)) await c.click();
    await page.waitForTimeout(400);
  };
  const set = (id, v) => page.evaluate(([id, v]) => {
    const e = document.getElementById(id);
    e.value = v;
    e.dispatchEvent(new Event('input', { bubbles: true }));
    e.dispatchEvent(new Event('change', { bubbles: true }));
  }, [id, v]);
  for (const room of rooms) {
    const dir = path.join(base, room);
    const lights = JSON.parse(fs.readFileSync(path.join(dir, 'lights.json')));
    if (!lights.length) continue;
    for (const f of fs.readdirSync(dir).filter(f => /^albedo_d\d\.png$/.test(f))) {
      const day = f.match(/d(\d)/)[1];
      await page.setInputFiles('#albedo-file', path.join(dir, f)); await page.waitForTimeout(600); await confirm();
      await page.setInputFiles('#normal-file', path.join(dir, `normal_d${day}.png`)); await page.waitForTimeout(600); await confirm();
      await set('ambient', 0);
      await set('show-marker', 'off');
      await set('zoom-value', 100);
      await page.waitForTimeout(300);
      for (let i = 0; i < lights.length; i++) {
        const L = lights[i];
        await set('light-color', L.color);
        await set('falloff', Math.round(L.radius * 0.75));
        await set('height', Math.round(L.height * 0.6));
        await set('power', (1.2 * L.strength).toFixed(1));
        const r = await page.evaluate(() => { const c = document.getElementById('canvas'); const b = c.getBoundingClientRect(); return [c.width, c.height, b.x, b.y, b.width, b.height]; });
        await page.mouse.move(r[2] + (L.x + 0.5) * r[4] / r[0], r[3] + (L.y + 0.5) * r[5] / r[1]);
        await page.waitForTimeout(250);
        const url = await page.evaluate(() => document.getElementById('canvas').toDataURL('image/png'));
        fs.writeFileSync(path.join(dir, `pass_${i}_d${day}.png`), Buffer.from(url.split(',')[1], 'base64'));
      }
      console.log(room, 'day', day, lights.length, 'lamps');
    }
  }
  await browser.close();
})();
