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
    console.log('Testing Workspace, List, Tree, and Report views on:', base);
    const browser = await chromium.launch({ channel: 'chrome', headless: true });
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await context.newPage();
    
    await login(page, 'Administrator', 'workflow-admin');
    console.log('✔ Authenticated as Administrator');
    
    const testCases = [
        {
            name: 'Workspace /desk/aintrix-home',
            url: base + '/desk/aintrix-home',
            screenshot: 'docs/engineering/verified_workspace_home.png'
        },
        {
            name: 'DocType List View: Aintrix Operations Issue',
            url: base + '/app/aintrix-operations-issue',
            screenshot: 'docs/engineering/verified_list_operations_issue.png'
        },
        {
            name: 'Native ERPNext List View: Company',
            url: base + '/app/company',
            screenshot: 'docs/engineering/verified_list_company.png'
        },
        {
            name: 'Company Tree View',
            url: base + '/app/company/view/tree',
            screenshot: 'docs/engineering/verified_tree_company.png'
        },
        {
            name: 'General Ledger Report View',
            url: base + '/app/query-report/General%20Ledger',
            screenshot: 'docs/engineering/verified_report_gl.png'
        }
    ];
    
    for (const tc of testCases) {
        console.log(`\nTesting: ${tc.name} (${tc.url})...`);
        await page.goto(tc.url, { waitUntil: 'domcontentloaded', timeout: 15000 });
        await page.waitForTimeout(3000);
        
        const info = await page.evaluate(() => {
            const head = document.querySelector('.page-head');
            const titleEl = document.querySelector('#aurora-current-title');
            return {
                auroraActive: document.body.classList.contains('aurora-active'),
                currentTitle: titleEl ? titleEl.textContent : null,
                headBg: head ? window.getComputedStyle(head).backgroundColor : null,
                bodyBg: window.getComputedStyle(document.body).backgroundColor,
                sidebarVisible: !!document.getElementById('aurora-nav'),
                headerVisible: !!document.querySelector('.aurora-global-header')
            };
        });
        
        console.log('Metrics for', tc.name, ':', JSON.stringify(info, null, 2));
        if (!info.auroraActive) {
            throw new Error(`FAIL: aurora-active class not found on ${tc.name}`);
        }
        await page.screenshot({ path: tc.screenshot, fullPage: false });
        console.log(`✔ Saved screenshot: ${tc.screenshot}`);
    }
    
    await browser.close();
    console.log('\n✔ ALL WORKSPACE, LIST, TREE, AND REPORT SUBPAGES VERIFIED WITH AURORA THEME!');
})();
