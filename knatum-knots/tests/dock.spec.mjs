import { chromium } from 'playwright'
const baseUrl = process.env.KNATUM_TEST_URL || 'http://127.0.0.1:8080'
const browser = await chromium.launch({headless: true, args: ['--no-sandbox']})
try {
  const page = await browser.newPage()
  await page.goto(baseUrl, {waitUntil: 'domcontentloaded', timeout: 60000})
  const checkDockLinks = async () => {
    for (const [href, label] of [['/datum/', 'Datum'], ['/wallet#watch', 'Wallet'], ['/wallet#signer', 'Signer']]) {
      const link = page.locator('a[href="' + href + '"]')
      await link.waitFor({state: 'visible', timeout: 30000})
      if ((await link.getAttribute('aria-label')) !== label) throw new Error('Wrong accessible label for ' + href)
    }
  }
  await checkDockLinks()
  for (const href of ['/knatum-assets/logos/datum.jpg', '/knatum-assets/logos/watch-only.webp', '/knatum-assets/logos/offline-signer.webp']) {
    const response = await page.request.get(new URL(href, baseUrl).toString())
    if (!response.ok()) throw new Error('Dock logo failed to load: ' + href)
  }
  if (await page.locator('[role="tablist"] [role="tab"]').count() !== 3) throw new Error('Original Radix tabs changed')
  await page.getByRole('tab', {name: 'Insights'}).click()
  await page.waitForURL(url => url.pathname === '/insights')
  await checkDockLinks()
  await page.getByRole('tab', {name: 'Settings'}).click()
  await page.waitForURL(url => url.pathname === '/settings')
  await checkDockLinks()
  await page.getByRole('link', {name: 'Datum'}).click()
  await page.waitForURL(url => url.pathname === '/datum/')
  await page.getByText('DATUM_PROXY_TEST').waitFor({state: 'visible'})
  await page.goto(baseUrl, {waitUntil: 'domcontentloaded'})
  await page.getByRole('link', {name: 'Wallet'}).click()
  await page.waitForURL(url => url.pathname === '/wallet' && url.hash === '#watch')
  await page.getByText('Knatum', {exact: false}).first().waitFor({state: 'visible'})
  await page.goto(baseUrl, {waitUntil: 'domcontentloaded'})
  await page.getByRole('link', {name: 'Signer'}).click()
  await page.waitForURL(url => url.pathname === '/wallet' && url.hash === '#signer')
  console.log('PASS: React dock, original Radix tabs, all three routes, and all three logos')
} finally { await browser.close() }
