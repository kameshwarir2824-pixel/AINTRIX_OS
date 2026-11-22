const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const base = 'http://127.0.0.1:18088';
const principal = 'phase2-workflow-restricted@example.invalid';
const delegate = 'workflow-delegate@example.invalid';
const resource = base + '/api/resource/Aintrix%20Access%20Proposal';
const doaResource = base + '/api/resource/Aintrix%20Delegation%20Authority';
const profile = base + '/api/resource/Aintrix%20Entity%20Profile/WTV';

async function login(page, user, file) {
    const pwd = fs.readFileSync(path.join(process.env.AINTRIX_PHASE2_SECRET_DIR, file), 'utf8').trim();
    assert.equal((await page.request.post(base + '/api/method/login', { form: { usr: user, pwd } })).status(), 200);
}

async function check() {
    const browser = await chromium.launch({ channel: 'chrome' });
    try {
        const admin = await browser.newPage();
        const restricted = await browser.newPage();
        const guest = await browser.newPage();
        await login(admin, 'Administrator', 'workflow-admin');
        await admin.goto(base + '/desk');
        await admin.waitForFunction(() => window.frappe?.boot);
        assert.equal(await admin.evaluate(() => frappe.boot.sitename), 'aintrix-phase2-workflow.localhost');
        await login(restricted, principal, 'restricted');
        assert.equal((await restricted.request.get(profile)).status(), 403);

        const csrf = await admin.evaluate(() => frappe.csrf_token);
        const options = data => ({ data, headers: { 'X-Frappe-CSRF-Token': csrf } });
        const draft = {
            company: 'Workflow Test Venture',
            requester: 'Administrator',
            principal,
            access_category: 'Operational',
            purpose: 'Synthetic access review',
            valid_from: '2026-11-17',
            valid_until: '2099-12-01',
        };

        // 1. Invalid date check
        const invalid = await admin.request.post(resource, options({ ...draft, valid_until: '2026-11-16' }));
        assert.equal(invalid.status(), 417);
        assert.match(JSON.stringify(await invalid.json()), /Valid Until must be on or after Valid From/);

        // 2. Create proposal
        const created = await admin.request.post(resource, options(draft));
        assert.equal(created.status(), 200);
        const name = (await created.json()).data.name;

        // 3. Dry-run permission preview
        const previewRes = await admin.request.get(base + `/api/method/aintrix_os.aintrix_os.doctype.aintrix_access_proposal.aintrix_access_proposal.preview_access_change?proposal_name=${name}`);
        assert.equal(previewRes.status(), 200);
        const previewData = (await previewRes.json()).message;
        assert.equal(previewData.status, 'BLOCKED_PENDING_ADR0002');
        assert.equal(previewData.disclaimer, 'PREVIEW ONLY — NO ACCESS GRANTED');
        assert.equal(previewData.simulated_mutations.roles_added, 0);

        // 4. Desk Form interaction & Review
        await admin.evaluate(name => frappe.set_route('Form', 'Aintrix Access Proposal', name), name);
        const purpose = admin.locator('textarea[data-fieldname="purpose"]:visible');
        await purpose.waitFor();
        assert.equal(await purpose.inputValue(), draft.purpose);
        const review = admin.locator('select[data-fieldname="review_status"]:visible');
        await review.selectOption('Reviewed');
        await admin.waitForFunction(() => cur_frm.doc.review_status === 'Reviewed');
        await admin.evaluate(() => cur_frm.save());
        const reviewed = (await (await admin.request.get(resource + '/' + name)).json()).data;
        assert.equal(reviewed.review_status, 'Reviewed');
        assert.ok(reviewed.reviewed_at);
        assert.equal((await admin.request.put(resource + '/' + name, options({ purpose: 'Changed after review' }))).status(), 417);

        // 5. Withdrawal
        const withdrawn = admin.locator('input[data-fieldname="withdrawn"]:visible');
        await withdrawn.check();
        await admin.waitForFunction(() => Number(cur_frm.doc.withdrawn) === 1);
        await admin.evaluate(() => cur_frm.save());
        await admin.reload();
        await withdrawn.waitFor();
        assert.ok(await withdrawn.isChecked());
        await admin.locator('.timeline-item').filter({ hasText: 'Withdrawn' }).first().waitFor();
        const reopen = await admin.request.put(resource + '/' + name, options({ withdrawn: 0 }));
        assert.equal(reopen.status(), 417);

        // 6. Rejection with Reason
        const rejectedDraft = {
            ...draft,
            purpose: 'Proposal to test rejection flow',
        };
        const rejCreated = await admin.request.post(resource, options(rejectedDraft));
        assert.equal(rejCreated.status(), 200);
        const rejName = (await rejCreated.json()).data.name;

        // Missing reason fails
        const badRej = await admin.request.put(resource + '/' + rejName, options({ review_status: 'Rejected', rejection_reason: '' }));
        assert.equal(badRej.status(), 417);

        // Valid rejection succeeds
        const goodRej = await admin.request.put(resource + '/' + rejName, options({
            review_status: 'Rejected',
            rejection_reason: 'Rejected due to absence of statutory signing authorization'
        }));
        assert.equal(goodRej.status(), 200);
        const rejData = (await goodRej.json()).data;
        assert.equal(rejData.review_status, 'Rejected');
        assert.ok(rejData.rejection_reason);

        // Terminal: cannot edit rejected proposal
        const tamperRej = await admin.request.put(resource + '/' + rejName, options({ purpose: 'Tampered purpose' }));
        assert.equal(tamperRej.status(), 417);

        // 7. Delegation creation & self-delegation denial
        const badDelegation = await admin.request.post(resource, options({
            ...draft,
            is_delegation: 1,
            delegator: principal,
            delegate: principal,
            delegated_capability: 'Operational Approval'
        }));
        assert.equal(badDelegation.status(), 417);
        assert.match(JSON.stringify(await badDelegation.json()), /Delegator cannot self-assign delegation/);

        const goodDelegation = await admin.request.post(resource, options({
            ...draft,
            is_delegation: 1,
            delegator: principal,
            delegate: delegate,
            delegated_capability: 'Operational Approval'
        }));
        assert.equal(goodDelegation.status(), 200);

        // 8. Create a dedicated reviewed proposal for review queues
        const reviewedProposal = await admin.request.post(resource, options({
            ...draft,
            purpose: 'Retained reviewed proposal'
        }));
        assert.equal(reviewedProposal.status(), 200);
        const reviewedPropName = (await reviewedProposal.json()).data.name;
        const reviewAction = await admin.request.put(resource + '/' + reviewedPropName, options({ review_status: 'Reviewed' }));
        assert.equal(reviewAction.status(), 200);

        // 9. Access Review API
        const reviewListRes = await admin.request.get(base + '/api/method/aintrix_os.aintrix_os.page.aintrix_access_review.aintrix_access_review.get_review?company=Workflow%20Test%20Venture');
        assert.equal(reviewListRes.status(), 200);
        const reviewList = (await reviewListRes.json()).message;
        assert.ok(reviewList.counts.Pending >= 0);
        assert.ok(reviewList.counts.Reviewed >= 1);
        assert.ok(reviewList.counts.Rejected >= 1);
        assert.ok(reviewList.counts.Withdrawn >= 1);
        assert.ok(reviewList.delegation_count >= 1);

        // 10. Negative security: restricted and guest denied
        for (const actor of [restricted, guest]) {
            assert.equal((await actor.request.get(resource)).status(), 403);
            assert.equal((await actor.request.get(resource + '/' + name)).status(), 403);
            assert.equal((await actor.request.get(doaResource)).status(), 403);
            assert.equal((await actor.request.get(profile)).status(), 403);
            assert.equal((await actor.request.get(base + '/api/resource/Aintrix%20Proposal%20Expiry')).status(), 403);
            assert.equal((await actor.request.get(base + '/api/method/aintrix_os.aintrix_os.page.aintrix_access_review.aintrix_access_review.get_review?company=Workflow%20Test%20Venture')).status(), 403);
        }

        // 11. Expired proposals
        const expired = await admin.request.post(resource, options({
            ...draft, valid_from: '2000-01-01', valid_until: '2000-01-02',
        }));
        assert.equal(expired.status(), 200);
        const expiredName = (await expired.json()).data.name;
        assert.equal((await admin.request.put(resource + '/' + expiredName, options({ review_status: 'Reviewed' }))).status(), 417);
        const extension = await admin.request.put(resource + '/' + expiredName, options({ valid_until: '2099-12-01' }));
        assert.equal(extension.status(), 417);
        assert.match(JSON.stringify(await extension.json()), /Expired proposal dates cannot change/);

        console.log('PASS proposal review, rejection with reason, delegation models, dry-run preview, and access denial');
    } finally {
        await browser.close();
    }
}

check().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
