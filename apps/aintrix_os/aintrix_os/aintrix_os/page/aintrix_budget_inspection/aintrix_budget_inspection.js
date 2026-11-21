frappe.pages['aintrix-budget-inspection'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __('Synthetic Budget Inspection'), single_column: true });
    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    status.textContent = __('Select a Company and reporting dates.');
    const results = document.createElement('section');
    results.className = 'aintrix-registry-actions';
    results.setAttribute('aria-label', __('Cost Center comparisons'));
    page.main.append(status, results);
    page.add_field({ label: __('Company'), fieldname: 'company', fieldtype: 'Link', options: 'Company' });
    page.add_field({ label: __('From Date'), fieldname: 'from_date', fieldtype: 'Date' });
    page.add_field({ label: __('To Date'), fieldname: 'to_date', fieldtype: 'Date' });

    let sequence = 0;
    page.add_inner_button(__('Compare Versions'), async () => {
        const filters = page.get_form_values();
        const request = ++sequence;
        results.replaceChildren();
        if (!filters.company || !filters.from_date || !filters.to_date) {
            status.textContent = __('Select a Company and reporting dates.'); return;
        }
        status.textContent = __('Loading estimate revision history…');
        try {
            const { message } = await frappe.call({ method: 'aintrix_os.aintrix_os.page.aintrix_budget_inspection.aintrix_budget_inspection.get_versions', type: 'GET', args: filters });
            if (request !== sequence) return;
            status.textContent = message.length ? __('Synthetic estimate versions; these are not approved budgets or actual ledger values.') : __('No scenario versions within the selected dates.');
            for (const file_type of ['CSV', 'XLSX']) {
                const link = document.createElement('a'); link.className = 'btn btn-default';
                link.textContent = __('Export Versions {0}', [file_type]);
                link.href = '/api/method/aintrix_os.aintrix_os.page.aintrix_budget_inspection.aintrix_budget_inspection.export_versions?' + new URLSearchParams({ ...filters, file_type });
                results.append(link);
            }
            for (const row of message) {
                const card = document.createElement('article');
                const link = document.createElement('a');
                link.href = '/desk/aintrix-budget-scenario/' + encodeURIComponent(row.name);
                link.textContent = __('{0} · Version {1} · {2}', [row.cost_center, row.version_number, row.is_latest ? __('Latest estimate') : __('Historical estimate')]);
                const detail = document.createElement('p');
                detail.textContent = __('{0} to {1} · {2} · Budget {3} · Forecast {4}', [row.period_start, row.period_end, row.currency, row.budget_amount, row.forecast_amount]);
                const change = document.createElement('p');
                change.textContent = row.previous_scenario && row.comparison_available
                    ? __('Change from {0}: budget {1}; forecast {2}. Percentage change: budget {3}; forecast {4}.', [row.previous_scenario, row.budget_change, row.forecast_change,
                        row.budget_change_percent === null ? __('Undefined from zero') : row.budget_change_percent + '%',
                        row.forecast_change_percent === null ? __('Undefined from zero') : row.forecast_change_percent + '%'])
                    : row.previous_scenario ? __('Predecessor comparison unavailable.') : __('Initial estimate; no predecessor.');
                const assumptions = document.createElement('p'); assumptions.textContent = row.notes;
                card.append(link, detail, change, assumptions); results.append(card);
            }
        } catch { if (request === sequence) status.textContent = __('Estimate versions could not be loaded.'); }
    });
    for (const file_type of ['CSV', 'XLSX']) page.add_inner_button(__('Export {0}', [file_type]), () => {
        const filters = page.get_form_values();
        if (!filters.company || !filters.from_date || !filters.to_date) return frappe.msgprint(__('Select a Company and reporting dates.'));
        window.open('/api/method/aintrix_os.aintrix_os.page.aintrix_budget_inspection.aintrix_budget_inspection.export_comparison?'
            + new URLSearchParams({ ...filters, file_type }), '_blank', 'noopener');
    });
    page.add_inner_button(__('Compare'), async () => {
        const filters = page.get_form_values();
        const request = ++sequence;
        results.replaceChildren();
        if (!filters.company || !filters.from_date || !filters.to_date) {
            status.textContent = __('Select a Company and reporting dates.');
            return;
        }
        status.textContent = __('Loading comparisons…');
        try {
            const { message } = await frappe.call({
                method: 'aintrix_os.aintrix_os.page.aintrix_budget_inspection.aintrix_budget_inspection.compare',
                type: 'GET', args: filters,
            });
            if (request !== sequence) return;
            status.textContent = message.length
                ? __('Synthetic estimates compared with native expense entries when present.')
                : __('No budget scenarios within the selected dates.');
            for (const row of message) {
                const card = document.createElement('article');
                const label = document.createElement('p');
                const actual = document.createElement('p');
                const link = document.createElement('button');
                label.textContent = __('{0} · {1} to {2} · Budget {3} {4} · Forecast {5} · Forecast variance {6}', [
                    row.cost_center, row.period_start, row.period_end, row.currency, row.budget_amount,
                    row.forecast_amount, row.forecast_variance,
                ]);
                actual.textContent = row.expense_entries
                    ? __('Expense actual {0} {1} · Diagnostic variance {2}', [
                        row.currency, row.expense_actual, row.diagnostic_actual_variance,
                    ])
                    : __('NO ACTUAL DATA');
                link.className = 'btn btn-default';
                link.type = 'button';
                link.textContent = __('Scenario version {0}', [row.version_number]);
                link.addEventListener('click', () => frappe.set_route('Form', 'Aintrix Budget Scenario', row.name));
                card.append(label, actual, link);
                results.append(card);
            }
        } catch {
            if (request === sequence) status.textContent = __('Budget comparisons could not be loaded.');
        }
    });
};
