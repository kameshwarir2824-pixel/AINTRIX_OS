frappe.pages['aintrix-budget-inspection'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: __('Synthetic Budget & Cash Inspection'),
        single_column: true
    });

    const aurora = window.aintrixAurora || {};
    const el = aurora.el || ((t, text, c) => {
        const n = document.createElement(t);
        if (text) n.textContent = __(text);
        if (c) n.className = c;
        return n;
    });
    const icons = aurora.icons || {};

    // Executive Budget Hero
    const hero = el('section', null, 'aurora-hero');
    const heroTag = el('div', null, 'aurora-hero-tagline');
    heroTag.innerHTML = (icons.budget || '') + '<span>' + __('SCENARIO MODELING & TREASURY RUNWAY') + '</span>';

    const heroTitle = el('h1', 'Budget & Runway Inspection');
    const heroDesc = el('p', 'Inspect synthetic cash flow projections, calculate runway exhaustion horizons, compare scenario versions, and analyze variance against native expense entries.', 'aurora-hero-desc');

    const heroActions = el('div', null, 'aurora-hero-actions');
    const btnCmd = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnCmd.href = '/desk/aintrix-command';
    btnCmd.innerHTML = (icons.command || '') + '<span>' + __('Command Centre') + '</span>';

    const btnAcc = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnAcc.href = '/desk/aintrix-accounting';
    btnAcc.innerHTML = (icons.accounting || '') + '<span>' + __('Accounting Lab') + '</span>';

    const btnFunding = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnFunding.href = '/desk/aintrix-funding-request';
    btnFunding.innerHTML = (icons.funding || '') + '<span>' + __('Funding Governance') + '</span>';

    heroActions.append(btnCmd, btnAcc, btnFunding);
    hero.append(heroTag, heroTitle, heroDesc, heroActions);
    page.main.append(hero);

    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    status.className = 'aurora-status-pill';
    status.textContent = __('Select a Company and reporting dates.');

    const secHeader = el('div', null, 'aurora-section-header');
    secHeader.append(
        el('h3', 'Cash Projections & Version Comparisons', 'aurora-section-title'),
        el('p', 'Multi-period roll-forwards, category breakdowns, and assumption change tracking.', 'aurora-section-subtitle')
    );
    page.main.append(secHeader);

    const results = document.createElement('section');
    results.className = 'aintrix-registry-actions';
    results.setAttribute('aria-label', __('Budget and cash projections'));
    page.main.append(status, results);

    page.add_field({ label: __('Company'), fieldname: 'company', fieldtype: 'Link', options: 'Company' });
    page.add_field({ label: __('From Date'), fieldname: 'from_date', fieldtype: 'Date' });
    page.add_field({ label: __('To Date'), fieldname: 'to_date', fieldtype: 'Date' });
    page.add_field({
        label: __('Scenario Type'),
        fieldname: 'scenario_type',
        fieldtype: 'Select',
        options: '\nAll\nExpected\nBest-case\nWorst-case',
        default: 'All'
    });

    let sequence = 0;

    // 1. CASH PROJECTIONS
    page.add_inner_button(__('Cash Projections'), async () => {
        const filters = page.get_form_values();
        const request = ++sequence;
        results.replaceChildren();
        if (!filters.company || !filters.from_date || !filters.to_date) {
            status.textContent = __('Select a Company and reporting dates.');
            return;
        }
        status.textContent = __('Loading synthetic cash projections…');
        try {
            const { message } = await frappe.call({
                method: 'aintrix_os.aintrix_os.page.aintrix_budget_inspection.aintrix_budget_inspection.get_cash_projections',
                type: 'GET',
                args: filters
            });
            if (request !== sequence) return;
            status.textContent = message.length
                ? __('Synthetic cash-flow scenarios; these are explicitly supplied estimates, not posted bank transactions or ledger entries.')
                : __('No cash projection scenarios found within the selected dates.');

            const actionsBar = document.createElement('div');
            actionsBar.style.display = 'flex';
            actionsBar.style.gap = '8px';
            actionsBar.style.marginBottom = '12px';

            for (const file_type of ['CSV', 'XLSX']) {
                const link = document.createElement('a');
                link.className = 'btn btn-default';
                link.textContent = __('Export Cash {0}', [file_type]);
                link.href = '/api/method/aintrix_os.aintrix_os.page.aintrix_budget_inspection.aintrix_budget_inspection.export_cash_projections?' +
                    new URLSearchParams({ ...filters, file_type });
                actionsBar.append(link);
            }
            results.append(actionsBar);

            for (const row of message) {
                const card = document.createElement('article');
                card.className = 'aintrix-card aurora-card';
                card.style.border = '1px solid var(--au-line)';
                card.style.borderRadius = 'var(--au-radius-md)';
                card.style.padding = '18px 20px';
                card.style.marginBottom = '16px';
                card.style.background = 'var(--au-surface-card)';

                const header = document.createElement('div');
                header.style.display = 'flex';
                header.style.justifyContent = 'space-between';
                header.style.alignItems = 'center';

                const link = document.createElement('a');
                link.href = '/desk/aintrix-budget-scenario/' + encodeURIComponent(row.name);
                link.textContent = __('{0} · {1} · Version {2} ({3})', [
                    row.title || row.name,
                    row.cost_center,
                    row.version_number,
                    row.scenario_type || 'Expected'
                ]);
                link.style.fontWeight = 'bold';

                const badge = document.createElement('span');
                badge.className = 'badge';
                badge.textContent = row.is_latest ? __('Latest Scenario') : __('Historical Version');
                header.append(link, badge);

                const periodInfo = document.createElement('p');
                periodInfo.textContent = __('Period: {0} to {1} · Currency: {2}', [row.period_start, row.period_end, row.currency]);

                const openingText = row.opening_cash_known
                    ? `${row.currency} ${row.opening_cash}`
                    : __('UNKNOWN (Explicit assumption not provided)');
                const closingText = row.closing_cash_known
                    ? `${row.currency} ${row.projected_closing_cash}`
                    : __('UNKNOWN (Opening cash unknown)');

                const summaryBox = document.createElement('div');
                const pOpening = document.createElement('p');
                pOpening.textContent = __('Opening Cash: {0}', [openingText]);
                const pInflows = document.createElement('p');
                pInflows.textContent = __('Projected Inflows: +{0} {1}', [row.currency, row.projected_inflows || 0]);
                const pOutflows = document.createElement('p');
                pOutflows.textContent = __('Projected Outflows: -{0} {1}', [row.currency, row.projected_outflows || 0]);
                const pNet = document.createElement('p');
                pNet.textContent = __('Projected Net Cash Flow: {0} {1}', [row.currency, row.projected_net_cash || 0]);
                const pClosing = document.createElement('p');
                pClosing.textContent = __('Projected Closing Cash: {0}', [closingText]);
                const pRunway = document.createElement('p');
                pRunway.textContent = __('Cash Runway Indicator: {0}', [row.cash_runway_status || __('UNKNOWN')]);
                summaryBox.append(pOpening, pInflows, pOutflows, pNet, pClosing, pRunway);

                const breakdown = document.createElement('div');
                const catKeys = Object.keys(row.categories || {});
                if (catKeys.length) {
                    const catTitle = document.createElement('p');
                    catTitle.textContent = __('Movement Breakdown by Category ({0} movements):', [row.movement_count]);
                    const catList = document.createElement('ul');
                    for (const cat of catKeys) {
                        const cData = row.categories[cat];
                        const li = document.createElement('li');
                        li.textContent = `${cat} (${cData.type}): ${row.currency} ${cData.total} (${cData.count} items)`;
                        catList.append(li);
                    }
                    breakdown.append(catTitle, catList);
                } else {
                    const noMove = document.createElement('p');
                    noMove.textContent = __('No scheduled cash movements recorded.');
                    breakdown.append(noMove);
                }

                if (row.carry_forward_available) {
                    const carryP = document.createElement('p');
                    carryP.textContent = __('Multi-period Roll-forward: Preceding scenario {0} closed at {1} {2}. Carried forward closing cash: {1} {3}.', [
                        row.preceding_scenario,
                        row.currency,
                        row.carried_opening_cash,
                        row.carried_projected_closing_cash
                    ]);
                    breakdown.append(carryP);
                }

                const notesP = document.createElement('p');
                notesP.textContent = __('Assumptions: {0}', [row.notes || __('None recorded')]);

                card.append(header, periodInfo, summaryBox, breakdown, notesP);
                results.append(card);
            }
        } catch {
            if (request === sequence) status.textContent = __('Cash projections could not be loaded.');
        }
    });

    // 2. ADD CASH SCENARIO DIALOG
    page.add_inner_button(__('New Cash Scenario'), () => {
        const filters = page.get_form_values();
        const dialog = new frappe.ui.Dialog({
            title: __('New Synthetic Cash Scenario'),
            fields: [
                { label: __('Company'), fieldname: 'company', fieldtype: 'Link', options: 'Company', reqd: 1, default: filters.company },
                { label: __('Scenario Title'), fieldname: 'title', fieldtype: 'Data', reqd: 1 },
                { label: __('Cost Center'), fieldname: 'cost_center', fieldtype: 'Link', options: 'Cost Center', reqd: 1 },
                { label: __('Scenario Type'), fieldname: 'scenario_type', fieldtype: 'Select', options: 'Expected\nBest-case\nWorst-case', default: 'Expected', reqd: 1 },
                { label: __('Period Start'), fieldname: 'period_start', fieldtype: 'Date', reqd: 1, default: filters.from_date },
                { label: __('Period End'), fieldname: 'period_end', fieldtype: 'Date', reqd: 1, default: filters.to_date },
                { label: __('Opening Cash Known'), fieldname: 'opening_cash_known', fieldtype: 'Check', default: 0 },
                { label: __('Explicit Opening Cash Amount'), fieldname: 'opening_cash', fieldtype: 'Currency', depends_on: 'eval:doc.opening_cash_known' },
                { label: __('Previous Scenario (for Revision)'), fieldname: 'previous_scenario', fieldtype: 'Link', options: 'Aintrix Budget Scenario' },
                { label: __('Scheduled Cash Movements (JSON Array)'), fieldname: 'cash_movements', fieldtype: 'Code', options: 'JSON',
                  description: __('Format: [{"movement_type": "Inflow"|"Outflow", "category": "...", "movement_date": "YYYY-MM-DD", "amount": 100, "description": "...", "source_reference": "..."}]') },
                { label: __('Assumptions and Notes'), fieldname: 'notes', fieldtype: 'Small Text', reqd: 1 }
            ],
            primary_action_label: __('Save Cash Scenario'),
            primary_action: async values => {
                try {
                    dialog.hide();
                    status.textContent = __('Recording cash projection scenario…');
                    const { message } = await frappe.call({
                        method: 'aintrix_os.aintrix_os.page.aintrix_budget_inspection.aintrix_budget_inspection.create_cash_scenario',
                        type: 'POST',
                        args: values
                    });
                    frappe.show_alert({ message: __('Recorded scenario {0}', [message.name]), indicator: 'green' });
                    status.textContent = __('Scenario recorded successfully.');
                    // Trigger refresh
                    page.get_inner_button(__('Cash Projections')).click();
                } catch {
                    status.textContent = __('Failed to save cash scenario.');
                }
            }
        });
        dialog.show();
    });

    // 3. COMPARE VERSIONS (EXISTING)
    page.add_inner_button(__('Compare Versions'), async () => {
        const filters = page.get_form_values();
        const request = ++sequence;
        results.replaceChildren();
        if (!filters.company || !filters.from_date || !filters.to_date) {
            status.textContent = __('Select a Company and reporting dates.');
            return;
        }
        status.textContent = __('Loading estimate revision history…');
        try {
            const { message } = await frappe.call({
                method: 'aintrix_os.aintrix_os.page.aintrix_budget_inspection.aintrix_budget_inspection.get_versions',
                type: 'GET',
                args: filters
            });
            if (request !== sequence) return;
            status.textContent = message.length
                ? __('Synthetic estimate versions; these are not approved budgets or actual ledger values.')
                : __('No scenario versions within the selected dates.');
            for (const file_type of ['CSV', 'XLSX']) {
                const link = document.createElement('a');
                link.className = 'btn btn-default';
                link.textContent = __('Export Versions {0}', [file_type]);
                link.href = '/api/method/aintrix_os.aintrix_os.page.aintrix_budget_inspection.aintrix_budget_inspection.export_versions?' +
                    new URLSearchParams({ ...filters, file_type });
                results.append(link);
            }
            for (const row of message) {
                const card = document.createElement('article');
                const link = document.createElement('a');
                link.href = '/desk/aintrix-budget-scenario/' + encodeURIComponent(row.name);
                link.textContent = __('{0} · Version {1} · {2}', [
                    row.cost_center,
                    row.version_number,
                    row.is_latest ? __('Latest estimate') : __('Historical estimate')
                ]);
                const detail = document.createElement('p');
                detail.textContent = __('{0} to {1} · {2} · Budget {3} · Forecast {4}', [
                    row.period_start,
                    row.period_end,
                    row.currency,
                    row.budget_amount,
                    row.forecast_amount
                ]);
                const change = document.createElement('p');
                change.textContent = row.previous_scenario && row.comparison_available
                    ? __('Change from {0}: budget {1}; forecast {2}. Percentage change: budget {3}; forecast {4}.', [
                        row.previous_scenario,
                        row.budget_change,
                        row.forecast_change,
                        row.budget_change_percent === null ? __('Undefined from zero') : row.budget_change_percent + '%',
                        row.forecast_change_percent === null ? __('Undefined from zero') : row.forecast_change_percent + '%'
                    ])
                    : row.previous_scenario ? __('Predecessor comparison unavailable.') : __('Initial estimate; no predecessor.');
                const assumptions = document.createElement('p');
                assumptions.textContent = row.notes;
                card.append(link, detail, change, assumptions);
                results.append(card);
            }
        } catch {
            if (request === sequence) status.textContent = __('Estimate versions could not be loaded.');
        }
    });

    // 4. EXPORT COMPARISON (EXISTING)
    for (const file_type of ['CSV', 'XLSX']) {
        page.add_inner_button(__('Export {0}', [file_type]), () => {
            const filters = page.get_form_values();
            if (!filters.company || !filters.from_date || !filters.to_date) {
                return frappe.msgprint(__('Select a Company and reporting dates.'));
            }
            window.open(
                '/api/method/aintrix_os.aintrix_os.page.aintrix_budget_inspection.aintrix_budget_inspection.export_comparison?' +
                    new URLSearchParams({ ...filters, file_type }),
                '_blank',
                'noopener'
            );
        }, __('Export'));
    }

    // 5. COMPARE AGAINST NATIVE EXPENSES (EXISTING)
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
                type: 'GET',
                args: filters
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
                    row.cost_center,
                    row.period_start,
                    row.period_end,
                    row.currency,
                    row.budget_amount,
                    row.forecast_amount,
                    row.forecast_variance
                ]);
                actual.textContent = row.expense_entries
                    ? __('Expense actual {0} {1} · Diagnostic variance {2}', [
                        row.currency,
                        row.expense_actual,
                        row.diagnostic_actual_variance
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
    window.aintrixAurora.prepare(page, 'Compare budget scenarios, cash projections and recorded actuals.', 'Select a company and reporting period to inspect scenarios and comparisons.', { invalidate: () => { ++sequence; } });
};
