const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { request } = require('playwright');

const baseURL = 'http://127.0.0.1:18088';
const site = 'aintrix-phase2-workflow.localhost';
const reportTitle = 'Workflow Registry ' + Date.now();
const restrictedUser = 'phase2-workflow-restricted@example.invalid';
const method = '/api/method/frappe.desk.reportview.export_query';
const jobName = 'frappe.desk.reportview.run_report_view_export_job';

async function login(context, usr, secret) {
    const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, secret), 'utf8').trim();
    assert.equal((await context.post('/api/method/login', { form: { usr, pwd } })).status(), 200);
}

async function list(context, type, fields, filters) {
    const virtual = type === 'RQ Job';
    const route = virtual ? '/api/method/frappe.desk.reportview.get' : '/api/resource/' + encodeURIComponent(type);
    const params = { fields: JSON.stringify(fields), filters: JSON.stringify(filters), order_by: 'creation desc' };
    if (virtual) params.doctype = type;
    const response = await context.get(route, {
        params,
    });
    const result = await response.json();
    assert.equal(response.status(), 200, result.exception || result.exc_type);
    if (!virtual) return result.data;
    return result.message.values.map(row => Object.fromEntries(result.message.keys.map((key, index) => [key, row[index]])));
}

async function check() {
    const [admin, restricted, guest] = await Promise.all(
        Array.from({ length: 3 }, () => request.newContext({ baseURL })),
    );
    try {
        await login(admin, 'Administrator', 'workflow-admin');
        await login(restricted, restrictedUser, 'restricted');
        const desk = await admin.get('/desk');
        assert.equal(desk.status(), 200);
        assert.match(await desk.text(), new RegExp('"sitename"\\s*:\\s*"' + site.replaceAll('.', '\\.') + '"'));

        const query = {
            doctype: 'Aintrix Entity Profile',
            fields: JSON.stringify(['name', 'registered_name']),
            filters: JSON.stringify({ name: 'WTV' }),
            file_format_type: 'CSV',
            export_in_background: '1',
            title: reportTitle,
        };
        const jobFilters = { job_name: jobName };
        const previous = await list(admin, 'RQ Job', ['name'], jobFilters);
        for (const actor of [restricted, guest]) {
            const response = await actor.get(method, { params: query });
            assert.ok([401, 403].includes(response.status()), `Expected export denial, got ${response.status()}`);
        }
        assert.deepEqual(await list(admin, 'RQ Job', ['name'], jobFilters), previous);
        console.log('PASS restricted and Guest export initiation denied without queuing');
        const allowed = await admin.get(method, { params: query });
        assert.equal(allowed.status(), 200);
        assert.match(JSON.stringify(await allowed.json()), /generated in the background/i);

        const fileFilters = { attached_to_doctype: 'Report', attached_to_name: reportTitle };
        let file;
        let job;
        for (let attempt = 0; attempt < 40; attempt++) {
            const files = await list(admin, 'File', ['name', 'file_url', 'owner', 'is_private'], fileFilters);
            assert.ok(files.length <= 1);
            file = files[0];
            const jobs = await list(admin, 'RQ Job', ['name', 'status'], jobFilters);
            job = jobs.find(candidate => !previous.some(old => old.name === candidate.name));
            if (file && job?.status === 'finished') break;
            assert.notEqual(job?.status, 'failed');
            await new Promise(resolve => setTimeout(resolve, 500));
        }
        assert.ok(file);
        assert.equal(job?.status, 'finished');
        assert.equal(file.owner, 'Administrator');
        assert.equal(file.is_private, 1);
        assert.match(file.file_url, /^\/private\/files\//);
        const download = await admin.get(file.file_url);
        assert.equal(download.status(), 200);
        const csv = await download.text();
        assert.match(csv, /"WTV","Workflow Test Updated"/);
        assert.doesNotMatch(csv, /WSC|Excluded Workflow Row/);
        const jobRoute = '/api/resource/RQ%20Job/' + encodeURIComponent(job.name);
        const status = await admin.get(jobRoute);
        assert.equal(status.status(), 200);
        assert.equal((await status.json()).data.status, 'finished');
        for (const actor of [restricted, guest]) {
            for (const route of [
                jobRoute,
                '/api/resource/File/' + encodeURIComponent(file.name),
                file.file_url,
            ]) {
                assert.ok([401, 403, 404].includes((await actor.get(route)).status()), route);
            }
            const jobs = await actor.get('/api/method/frappe.desk.reportview.get', {
                params: { doctype: 'RQ Job', fields: '["name","status"]', order_by: 'creation desc' },
            });
            assert.ok([401, 403].includes(jobs.status()), `Job list denial returned ${jobs.status()}`);
        }
        console.log('PASS finished job, filtered export, private File and status/download denial');
        assert.deepEqual(await list(admin, 'Email Queue', ['name'], []), []);
        console.log('PASS no outbound email queued on the muted disposable site');
    } finally {
        await Promise.all([admin.dispose(), restricted.dispose(), guest.dispose()]);
    }
}

check().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
