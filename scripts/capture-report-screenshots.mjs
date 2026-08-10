import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const playwrightEntry = path.join(
  os.tmpdir(),
  'tounbot-capture-tools',
  'node_modules',
  'playwright-core',
  'index.mjs'
);
const { chromium } = await import(pathToFileURL(playwrightEntry).href);

const root = process.cwd();
const output = path.join(root, 'rapport_pfa_tounbot_fr', 'assets', 'screenshots');
const executablePath = path.join(
  process.env.LOCALAPPDATA,
  'ms-playwright',
  'chromium-1228',
  'chrome-win64',
  'chrome.exe'
);

await fs.mkdir(output, { recursive: true });

const browser = await chromium.launch({
  executablePath,
  headless: true,
  args: [
    '--use-fake-ui-for-media-stream',
    '--use-fake-device-for-media-stream',
    '--hide-scrollbars'
  ]
});
const context = await browser.newContext({
  viewport: { width: 1440, height: 1000 },
  locale: 'fr-FR',
  permissions: ['microphone']
});
const page = await context.newPage();

async function settle() {
  await page.waitForLoadState('domcontentloaded');
  await page.waitForTimeout(1800);
}

async function shot(name, fullPage = false) {
  await page.screenshot({
    path: path.join(output, name),
    fullPage,
    animations: 'disabled'
  });
  console.log(`captured ${name}`);
}

await page.goto('http://localhost:3000/login');
await settle();
await shot('login-admin.png');

await page.goto('http://localhost:3000/chat');
await settle();
await shot('chat-accueil.png');

const composer = page.locator('.composer textarea');
await composer.fill('Quelles offres Internet sont disponibles pour une entreprise ?');
await page.locator('.send-button').click();
await page.waitForFunction(() => !document.querySelector('.typing'), null, { timeout: 120000 }).catch(() => {});
await page.waitForTimeout(1500);
const sourceButton = page.locator('.source-trigger').last();
if (await sourceButton.count()) {
  await sourceButton.click();
  await page.waitForTimeout(500);
}
await shot('chat-citations.png');

await page.goto('http://localhost:3000/chat');
await settle();
const mic = page.getByTitle('Message vocal');
await mic.click();
await page.waitForTimeout(2500);
const finish = page.locator('.recording button');
if (await finish.count()) await finish.click();
await page.locator('.transcript-review').waitFor({ state: 'visible', timeout: 90000 }).catch(() => {});
await shot('voice-review.png');

await page.goto('http://localhost:3000/login');
await settle();
await page.locator('input[name="username"]').fill('admin');
await page.locator('input[name="password"]').fill('LocalAdmin_TounBot_7pK4mN9x');
await page.locator('form button[type="submit"]').click();
await page.waitForURL('**/admin', { timeout: 30000 });
await settle();
await shot('dashboard-kpi.png', true);

await page.goto('http://localhost:3000/admin/rag-quality');
await settle();
await shot('rag-quality.png', true);

await browser.close();
