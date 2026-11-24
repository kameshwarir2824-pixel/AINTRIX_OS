frappe.pages['aintrix-search'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __('AINTRIX Search'), single_column: true });

    const aurora = window.aintrixAurora || {};
    const el = aurora.el || ((t, text, c) => {
        const n = document.createElement(t);
        if (text) n.textContent = __(text);
        if (c) n.className = c;
        return n;
    });
    const icons = aurora.icons || {};

    // Executive Search Hero
    const hero = el('section', null, 'aurora-hero');
    const heroTag = el('div', null, 'aurora-hero-tagline');
    heroTag.innerHTML = (icons.search || '') + '<span>' + __('CROSS-DOMAIN SEARCH PLANE') + '</span>';

    const heroTitle = el('h1', 'Unified Executive Search');
    const heroDesc = el('p', 'Search authorized company records across legal entity profiles, agreements, access proposals, opportunities, obligations, and meetings.', 'aurora-hero-desc');

    const heroActions = el('div', null, 'aurora-hero-actions');
    const btnHome = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnHome.href = '/desk/aintrix-home';
    btnHome.innerHTML = (icons.home || '') + '<span>' + __('Executive Home') + '</span>';

    const btnCmd = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnCmd.href = '/desk/aintrix-command';
    btnCmd.innerHTML = (icons.command || '') + '<span>' + __('Command Centre') + '</span>';

    heroActions.append(btnHome, btnCmd);
    hero.append(heroTag, heroTitle, heroDesc, heroActions);
    page.main.append(hero);

    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    status.className = 'aurora-status-pill';
    status.textContent = __('Select a Company and enter at least two characters.');

    const secHeader = el('div', null, 'aurora-section-header');
    secHeader.append(
        el('h3', 'Matching Records by Domain', 'aurora-section-title'),
        el('p', 'Instant keyboard navigation across up to eight results per authorized module.', 'aurora-section-subtitle')
    );
    page.main.append(secHeader);

    const results = document.createElement('section');
    results.className = 'aintrix-registry-actions';
    results.setAttribute('aria-label', __('Search results'));
    page.main.append(status, results);
    let sequence = 0;
    let timer;
    function schedule() {
        clearTimeout(timer);
        results.replaceChildren();
        status.textContent = __('Updating search…');
        const request = ++sequence;
        timer = setTimeout(() => lookup(request), 250);
    }
    page.add_field({ label: __('Company'), fieldname: 'company', fieldtype: 'Link', options: 'Company', change: schedule });
    page.add_field({
        label: __('Module'), fieldname: 'module', fieldtype: 'Select',
        options: 'All\nGoals\nAgreements\nAccess proposals\nOperations\nOpportunities\nCompliance\nMeetings\nFunding',
        change: schedule,
    });
    const text = page.add_field({ label: __('Search text'), fieldname: 'text', fieldtype: 'Data' });
    text.$input.attr('placeholder', __('Type keywords to search across legal entities, agreements, meetings...'));
    text.$input.on('input', schedule);

    async function lookup(request) {
        const filters = page.get_form_values();
        const term = (text.$input.val() || '').trim();
        results.replaceChildren();
        if (!filters.company || term.length < 2) {
            status.textContent = __('Select a Company and enter at least two characters.');
            return;
        }
        status.textContent = __('Searching authorized modules…');
        try {
            const { message } = await frappe.call({
                method: 'aintrix_os.aintrix_os.page.aintrix_search.aintrix_search.lookup', type: 'GET',
                args: { company: filters.company, module: filters.module || 'All', text: term },
            });
            if (request !== sequence) return;
            const count = message.reduce((total, group) => total + group.rows.length, 0);
            status.textContent = count ? __('{0} matches shown, up to eight per module.', [count]) : __('No matches.');
            for (const group of message) {
                const section = document.createElement('section');
                const title = document.createElement('h2');
                title.textContent = __(group.module);
                section.append(title);
                for (const row of group.rows) {
                    const button = document.createElement('button');
                    button.type = 'button';
                    button.className = 'btn btn-default';
                    button.innerHTML = '<span>' + frappe.utils.escape_html(row.title) + '</span><span class="aurora-action-arrow">' + (icons.arrowRight || '→') + '</span>';
                    button.addEventListener('click', () => frappe.set_route('Form', group.doctype, row.name));
                    section.append(button);
                }
                results.append(section);
            }
        } catch {
            if (request === sequence) status.textContent = __('Search could not be completed.');
        }
    }
    window.aintrixAurora.prepare(page, 'Find authorized company records across AINTRIX workspaces.', 'Choose a company and enter a search term to find authorized records.');
};
