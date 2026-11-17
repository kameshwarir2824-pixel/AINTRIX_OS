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
    page.add_field({ label: __('State'), fieldname: 'state', fieldtype: 'Select', options: 'All\nPending\nReviewed\nExpired\nWithdrawn' });
    let sequence = 0;
    page.add_inner_button(__('Show Access Review'), async () => {
        const { company, state } = page.get_form_values();
        const request = ++sequence;
        results.replaceChildren();
        status.textContent = company ? __('Loading access reviews…') : __('Select a Company.');
        if (!company) return;
        try {
            const { message } = await frappe.call({
                method: 'aintrix_os.aintrix_os.page.aintrix_access_review.aintrix_access_review.get_review',
                type: 'GET', args: { company, state: state || 'All' },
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
};
