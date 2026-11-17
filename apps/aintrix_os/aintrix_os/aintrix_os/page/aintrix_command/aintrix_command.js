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
    let ready;
    page.add_inner_button(__('Generate Local Mock Summary'), async () => {
        if (!ready) return;
        const company = ready;
        summary.textContent = __('Generating local mock summary…');
        try {
            const { message } = await frappe.call({
                method: 'aintrix_os.aintrix_os.page.aintrix_command.aintrix_command.summarize_company',
                args: { company },
            });
            if (ready === company) summary.textContent = message.summary;
        } catch {
            if (ready === company) summary.textContent = __('The local mock summary could not be generated.');
        }
    });
    page.add_field({
        label: __('Company'), fieldname: 'company', fieldtype: 'Link', options: 'Company',
        async change() {
            const company = this.get_value();
            if (company === selected) return;
            selected = company;
            ready = undefined;
            panels.replaceChildren();
            recent.replaceChildren();
            summary.textContent = '';
            status.textContent = company ? __('Loading Company indicators…') : __('Select a Company.');
            if (!company) return;
            try {
                const { message } = await frappe.call({
                    method: 'aintrix_os.aintrix_os.page.aintrix_command.aintrix_command.get_summary',
                    type: 'GET', args: { company },
                });
                if (selected !== company) return;
                ready = company;
                status.textContent = __('Synthetic lab records as of {0}', [message.as_of]);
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
                if (selected === company) {
                    selected = undefined;
                    status.textContent = __('Company indicators could not be loaded.');
                }
            }
        },
    });
};
