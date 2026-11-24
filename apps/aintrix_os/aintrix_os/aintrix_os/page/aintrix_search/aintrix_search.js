frappe.pages['aintrix-search'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __('AINTRIX Search'), single_column: true });
    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    status.textContent = __('Select a Company and enter at least two characters.');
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
                    button.textContent = row.title;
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
