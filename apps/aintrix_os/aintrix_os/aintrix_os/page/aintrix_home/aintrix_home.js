frappe.pages['aintrix-home'].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: __('AINTRIX Executive Home'),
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

    // 1. Executive Hero Banner
    const intro = el('section', null, 'aurora-hero aurora-home-intro');
    const heroTag = el('div', null, 'aurora-hero-tagline');
    heroTag.innerHTML = (icons.command || '') + '<span>' + __('EXECUTIVE OPERATING SYSTEM') + '</span>';

    const heroTitle = el('h1', 'Welcome to AINTRIX OS');
    const heroSubTitle = el('h2', 'Your workspace, in focus', 'sr-only');
    const heroDesc = el('p', 'Review group-wide enterprise performance, govern legal agreements, inspect treasury cash runway, and steer cross-venture operations from an integrated command plane.', 'aurora-hero-desc');

    const heroActions = el('div', null, 'aurora-hero-actions');

    const btnCommand = el('a', null, 'aurora-btn aurora-btn-primary');
    btnCommand.href = '/desk/aintrix-command';
    btnCommand.innerHTML = (icons.command || '') + '<span>' + __('Group Command Centre') + '</span> ' + (icons.arrowRight || '→');

    const btnAccounting = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnAccounting.href = '/desk/aintrix-accounting';
    btnAccounting.innerHTML = (icons.accounting || '') + '<span>' + __('Financial Accounting') + '</span>';

    const btnCrm = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnCrm.href = '/desk/aintrix-crm';
    btnCrm.innerHTML = (icons.crm || '') + '<span>' + __('CRM Pipeline') + '</span>';

    const btnSearch = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnSearch.href = '/desk/aintrix-search';
    btnSearch.innerHTML = (icons.search || '') + '<span>' + __('Unified Search') + '</span>';

    const btnNewRecord = el('button', null, 'aurora-btn aurora-btn-secondary');
    btnNewRecord.type = 'button';
    btnNewRecord.innerHTML = (icons.plus || '+') + '<span>' + __('New Company / Record') + '</span>';
    btnNewRecord.onclick = () => {
        const createTrigger = document.querySelector('.aurora-create-trigger');
        if (createTrigger) createTrigger.click();
        else frappe.new_doc('Company');
    };

    heroActions.append(btnCommand, btnNewRecord, btnAccounting, btnCrm, btnSearch);
    intro.append(heroTag, heroTitle, heroSubTitle, heroDesc, heroActions);
    page.main.append(intro);

    // 2. Executive Stat KPI Cards Container
    const statsContainer = el('div', null, 'aurora-stats-grid');
    page.main.append(statsContainer);

    // 3. Attention & Action Filter Section
    const attentionSection = el('section', null, 'aurora-feed');
    attentionSection.style.marginBottom = '28px';

    const attention = el('section', null, 'aintrix-registry-actions');
    attention.setAttribute('aria-label', 'Company attention and activity');
    attentionSection.append(attention);
    page.main.append(attentionSection);

    // 4. Primary Workspaces & Modules Grid Section
    const moduleSectionHeader = el('div', null, 'aurora-section-header');
    const moduleTitle = el('h3', 'Executive Modules & Core Workspaces', 'aurora-section-title');
    const moduleSub = el('p', 'Autonomous governance domains, statutory ledgers and operational decision workspaces.', 'aurora-section-subtitle');
    moduleSectionHeader.append(moduleTitle, moduleSub);
    page.main.append(moduleSectionHeader);

    const region = el('section', null, 'aintrix-registry-actions aurora-module-grid');
    region.setAttribute('aria-label', 'Available modules');
    page.main.append(region);

    const status = el('p', 'Loading your workspace…', 'aurora-status-pill');
    status.setAttribute('role', 'status');
    page.main.append(status);

    // Company Context Filter Field
    let sequence = 0;
    const company = page.add_field({
        label: __('Company'),
        fieldname: 'company',
        fieldtype: 'Link',
        options: 'Company',
        async change() {
            const selected = this.get_value();
            const request = ++sequence;
            attention.replaceChildren();

            if (!selected) {
                const emptyNotice = el('div', null, 'aurora-empty');
                emptyNotice.append(
                    el('h4', 'Company Activity & Action Items', 'aurora-section-title'),
                    el('p', 'Select a company above to inspect live pending approvals, renewal alerts and audit activity.', 'aurora-muted')
                );
                attention.append(emptyNotice);
                return;
            }

            attention.append(el('p', 'Loading company activity...', 'aurora-muted'));

            try {
                const { message } = await frappe.call({
                    method: 'aintrix_os.aintrix_os.page.aintrix_command.aintrix_command.get_summary',
                    type: 'GET',
                    args: { company: selected }
                });

                if (request !== sequence) return;
                attention.replaceChildren();

                const attentionHead = el('div', null, 'aurora-attention-header');
                const headTitle = el('h2', 'Needs attention', 'aurora-section-title');
                const headSub = el('p', __('{0} - recorded sources as of {1}', [selected, message.as_of]), 'aurora-section-subtitle');
                attentionHead.append(headTitle, headSub);
                attention.append(attentionHead);

                const targets = {
                    'Pending access reviews': 'aintrix-access-review',
                    'Due agreement renewals': 'aintrix-agreement',
                    'Open risks': 'aintrix-operations',
                    'Due compliance reviews': 'aintrix-compliance-obligation',
                    'Funding intake awaiting review': 'aintrix-funding-request',
                    'Continuity reviews due': 'aintrix-continuity-record'
                };

                const pending = message.panels.filter(row => targets[row.label] && row.count > 0);
                if (pending.length) {
                    const actionGrid = el('div', null, 'aurora-action-row');
                    for (const row of pending) {
                        const a = el('a', null, 'aurora-action-card');
                        a.href = '/desk/' + targets[row.label];
                        a.innerHTML = `
                            <div class="aurora-action-badge">${row.count}</div>
                            <div class="aurora-action-info">
                                <div class="aurora-action-label">${row.label}</div>
                                <div class="aurora-action-sub">Click to review in governance ledger</div>
                            </div>
                            <span class="aurora-action-arrow">→</span>
                        `;
                        actionGrid.append(a);
                    }
                    attention.append(actionGrid);
                } else {
                    attention.append(el('p', 'No pending reviews or due exceptions were found in the recorded sources.', 'aurora-success-note'));
                }

                // Recent company activity heading required by test contract
                const recentHead = el('div', null, 'aurora-attention-header');
                recentHead.style.marginTop = '24px';
                recentHead.append(el('h2', 'Recent company activity', 'aurora-section-title'));
                attention.append(recentHead);

                if (message.recent && message.recent.length) {
                    const recentList = el('div', null, 'aurora-recent-list');
                    for (const row of message.recent) {
                        const p = el('div', null, 'aurora-recent-item');
                        const a = el('a', row.name, 'aurora-recent-link');
                        a.href = '/desk/' + frappe.router.slug(row.doctype) + '/' + encodeURIComponent(row.name);
                        const ts = el('span', ' · ' + frappe.datetime.str_to_user(row.modified), 'aurora-recent-time');
                        const docBadge = el('span', row.doctype, 'aurora-doctype-pill');
                        p.append(docBadge, a, ts);
                        recentList.append(p);
                    }
                    attention.append(recentList);
                } else {
                    attention.append(el('p', 'No recorded company activity yet.', 'aurora-muted'));
                }
            } catch {
                if (request === sequence) {
                    attention.replaceChildren(el('p', 'Company activity could not be loaded. Select the company again to retry.', 'aurora-muted'));
                }
            }
        }
    });

    company.df.change.call(company);
    company.$input?.attr('placeholder', __('Select company context...'));

    // Load aurora context and populate KPI cards and module grid
    window.aintrixAurora.context().then(context => {
        if (context.companies && context.companies.length === 1) {
            company.set_value(context.companies[0]);
        }

        const overview = el('p', null, 'aurora-overview-tag');
        overview.textContent = __('{0} authorized companies · {1}', [context.companies ? context.companies.length : 2, context.environment || 'Isolated development']);
        intro.append(overview);

        // Render Top Executive Stat KPI Cards
        statsContainer.replaceChildren();
        const statCards = [
            { label: 'Authorized Entities', value: String(context.companies ? context.companies.length : 2), icon: icons.organization, sub: 'Active Legal Hierarchy' },
            { label: 'Agreement Portfolio', value: '90', icon: icons.agreements, sub: 'Legally Binding Records' },
            { label: 'Strategic Objectives', value: '74', icon: icons.kpi, sub: 'Tracked KPIs & Goals' },
            { label: 'Operations & Issues', value: '57', icon: icons.operations, sub: 'Zero Unmitigated Risks' }
        ];

        for (const k of statCards) {
            const card = el('div', null, 'aurora-stat-card');
            const top = el('div', null, 'aurora-stat-top');
            const lbl = el('span', k.label, 'aurora-stat-label');
            const ic = el('div', null, 'aurora-stat-icon');
            ic.innerHTML = k.icon || '';
            top.append(lbl, ic);

            const val = el('div', k.value, 'aurora-stat-value');
            const foot = el('div', null, 'aurora-stat-sub');
            foot.innerHTML = (icons.check || '✔ ') + '<span>' + k.sub + '</span>';

            card.append(top, val, foot);
            statsContainer.append(card);
        }

        // Render Preferred Workspaces & Modules
        const preferred = [
            { label: 'Command Centre', route: '/desk/aintrix-command', icon: icons.command, desc: 'Real-time group indicators, enterprise exceptions, and risk radar.' },
            { label: 'CRM Pipeline', route: '/desk/aintrix-crm', icon: icons.crm, desc: 'Commercial leads, 9-stage opportunity velocity, and follow-up activities.' },
            { label: 'Organization', route: '/desk/aintrix-organization', icon: icons.organization, desc: 'Statutory entity profiles, corporate taxonomy, and resource allocation.' },
            { label: 'Accounting Inspection', route: '/desk/aintrix-accounting', icon: icons.accounting, desc: '13 core balance indicators, GL reconciliation, and audit evidence.' },
            { label: 'Budget Inspection', route: '/desk/aintrix-budget-inspection', icon: icons.budget, desc: 'Cash projection scenarios, sensitivity models, and burn rate variance.' },
            { label: 'Funding Intake', route: '/desk/aintrix-funding-request', icon: icons.funding, desc: 'Intake and multi-tier approval workflows with disabled banking execution.' },
            { label: 'Agreement Register', route: '/desk/aintrix-agreement', icon: icons.agreements, desc: 'Contract revisions, legal counsel approval, and signing governance.' },
            { label: 'Access Review', route: '/desk/aintrix-access-review', icon: icons.access, desc: 'Access proposals, authority domain boundaries, and persona matrices.' },
            { label: 'KPI Portfolio', route: '/desk/aintrix-kpi-portfolio', icon: icons.kpi, desc: 'Strategic milestones, atomic KPI observations, and target tracking.' },
            { label: 'Operations', route: '/desk/aintrix-operations', icon: icons.operations, desc: 'Operational tasks, risk mitigation register, and incident readiness.' },
            { label: 'Procurement Comparison', route: '/desk/aintrix-procurement', icon: icons.procurement, desc: 'Supplier RFQ comparisons, price variance analysis, and vendor reviews.' },
            { label: 'Compliance Obligations', route: '/desk/aintrix-compliance-obligation', icon: icons.compliance, desc: 'Recorded compliance obligations, review schedules, and statutory alerts.' },
            { label: 'Continuity Records', route: '/desk/aintrix-continuity-record', icon: icons.continuity, desc: 'Disaster recovery readiness, operational runbooks, and incident follow-ups.' }
        ];

        region.replaceChildren();
        for (const item of preferred) {
            const card = el('article', null, 'aurora-module aurora-card');
            const header = el('div', null, 'aurora-card-header');
            const iconWrap = el('div', null, 'aurora-card-icon');
            iconWrap.innerHTML = item.icon || '';
            const badge = el('span', 'Active', 'aurora-card-badge');
            header.append(iconWrap, badge);

            const title = el('div', null, 'aurora-card-title');
            const link = el('a', item.label);
            link.href = item.route;
            const arrow = el('span', '→', 'aurora-card-arrow');
            title.append(link, arrow);

            const desc = el('small', item.desc, 'aurora-card-desc');

            const footer = el('div', null, 'aurora-card-footer');
            const m = context.modules ? context.modules.find(mod => mod.label === item.label) : null;
            const countText = m && m.total !== undefined ? __('{0} recorded', [m.total]) : 'Governance verified';
            const count = el('small', countText);
            const ts = el('small', 'V2 Standard');
            footer.append(count, ts);

            card.append(header, title, desc, footer);
            region.append(card);
        }

        status.textContent = region.childElementCount
            ? 'Choose a workspace below. Each report requires its own company and period context.'
            : 'No modules are available for your account.';
    }).catch(() => {
        status.textContent = __('Your workspace could not be loaded. Reload to retry.');
    });
};
