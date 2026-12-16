import { chromium } from 'playwright'
const baseUrl = process.env.KNATUM_TEST_URL || 'http://127.0.0.1:8080'
const browser = await chromium.launch({headless: true, args: ['--no-sandbox']})
try {
  const context = await browser.newContext({httpCredentials: {username: 'admin', password: 'datum-ci-password'}})
  const page = await context.newPage()
  const browserErrors = []
  const datumResponses = []
  page.on('response', response => {
    const path = new URL(response.url()).pathname
    if (path === '/config' || path === '/datum/config') {
      datumResponses.push({method: response.request().method(), status: response.status(), url: response.url(), location: response.headers()['location'] || null, wwwAuthenticate: response.headers()['www-authenticate'] || null})
    }
    if (response.status() >= 400 && !(response.status() === 401 && path === '/config')) browserErrors.push('HTTP ' + response.status() + ' ' + response.url())
  })
  page.on('requestfailed', request => browserErrors.push('REQUEST FAILED ' + request.url() + ': ' + (request.failure()?.errorText || 'unknown error')))
  page.on('pageerror', error => browserErrors.push(error.stack || error.message))
  page.on('console', message => { if (message.type() === 'error') browserErrors.push(message.text()) })
  await page.goto(baseUrl, {waitUntil: 'domcontentloaded', timeout: 60000})
  const checkDockLinks = async () => {
    for (const [href, label] of [['/wallet#datum', 'Datum'], ['/wallet#wallet-generator', 'Wallet Generator'], ['/wallet#watch', 'Wallet'], ['/wallet#signer', 'Signer']]) {
      const link = page.locator('a[href="' + href + '"]')
      await link.waitFor({state: 'visible', timeout: 30000})
      if ((await link.getAttribute('aria-label')) !== label) throw new Error('Wrong accessible label for ' + href)
    }
  }
  await checkDockLinks()
  const dockWatchImage = page.locator('a[aria-label="Wallet"] img')
  if (!(await dockWatchImage.getAttribute('src')).endsWith('/watch-only.svg')) throw new Error('Knots dock still uses the blurry legacy watch-only image')
  const dockOutline = page.locator('[data-knatum-dock-outline="true"]')
  const dockOutlineHeight = await dockOutline.evaluate(element => element.getBoundingClientRect().height)
  if (dockOutlineHeight < 36 || dockOutlineHeight > 44) throw new Error('Knatum dock outline should retain its compact original height; got ' + dockOutlineHeight + 'px')
  for (const href of ['/knatum-assets/logos/datum.jpg', '/knatum-assets/logos/watch-only.svg', '/knatum-assets/logos/offline-signer.webp', '/knatum-assets/logos/wallet-generator.webp']) {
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
  await page.waitForURL(url => url.pathname === '/wallet' && url.hash === '#datum')
  if (await page.locator('#datum-dot, #datum-label').count() !== 0) throw new Error('DATUM status indicator must not appear in the top bar')
  const datumFrame = page.frameLocator('iframe[title="Knettermans Datum"]')
  const datumFramePage = page.frames().find(frame => frame.url().includes('/datum/open'))
  if (!datumFramePage) throw new Error('Embedded DATUM frame was not created')
  if (await datumFramePage.evaluate(() => history.scrollRestoration) !== 'manual') throw new Error('DATUM frame must disable browser scroll restoration')
  if (await page.locator('.dashboard-panel-toolbar').count()) throw new Error('Duplicate floating Datum toolbar is still present')
  await datumFrame.getByRole('heading', {name: 'Knettermans Datum'}).waitFor({state: 'visible'})
  if (!(await datumFrame.getByText('admin', {exact: true}).isVisible())) throw new Error('DATUM admin username is missing')
  if (!(await datumFrame.locator('code').filter({hasText: 'datum-ci-password'}).isVisible())) throw new Error('DATUM admin password is missing')
  await datumFrame.getByRole('link', {name: 'Continue to Datum'}).click()
  await datumFramePage.waitForURL(url => url.pathname === '/datum/', {timeout: 30000})
  await datumFrame.getByText('DATUM_PROXY_TEST').waitFor({state: 'visible'})
  const configNavigation = datumFramePage.waitForURL(url => url.pathname === '/config', {timeout: 30000})
  await datumFrame.getByRole('link', {name: 'Config'}).click()
  await configNavigation
  // Chromium handles HTTP Digest's intermediate 401 challenge internally when
  // httpCredentials are configured; Playwright's page response events do not
  // consistently expose that handshake. Assert the authenticated page content
  // and stylesheet instead of counting browser-internal challenge responses.
  const assertNativeDatumLayout = async (marker, pageName) => {
    await datumFrame.getByText(marker).waitFor({state: 'visible'})
    await datumFrame.locator('.container .header').waitFor({state: 'visible'})
    await datumFrame.locator('.menu-container').waitFor({state: 'visible'})
    await datumFrame.locator('.tables-container .table-wrapper .table-container').waitFor({state: 'visible'})
    const background = await datumFrame.locator('body').evaluate(element => getComputedStyle(element).backgroundColor)
    if (background !== 'rgb(10, 20, 30)') throw new Error('DATUM ' + pageName + ' stylesheet was not applied: ' + background)
    const stylesheet = await datumFrame.locator('link[rel="stylesheet"]').getAttribute('href')
    if (stylesheet !== '/datum/assets/style.css') throw new Error('DATUM ' + pageName + ' stylesheet path was not rewritten: ' + stylesheet)
  }
  await assertNativeDatumLayout('DATUM_CONFIG_TEST', 'configuration')
  const payoutAddress = datumFrame.locator('#mining_pool_address')
  await payoutAddress.fill('1BoatSLRHtKNngkdXEeobR76b53LETtpyT')
  const payoutFieldColors = await payoutAddress.evaluate(element => {
    const style = getComputedStyle(element)
    return {background: style.backgroundColor, color: style.color}
  })
  // The field is focused after fill(), so the intended focused shade is #111;
  // the unfocused shade is #050505. Both must remain dark with white text.
  if (payoutFieldColors.background !== 'rgb(17, 17, 17)' || payoutFieldColors.color !== 'rgb(255, 255, 255)') {
    throw new Error('Focused DATUM Bitcoin address field must stay dark with readable white text: ' + JSON.stringify(payoutFieldColors))
  }
  await payoutAddress.evaluate(element => element.blur())
  const payoutFieldBlurredColors = await payoutAddress.evaluate(element => {
    const style = getComputedStyle(element)
    return {background: style.backgroundColor, color: style.color}
  })
  if (payoutFieldBlurredColors.background !== 'rgb(5, 5, 5)' || payoutFieldBlurredColors.color !== 'rgb(255, 255, 255)') {
    throw new Error('Unfocused DATUM Bitcoin address field must stay dark with readable white text: ' + JSON.stringify(payoutFieldBlurredColors))
  }
  if (await datumFramePage.evaluate(() => window.scrollY) > 1) throw new Error('DATUM configuration should open at the top')
  const rentedRigLabel = datumFrame.locator('label[for="stratum_vardiff_below_pool_min"]')
  await rentedRigLabel.waitFor({state: 'visible'})
  const rentedRigLabelText = await rentedRigLabel.evaluate(element => element.innerText)
  if (!rentedRigLabelText.includes('minimum difficulty\n(work stays committed at the minimum; recommended for rented rigs)')) throw new Error('DATUM rented-rig explanation must begin on a new line: ' + JSON.stringify(rentedRigLabelText))

  // An address-only change is saved without restarting the Gateway.
  const addressPost = page.waitForResponse(response =>
    response.url().endsWith('/config') && response.request().method() === 'POST' && response.status() === 302)
  const addressReload = page.waitForResponse(response =>
    response.url().endsWith('/config') && response.request().method() === 'GET' && response.status() === 200)
  await datumFrame.getByRole('button', {name: 'Save'}).click()
  await Promise.all([addressPost, addressReload])
  const savedAddress = await datumFrame.locator('#mining_pool_address').inputValue()
  if (savedAddress !== '1BoatSLRHtKNngkdXEeobR76b53LETtpyT') throw new Error('DATUM native save did not persist the submitted payout address: ' + savedAddress)
  await assertNativeDatumLayout('DATUM_CONFIG_TEST', 'configuration after save')

  // Changing the pool host is a native restart-triggering setting. DATUM's
  // original restart page and Continue form must pass through unchanged.
  await datumFrame.locator('#datum_pool_port').fill('28916')
  const restartPost = page.waitForResponse(response =>
    response.url().endsWith('/config') && response.request().method() === 'POST' && response.status() === 302)
  await datumFrame.getByRole('button', {name: 'Save'}).click()
  await restartPost
  await datumFrame.getByText('Changes Successful').waitFor({state: 'visible', timeout: 30000})
  await datumFrame.getByText('DATUM Gateway is restarting... Please wait a few seconds before continuing.').waitFor({state: 'visible'})
  // Continue performs a top-level navigation inside the iframe. Do not depend
  // on observing Chromium's intermediate HTTP Digest challenge/retry as a single
  // response event; wait for DATUM's authenticated configuration form to return.
  const reloadedPoolPort = datumFrame.locator('#datum_pool_port')
  const continueResponse = page.waitForResponse(response => {
    const url = new URL(response.url())
    return url.pathname === '/config'
      && url.searchParams.get('knatum_continue') === '1'
      && response.request().method() === 'GET'
      && response.status() === 200
  }, {timeout: 30000})
  await datumFrame.getByRole('button', {name: 'Continue'}).click()
  await continueResponse
  try {
    await reloadedPoolPort.waitFor({state: 'visible', timeout: 30000})
  } catch (error) {
    const frameState = await datumFramePage.evaluate(() => ({url: location.href, title: document.title, body: document.body?.innerText?.slice(0, 1800) || ''})).catch(e => ({evaluationError: e.message}))
    throw new Error('DATUM Continue did not return to the authenticated config form. Frame state: ' + JSON.stringify(frameState) + '\\nDATUM responses: ' + JSON.stringify(datumResponses) + '\\nBrowser errors: ' + browserErrors.join('\\n') + '\\nOriginal error: ' + error.message)
  }
  const savedPoolHost = await datumFrame.locator('#datum_pool_port').inputValue()
  if (savedPoolHost !== '28916') throw new Error('DATUM restart did not reload the saved pool port: ' + savedPoolHost)
  if ((await datumFrame.locator('#mining_pool_address').inputValue()) !== '1BoatSLRHtKNngkdXEeobR76b53LETtpyT') {
    throw new Error('DATUM restart did not preserve the saved payout address')
  }

  // The same browser credentials and native page layout must work across every DATUM admin page and action.
  await datumFramePage.goto(new URL('/clients', baseUrl).toString())
  await datumFramePage.waitForURL(url => url.pathname === '/clients', {timeout: 30000})
  await assertNativeDatumLayout('DATUM_ADMIN_PAGE_TEST', 'clients')
  await datumFramePage.goto(new URL('/threads', baseUrl).toString())
  await datumFramePage.waitForURL(url => url.pathname === '/threads', {timeout: 30000})
  await assertNativeDatumLayout('DATUM_ADMIN_PAGE_TEST', 'threads')
  const commandStatus = await datumFrame.locator('body').evaluate(async () => {
    const response = await fetch('/cmd', {method: 'POST', headers: {'Content-Type': 'application/x-www-form-urlencoded'}, body: 'csrf=knatum-ci-native-csrf-token'})
    return response.status
  })
  if (commandStatus !== 200) throw new Error('DATUM command endpoint rejected the already-authenticated credentials: HTTP ' + commandStatus)
  // Every wallet route must work from DATUM and from each other wallet section.
  const routes = [
    ['wallet-generator', 'Wallet Generator'],
    ['watch', 'Watch-only wallet'],
    ['signer', 'Offline signer handoff'],
    ['security', 'Keys stay off the server.']
  ]
  const assertWalletRoute = async (id, heading) => {
    await page.waitForURL(url => url.pathname === '/wallet' && url.hash === '#' + id, {timeout: 30000})
    await page.locator('#' + id + '.panel.active').waitFor({state: 'visible'})
    if (await page.locator('.panel:visible').count() !== 1) throw new Error('Navigation to ' + id + ' left multiple sections visible')
    await page.getByRole('heading', {name: heading}).waitFor({state: 'visible'})
  }
  // Header pictograms are the same destinations as the home dock.
  for (const [id, heading] of routes.slice(0, 3)) {
    await page.goto(baseUrl + '/wallet#datum', {waitUntil: 'domcontentloaded'})
    await page.locator('#datum.panel.active iframe').waitFor({state: 'visible'})
    await page.locator('a.wallet-shortcut[href="/wallet#' + id + '"]').click()
    await assertWalletRoute(id, heading)
  }
  // Exercise every in-workspace tab from every wallet page, not just direct loads.
  for (const [fromId] of routes) {
    await page.goto(baseUrl + '/wallet#' + fromId, {waitUntil: 'domcontentloaded'})
    await page.locator('#' + fromId + '.panel.active').waitFor({state: 'visible'})
    for (const [toId, heading] of routes) {
      await page.locator('a.tab[href="/wallet#' + toId + '"]').click()
      await assertWalletRoute(toId, heading)
    }
  }
  // Datum's header pictogram returns to the embedded dashboard from each wallet section.
  for (const [id] of routes) {
    await page.goto(baseUrl + '/wallet#' + id, {waitUntil: 'domcontentloaded'})
    await page.locator('#' + id + '.panel.active').waitFor({state: 'visible'})
    await page.locator('a.brand-shortcut[href="/wallet#datum"]').click()
    await page.waitForURL(url => url.pathname === '/wallet' && url.hash === '#datum', {timeout: 30000})
    await page.locator('#datum.panel.active iframe').waitFor({state: 'visible'})
  }
  // Browser back/forward must keep the URL and selected panel synchronized.
  await page.goto(baseUrl + '/wallet#watch', {waitUntil: 'domcontentloaded'})
  await page.locator('#watch.panel.active').waitFor({state: 'visible'})
  await page.locator('a.tab[href="/wallet#signer"]').click()
  await assertWalletRoute('signer', 'Offline signer handoff')
  await page.goBack()
  await assertWalletRoute('watch', 'Watch-only wallet')
  await page.goForward()
  await assertWalletRoute('signer', 'Offline signer handoff')
  await page.goto(baseUrl + '/wallet#wallet-generator', {waitUntil: 'domcontentloaded'})
  await page.getByText('air-gapped device', {exact: false}).waitFor({state: 'visible'})
  await page.getByRole('button', {name: 'Generate 21-word wallet'}).click()
  try {
    await page.locator('#gen-results:not(.hidden)').waitFor({state: 'visible', timeout: 10000})
  } catch (error) {
    const status = await page.locator('#gen-status').textContent().catch(() => '<missing status element>')
    throw new Error('Wallet Generator did not reveal results. Status: ' + status + '\\nBrowser errors: ' + browserErrors.join('\\n') + '\\nOriginal error: ' + error.message)
  }
  const phrase = await page.locator('#gen-mnemonic').inputValue()
  if (phrase.trim().split(/\s+/).length !== 21) throw new Error('Wallet Generator did not create a 21-word BIP39 phrase')
  if (!(await page.locator('#gen-xpub').textContent()).startsWith('xpub')) throw new Error('Wallet Generator did not derive an account xpub')
  await page.getByRole('button', {name: 'Combined xpub + fingerprint QR for Watch-only Wallet'}).click()
  await page.locator('#qr-modal:not(.hidden)').waitFor({state: 'visible'})
  const combinedQr = JSON.parse(await page.locator('#qr-frame-text').textContent())
  if (combinedQr.type !== 'knettermans-watch-only' || combinedQr.version !== 1 || combinedQr.derivation !== "m/84'/0'/0'") throw new Error('Combined wallet QR format is incompatible')
  if ('mnemonic' in combinedQr || 'passphrase' in combinedQr || 'xprv' in combinedQr) throw new Error('Private wallet data leaked into the public QR')
  await page.getByRole('button', {name: 'Close'}).click()
  await page.evaluate(async () => {
    // A structurally valid PSBT with a 400-byte proprietary global value.
    // It is deliberately >450 bytes so this exercises the animated UR path.
    const tx = [
      2, 0, 0, 0, 1, ...Array(32).fill(0), 0, 0, 0, 0, 0,
      255, 255, 255, 255, 1, ...Array(8).fill(0), 0, 0, 0, 0, 0
    ]
    const raw = new Uint8Array([
      0x70, 0x73, 0x62, 0x74, 0xff,
      1, 0, tx.length, ...tx,
      7, 0xfc, 4, 0x74, 0x65, 0x73, 0x74, 1,
      0xfd, 0x90, 0x01, ...Array(400).fill(0x42),
      0, 0, 0
    ])
    const binary = Array.from(raw, byte => String.fromCharCode(byte)).join('')
    await window.KnatumQr.showPsbtQr(btoa(binary), 'Test PSBT QR')
  })
  await page.locator('#qr-modal:not(.hidden)').waitFor({state: 'visible'})
  if (!(await page.locator('#qr-frame-text').textContent()).startsWith('ur:crypto-psbt/')) throw new Error('Animated PSBT QR is not in the Android-compatible UR format')
  await page.getByRole('button', {name: 'Close'}).click()
  await page.goto(baseUrl, {waitUntil: 'domcontentloaded'})
  // Match the exact Watch-only route; "Wallet" also matches "Wallet Generator".
  const watchOnlyLink = page.locator('a[href="/wallet#watch"]')
  await watchOnlyLink.waitFor({state: 'visible'})
  await watchOnlyLink.click()
  await page.waitForURL(url => url.pathname === '/wallet' && url.hash === '#watch')
  await page.getByText('Knatum', {exact: false}).first().waitFor({state: 'visible'})
  await page.goto(baseUrl, {waitUntil: 'domcontentloaded'})
  await page.getByRole('link', {name: 'Signer'}).click()
  await page.waitForURL(url => url.pathname === '/wallet' && url.hash === '#signer')
  console.log('PASS: React dock, original Radix tabs, wallet routes, and all dock logos')
} finally { await browser.close() }
