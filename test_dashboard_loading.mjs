/** 正文优先与资源故障回归 / Content-first and failed-asset regression. */
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { resolve, dirname, join, sep } from 'node:path';
import { chromium } from 'playwright';

const artifact = resolve(process.argv[2] || 'index.html');
const root = dirname(artifact);
const server = createServer(async (req, res) => {
  const pathname = decodeURIComponent(new URL(req.url, 'http://localhost').pathname);
  const file = resolve(join(root, pathname === '/' ? 'index.html' : pathname.slice(1)));
  if (!file.startsWith(root + sep)) { res.writeHead(403).end(); return; }
  try {
    const bytes = await readFile(file);
    res.writeHead(200, { 'Content-Type': file.endsWith('.js') ? 'text/javascript' : 'text/html' });
    res.end(bytes);
  } catch { res.writeHead(404).end(); }
});
await new Promise((done) => server.listen(0, '127.0.0.1', done));
const origin = `http://127.0.0.1:${server.address().port}`;
const url = `${origin}/${artifact.slice(root.length + 1)}`;
const browser = await chromium.launch(process.env.PLAYWRIGHT_CHROMIUM_PATH ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM_PATH } : {});
try {
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 } });
  const page = await context.newPage();
  const errors = [], requests = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('request', (request) => requests.push(request.url()));
  let release, requested;
  const held = new Promise((done) => { release = done; });
  const assetRequested = new Promise((done) => { requested = done; });
  await page.route('**/assets/plotly-2.27.0.min.js', async (route) => { requested(); await held; await route.continue(); });
  const navigation = page.goto(url, { waitUntil: 'load' });
  try {
    await assetRequested;
    assert.ok(await page.locator('h1').isVisible(), 'Chinese heading is visible while Plotly is still blocked');
    assert.match(await page.locator('h1').textContent(), /市场脆弱性看板/);
    assert.ok(await page.locator('[data-testid="chain-level"] b').isVisible(), 'Risk level is visible before Plotly loads');
    assert.equal(await page.locator('#chart-fsi .main-svg').count(), 0);
    console.log('PASS static Chinese content and KPI visible before held Plotly download completes');
  } finally { release(); }
  await navigation;
  // 资金压力指数可能因数据缺失而不可用。 / The FSI can be unavailable in a degraded snapshot.
  if (await page.locator('#chart-fsi').count()) {
    await page.locator('#chart-fsi .main-svg').first().waitFor();
  } else {
    assert.ok(await page.locator('[data-testid="fsi"].st-na').isVisible());
    await page.locator('#sec-funding > summary').click();
    await page.locator('#chart-sofr-hero .main-svg').first().waitFor();
  }
  assert.deepEqual(errors, []);
  assert.ok(requests.every((request) => request.startsWith(origin)), 'All requested assets are same-origin');
  console.log('PASS same-origin Plotly renders after content, without external requests or page errors');
  await context.close();

  const failureContext = await browser.newContext();
  const failed = await failureContext.newPage(), failureErrors = [];
  failed.on('pageerror', (e) => failureErrors.push(e.message));
  await failed.route('**/assets/plotly-2.27.0.min.js', (route) => route.abort('failed'));
  await failed.goto(url, { waitUntil: 'load' });
  assert.ok(await failed.locator('h1').isVisible());
  await failed.locator('#sec-funding > summary').click();
  assert.ok(await failed.locator('#chart-sofr-hero').isVisible());
  assert.equal(await failed.locator('#chart-sofr-hero').textContent(), '图表暂不可用。快照数值与指标解释仍可阅读。');
  assert.ok((await failed.locator('[data-fp-value="reserves"]').textContent()).includes('$'));
  assert.deepEqual(failureErrors, []);
  console.log('PASS missing chart library retains Chinese content and shows a Chinese fallback without page errors');
  await failureContext.close();
} finally { await browser.close(); await new Promise((done) => server.close(done)); }
