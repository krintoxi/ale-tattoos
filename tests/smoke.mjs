// Opens a built gallery in headless Chrome over the DevTools protocol, checks the main features at
// computer and phone sizes, and saves screenshots.
//   node tests/smoke.mjs example-shop/YOUR-STUDIO.html tests/out
// Needs Node 22+ (built-in WebSocket) and Chrome. Set CHROME=/path/to/chrome if it is not found.
import {spawn} from 'node:child_process'; import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os';
const html = path.resolve(process.argv[2] || ''), out = path.resolve(process.argv[3] || 'tests/out');
if (!fs.existsSync(html)) { console.error('usage: node tests/smoke.mjs <gallery.html> [out folder]'); process.exit(2) }
fs.mkdirSync(out, {recursive: true}); const dl = path.join(out, 'dl'); fs.rmSync(dl, {recursive: true, force: true}); fs.mkdirSync(dl);
const chromePath = process.env.CHROME || ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe'].find(p => fs.existsSync(p));
if (!chromePath) { console.error('Chrome not found; set CHROME'); process.exit(2) }
const prof = fs.mkdtempSync(path.join(os.tmpdir(), 'gallery-chrome-')), port = 9300 + Math.floor(Math.random() * 600);
const chrome = spawn(chromePath, ['--headless=new', '--remote-debugging-port=' + port, '--user-data-dir=' + prof, '--no-first-run', 'about:blank'], {stdio: 'ignore'});
const sleep = ms => new Promise(r => setTimeout(r, ms));
let tgt; for (let i = 0; i < 60; i++) { try { tgt = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t => t.type === 'page'); if (tgt) break } catch {} await sleep(250) }
const ws = new WebSocket(tgt.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
let n = 0; const pend = new Map(); const netReqs = [];
ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id) { pend.get(d.id)(d); pend.delete(d.id) } else if (d.method === 'Network.requestWillBeSent' && !/^(data|blob|file):/.test(d.params.request.url)) netReqs.push(d.params.request.url) };
const send = (method, params = {}) => new Promise(r => { const id = ++n; pend.set(id, d => r(d.result || {})); ws.send(JSON.stringify({id, method, params})) });
const js = async e => { const r = await send('Runtime.evaluate', {expression: e, awaitPromise: true, returnByValue: true}); if (r.exceptionDetails) throw new Error(e.slice(0, 80) + ' -> ' + JSON.stringify(r.exceptionDetails.exception?.description || r.exceptionDetails.text)); return r.result.value };
const shot = async name => { const r = await send('Page.captureScreenshot', {format: 'png'}); fs.writeFileSync(path.join(out, name + '.png'), Buffer.from(r.data, 'base64')) };
let failures = 0; const check = (name, cond, detail) => { console.log((cond ? 'ok   ' : 'FAIL ') + name + (detail !== undefined ? '  ' + JSON.stringify(detail) : '')); if (!cond) failures++ };
await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable');
await send('Browser.setDownloadBehavior', {behavior: 'allow', downloadPath: dl});
const url = 'file://' + encodeURI(html).replace(/#/g, '%23');
async function load() { await send('Page.navigate', {url}); for (let i = 0; i < 600; i++) { try { if (await js('!!window.__ALE_GALLERY__&&document.readyState==="complete"')) return } catch {} await sleep(100) } throw new Error('gallery did not load') }
const click = sel => js(`(()=>{const e=document.querySelector(${JSON.stringify(sel)});if(!e)throw new Error('missing ${sel.replace(/'/g, '')}');e.click();return 1})()`);

for (const [tag, w, h, mobile] of [['desktop', 1366, 900, false], ['phone', 375, 812, true]]) {
  await send('Emulation.setDeviceMetricsOverride', {width: w, height: h, deviceScaleFactor: 2, mobile});
  await send('Emulation.setTouchEmulationEnabled', {enabled: mobile});
  await load(); await js('localStorage.clear();sessionStorage.clear()'); await load();
  await js('__ALE_GALLERY__.ready.then(()=>1)'); await sleep(400);
  const count = await js('__ALE_GALLERY__.count');
  check(tag + ' designs', count > 0, count);
  const res = await js(`(()=>{let bad=0;const p=JSON.parse(document.getElementById('catalog-data').textContent);for(const i of p.items)if(!/^data:image/.test(__ALE_GALLERY__.url(i.id)||''))bad++;return bad})()`);
  check(tag + ' every picture is inside the file', res === 0, res);
  const dec = await js(`(async()=>{let bad=0;const ids=JSON.parse(document.getElementById('catalog-data').textContent).items.map(i=>i.id);for(let j=0;j<ids.length;j+=Math.max(1,Math.floor(ids.length/25))){const im=new Image;im.src=__ALE_GALLERY__.url(ids[j]);try{await im.decode();if(!im.naturalWidth)bad++}catch{bad++}}return bad})()`);
  check(tag + ' pictures decode', dec === 0, dec);
  check(tag + ' no sideways scroll', await js('document.documentElement.scrollWidth-innerWidth') <= 0);
  const bar = await js(`getComputedStyle(document.getElementById('loadbar')).display==='none'||document.getElementById('loadbar').hidden||document.getElementById('loadbar').classList.contains('out')`);
  check(tag + ' loading bar gone', bar);
  await sleep(300); await shot(tag + '-1-top');
  await js(`document.querySelector('#galeria').scrollIntoView();0`); await sleep(700); await shot(tag + '-2-gallery');
  const cards = await js(`document.querySelectorAll('#grid .tattoo-card').length`);
  check(tag + ' grid shows cards', cards > 0, cards);
  // search by the first design's first tag or title word
  const word = await js(`(()=>{const p=JSON.parse(document.getElementById('catalog-data').textContent);const i=p.items[0];return (i.tags[0]||i.title.split(' ')[0])})()`);
  await js(`(()=>{const s=document.getElementById('search');s.value=${JSON.stringify(word)};s.dispatchEvent(new Event('input',{bubbles:true}))})()`); await sleep(450);
  const found = await js('__ALE_GALLERY__.getVisibleIds().length'); check(tag + ' search finds "' + word + '"', found > 0 && found <= count, found);
  await js(`(()=>{const s=document.getElementById('search');s.value='zzzzqqq';s.dispatchEvent(new Event('input',{bubbles:true}))})()`); await sleep(400);
  check(tag + ' empty search shows the empty message', await js(`!document.getElementById('empty').hidden`));
  await click('#clear-search'); await sleep(300);
  // categories
  const cat = await js('__ALE_GALLERY__.categories[__ALE_GALLERY__.categories.length-1]');
  await click(`[data-category="${cat}"]`); await sleep(400);
  const inCat = await js('__ALE_GALLERY__.getVisibleIds().length'); check(tag + ' category ' + cat, inCat > 0 && inCat <= count, inCat);
  await js(`document.querySelector('.results-top').scrollIntoView();0`); await sleep(700); await shot(tag + '-3-category');
  // viewer
  await click('#grid [data-open]'); await sleep(600);
  const v = await js(`(async()=>{const i=document.getElementById('viewer-image');await i.decode();return {open:document.getElementById('viewer').open,w:i.naturalWidth,title:document.getElementById('viewer-title').textContent,num:document.getElementById('viewer-number').textContent}})()`);
  check(tag + ' viewer opens a design', v.open && v.w > 0 && v.title, v);
  await shot(tag + '-4-viewer');
  await click('#viewer-next'); await sleep(250);
  await click('#viewer-save'); await sleep(250);
  await click('#viewer-fullscreen'); await sleep(500);
  check(tag + ' present mode', await js(`document.getElementById('viewer').classList.contains('present')`));
  await click('#pb-flip'); await sleep(3200); await shot(tag + '-5-present');
  await click('#pb-exit'); await sleep(300); await click('#viewer-close'); await sleep(400);
  // favourites and the client list
  await click('#reset'); await sleep(300);
  await js(`(()=>{const b=[...document.querySelectorAll('#grid [data-save]')].find(b=>b.getAttribute('aria-pressed')!=='true');if(b)b.click();return 1})()`); await sleep(200);
  const want = await js(`Number(document.querySelector('[data-saved-count]').textContent)`);
  await click('#favorites-filter'); await sleep(400);
  const favs = await js('__ALE_GALLERY__.getVisibleIds().length'); check(tag + ' favorites filter', favs === want && favs > 0, favs);
  await js(`(()=>{const c=document.getElementById('client-name');c.value='Sam';c.dispatchEvent(new Event('input'))})()`);
  await js(`(()=>{const t=document.getElementById('selection-toolbar');window.scrollTo(0,t.getBoundingClientRect().top+scrollY-12)})();0`); await sleep(3200); await shot(tag + '-6-favorites');
  await click('#export-favorites'); await sleep(1500);
  const files = fs.readdirSync(dl).filter(f => f.endsWith('.txt'));
  check(tag + ' client list downloads', files.some(f => /sam/i.test(f)), files);
  fs.rmSync(dl, {recursive: true, force: true}); fs.mkdirSync(dl);
  // remembered after reopening
  await load(); await sleep(500);
  check(tag + ' favorites kept after reopening', await js(`Number(document.querySelector('[data-saved-count]').textContent)`) === want);
  await click('#about-button'); await sleep(400); await shot(tag + '-7-about'); await click('#about-done');
}
check('no network requests', netReqs.length === 0, netReqs.slice(0, 5));
ws.close(); chrome.kill(); await new Promise(r => { chrome.once('exit', r); setTimeout(r, 3000) }); try { fs.rmSync(prof, {recursive: true, force: true, maxRetries: 5}) } catch {}
console.log(failures ? failures + ' check(s) failed' : 'all checks passed'); process.exit(failures ? 1 : 0);
