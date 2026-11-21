frappe.pages['aintrix-accounting'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __('Accounting Inspection'), single_column: true });
    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    status.textContent = __('Select a Company.');
    const checks = document.createElement('section');
    checks.className = 'aintrix-registry-actions';
    checks.setAttribute('aria-label', __('Company accounting checks'));
    page.main.append(status, checks);
    page.add_field({ label: __('From Date'), fieldname: 'from_date', fieldtype: 'Date' });
    page.add_field({ label: __('To Date'), fieldname: 'to_date', fieldtype: 'Date' });
    page.add_field({ label: __('Account'), fieldname: 'account', fieldtype: 'Link', options: 'Account' });
    page.add_field({ label: __('Cost Center'), fieldname: 'cost_center', fieldtype: 'Link', options: 'Cost Center' });
    const ledger = document.createElement('section');
    ledger.className = 'aintrix-registry-actions';
    ledger.setAttribute('aria-label', __('Native GL inspection'));
    const ledgerStatus = document.createElement('p');
    ledgerStatus.setAttribute('role', 'status');
    page.main.append(ledgerStatus, ledger);
    let ledgerSequence = 0;
    page.add_inner_button(__('Reconciliation Diagnostics'), async () => {
        const args = { company: page.fields_dict.company.get_value(), from_date: page.fields_dict.from_date.get_value(), to_date: page.fields_dict.to_date.get_value() };
        if (!args.company || !args.from_date || !args.to_date) return frappe.msgprint(__('Select a Company and reporting dates.'));
        const request = ++ledgerSequence;
        const { message } = await frappe.call({ method: 'aintrix_os.aintrix_os.page.aintrix_accounting.aintrix_accounting.get_reconciliation', type: 'GET', args });
        if (request !== ledgerSequence) return;
        ledger.replaceChildren();
        ledgerStatus.textContent = message.entry_count
            ? __('{0} native GL rows; reference reviews {1}; period debit/credit balanced: {2}. This does not establish bank reconciliation.',
                [message.entry_count, message.review_count, message.period_balanced ? __('Yes') : __('No')])
            : __('NO NATIVE GL DATA; reconciliation is not established.');
        for (const file_type of ['CSV', 'XLSX']) {
            const link = document.createElement('a'); link.className = 'btn btn-default'; link.textContent = __('Export Diagnostics {0}', [file_type]);
            link.href = '/api/method/aintrix_os.aintrix_os.page.aintrix_accounting.aintrix_accounting.export_reconciliation?' + new URLSearchParams({ ...args, file_type });
            ledger.append(link);
        }
        for (const row of message.rows) {
            const detail = document.createElement('p'); detail.textContent = [row.entry, ...row.issues,
                row.cost_center_unassigned ? __('Cost Center unassigned; policy not evaluated') : ''].filter(Boolean).join(' · ');
            ledger.append(detail);
        }
    });
    page.add_inner_button(__('Native Trial Balance'), () => {
        const company = page.fields_dict.company.get_value();
        if (!company) return frappe.msgprint(__('Select a Company.'));
        frappe.set_route('query-report', 'Trial Balance', { company,
            from_date: page.fields_dict.from_date.get_value(), to_date: page.fields_dict.to_date.get_value() });
    });
    page.add_inner_button(__('Inspect GL'), async () => {
        const filters = Object.fromEntries(Object.entries(page.get_form_values()).filter(([, value]) => value));
        const request = ++ledgerSequence;
        ledger.replaceChildren();
        if (!filters.company || !filters.from_date || !filters.to_date) {
            ledgerStatus.textContent = __('Select a Company and reporting dates.');
            return;
        }
        ledgerStatus.textContent = __('Loading native GL…');
        try {
            const { message } = await frappe.call({ method: 'aintrix_os.aintrix_os.page.aintrix_accounting.aintrix_accounting.get_ledger', type: 'GET', args: filters });
            if (request !== ledgerSequence) return;
            ledgerStatus.textContent = message.rows.length
                ? __('{0} native GL rows · {1} · debit {2} · credit {3}', [message.rows.length, message.currency, message.debit, message.credit])
                : __('NO NATIVE GL DATA in the selected period.');
            for (const row of message.rows) {
                const link = document.createElement('a');
                link.href = '/desk/gl-entry/' + encodeURIComponent(row.name);
                link.textContent = [row.posting_date, row.account, row.debit, row.credit, row.voucher_no].join(' · ');
                ledger.append(link);
            }
        } catch {
            if (request === ledgerSequence) ledgerStatus.textContent = __('Native GL could not be loaded.');
        }
    });
    for (const file_type of ['CSV', 'XLSX']) page.add_inner_button(__('Export GL {0}', [file_type]), () => {
        const filters = Object.fromEntries(Object.entries(page.get_form_values()).filter(([, value]) => value));
        if (!filters.company || !filters.from_date || !filters.to_date) return frappe.msgprint(__('Select a Company and reporting dates.'));
        window.open('/api/method/aintrix_os.aintrix_os.page.aintrix_accounting.aintrix_accounting.export_ledger?'
            + new URLSearchParams({ ...filters, file_type }), '_blank', 'noopener');
    });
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
            ++ledgerSequence;
            ledger.replaceChildren();
            ledgerStatus.textContent = __('Select dates and inspect native GL for the current Company.');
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
