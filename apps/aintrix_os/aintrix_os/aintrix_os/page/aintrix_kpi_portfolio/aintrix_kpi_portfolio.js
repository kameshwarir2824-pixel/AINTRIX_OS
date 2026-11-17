frappe.pages['aintrix-kpi-portfolio'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __('Synthetic KPI Portfolio'), single_column: true });
    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    status.textContent = __('Select a Company and reporting dates.');
    const results = document.createElement('section');
    results.className = 'aintrix-registry-actions';
    results.setAttribute('aria-label', __('Goal comparisons'));
    page.main.append(status, results);
    page.add_field({ label: __('Company'), fieldname: 'company', fieldtype: 'Link', options: 'Company' });
    page.add_field({ label: __('From Date'), fieldname: 'from_date', fieldtype: 'Date' });
    page.add_field({ label: __('To Date'), fieldname: 'to_date', fieldtype: 'Date' });
    const link = (label, type, name) => {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'btn btn-default';
        button.textContent = label;
        button.addEventListener('click', () => frappe.set_route('Form', type, name));
        return button;
    };
    let sequence = 0;
    page.add_inner_button(__('Compare'), async () => {
        const filters = page.get_form_values();
        const request = ++sequence;
        results.replaceChildren();
        if (!filters.company || !filters.from_date || !filters.to_date) {
            status.textContent = __('Select a Company and reporting dates.');
            return;
        }
        status.textContent = __('Loading goals…');
        try {
            const { message } = await frappe.call({
                method: 'aintrix_os.aintrix_os.page.aintrix_kpi_portfolio.aintrix_kpi_portfolio.get_portfolio',
                type: 'GET', args: filters,
            });
            if (request !== sequence) return;
            status.textContent = message.length ? __('Goals in the selected reporting period.') : __('No goals in period.');
            for (const goal of message) {
                const card = document.createElement('article');
                const detail = document.createElement('p');
                card.append(link(goal.title, 'Aintrix Strategic Goal', goal.name));
                if (goal.parent_goal) card.append(link(__('Parent Goal'), 'Aintrix Strategic Goal', goal.parent_goal));
                if (!goal.current) {
                    detail.textContent = __('No measurement in period');
                } else {
                    const current = goal.current;
                    detail.textContent = __('{0} to {1} · Actual {2} {3} · Target {4} · {5}', [
                        current.period_start, current.period_end, current.actual, current.unit, current.target_snapshot,
                        __(goal.outcome),
                    ]);
                    card.append(link(__('Current Measurement'), 'Aintrix Goal Measurement', current.name));
                    if (goal.previous) card.append(link(__('Previous: {0} {1}', [goal.previous.actual, goal.previous.unit]),
                        'Aintrix Goal Measurement', goal.previous.name));
                    if (current.supersedes) card.append(link(__('Corrected Original'), 'Aintrix Goal Measurement', current.supersedes));
                }
                card.append(detail);
                results.append(card);
            }
        } catch {
            if (request === sequence) status.textContent = __('Goal comparisons could not be loaded.');
        }
    });
};
