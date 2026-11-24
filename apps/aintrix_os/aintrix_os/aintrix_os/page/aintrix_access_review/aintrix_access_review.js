frappe.pages['aintrix-access-review'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __('Synthetic Access Review'), single_column: true });
    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    status.textContent = __('Select a Company.');
    const results = document.createElement('section');
    results.className = 'aintrix-registry-actions';
    results.setAttribute('aria-label', __('Access proposal review'));
    page.main.append(status, results);
    page.add_field({ label: __('Company'), fieldname: 'company', fieldtype: 'Link', options: 'Company' });
    page.add_field({ label: __('Proposed User'), fieldname: 'principal', fieldtype: 'Link', options: 'User' });
    page.add_field({ label: __('Search proposals'), fieldname: 'text', fieldtype: 'Data' });
    page.add_field({ label: __('State'), fieldname: 'state', fieldtype: 'Select', options: 'All\nPending\nReviewed\nRejected\nExpired\nWithdrawn' });
    let sequence = 0;
    page.add_inner_button(__('Export CSV'), () => {
        const filters = Object.fromEntries(Object.entries(page.get_form_values()).filter(([, value]) => value));
        if (!filters.company) return frappe.msgprint(__('Select a Company.'));
        window.open('/api/method/aintrix_os.aintrix_os.page.aintrix_access_review.aintrix_access_review.export_review?'
            + new URLSearchParams(filters), '_blank', 'noopener');
    }, __('Export'));
    page.add_inner_button(__('Show Access Review'), async () => {
        const { company, state, text, principal } = page.get_form_values();
        const request = ++sequence;
        results.replaceChildren();
        status.textContent = company ? __('Loading access reviews…') : __('Select a Company.');
        if (!company) return;
        try {
            const { message } = await frappe.call({
                method: 'aintrix_os.aintrix_os.page.aintrix_access_review.aintrix_access_review.get_review',
                type: 'GET', args: { company, state: state || 'All', text, principal },
            });
            if (request !== sequence) return;
            const counts = Object.entries(message.counts).map(([label, count]) => __(label) + ': ' + count).join(' · ');
            status.textContent = counts || __('No proposals.');
            const scheduler = document.createElement('p');
            scheduler.textContent = message.evaluator?.last_execution
                ? __('Expiry evaluator last ran {0}', [frappe.datetime.str_to_user(message.evaluator.last_execution)])
                : __('Expiry evaluator has no recorded run.');
            results.append(scheduler);
            for (const row of message.rows) {
                const button = document.createElement('button');
                button.type = 'button';
                button.className = 'btn btn-default';
                button.textContent = __('{0} · {1} · {2} days old', [row.name, __(row.state), row.age_days]);
                button.addEventListener('click', () => frappe.set_route('Form', 'Aintrix Access Proposal', row.name));
                results.append(button);
                for (const event of row.audit_events) {
                    const audit = document.createElement('p');
                    audit.textContent = __('Recorded actor {0} · {1} · {2}', [event.actor, event.recorded_at, JSON.stringify(event.changes)]);
                    results.append(audit);
                }
                if (row.expiry_event) {
                    const audit = document.createElement('button');
                    audit.type = 'button';
                    audit.className = 'btn btn-default';
                    audit.textContent = __('Expiry audit for {0}', [row.name]);
                    audit.addEventListener('click', () => frappe.set_route('Form', 'Aintrix Proposal Expiry', row.expiry_event.name));
                    results.append(audit);
                }
            }
        } catch {
            if (request === sequence) status.textContent = __('Access reviews could not be loaded.');
        }
    });
    window.aintrixAurora.prepare(page, 'Review access requests and audit evidence. Preview authority does not grant permissions.', 'Select a company, then choose Show Access Review to open the review queue.', { invalidate: () => { ++sequence; } });
};
