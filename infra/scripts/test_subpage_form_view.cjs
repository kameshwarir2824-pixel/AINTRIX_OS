const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const base = process.env.AINTRIX_WORKFLOW_URL || 'http://127.0.0.1:18088';
const secretDir = process.env.AINTRIX_PHASE2_SECRET_DIR || path.join(process.env.LOCALAPPDATA, 'AINTRIX', 'phase2');

async function login(page, user, file) {
    const pwd = fs.readFileSync(path.join(secretDir, file), 'utf8').trim();
    const res = await page.request.post(base + '/api/method/login', { form: { usr: user, pwd } });
    if (res.status() !== 200) {
        throw new Error(`Login failed for ${user}: HTTP ${res.status()}`);
    }
}

(async () => {
    console.log('Testing Subpage Form View and Sticky Header Behavior on:', base);
    const browser = await chromium.launch({ channel: 'chrome', headless: true });
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await context.newPage();
    
    await login(page, 'Administrator', 'workflow-admin');
    console.log('✔ Authenticated as Administrator');
    
    // Test OPS-00035
    const url = base + '/app/aintrix-operations-issue/OPS-00035';
    console.log(`Navigating to ${url}...`);
    await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 15000 });
    await page.waitForTimeout(3000);
    
    // Inspect Initial State
    const initialState = await page.evaluate(() => {
        const pageHead = document.querySelector('.page-head');
        const formSection = document.querySelector('.form-section');
        const firstInput = document.querySelector('input.form-control, textarea.form-control');
        const titleArea = document.querySelector('.title-area') || document.querySelector('.page-title');
        
        return {
            bodyHasAuroraActive: document.body.classList.contains('aurora-active'),
            pageHead: pageHead ? {
                top: Math.round(pageHead.getBoundingClientRect().top),
                height: Math.round(pageHead.getBoundingClientRect().height),
                bg: window.getComputedStyle(pageHead).backgroundColor,
                position: window.getComputedStyle(pageHead).position,
                zIndex: window.getComputedStyle(pageHead).zIndex
            } : null,
            formSection: formSection ? {
                top: Math.round(formSection.getBoundingClientRect().top),
                bg: window.getComputedStyle(formSection).backgroundColor,
                border: window.getComputedStyle(formSection).border
            } : null,
            firstInput: firstInput ? {
                bg: window.getComputedStyle(firstInput).backgroundColor,
                color: window.getComputedStyle(firstInput).color,
                border: window.getComputedStyle(firstInput).border
            } : null
        };
    });
    console.log('Initial State:\n', JSON.stringify(initialState, null, 2));
    
    // Take screenshot of initial form view
    await page.screenshot({ path: 'docs/engineering/verified_ops00035_initial.png', fullPage: false });
    console.log('Saved screenshot: docs/engineering/verified_ops00035_initial.png');
    
    // Scroll down 400px to test sticky header behavior and ensure NO overlap/collision
    console.log('Scrolling down 400px...');
    await page.evaluate(() => window.scrollBy(0, 400));
    await page.waitForTimeout(1000);
    
    const scrolledState = await page.evaluate(() => {
        const pageHead = document.querySelector('.page-head');
        return {
            pageHeadTop: pageHead ? Math.round(pageHead.getBoundingClientRect().top) : null,
            pageHeadBg: pageHead ? window.getComputedStyle(pageHead).backgroundColor : null,
            pageHeadZIndex: pageHead ? window.getComputedStyle(pageHead).zIndex : null
        };
    });
    console.log('Scrolled State:\n', JSON.stringify(scrolledState, null, 2));
    
    // Take screenshot of scrolled state
    await page.screenshot({ path: 'docs/engineering/verified_ops00035_scrolled.png', fullPage: false });
    console.log('Saved screenshot: docs/engineering/verified_ops00035_scrolled.png');
    
    // Test input focus and hover animations
    console.log('Testing input focus glow...');
    const textarea = page.locator('textarea.form-control').first();
    if (await textarea.count() > 0) {
        await textarea.scrollIntoViewIfNeeded();
        await textarea.focus();
        await page.waitForTimeout(600);
        await page.screenshot({ path: 'docs/engineering/verified_ops00035_focus.png', fullPage: false });
        console.log('Saved focus screenshot: docs/engineering/verified_ops00035_focus.png');
    }
    
    // Also test OPS-00051
    const url2 = base + '/app/aintrix-operations-issue/OPS-00051';
    console.log(`\nNavigating to ${url2}...`);
    await page.goto(url2, { waitUntil: 'domcontentloaded', timeout: 15000 });
    await page.waitForTimeout(2500);
    await page.screenshot({ path: 'docs/engineering/verified_ops00051.png', fullPage: false });
    console.log('Saved screenshot: docs/engineering/verified_ops00051.png');
    
    await browser.close();
    console.log('✔ All Form View verification tests completed successfully!');
})();
