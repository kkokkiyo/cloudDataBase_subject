import { chromium } from 'playwright';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
const root = process.env.PREVIEW_BASE || 'http://127.0.0.1:4173';
const out = process.env.EVIDENCE_DIR || 'coursework/ci-evidence';
await mkdir(out, { recursive: true });
const startedAt = new Date().toISOString();
const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1365, height: 900 }, deviceScaleFactor: 1 });
const report = { label: 'LOCAL BUILD PREVIEW (NOT AWS LIVE SERVICE)', origin: root,
                 startedAt, checks: [], browser: 'Playwright Chromium' };
async function visit(name, route, test) {
  const response = await page.goto(root + route, { waitUntil: 'domcontentloaded' });
  await test();
  const screenshot = path.join(out, 'local-preview-' + name + '.png');
  await page.screenshot({ path: screenshot, fullPage: true, animations: 'disabled' });
  report.checks.push({ name, route, httpStatus: response?.status(), screenshot, passed: true });
}
try {
  await visit('home', '/', async () => {
    await page.getByRole('link', { name: 'Research Atlas' }).first().waitFor();
    const contactLinks = page.locator('nav a[href="/contact/"]');
    await contactLinks.first().waitFor({ timeout: 8000 });
    if (await contactLinks.count() < 1) throw new Error('Contact missing from main navigation');
    await contactLinks.first().click();
    await page.waitForURL('**/contact/');
    await page.getByRole('link', { name: 'Resume / CV' }).waitFor();
    await page.goto(root + '/', { waitUntil: 'domcontentloaded' });
  });
  await visit('atlas', '/atlas/', async () => {
    await page.waitForFunction(() => document.querySelector('#count')?.textContent?.trim() === '(3)', { timeout: 8000 });
    await page.locator('#cards .card').first().waitFor();
    const buttons = await page.locator('#filters button').count();
    if (buttons < 8) throw new Error('Expected at least eight skill filters');
  });
  await visit('atlas-filter', '/atlas/', async () => {
    await page.waitForFunction(() => document.querySelector('#count')?.textContent?.trim() === '(3)', { timeout: 8000 });
    await page.locator('#filters button').filter({ hasText: 'HCI' }).click();
    const count = await page.locator('#count').innerText();
    if (count !== '(2)') throw new Error('HCI filtering failed: ' + count);
    await page.waitForFunction(() => document.querySelector('#status')?.textContent?.includes('HCI'));
  });
  await visit('dot-pacman-replay', '/pipeline/?project=dot-pacman', async () => {
    await page.waitForFunction(() => document.querySelector('#title')?.textContent?.trim() === '게임 원본 입력');
    await page.locator('#steps button').nth(1).click();
    await page.locator('#media-asset img').waitFor();
    await page.waitForFunction(() => { const img=document.querySelector('#media-asset img'); return img?.complete && img.naturalWidth>0; });
  });
  await visit('dot-pacman-tactile', '/pipeline/?project=dot-pacman', async () => {
    await page.locator('#title').getByText('게임 원본 입력').waitFor({ timeout: 8000 });
    await page.locator('#steps button').nth(3).click();
    await page.waitForFunction(() => { const img=document.querySelector('#media-asset img'); return img?.complete && img.naturalWidth>0; });
  });
  await visit('safelift-xr-replay', '/pipeline/?project=safelift-xr', async () => {
    await page.waitForFunction(() => document.querySelector('#title')?.textContent?.trim() === '동작·센서 입력');
    await page.locator('#steps button').nth(3).click();
    await page.locator('#media-asset video[src="/replay-media/safelift-xr/safelift-demo.mp4"]').waitFor();
  });
  await visit('journey', '/research/', async () => {
    await page.locator('h1').first().waitFor();
  });
  await visit('contact', '/contact/', async () => {
    await page.getByRole('link', { name: 'Resume / CV' }).waitFor();
  });
  await visit('guestbook-ui', '/guestbook/', async () => {
    await page.locator('#guestbook-form').waitFor();
    await page.locator('#entries').waitFor({ state: 'attached' });
  });
  report.finishedAt = new Date().toISOString();
  report.success = true;
} catch (error) {
  report.finishedAt = new Date().toISOString();
  report.success = false;
  report.error = String(error?.stack || error);
  await writeFile(path.join(out, 'preview-checks.json'), JSON.stringify(report, null, 2));
  await browser.close();
  throw error;
}
await writeFile(path.join(out, 'preview-checks.json'), JSON.stringify(report, null, 2));
await browser.close();
console.log('Verified local preview routes:', report.checks.length);
