const { chromium } = require('playwright');
const path = require('path');

(async () => {
    const browser = await chromium.launch({ headless: true });
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page = await context.newPage();

    page.on('console', msg => console.log('PAGE LOG:', msg.text()));
    page.on('pageerror', err => console.log('PAGE ERROR:', err.message));

    const base = 'http://127.0.0.1:18088';
    const secretDir = process.env.AINTRIX_PHASE2_SECRET_DIR || path.join(process.env.LOCALAPPDATA, 'AINTRIX', 'phase2');
    const pwd = require('fs').readFileSync(path.join(secretDir, 'workflow-admin'), 'utf8').trim();

    // 1. Authenticate via API
    console.log('Logging in via API...');
    const loginRes = await page.request.post(base + '/api/method/login', {
        form: { usr: 'Administrator', pwd }
    });
    console.log('Login status:', loginRes.status());
    await page.goto(base + '/desk', { waitUntil: 'domcontentloaded' });

    // Set light theme
    await page.evaluate(() => {
        document.documentElement.dataset.theme = 'light';
        localStorage.setItem('aintrix-appearance', 'light');
    });

    // 2. Navigate to Compliance Obligation
    console.log('\n--- Navigating to /desk/aintrix-os/aintrix-compliance-obligation ---');
    await page.goto(base + '/desk/aintrix-os/aintrix-compliance-obligation');
    await page.waitForTimeout(3000);

    const complianceHighlight = await page.evaluate(() => {
        const activeLink = document.querySelector('#aurora-nav a[aria-current="page"]');
        const allLinks = Array.from(document.querySelectorAll('#aurora-nav a')).map(a => ({
            text: a.innerText.trim(),
            route: a.dataset.route,
            href: a.href,
            active: a.getAttribute('aria-current') === 'page' || a.classList.contains('active')
        }));
        return {
            currentRoute: frappe.get_route ? frappe.get_route() : null,
            activeLink: activeLink ? activeLink.innerText.trim() : null,
            allLinks
        };
    });
    console.log('Compliance Route Info:', complianceHighlight.currentRoute);
    console.log('Active Link in Sidebar:', complianceHighlight.activeLink);
    await page.screenshot({ path: path.join(__dirname, '../../docs/engineering/debug_compliance_sidebar.png') });

    // 3. Navigate to Command Centre
    console.log('\n--- Navigating to /desk/aintrix_os/aintrix_command ---');
    await page.goto(base + '/desk/aintrix_os/aintrix_command');
    await page.waitForTimeout(3000);

    const commandDom = await page.evaluate(() => {
        const activeLink = document.querySelector('#aurora-nav a[aria-current="page"]');
        const mainElements = Array.from(document.querySelectorAll('.page-container .layout-main-section *'))
            .map(el => ({ tag: el.tagName, class: el.className, text: el.innerText ? el.innerText.substring(0, 30) : '' }))
            .filter(e => e.class && (e.class.includes('aintrix') || e.class.includes('aurora')));
        return {
            currentRoute: frappe.get_route ? frappe.get_route() : null,
            activeLink: activeLink ? activeLink.innerText.trim() : null,
            mainElements: mainElements.slice(0, 15)
        };
    });
    console.log('Command Route Info:', commandDom.currentRoute);
    console.log('Active Link in Command:', commandDom.activeLink);

    // Verify empty containers
    const emptyContainerCheck = await page.evaluate(() => {
        const containers = Array.from(document.querySelectorAll('.aintrix-registry-actions, .aurora-feed'));
        return containers.map(c => {
            const rect = c.getBoundingClientRect();
            const computed = getComputedStyle(c);
            return {
                display: computed.display,
                height: rect.height,
                childCount: c.children.length,
                text: c.innerText.trim()
            };
        });
    });
    console.log('Containers on Command Centre:', JSON.stringify(emptyContainerCheck, null, 2));

    await page.screenshot({ path: path.join(__dirname, '../../docs/engineering/verified_command_light_clean.png') });

    // 4. Test Dark Mode
    console.log('\n--- Testing Dark Mode on /desk/aintrix-os/aintrix-compliance-obligation ---');
    await page.evaluate(() => {
        document.documentElement.dataset.theme = 'dark';
        localStorage.setItem('aintrix-appearance', 'dark');
    });
    await page.goto(base + '/desk/aintrix-os/aintrix-compliance-obligation');
    await page.waitForTimeout(3000);
    const darkComplianceHighlight = await page.evaluate(() => {
        const activeLink = document.querySelector('#aurora-nav a[aria-current="page"]');
        return activeLink ? activeLink.innerText.trim() : null;
    });
    console.log('Dark Mode Active Link in Sidebar:', darkComplianceHighlight);
    await page.screenshot({ path: path.join(__dirname, '../../docs/engineering/verified_compliance_dark_clean.png') });

    await browser.close();
    console.log('Finished debug run successfully.');
})();
