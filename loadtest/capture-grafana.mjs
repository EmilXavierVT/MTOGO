// Optional evidence capture. Credentials are read privately and never printed.
import fs from 'node:fs/promises';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const require = createRequire(import.meta.url);
const { chromium } = require(path.join(root, '.loadtest/browser-tools/node_modules/playwright'));
const statePath = path.resolve(process.argv[2] || '');
if (!statePath.startsWith(path.join(root, '.loadtest') + path.sep) || path.basename(statePath) !== 'state.json') {
  throw new Error('Use a private state.json from this checkout');
}
const state = JSON.parse(await fs.readFile(statePath, 'utf8'));
const directory = path.dirname(statePath);
const summary = JSON.parse(await fs.readFile(path.join(directory, 'summary.json'), 'utf8'));
const browser = await chromium.launch({headless: true});
const evidence = [];
try {
  const context = await browser.newContext({viewport: {width: 1800, height: 1100}, timezoneId: 'UTC'});
  const login = await context.request.post('http://127.0.0.1:13001/login', {
    data: {user: 'admin', password: state.grafana_password},
  });
  if (!login.ok()) throw new Error('Could not authenticate to the isolated Grafana');
  const page = await context.newPage();
  for (const window of summary.rolling_5m.length ? summary.rolling_5m : [{
    phase: 'smoke', from: Date.parse(summary.started_utc) / 1000, to: Date.parse(summary.ended_utc) / 1000,
  }]) {
    const url = new URL('http://127.0.0.1:13001/d/mtogo-backend/mtogo-backend');
    url.searchParams.set('from', String(Math.floor(window.from * 1000)));
    url.searchParams.set('to', String(Math.floor(window.to * 1000)));
    url.searchParams.set('timezone', 'utc');
    url.searchParams.set('var-endpoint', '$__all');
    url.searchParams.set('var-method', '$__all');
    await page.goto(url.href, {waitUntil: 'domcontentloaded'});
    await page.getByText('Backend health', {exact: true}).waitFor({timeout: 30000});
    await page.waitForTimeout(2500);
    const overview = window.phase + '-overview.png';
    await page.screenshot({path: path.join(directory, overview)});
    const row = page.getByText('Endpoint details', {exact: true});
    await row.scrollIntoViewIfNeeded();
    await row.click();
    await page.waitForTimeout(1500);
    const endpoints = window.phase + '-endpoints.png';
    await page.screenshot({path: path.join(directory, endpoints), fullPage: true});
    evidence.push({phase: window.phase, from_utc: new Date(window.from * 1000).toISOString(),
      to_utc: new Date(window.to * 1000).toISOString(), url: url.href,
      overview, endpoints, captured_utc: new Date().toISOString(), browser: browser.version(),
      viewport: {width: 1800, height: 1100}});
  }
  await fs.writeFile(path.join(directory, 'grafana-evidence.json'), JSON.stringify(evidence, null, 2) + '\n');
  console.log('Saved Grafana evidence for ' + evidence.length + ' windows.');
} finally {
  await browser.close();
}
