const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { request } = require('playwright');

const baseURL = 'http://127.0.0.1:18087';
const whoami = '/api/method/frappe.auth.get_logged_user';
const profile = '/api/resource/Aintrix%20Entity%20Profile/DMA';
const user = 'phase2-browser-restricted@example.invalid';

async function check() {
    const anonymous = await request.newContext({ baseURL });
    const signedIn = await request.newContext({ baseURL });
    try {
        const guest = await anonymous.get(profile);
        assert.equal(guest.status(), 403);

        const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, 'restricted'), 'utf8').trim();
        const login = await signedIn.post('/api/method/login', { form: { usr: user, pwd } });
        assert.equal(login.status(), 200);
        const identity = await signedIn.get(whoami);
        assert.equal(identity.status(), 200);
        assert.equal((await identity.json()).message, user);
        assert.equal((await signedIn.get(profile)).status(), 403);

        const desk = await signedIn.get('/desk');
        const html = await desk.text();
        assert.match(html, /"sitename"\s*:\s*"aintrix-phase2\.localhost"/);
        const csrf = html.match(/frappe\.csrf_token\s*=\s*"([^"]+)"/)?.[1];
        assert.ok(csrf);
        const savedSession = await signedIn.storageState();
        assert.ok(savedSession.cookies.some(cookie => cookie.name === 'sid' && cookie.httpOnly));
        const logout = await signedIn.post('/api/method/logout', { headers: { 'X-Frappe-CSRF-Token': csrf } });
        assert.equal(logout.status(), 200);

        const previousSession = await request.newContext({ baseURL, storageState: savedSession });
        try {
            const loggedOut = await previousSession.get(whoami);
            assert.ok([401, 403].includes(loggedOut.status()));
            assert.equal((await previousSession.get(profile)).status(), 403);
        } finally {
            await previousSession.dispose();
        }
        console.log('PASS restricted sign-in, HttpOnly session, logout invalidation and registry denial');
    } finally {
        await Promise.all([anonymous.dispose(), signedIn.dispose()]);
    }
}

check().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
