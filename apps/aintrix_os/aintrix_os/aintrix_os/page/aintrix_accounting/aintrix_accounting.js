frappe.pages['aintrix-accounting'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __('Accounting Inspection'), single_column: true });
    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    status.textContent = __('Select a Company.');
    const checks = document.createElement('section');
    checks.className = 'aintrix-registry-actions';
    checks.setAttribute('aria-label', __('Company accounting checks'));
    page.main.append(status, checks);
    let selected;
    const button = (label, open) => {
        const element = document.createElement('button');
        element.type = 'button';
        element.className = 'btn btn-default';
        element.textContent = label;
        element.addEventListener('click', open);
        checks.append(element);
    };
    page.add_field({
        label: __('Company'), fieldname: 'company', fieldtype: 'Link', options: 'Company',
        async change() {
            const company = this.get_value();
            if (company === selected) return;
            selected = company;
            checks.replaceChildren();
            status.textContent = company ? __('Loading accounting checks…') : __('Select a Company.');
            if (!company) return;
            try {
                const { message } = await frappe.call({
                    method: 'aintrix_os.aintrix_os.page.aintrix_accounting.aintrix_accounting.inspect_company',
                    type: 'GET', args: { company },
                });
                if (selected !== company) return;
                status.textContent = __('Synthetic Company currency {0} · {1} active GL entries', [
                    message.currency, message.active_ledger_entry_count,
                ]);
                for (const row of message.checks) {
                    const label = __('{0}: {1}', [row.label, row.state]);
                    if (row.value && row.state === 'Valid Company link') {
                        button(label, () => frappe.set_route('Form', row.doctype, row.value));
                    } else {
                        const text = document.createElement('p');
                        text.textContent = label;
                        checks.append(text);
                    }
                }
                for (const [doctype, count] of [['Account', message.account_count], ['Cost Center', message.cost_center_count]]) {
                    button(__('{0} ({1})', [doctype, count]), () => frappe.set_route('List', doctype, { company }));
                }
                for (const report of ['General Ledger', 'Trial Balance']) {
                    button(__(report), () => frappe.set_route('query-report', report, { company }));
                }
            } catch {
                if (selected === company) {
                    selected = undefined;
                    status.textContent = __('Accounting checks could not be loaded.');
                }
            }
        },
    });
};
