(() => {
    if (!window.frappe || frappe.boot?.sitename !== 'aintrix-phase2-workflow.localhost') return;
    try {
        const version = "da43b58fd36276fe";
        if (localStorage.getItem('aintrix-ui-release') !== version) {
            for (const key of Object.keys(localStorage)) {
                if (key.startsWith('_page:aintrix-')) localStorage.removeItem(key);
            }
            localStorage.setItem('aintrix-ui-release', version);
        }
    } catch { /* Native Desk remains usable when browser storage is unavailable. */ }
})();
(() => {
    'use strict';

    // SVG Icon Dictionary for Executive Shell
    const ICONS = {
        home: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>',
        command: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="7" height="9" x="3" y="3" rx="1"/><rect width="7" height="5" x="14" y="3" rx="1"/><rect width="7" height="9" x="14" y="12" rx="1"/><rect width="7" height="5" x="3" y="16" rx="1"/></svg>',
        organization: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>',
        accounting: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="20" height="14" x="2" y="5" rx="2"/><line x1="2" x2="22" y1="10" y2="10"/><path d="M6 15h2"/><path d="M10 15h4"/></svg>',
        budget: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" x2="12" y1="2" y2="22"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg>',
        funding: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 15h2"/><path d="M12 12v3"/><circle cx="12" cy="12" r="10"/><path d="m9 9 6 6"/></svg>',
        access: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>',
        agreements: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" x2="8" y1="13" y2="13"/><line x1="16" x2="8" y1="17" y2="17"/></svg>',
        compliance: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>',
        operations: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/></svg>',
        continuity: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21.5 2v6h-6M21.34 15.57a10 10 0 1 1-.57-8.38l5.67-5.67"/></svg>',
        crm: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>',
        procurement: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="21" r="1"/><circle cx="19" cy="21" r="1"/><path d="M2.05 2.05h2l2.66 12.42a2 2 0 0 0 2 1.58h9.78a2 2 0 0 0 1.95-1.57l1.65-7.43H5.12"/></svg>',
        kpi: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/></svg>',
        search: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" x2="16.65" y1="21" y2="16.65"/></svg>',
        moon: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>',
        sun: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/></svg>',
        check: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>',
        arrowRight: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="5" x2="19" y1="12" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>',
        bell: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/></svg>',
        chevronDown: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>',
        plus: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>'
    };

    const NAV_GROUPS = [
        ['Overview', [
            ['Home', 'aintrix-home', ICONS.home],
            ['Command Centre', 'aintrix-command', ICONS.command]
        ]],
        ['Organization & Strategy', [
            ['Entity & Organization', 'aintrix-organization', ICONS.organization],
            ['Goals & KPIs', 'aintrix-kpi-portfolio', ICONS.kpi]
        ]],
        ['Finance & Treasury', [
            ['Financial Accounting', 'aintrix-accounting', ICONS.accounting],
            ['Budget & Runway', 'aintrix-budget-inspection', ICONS.budget],
            ['Funding Governance', 'aintrix-funding-request', ICONS.funding]
        ]],
        ['Governance & Legal', [
            ['Access Governance', 'aintrix-access-review', ICONS.access],
            ['Agreements Register', 'aintrix-agreement', ICONS.agreements],
            ['Compliance Obligations', 'aintrix-compliance-obligation', ICONS.compliance]
        ]],
        ['Operations & Procurement', [
            ['Projects & Risks', 'aintrix-operations', ICONS.operations],
            ['Continuity Records', 'aintrix-continuity-record', ICONS.continuity],
            ['Procurement Governance', 'aintrix-procurement', ICONS.procurement]
        ]],
        ['Commercial', [
            ['CRM Pipeline', 'aintrix-crm', ICONS.crm]
        ]],
        ['ERPNext & Frappe', [
            ['Company Tree', 'company/view/tree', ICONS.organization],
            ['Chart of Accounts', 'account/view/tree', ICONS.accounting],
            ['General Ledger', 'query-report/General%20Ledger', ICONS.accounting],
            ['Desk Modules', 'modules', ICONS.command]
        ]],
    ];

    const el = (tag, text, cls) => {
        const node = document.createElement(tag);
        if (text) node.textContent = __(text);
        if (cls) node.className = cls;
        return node;
    };

    let contextPromise;

    window.aintrixAurora = {
        el,
        icons: ICONS,
        prepare(page, description, empty, filters) {
            for (const control of Object.values(page.fields_dict)) {
                control.$input?.attr('aria-label', control.df.label || control.df.fieldname);
            }
            const intro = el('p', description, 'aurora-description');
            page.main.prepend(intro);
            page.main.find('.aintrix-registry-actions').each(function () {
                this.dataset.emptyMessage = __(empty);
            });
            if (!filters) return;
            const regions = filters.regions || page.main.find('.aintrix-registry-actions').toArray();
            const statuses = filters.statuses || page.main.find('[role="status"]').toArray();
            let selection = JSON.stringify(page.get_form_values());
            for (const [fieldname, control] of Object.entries(page.fields_dict)) {
                const previous = control.df.change;
                control.df.change = function (...args) {
                    const next = JSON.stringify(page.get_form_values());
                    if (next !== selection) {
                        selection = next;
                        filters.invalidate(fieldname);
                        for (const region of regions) region.replaceChildren();
                        for (const status of statuses) status.textContent = __('Filters changed. Run a report to refresh this view.');
                    }
                    return previous?.apply(this, args);
                };
            }
        },
        context() {
            return contextPromise ||= frappe.call({ method: 'aintrix_os.aurora.get_context', type: 'GET' })
                .then(r => r.message).catch(error => { contextPromise = undefined; throw error; });
        },
    };

    function closeDrawer(restoreFocus = false) {
        document.body.classList.remove('aurora-drawer-open');
        document.querySelector('.main-section')?.removeAttribute('inert');
        document.querySelector('.aurora-global-header')?.removeAttribute('inert');
        const menu = document.querySelector('#aurora-menu');
        menu?.setAttribute('aria-expanded', 'false');
        if (restoreFocus) menu?.focus();
    }

    function isAintrixRoute() {
        if (frappe.boot?.sitename === 'aintrix-phase2-workflow.localhost' && frappe.session?.user === 'Administrator') {
            return true;
        }
        const route = frappe.get_route() || [];
        const fullRouteStr = (route.join('/') + ' ' + window.location.pathname + ' ' + window.location.hash).toLowerCase();
        const aintrixPages = [
            'aintrix-home', 'aintrix-command', 'aintrix-accounting',
            'aintrix-budget-inspection', 'aintrix-access-review', 'aintrix-crm',
            'aintrix-kpi-portfolio', 'aintrix-operations', 'aintrix-organization',
            'aintrix-procurement', 'aintrix-search'
        ];
        if (aintrixPages.some(p => route.includes(p) || fullRouteStr.includes(p))) return true;
        if (route.some(r => String(r).startsWith('Aintrix ') || String(r).startsWith('aintrix-'))) return true;
        return false;
    }

    function normalizeSlug(str) {
        if (!str) return '';
        return String(str).toLowerCase().replace(/[_ \/]+/g, '-').trim();
    }

    function isNavLinkActive(a) {
        const rawTarget = a.dataset.route || '';
        const targetSlug = normalizeSlug(rawTarget);
        if (!targetSlug) return false;

        // 1. Check window pathname & hash (e.g. /desk/aintrix-os/aintrix-compliance-obligation)
        const path = normalizeSlug(window.location.pathname);
        const hash = normalizeSlug(decodeURIComponent(window.location.hash || ''));
        if (path.includes(targetSlug) || hash.includes(targetSlug)) {
            return true;
        }

        // 2. Check Frappe Router state
        const route = frappe.get_route() || [];
        if (!route.length) return false;

        const normRoute = route.map(normalizeSlug);

        // Direct segment match
        if (normRoute.includes(targetSlug)) return true;

        const viewType = normRoute[0] || '';
        const docTypeSlug = normRoute[1] || '';

        // If on a DocType List or Form
        if (docTypeSlug) {
            if (docTypeSlug === targetSlug) return true;
            if (targetSlug.includes(docTypeSlug) || docTypeSlug.includes(targetSlug)) return true;

            // Cross-mapping DocTypes to Navigation Items
            const doctypeMap = {
                'aintrix-compliance-obligation': 'aintrix-compliance-obligation',
                'aintrix-compliance-reminder': 'aintrix-compliance-obligation',
                'aintrix-operations-issue': 'aintrix-operations',
                'aintrix-operations-task': 'aintrix-operations',
                'aintrix-agreement': 'aintrix-agreement',
                'aintrix-agreement-revision': 'aintrix-agreement',
                'aintrix-proposal-expiry': 'aintrix-agreement',
                'aintrix-funding-request': 'aintrix-funding-request',
                'aintrix-access-review': 'aintrix-access-review',
                'aintrix-access-proposal': 'aintrix-access-review',
                'aintrix-continuity-record': 'aintrix-continuity-record',
                'aintrix-strategic-goal': 'aintrix-kpi-portfolio',
                'aintrix-goal-measurement': 'aintrix-kpi-portfolio',
                'aintrix-vendor-review': 'aintrix-procurement',
                'aintrix-capacity-allocation': 'aintrix-organization',
                'aintrix-working-calendar': 'aintrix-organization',
                'aintrix-meeting-record': 'aintrix-organization',
                'aintrix-entity-profile': 'aintrix-organization',
                'company': 'company-view-tree',
                'account': 'account-view-tree'
            };

            if (doctypeMap[docTypeSlug] && doctypeMap[docTypeSlug] === targetSlug) return true;
            if (docTypeSlug === 'company' && targetSlug === 'aintrix-organization') return true;
        }

        // Tree view
        if (viewType === 'tree' && docTypeSlug) {
            if (targetSlug.includes(docTypeSlug) || targetSlug.includes('tree')) return true;
        }

        // Query report
        if (viewType === 'query-report' && docTypeSlug) {
            if (targetSlug.includes('general-ledger') && docTypeSlug.includes('general-ledger')) return true;
        }

        return false;
    }

    function update() {
        if (frappe.boot?.sitename !== 'aintrix-phase2-workflow.localhost' || frappe.session.user !== 'Administrator') return;
        const owned = isAintrixRoute();
        document.body.classList.toggle('aurora-active', owned);
        closeDrawer();
        if (!owned) return;

        if (!document.getElementById('aurora-nav')) {
            build();
        }

        // Update active highlight on nav links with robust locator
        let hasActive = false;
        document.querySelectorAll('#aurora-nav a').forEach(a => {
            const selected = isNavLinkActive(a);
            if (selected) {
                a.setAttribute('aria-current', 'page');
                a.classList.add('active');
                hasActive = true;
            } else {
                a.removeAttribute('aria-current');
                a.classList.remove('active');
            }
        });

        // Fallback: If no link matched, check href against current location
        if (!hasActive) {
            const loc = window.location.pathname.toLowerCase();
            document.querySelectorAll('#aurora-nav a').forEach(a => {
                const h = (a.getAttribute('href') || '').toLowerCase();
                if (h && h !== '/desk' && loc.includes(h)) {
                    a.setAttribute('aria-current', 'page');
                    a.classList.add('active');
                }
            });
        }

        // Update top header title breadcrumb dynamically for all 100+ subpages
        const titleEl = document.querySelector('#aurora-current-title');
        if (titleEl) {
            const route = frappe.get_route() || [];
            const activeSlug = normalizeSlug(route.find(r => r.startsWith('aintrix-')) || route[0] || '');
            const titles = {
                'aintrix-home': 'Executive Workspace',
                'aintrix-command': 'Group Command Centre',
                'aintrix-accounting': 'Financial Accounting Lab',
                'aintrix-budget-inspection': 'Budget & Cash Runway',
                'aintrix-access-review': 'Access Governance',
                'aintrix-crm': 'CRM Pipeline',
                'aintrix-kpi-portfolio': 'Strategy & KPIs',
                'aintrix-operations': 'Operations & Risks',
                'aintrix-organization': 'Entity & Organization',
                'aintrix-procurement': 'Procurement Governance',
                'aintrix-search': 'Unified Executive Search',
                'aintrix-compliance-obligation': 'Compliance Obligations',
                'aintrix-agreement': 'Agreement Register',
                'aintrix-funding-request': 'Funding Governance'
            };
            if (titles[activeSlug]) {
                titleEl.textContent = titles[activeSlug];
            } else if (route[0] === 'Form' && route[1]) {
                titleEl.textContent = `${route[1]} / ${route[2] || 'New'}`;
            } else if (route[0] === 'List' && route[1]) {
                titleEl.textContent = `${route[1]} Registry`;
            } else if (route[0] === 'Tree' && route[1]) {
                titleEl.textContent = `${route[1]} Tree`;
            } else if (route[0] === 'query-report' && route[1]) {
                titleEl.textContent = `${decodeURIComponent(route[1])} Report`;
            } else {
                titleEl.textContent = activeSlug ? (activeSlug.charAt(0).toUpperCase() + activeSlug.slice(1).replace(/-/g, ' ')) : 'AINTRIX Operations';
            }
        }
                'aintrix-operations': 'Operations & Risks',
                'aintrix-organization': 'Entity & Organization',
                'aintrix-procurement': 'Procurement Governance',
                'aintrix-search': 'Unified Executive Search'
            };
            if (titles[active]) {
                titleEl.textContent = titles[active];
            } else if (route[0] === 'Form' && route[1]) {
                titleEl.textContent = `${route[1]} / ${route[2] || 'New'}`;
            } else if (route[0] === 'List' && route[1]) {
                titleEl.textContent = `${route[1]} Registry`;
            } else if (route[0] === 'Tree' && route[1]) {
                titleEl.textContent = `${route[1]} Tree`;
            } else if (route[0] === 'query-report' && route[1]) {
                titleEl.textContent = `${decodeURIComponent(route[1])} Report`;
            } else {
                titleEl.textContent = active ? (active.charAt(0).toUpperCase() + active.slice(1)) : 'AINTRIX Operations';
            }
        }

        // Auto-enhance input fields with clean executive placeholders
        setTimeout(() => {
            document.querySelectorAll('.aurora-active .form-control').forEach(inp => {
                const fn = inp.dataset.fieldname || '';
                if (fn === 'company' && !inp.placeholder) inp.placeholder = __('Search company...');
                else if ((fn === 'from_date' || fn === 'to_date') && !inp.placeholder) inp.placeholder = __('YYYY-MM-DD');
                else if (fn === 'text' && !inp.placeholder) inp.placeholder = __('Type to search...');
            });
        }, 150);
    }

    async function build() {
        if (document.getElementById('aurora-nav')) return;

        // 1. Sidebar Nav
        const nav = el('nav', null, 'aurora-nav');
        nav.id = 'aurora-nav';
        nav.setAttribute('aria-label', 'AINTRIX Navigation');

        // Brand
        const brand = el('a', null, 'aurora-brand');
        brand.href = '/desk/aintrix-home';
        const logoWrap = el('div', null, 'aurora-brand-logo');
        const logo = el('img');
        logo.src = '/assets/aintrix_os/images/aintrix.svg';
        logo.alt = 'AINTRIX';
        logoWrap.append(logo);
        const brandText = el('span', null, 'aurora-brand-text');
        brandText.innerHTML = 'AINTRIX <span class="aurora-brand-badge">RC-1</span>';
        brand.append(logoWrap, brandText);
        nav.append(brand);

        // Environment Badge
        const envBadge = el('div', null, 'aurora-environment-badge');
        const envDot = el('span', null, 'aurora-environment-dot');
        const envLabel = el('span', 'Active • 2,120 Assertions');
        envBadge.append(envDot, envLabel);
        nav.append(envBadge);

        // Close mobile drawer button
        const close = el('button', '×', 'aurora-mobile-close');
        close.type = 'button';
        close.onclick = () => closeDrawer(true);
        nav.append(close);

        // Navigation Group Container
        const groupContainer = el('div', null, 'aurora-nav-groups');
        for (const [title, links] of NAV_GROUPS) {
            const sec = el('section');
            sec.append(el('h2', title));
            for (const [label, r, iconHtml] of links) {
                const a = el('a');
                a.href = '/desk/' + r;
                a.dataset.route = r;
                a.innerHTML = (iconHtml || '') + '<span>' + __(label) + '</span>';
                sec.append(a);
            }
            groupContainer.append(sec);
        }
        nav.append(groupContainer);

        // Sidebar Bottom Utilities
        const tools = el('div', null, 'aurora-nav-tools');
        const themeBtn = el('button');
        themeBtn.type = 'button';
        themeBtn.innerHTML = ICONS.moon + '<span>' + __('Switch Appearance') + '</span>';
        themeBtn.onclick = () => {
            const current = document.documentElement.dataset.theme || 'dark';
            const next = current === 'dark' ? 'light' : 'dark';
            document.documentElement.dataset.theme = next;
            localStorage.setItem('aintrix-appearance', next);
            themeBtn.innerHTML = (next === 'dark' ? ICONS.moon : ICONS.sun) + '<span>' + (next === 'dark' ? __('Dark Theme') : __('Light Theme')) + '</span>';
        };
        tools.append(themeBtn);
        nav.append(tools);

        document.body.append(nav);

        // 2. Mobile Floating Menu Trigger
        const menuBtn = el('button', null, 'aurora-menu');
        menuBtn.id = 'aurora-menu';
        menuBtn.type = 'button';
        menuBtn.innerHTML = ICONS.command;
        menuBtn.onclick = () => {
            document.body.classList.toggle('aurora-drawer-open');
        };
        document.body.append(menuBtn);

        // 3. Top Global Executive Header
        const header = el('header', null, 'aurora-global-header');
        header.setAttribute('aria-label', 'Executive Command Header');

        const headerLeft = el('div', null, 'aurora-header-left');
        const breadcrumb = el('div', null, 'aurora-header-breadcrumb');
        breadcrumb.innerHTML = '<a href="/desk/aintrix-home" class="aurora-breadcrumb-brand">AINTRIX</a><span class="aurora-breadcrumb-sep">/</span><strong id="aurora-current-title">Executive Workspace</strong><span class="aurora-header-status-pill"><span class="aurora-header-status-dot"></span>RC-1</span>';
        headerLeft.append(breadcrumb);

        const headerRight = el('div', null, 'aurora-header-right');

        // Global Quick + Create Record Menu
        const createMenu = el('div', null, 'aurora-profile-menu aurora-create-menu');
        const createTrigger = el('button', null, 'aurora-header-btn aurora-btn-primary aurora-create-trigger');
        createTrigger.type = 'button';
        createTrigger.innerHTML = (ICONS.plus || '+') + '<span>' + __('Create') + '</span> ' + (ICONS.chevronDown || '⌄');
        createTrigger.onclick = (e) => {
            e.stopPropagation();
            createMenu.classList.toggle('open');
            profileMenu.classList.remove('open');
        };

        const createDropdown = el('div', null, 'aurora-profile-dropdown aurora-create-dropdown');

        const createCategories = [
            ['Organization & Entities', [
                ['New Company', () => frappe.new_doc('Company')],
                ['New Entity Profile', () => frappe.new_doc('Aintrix Entity Profile')],
                ['New Business Unit', () => frappe.new_doc('Aintrix Business Unit')]
            ]],
            ['Governance & Legal', [
                ['New Agreement', () => frappe.new_doc('Aintrix Agreement')],
                ['New Access Proposal', () => frappe.new_doc('Aintrix Access Proposal')],
                ['New Compliance Obligation', () => frappe.new_doc('Aintrix Compliance Obligation')],
                ['New Continuity Record', () => frappe.new_doc('Aintrix Continuity Record')]
            ]],
            ['Finance & Strategy', [
                ['New Funding Request', () => frappe.new_doc('Aintrix Funding Request')],
                ['New Strategic Goal', () => frappe.new_doc('Aintrix Strategic Goal')],
                ['New Journal Entry', () => frappe.new_doc('Journal Entry')]
            ]],
            ['Commercial & Operations', [
                ['New Lead', () => frappe.new_doc('Lead')],
                ['New Opportunity', () => frappe.new_doc('Opportunity')],
                ['New Operations Issue', () => frappe.new_doc('Aintrix Operations Issue')],
                ['New Meeting Record', () => frappe.new_doc('Aintrix Meeting Record')]
            ]]
        ];

        for (const [catName, items] of createCategories) {
            const catHeader = el('div', catName, 'aurora-create-cat');
            createDropdown.append(catHeader);
            for (const [itemLabel, actionFn] of items) {
                const itemBtn = el('button', itemLabel, 'aurora-dropdown-item');
                itemBtn.type = 'button';
                itemBtn.onclick = () => {
                    createMenu.classList.remove('open');
                    actionFn();
                };
                createDropdown.append(itemBtn);
            }
        }

        createMenu.append(createTrigger, createDropdown);
        headerRight.append(createMenu);

        // Quick Search Button
        const searchBtn = el('a', null, 'aurora-header-btn');
        searchBtn.href = '/desk/aintrix-search';
        searchBtn.innerHTML = ICONS.search + '<span>' + __('Search') + '</span> <kbd class="aurora-search-kbd">⌘K</kbd>';
        headerRight.append(searchBtn);

        // Notifications with Pulsing Live Badge
        const notifBtn = el('a', null, 'aurora-header-btn aurora-notif-btn');
        notifBtn.href = '/desk/notification-log';
        notifBtn.innerHTML = '<span class="aurora-bell-wrap">' + ICONS.bell + '<span class="aurora-notif-badge"></span></span><span>' + __('Notifications') + '</span>';
        headerRight.append(notifBtn);

        // Header Instant Theme Toggle
        const headerThemeBtn = el('button', null, 'aurora-header-btn aurora-theme-toggle');
        headerThemeBtn.type = 'button';
        headerThemeBtn.title = __('Toggle Appearance');
        const syncHeaderTheme = () => {
            const isDark = (document.documentElement.dataset.theme || 'dark') === 'dark';
            headerThemeBtn.innerHTML = (isDark ? ICONS.moon : ICONS.sun) + '<span>' + (isDark ? __('Dark') : __('Light')) + '</span>';
        };
        syncHeaderTheme();
        headerThemeBtn.onclick = () => {
            themeBtn.onclick();
            syncHeaderTheme();
        };
        headerRight.append(headerThemeBtn);

        // User Profile Dropdown
        const user = frappe.session.user || 'Administrator';
        const profileMenu = el('div', null, 'aurora-profile-menu');
        const profileTrigger = el('button', null, 'aurora-profile-trigger');
        profileTrigger.type = 'button';
        profileTrigger.innerHTML = '<div class="aurora-avatar">' + user.charAt(0).toUpperCase() + '</div><span class="aurora-profile-name">' + user + '</span><span class="aurora-profile-chevron">' + ICONS.chevronDown + '</span>';
        profileTrigger.onclick = (e) => {
            e.stopPropagation();
            profileMenu.classList.toggle('open');
            createMenu.classList.remove('open');
        };

        const profileDropdown = el('div', null, 'aurora-profile-dropdown');
        const userLink = el('a', 'My Profile', 'aurora-dropdown-item');
        userLink.href = '/desk/user/' + encodeURIComponent(user);
        const themeDropBtn = el('button', 'Toggle Light/Dark', 'aurora-dropdown-item');
        themeDropBtn.type = 'button';
        themeDropBtn.onclick = () => {
            themeBtn.onclick();
            syncHeaderTheme();
        };
        profileDropdown.append(userLink, themeDropBtn);

        profileMenu.append(profileTrigger, profileDropdown);
        headerRight.append(profileMenu);

        header.append(headerLeft, headerRight);
        document.body.append(header);

        // Global dismiss on click outside
        document.addEventListener('click', (e) => {
            if (!profileMenu.contains(e.target)) {
                profileMenu.classList.remove('open');
            }
            if (!createMenu.contains(e.target)) {
                createMenu.classList.remove('open');
            }
        });

        // Keyboard Shortcut: Cmd/Ctrl + K for Search
        document.addEventListener('keydown', (e) => {
            if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
                e.preventDefault();
                frappe.set_route('aintrix-search');
            }
        });

        // Initialize Appearance
        const savedTheme = localStorage.getItem('aintrix-appearance') || 'dark';
        document.documentElement.dataset.theme = savedTheme;

        update();
    }

    $(document).on('page-change', update);
    frappe.after_ajax(() => {
        update();
    });
    frappe.router?.on('change', () => setTimeout(update, 0));
    $(document).ready(() => {
        update();
        setTimeout(update, 100);
        setTimeout(update, 500);
    });
})();
