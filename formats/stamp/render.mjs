#!/usr/bin/env node
// Draws a scene frame by frame in headless Chrome (GPU, over the DevTools protocol, no library) and writes JPEGs.
// The scene page exposes window.load(timeline) -> seconds and window.seek(t) -> Promise. Deterministic: frame i is t = i / fps.
// Called by make.py:  node render.mjs --scene scene.html --timeline <timeline.json> --out <dir> [--times 1,5,9]
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import http from 'node:http';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const args = {};
for (let i = 2; i < process.argv.length; i += 2) args[process.argv[i].slice(2)] = process.argv[i + 1];
const HERE = path.dirname(fileURLToPath(import.meta.url));
const PNG = args.png === '1';
const out = path.resolve(args.out);
const FPS = Number(args.fps ?? 30);
const CHROME = args.chrome ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const timeline = JSON.parse(fs.readFileSync(args.timeline, 'utf8'));

fs.rmSync(out, { recursive: true, force: true });
fs.mkdirSync(out, { recursive: true });

// Serve this folder on localhost so ES modules and fonts load (file:// blocks module imports).
const TYPES = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.ttf': 'font/ttf', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml' };
const server = http.createServer((req, res) => {
  const p = path.join(HERE, decodeURIComponent(new URL(req.url, 'http://x').pathname));
  if (!p.startsWith(HERE) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(p)] ?? 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const base = `http://127.0.0.1:${server.address().port}`;

const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'mock-render-'));
const chrome = spawn(CHROME, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--window-size=540,960',
  '--hide-scrollbars', '--mute-audio', '--no-first-run', '--no-default-browser-check', '--enable-gpu', '--use-angle=d3d11',
  '--ignore-gpu-blocklist', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
let chromeErr = '';
chrome.stderr.on('data', (d) => { chromeErr = (chromeErr + d).slice(-3000); });

let ws, id = 0;
const pending = new Map();
const send = (method, params = {}) => new Promise((resolve, reject) => {
  const msg = { id: ++id, method, params };
  pending.set(msg.id, { resolve, reject, method });
  ws.send(JSON.stringify(msg));
});
const evaluate = async (expression) => {
  const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
  return r.result?.value;
};

async function main() {
  const portFile = path.join(profile, 'DevToolsActivePort');
  for (let i = 0; i < 600 && !fs.existsSync(portFile); i++) await sleep(100);
  const port = fs.readFileSync(portFile, 'utf8').split('\n')[0].trim();
  let target;
  for (let i = 0; i < 50 && !target; i++) {
    target = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find((t) => t.type === 'page');
    if (!target) await sleep(100);
  }
  ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
  const logs = [];
  ws.onmessage = (e) => {
    const m = JSON.parse(e.data);
    if (m.method === 'Runtime.consoleAPICalled') logs.push(m.params.args.map((a) => a.value ?? a.description).join(' '));
    if (m.method === 'Runtime.exceptionThrown') logs.push('EXC ' + (m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text));
    if (m.id && pending.has(m.id)) {
      const p = pending.get(m.id);
      pending.delete(m.id);
      m.error ? p.reject(new Error(`${p.method}: ${m.error.message}`)) : p.resolve(m.result);
    }
  };
  await send('Page.enable');
  await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 540, height: 960, deviceScaleFactor: 2, mobile: false });
  if (PNG) await send('Emulation.setDefaultBackgroundColorOverride', { color: { r: 0, g: 0, b: 0, a: 0 } });
  await send('Page.navigate', { url: `${base}/${args.scene}` });
  let ready = false;
  for (let i = 0; i < 300 && !ready; i++) {
    ready = await evaluate('typeof window.load === "function"').catch(() => false);
    if (!ready) await sleep(100);
  }
  if (!ready) throw new Error(`scene never exposed window.load. Console: ${logs.join(' | ')}`);
  const seconds = await evaluate(`window.load(${JSON.stringify(timeline)})`);
  const times = args.times ? String(args.times).split(',').map(Number) : Array.from({ length: Math.ceil(seconds * FPS) }, (_, i) => i / FPS);
  const t0 = Date.now();
  for (let i = 0; i < times.length; i++) {
    await evaluate(`window.seek(${times[i].toFixed(4)})`);
    const shot = await send('Page.captureScreenshot', PNG ? { format: 'png', captureBeyondViewport: false } : { format: 'jpeg', quality: 93, captureBeyondViewport: false });
    fs.writeFileSync(path.join(out, `f${String(i).padStart(5, '0')}.${PNG ? 'png' : 'jpg'}`), Buffer.from(shot.data, 'base64'));
  }
  const unsafe = await evaluate('window.__viol || null').catch(() => null);
  console.log(JSON.stringify({ frames: times.length, seconds, render_s: (Date.now() - t0) / 1000, unsafe, logs: logs.slice(-8) }));
}

main()
  .catch((e) => { console.error(`render: ${e.message}\nchrome: ${chromeErr.slice(-600)}`); process.exitCode = 1; })
  .finally(() => {
    try { ws?.close(); } catch {}
    chrome.kill();
    server.close();
    setTimeout(() => { try { fs.rmSync(profile, { recursive: true, force: true }); } catch {} }, 1500);
  });
