// Browser checks for the ticker hub previews (assets/ticker.js) against the test WordPress from setup_wp.sh,
// whose mu-plugin tests/wp/mu/fake-ticker.php prints a ticker. Run: SITE_URL=… node tests/wp/check_ticker.js
// Needs Playwright (NODE_PATH pointing at a global install is fine). SHOTS=dir saves screenshots.
const { chromium } = require('playwright');

const SITE = (process.env.SITE_URL || 'http://127.0.0.1:8080').replace(/\/$/, '');
const fails = [];
function check(cond, msg) { console.log((cond ? 'PASS ' : 'FAIL ') + msg); if (!cond) fails.push(msg); }

(async () => {
	const browser = await chromium.launch();
	try {
		// ---- desktop: hover, label lookup, keyboard -------------------------------------------------
		const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
		const previewCalls = [];
		page.on('request', (r) => { if (r.url().includes('/ipob/v1/hub-preview')) previewCalls.push(r.url()); });
		await page.goto(SITE + '/', { waitUntil: 'load' });
		await page.waitForTimeout(300);
		check(previewCalls.length === 0, 'no preview request until a visitor interacts');

		const pop = page.locator('#ipob-hubpop');
		await page.hover('[data-ipob-term="index:nifty-50"]', { force: true });
		await pop.waitFor({ state: 'visible', timeout: 3000 }).catch(() => {});
		check(await pop.isVisible(), 'hover on a ticker item opens the popover');
		check((await pop.locator('.ipob-hubpop-title').innerText()).includes('Nifty 50'), 'popover names the hub');
		check(await pop.locator('.ipob-hubpop-list li').count() === 2, 'popover lists our latest posts for the term');
		const more = pop.locator('.ipob-hubpop-more');
		check((await more.getAttribute('href')).endsWith('/index/nifty-50/') && (await more.innerText()).includes('Open Nifty 50 hub'), 'popover links to the hub');
		check(await page.locator('.ipob-ticker.ipob-ticker-paused').count() === 1, 'marquee is paused while the popover is open');
		check(await page.getAttribute('[data-ipob-term="index:nifty-50"]', 'aria-expanded') === 'true', 'item announces aria-expanded=true');
		if (process.env.SHOTS) { await page.screenshot({ path: process.env.SHOTS + '/ticker-hover.png', clip: { x: 0, y: 0, width: 640, height: 300 } }); }

		await page.mouse.move(900, 600);
		await page.waitForTimeout(500);
		check(!(await pop.isVisible()), 'popover closes when the pointer leaves');
		check(await page.locator('.ipob-ticker.ipob-ticker-paused').count() === 0, 'marquee resumes after closing');

		await page.hover('li.ticker-item >> nth=0', { force: true });
		await page.waitForTimeout(800);
		check(await pop.isVisible() && (await pop.innerText()).includes('Nifty 50'), 'label-only item ("NIFTY 50 25,114.30 ▲") resolves by name');
		await page.mouse.move(900, 600);
		await page.waitForTimeout(500);

		const before = previewCalls.length;
		await page.hover('li.ticker-item >> nth=1', { force: true });
		await page.waitForTimeout(800);
		check(!(await pop.isVisible()), 'unknown ticker label shows no popover');
		await page.hover('li.ticker-item >> nth=0', { force: true });
		await page.waitForTimeout(400);
		check(previewCalls.length === before + 1, 'previews are cached in the page (one request per term)');
		await page.mouse.move(900, 600);
		await page.waitForTimeout(500);

		await page.hover('li.ticker-item >> nth=2', { force: true });
		await page.waitForTimeout(800);
		check(await pop.isVisible() && (await pop.innerText()).includes('Bank Nifty'), 'NIFTY BANK label opens the Bank Nifty preview');
		await page.mouse.move(900, 600);
		await page.waitForTimeout(500);
		await page.hover('li.ticker-item >> nth=3', { force: true });
		await page.waitForTimeout(800);
		check(!(await pop.isVisible()), 'hub without posts (Sensex) shows no popover');
		await page.mouse.move(900, 600);
		await page.waitForTimeout(300);

		// keyboard
		await page.focus('[data-ipob-term="index:nifty-50"]');
		await page.waitForTimeout(600);
		check(await pop.isVisible(), 'keyboard focus opens the popover');
		await page.keyboard.press('Tab');
		check(await page.evaluate(() => document.activeElement && document.activeElement.closest('#ipob-hubpop') !== null), 'Tab moves into the popover');
		await page.keyboard.press('Escape');
		check(!(await pop.isVisible()), 'Escape closes the popover');
		check(await page.evaluate(() => document.activeElement && document.activeElement.getAttribute('data-ipob-term') === 'index:nifty-50'), 'Escape returns focus to the ticker item');
		check(await page.getAttribute('li.ticker-item >> nth=0', 'tabindex') === '0', 'label items become keyboard-focusable once prepared');
		await page.close();

		// ---- touch: bottom sheet ---------------------------------------------------------------------
		const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
		const m = await ctx.newPage();
		await m.goto(SITE + '/', { waitUntil: 'load' });
		const url = m.url();
		await m.tap('.ipob-ticker a[href*="/stock/acmerings/"]', { force: true });
		const sheet = m.locator('#ipob-hubpop.ipob-hubpop--sheet');
		await sheet.waitFor({ state: 'visible', timeout: 3000 }).catch(() => {});
		check(await sheet.isVisible(), 'tap on touch opens a bottom sheet');
		check(m.url() === url, 'first tap previews instead of navigating');
		check(await m.getAttribute('#ipob-hubpop', 'aria-modal') === 'true' && await m.locator('.ipob-hubpop-backdrop.is-open').count() === 1, 'sheet is modal with a backdrop');
		const box = await sheet.boundingBox();
		check(box && Math.abs(box.y + box.height - 844) < 2 && box.x >= 0 && Math.abs(box.width - 390) < 1, 'sheet is docked to the bottom, exactly full width');
		const close = await m.locator('.ipob-hubpop-close').boundingBox();
		check(close && close.x + close.width <= 390 && close.width >= 44 && close.height >= 44, 'close button is on screen with a 44px touch target');
		check((await sheet.innerText()).includes('Acme Smart Rings'), 'sheet shows the stock hub preview');
		if (process.env.SHOTS) { await m.screenshot({ path: process.env.SHOTS + '/ticker-sheet.png' }); }
		await m.tap('.ipob-hubpop-close');
		await m.waitForTimeout(200);
		check(!(await sheet.isVisible()), 'close button dismisses the sheet');
		await ctx.close();
	} finally {
		await browser.close();
	}
	console.log(`\n${fails.length} failure(s)`);
	process.exit(fails.length ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
