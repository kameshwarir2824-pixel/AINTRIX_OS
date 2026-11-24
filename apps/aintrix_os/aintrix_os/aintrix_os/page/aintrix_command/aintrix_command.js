frappe.pages['aintrix-command'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: __('Synthetic Command Centre'),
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

    // Executive Command Hero
    const hero = el('section', null, 'aurora-hero');
    const heroTag = el('div', null, 'aurora-hero-tagline');
    heroTag.innerHTML = (icons.command || '') + '<span>' + __('ENTERPRISE RISK & STATUTORY RADAR') + '</span>';

    const heroTitle = el('h1', 'Synthetic Command Centre');
    const heroDesc = el('p', 'Inspect cross-venture operational indicators, statutory entity health, treasury exceptions, and generate immutable snapshot audits.', 'aurora-hero-desc');

    const heroActions = el('div', null, 'aurora-hero-actions');
    const btnAcc = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnAcc.href = '/desk/aintrix-accounting';
    btnAcc.innerHTML = (icons.accounting || '') + '<span>' + __('Accounting Inspection') + '</span>';

    const btnBudget = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnBudget.href = '/desk/aintrix-budget-inspection';
    btnBudget.innerHTML = (icons.budget || '') + '<span>' + __('Budget & Runway') + '</span>';

    const btnCrm = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnCrm.href = '/desk/aintrix-crm';
    btnCrm.innerHTML = (icons.crm || '') + '<span>' + __('CRM Pipeline') + '</span>';

    const btnOps = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnOps.href = '/desk/aintrix-operations';
    btnOps.innerHTML = (icons.operations || '') + '<span>' + __('Projects & Risks') + '</span>';

    heroActions.append(btnAcc, btnBudget, btnCrm, btnOps);
    hero.append(heroTag, heroTitle, heroDesc, heroActions);
    page.main.append(hero);

    // Live Status Pill
    const status = el('p', 'Select a Company.', 'aurora-status-pill');
    status.setAttribute('role', 'status');
    page.main.append(status);

    // Section 1: Indicators Panels
    const panelsHeader = el('div', null, 'aurora-section-header');
    panelsHeader.append(
        el('h3', 'Company Indicators & Domain Panels', 'aurora-section-title'),
        el('p', 'Live counts and filtered drilldowns across statutory ledgers and commercial entities.', 'aurora-section-subtitle')
    );
    page.main.append(panelsHeader);

    const panels = el('section', null, 'aintrix-registry-actions');
    panels.setAttribute('aria-label', __('Company indicators'));
    page.main.append(panels);

    // Section 2: Recent Activity
    const recentHeader = el('div', null, 'aurora-section-header');
    recentHeader.append(
        el('h3', 'Recent Audit & Governance Activity', 'aurora-section-title'),
        el('p', 'Chronological transaction stream, contract signings, and operational modifications.', 'aurora-section-subtitle')
    );
    page.main.append(recentHeader);

    const recent = el('section', null, 'aintrix-registry-actions');
    recent.setAttribute('aria-label', __('Recent activity'));
    page.main.append(recent);

    // Section 3: Summary Output
    const summaryHeader = el('div', null, 'aurora-section-header');
    summaryHeader.append(
        el('h3', 'Executive Audit Snapshot', 'aurora-section-title'),
        el('p', 'Deterministic summary output with SHA-256 evidence chain verification.', 'aurora-section-subtitle')
    );
    page.main.append(summaryHeader);

    const summaryWrapper = el('div', null, 'aurora-feed');
    const summary = el('p', '', 'aurora-summary-text');
    summary.setAttribute('role', 'status');
    summaryWrapper.append(summary);
    page.main.append(summaryWrapper);

    const linkTo = (region, label, doctype, view, options) => {
        const link = document.createElement('button');
        link.type = 'button';
        link.className = 'btn btn-default';
        link.textContent = label;
        link.addEventListener('click', () => frappe.set_route(view, doctype, options));
        region.append(link);
    };

    let selected;
    // Helper to toggle section header visibility cleanly
    const toggleHeaders = (show) => {
        panelsHeader.style.display = show ? '' : 'none';
        recentHeader.style.display = show ? '' : 'none';
        summaryHeader.style.display = show ? '' : 'none';
    };
    toggleHeaders(false);

    let requestSequence = 0;
    let ready;

    page.add_inner_button(__('Generate Local Mock Summary'), async () => {
        if (!ready?.company) {
            summary.textContent = __('Select a Company before generating a local mock summary.');
            return;
        }
        const selection = ready;
        summary.textContent = __('Generating local mock summary…');
        try {
            const { message } = await frappe.call({
                method: 'aintrix_os.aintrix_os.page.aintrix_command.aintrix_command.summarize_company',
                args: { company: selection.company, from_date: selection.from_date, to_date: selection.to_date },
            });
            if (ready === selection) summary.textContent = message.summary;
        } catch {
            if (ready === selection) summary.textContent = __('The local mock summary could not be generated.');
        }
    });

    async function refresh() {
        const filters = page.get_form_values();
        const scope = filters.scope || 'Company';
        const company = scope === 'Group' ? undefined : filters.company;
        const args = { company, scope, from_date: filters.from_date, to_date: filters.to_date };
        const key = JSON.stringify(args);
        if (key === selected) return;
        selected = key;
        const request = ++requestSequence;
        ready = undefined;
        panels.replaceChildren();
        recent.replaceChildren();
        summary.textContent = '';
        toggleHeaders(false);

        if (!company && scope === 'Company') {
            status.textContent = __('Select a Company.');
            return;
        }
        if (Boolean(args.from_date) !== Boolean(args.to_date)) {
            status.textContent = __('Enter both recorded-date filters.');
            return;
        }
        if (args.from_date && args.from_date > args.to_date) {
            status.textContent = __('From Date must be on or before To Date.');
            return;
        }
        status.textContent = __('Loading indicators…');
        try {
            const { message } = await frappe.call({
                method: 'aintrix_os.aintrix_os.page.aintrix_command.aintrix_command.get_summary',
                type: 'GET',
                args,
            });
            if (request !== requestSequence) return;
            ready = args;
            toggleHeaders(true);
            status.textContent = scope === 'Group'
                ? __('Synthetic Group records as of {0}', [message.as_of])
                : __('Synthetic lab records as of {0}', [message.as_of]);

            for (const row of message.panels) {
                if (row.available === false) {
                    const unavailable = document.createElement('p');
                    unavailable.className = 'aurora-muted';
                    unavailable.textContent = __('{0}: unavailable', [row.label]);
                    panels.append(unavailable);
                    continue;
                }
                linkTo(panels, __('{0} ({1})', [row.label, row.count]), row.doctype, 'List', row.filters);
            }
            for (const row of message.recent) {
                linkTo(recent, __('{0} · {1}', [row.doctype, row.name]), row.doctype, 'Form', row.name);
            }
        } catch {
            if (request === requestSequence) {
                selected = undefined;
                status.textContent = __('Company indicators could not be loaded.');
            }
        }
    }

    page.add_field({ label: __('View'), fieldname: 'scope', fieldtype: 'Select', options: 'Company\nGroup', change: refresh });
    const companyField = page.add_field({ label: __('Company'), fieldname: 'company', fieldtype: 'Link', options: 'Company', change: refresh });
    page.add_field({ label: __('Recorded From'), fieldname: 'from_date', fieldtype: 'Date', change: refresh });
    page.add_field({ label: __('Recorded To'), fieldname: 'to_date', fieldtype: 'Date', change: refresh });
    window.aintrixAurora.prepare(page, 'Company indicators, pending decisions and recorded activity.', 'Select a company to review recorded indicators. Add dates to narrow the reporting period.');

    // Auto-select initial company from user context if available
    window.aintrixAurora.context().then(context => {
        if (context.companies && context.companies.length) {
            const current = companyField.get_value();
            if (!current) {
                companyField.set_value(context.companies[0]);
            }
        }
    }).catch(() => {});
};
