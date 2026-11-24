frappe.pages['aintrix-kpi-portfolio'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __('Synthetic KPI Portfolio'), single_column: true });

    const aurora = window.aintrixAurora || {};
    const el = aurora.el || ((t, text, c) => {
        const n = document.createElement(t);
        if (text) n.textContent = __(text);
        if (c) n.className = c;
        return n;
    });
    const icons = aurora.icons || {};

    // Executive KPI Hero
    const hero = el('section', null, 'aurora-hero');
    const heroTag = el('div', null, 'aurora-hero-tagline');
    heroTag.innerHTML = (icons.kpi || '') + '<span>' + __('STRATEGIC OBJECTIVES & ATOMIC MEASURES') + '</span>';

    const heroTitle = el('h1', 'Strategy & KPI Portfolio');
    const heroDesc = el('p', 'Inspect corporate strategic milestones, measure target performance against recorded actuals, and compare multi-period variances.', 'aurora-hero-desc');

    const heroActions = el('div', null, 'aurora-hero-actions');
    const btnCmd = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnCmd.href = '/desk/aintrix-command';
    btnCmd.innerHTML = (icons.command || '') + '<span>' + __('Command Centre') + '</span>';

    const btnOps = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnOps.href = '/desk/aintrix-operations';
    btnOps.innerHTML = (icons.operations || '') + '<span>' + __('Operations') + '</span>';

    const btnCrm = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnCrm.href = '/desk/aintrix-crm';
    btnCrm.innerHTML = (icons.crm || '') + '<span>' + __('CRM Pipeline') + '</span>';

    heroActions.append(btnCmd, btnOps, btnCrm);
    hero.append(heroTag, heroTitle, heroDesc, heroActions);
    page.main.append(hero);

    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    status.className = 'aurora-status-pill';
    status.textContent = __('Select a Company and reporting dates.');

    const secHeader = el('div', null, 'aurora-section-header');
    secHeader.append(
        el('h3', 'Period Target Comparisons & Goals', 'aurora-section-title'),
        el('p', 'Historical snapshot deltas, direction targets, and measurement breakdown.', 'aurora-section-subtitle')
    );
    page.main.append(secHeader);

    const results = document.createElement('section');
    results.className = 'aintrix-registry-actions';
    results.setAttribute('aria-label', __('Goal comparisons'));
    page.main.append(status, results);
    page.add_field({ label: __('Company'), fieldname: 'company', fieldtype: 'Link', options: 'Company' });
    page.add_field({ label: __('From Date'), fieldname: 'from_date', fieldtype: 'Date' });
    page.add_field({ label: __('To Date'), fieldname: 'to_date', fieldtype: 'Date' });
    page.add_field({ label: __('Previous From Date'), fieldname: 'previous_from', fieldtype: 'Date' });
    page.add_field({ label: __('Previous To Date'), fieldname: 'previous_to', fieldtype: 'Date' });
    page.add_field({ label: __('Synthetic aggregation'), fieldname: 'aggregation', fieldtype: 'Select', options: 'Separate\nSynthetic Sum', default: 'Separate' });
    for (const file_type of ['CSV', 'XLSX']) page.add_inner_button(__('Export {0}', [file_type]), () => {
        const filters = page.get_form_values();
        if (!filters.company || !filters.from_date || !filters.to_date) return frappe.msgprint(__('Select a Company and reporting dates.'));
        window.open('/api/method/aintrix_os.aintrix_os.page.aintrix_kpi_portfolio.aintrix_kpi_portfolio.export_portfolio?'
            + new URLSearchParams({ ...filters, file_type }), '_blank', 'noopener');
    }, __('Export'));
    const link = (label, type, name) => {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'btn btn-default';
        button.textContent = label;
        button.addEventListener('click', () => frappe.set_route('Form', type, name));
        return button;
    };
    let sequence = 0;
    page.add_inner_button(__('Compare Exact Periods'), async () => {
        const { company, from_date, to_date, previous_from, previous_to } = page.get_form_values();
        const filters = { company, from_date, to_date, previous_from, previous_to };
        const request = ++sequence;
        results.replaceChildren();
        if (Object.values(filters).some(value => !value)) {
            status.textContent = __('Select a Company and both exact reporting periods.');
            return;
        }
        status.textContent = __('Loading exact period comparison…');
        try {
            const { message } = await frappe.call({
                method: 'aintrix_os.aintrix_os.page.aintrix_kpi_portfolio.aintrix_kpi_portfolio.compare_periods',
                type: 'GET', args: filters,
            });
            if (request !== sequence) return;
            status.textContent = __('Exact selected periods · {0} goals', [message.comparisons.length]);
            const basis = document.createElement('p');
            basis.textContent = message.basis;
            results.append(basis);
            for (const row of message.comparisons) {
                const card = document.createElement('article');
                card.append(link(row.title, 'Aintrix Strategic Goal', row.goal));
                const text = document.createElement('p');
                text.textContent = row.comparison_available
                    ? __('Previous {0} {1} · Current {2} {3} · Actual delta {4}', [row.previous.actual, row.previous.unit, row.current.actual, row.current.unit, row.actual_delta])
                    : __('Comparison unavailable: {0}', [__(row.reason)]);
                card.append(text);
                for (const [label, source] of [[__('Previous source'), row.previous], [__('Current source'), row.current]]) {
                    if (source) {
                        card.append(link(__('{0} · {1} to {2}', [label, source.period_start, source.period_end]), 'Aintrix Goal Measurement', source.name));
                        const target = document.createElement('p');
                        target.textContent = __('{0} · Target snapshot {1} · {2}', [label, source.target_snapshot, source.direction_snapshot || __('Direction unspecified')]);
                        card.append(target);
                    }
                }
                results.append(card);
            }
            for (const file_type of ['CSV', 'XLSX']) {
                const button = document.createElement('button');
                button.type = 'button'; button.className = 'btn btn-default';
                button.textContent = __('Export exact periods {0}', [file_type]);
                button.addEventListener('click', () => window.open('/api/method/aintrix_os.aintrix_os.page.aintrix_kpi_portfolio.aintrix_kpi_portfolio.export_periods?'
                    + new URLSearchParams({ ...filters, file_type }), '_blank', 'noopener'));
                results.append(button);
            }
        } catch {
            if (request === sequence) status.textContent = __('Exact comparison could not be loaded. Check Company, dates and access.');
        }
    });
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
    window.aintrixAurora.prepare(page, 'Compare strategic goals and recorded measures across reporting periods.', 'Select a company and reporting dates, then choose Compare to review goal progress.', { invalidate: () => { ++sequence; } });
};
