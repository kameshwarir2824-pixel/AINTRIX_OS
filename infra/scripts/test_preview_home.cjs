const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

async function main() {
    const secrets = process.env.AINTRIX_PHASE2_SECRET_DIR || path.join(process.env.LOCALAPPDATA, 'AINTRIX/phase2');
    const pwd = fs.readFileSync(path.join(secrets, 'workflow-admin'), 'utf8').trim();
    const browser = await chromium.launch({ channel: 'chrome', headless: true });
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });

    console.log('Logging in...');
    const loginRes = await page.request.post('http://127.0.0.1:18088/api/method/login', {
        form: { usr: 'Administrator', pwd: pwd }
    });
    console.log('Login status:', loginRes.status());

    page.on('console', msg => console.log('BROWSER LOG:', msg.type(), msg.text()));
    page.on('response', resp => {
        if (resp.url().includes('aintrix_home') || resp.url().includes('aurora')) {
            console.log('NETWORK:', resp.status(), resp.url());
        }
    });

    console.log('Navigating to /app/aintrix-home...');
    await page.goto('http://127.0.0.1:18088/desk');
    await page.evaluate(() => {
        localStorage.clear();
        sessionStorage.clear();
    });
    await page.goto('http://127.0.0.1:18088/app/aintrix-home', { waitUntil: 'networkidle', timeout: 30000 });
    await page.waitForTimeout(3000);

    const outDir = path.join(__dirname, '../../docs/engineering');
    const screenshotPath = path.join(outDir, 'home_redesign_preview.png');
    await page.screenshot({ path: screenshotPath, fullPage: true });
    console.log('Saved screenshot to:', screenshotPath);

    await browser.close();
}

main().catch(err => {
    console.error('Error:', err);
    process.exit(1);
});
