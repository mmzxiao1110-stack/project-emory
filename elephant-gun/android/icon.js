// Draws the app icon (the elephant from the game) into the Android resource folder given.
const {chromium} = require('playwright'), fs = require('fs'), path = require('path');
(async () => {
  const b = await chromium.launch(), p = await b.newPage({viewport:{width:432, height:432}});
  await p.goto('file://' + path.resolve(__dirname, '../index.html'), {waitUntil:'domcontentloaded'});
  const art = await p.evaluate(() => document.querySelectorAll('#faces svg')[2].innerHTML);
  // Android crops the outer third of the picture, so the elephant fills only the middle.
  await p.setContent(`<body style="margin:0;background:transparent"><svg width="432" height="432" viewBox="-24 -26 148 148">${art}</svg>`);
  const dir = path.join(process.argv[2], 'mipmap-xxxhdpi'); fs.mkdirSync(dir, {recursive:true});
  await p.screenshot({path:path.join(dir, 'icon_front.png'), omitBackground:true});
  await b.close();
})();
