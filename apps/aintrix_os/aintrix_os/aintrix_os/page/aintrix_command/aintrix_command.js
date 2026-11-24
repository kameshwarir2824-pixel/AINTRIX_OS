frappe.pages['aintrix-command'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __('Synthetic Command Centre'), single_column: true });
    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    status.textContent = __('Select a Company.');
    const panels = document.createElement('section');
    const recent = document.createElement('section');
    const summary = document.createElement('p');
    summary.setAttribute('role', 'status');
    for (const [region, label] of [[panels, __('Company indicators')], [recent, __('Recent activity')]]) {
        region.className = 'aintrix-registry-actions';
        region.setAttribute('aria-label', label);
    }
    page.main.append(status, panels, recent, summary);
    const linkTo = (region, label, doctype, view, options) => {
        const link = document.createElement('button');
        link.type = 'button';
        link.className = 'btn btn-default';
        link.textContent = label;
        link.addEventListener('click', () => frappe.set_route(view, doctype, options));
        region.append(link);
    };
    let selected;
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
                    type: 'GET', args,
                });
                if (request !== requestSequence) return;
                ready = args;
                status.textContent = scope === 'Group'
                    ? __('Synthetic Group records as of {0}', [message.as_of])
                    : __('Synthetic lab records as of {0}', [message.as_of]);
                for (const row of message.panels) {
                    if (row.available === false) {
                        const unavailable = document.createElement('p');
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
    page.add_field({ label: __('Company'), fieldname: 'company', fieldtype: 'Link', options: 'Company', change: refresh });
    page.add_field({ label: __('Recorded From'), fieldname: 'from_date', fieldtype: 'Date', change: refresh });
    page.add_field({ label: __('Recorded To'), fieldname: 'to_date', fieldtype: 'Date', change: refresh });
    window.aintrixAurora.prepare(page, 'Company indicators, pending decisions and recorded activity.', 'Select a company to review recorded indicators. Add dates to narrow the reporting period.');
};
