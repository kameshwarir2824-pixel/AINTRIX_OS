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
    page.add_field({ label: __('Synthetic aggregation'), fieldname: 'aggregation', fieldtype: 'Select', options: 'Separate\nSynthetic Sum', default: 'Separate' });
    for (const file_type of ['CSV', 'XLSX']) page.add_inner_button(__('Export {0}', [file_type]), () => {
        const filters = page.get_form_values();
        if (!filters.company || !filters.from_date || !filters.to_date) return frappe.msgprint(__('Select a Company and reporting dates.'));
        window.open('/api/method/aintrix_os.aintrix_os.page.aintrix_kpi_portfolio.aintrix_kpi_portfolio.export_portfolio?'
            + new URLSearchParams({ ...filters, file_type }), '_blank', 'noopener');
    });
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
                if (goal.aggregate) {
                    const aggregate = document.createElement('p');
                    aggregate.textContent = goal.aggregate.available
                        ? __('Synthetic child sum: {0} {1} · {2} to {3} · sources {4}', [goal.aggregate.actual, goal.aggregate.unit,
                            goal.aggregate.period_start, goal.aggregate.period_end, goal.aggregate.sources.join(', ')])
                        : __('Parent aggregate unavailable: {0}', [__(goal.aggregate.reason)]);
                    card.append(aggregate);
                }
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
                    const trend = (goal.trend || []).filter(row => row.unit === current.unit);
                    if (trend.length > 1) {
                        const figure = document.createElement('figure');
                        const caption = document.createElement('figcaption');
                        caption.textContent = __('Measured trend ({0})', [current.unit]);
                        const chart = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
                        chart.setAttribute('viewBox', '0 0 300 100');
                        chart.setAttribute('role', 'img');
                        chart.setAttribute('aria-label', trend.map(row => row.period_end + ': ' + row.actual + ' ' + row.unit).join('; '));
                        chart.style.cssText = 'width:100%;max-width:300px;height:100px;color:var(--color-text)';
                        const values = trend.map(row => Number(row.actual));
                        const low = Math.min(...values);
                        const span = Math.max(...values) - low || 1;
                        const line = document.createElementNS(chart.namespaceURI, 'polyline');
                        line.setAttribute('points', values.map((value, index) =>
                            (10 + index / (values.length - 1) * 280) + ',' + (90 - (value - low) / span * 80)).join(' '));
                        line.setAttribute('fill', 'none');
                        line.setAttribute('stroke', 'currentColor');
                        line.setAttribute('stroke-width', '2');
                        chart.append(line);
                        figure.append(caption, chart);
                        card.append(figure);
                    }
                }
                card.append(detail);
                results.append(card);
            }
        } catch {
            if (request === sequence) status.textContent = __('Goal comparisons could not be loaded.');
        }
    });
};
