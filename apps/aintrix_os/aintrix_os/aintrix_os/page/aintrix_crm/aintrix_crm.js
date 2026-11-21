frappe.pages['aintrix-crm'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __('Synthetic CRM Pipeline'), single_column: true });
    const results = document.createElement('section');
    results.className = 'aintrix-registry-actions';
    results.setAttribute('aria-label', __('Opportunities'));
    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    page.main.append(status, results);
    page.add_inner_button(__('Leads'), () => frappe.set_route('List', 'Lead'));
    page.add_inner_button(__('Qualification History'), async () => {
        const filters = Object.fromEntries(Object.entries(page.get_form_values()).filter(([, value]) => value));
        if (!filters.company || !filters.from_date || !filters.to_date) return frappe.msgprint(__('Select Company, From Date and To Date for recorded changes.'));
        const { message } = await frappe.call({ method: 'aintrix_os.crm_audit.get_history', type: 'GET', args: filters });
        if (frappe.get_route()[0] !== 'aintrix-crm' || frappe.session.user !== 'Administrator'
            || JSON.stringify(filters) !== JSON.stringify(Object.fromEntries(Object.entries(page.get_form_values()).filter(([, value]) => value)))) return;
        const dialog = new frappe.ui.Dialog({ title: __('Recorded Qualification History'), fields: [{ fieldname: 'history', fieldtype: 'HTML' }] });
        const section = document.createElement('section'); section.className = 'aintrix-registry-actions';
        const notice = document.createElement('p'); notice.setAttribute('role', 'status');
        notice.textContent = __('Prospective audit configuration recorded: {0}. Earlier qualification history is incomplete; no conversion rate is inferred. Owner filtering uses current Lead owner.',
            [message.tracking_config_recorded_at || __('Unknown')]);
        section.append(notice);
        for (const file_type of ['CSV', 'XLSX']) {
            const link = document.createElement('a'); link.className = 'btn btn-default'; link.textContent = __('Export {0}', [file_type]);
            link.href = '/api/method/aintrix_os.crm_audit.export_history?' + new URLSearchParams({ ...filters, file_type });
            section.append(link);
        }
        for (const row of message.rows) {
            const link = document.createElement('a'); link.href = '/desk/lead/' + encodeURIComponent(row.lead); link.textContent = row.lead;
            const detail = document.createElement('p');
            detail.textContent = [row.recorded_at, row.actor, row.field === 'status' ? __('Status') : __('Owner'), row.previous, '→', row.current].join(' · ');
            section.append(link, detail);
        }
        if (!message.rows.length) { const empty = document.createElement('p'); empty.textContent = __('No recorded changes in this event period.'); section.append(empty); }
        dialog.fields_dict.history.$wrapper.append(section); dialog.show();
    });
    let requestNumber = 0;
    let selectedCompany;
    for (const field of [
        { label: __('Owner'), fieldname: 'owner', fieldtype: 'Link', options: 'User' },
        { label: __('From Date'), fieldname: 'from_date', fieldtype: 'Date' },
        { label: __('To Date'), fieldname: 'to_date', fieldtype: 'Date' },
    ]) page.add_field({ ...field, change() { selectedCompany = undefined; } });
    page.add_inner_button(__('Refresh'), () => { selectedCompany = undefined; page.fields_dict.company.df.change.call(page.fields_dict.company); });
    for (const file_type of ['CSV', 'XLSX']) page.add_inner_button(__('Export {0}', [file_type]), () => {
        const filters = page.get_form_values();
        if (!filters.company) return frappe.msgprint(__('Select a Company.'));
        window.open('/api/method/aintrix_os.aintrix_os.page.aintrix_crm.aintrix_crm.export_pipeline?'
            + new URLSearchParams({ ...Object.fromEntries(Object.entries(filters).filter(([, value]) => value)), file_type }), '_blank', 'noopener');
    });
    page.add_field({
        label: __('Company'), fieldname: 'company', fieldtype: 'Link', options: 'Company',
        async change() {
            const company = this.get_value();
            if (company === selectedCompany) return;
            selectedCompany = company;
            const request = ++requestNumber;
            results.replaceChildren();
            status.textContent = company ? __('Loading pipeline…') : __('Select a Company.');
            if (!company) return;
            try {
                const response = await frappe.call({
                    method: 'aintrix_os.aintrix_os.page.aintrix_crm.aintrix_crm.get_pipeline',
                    type: 'GET', args: { ...page.get_form_values(), company },
                });
                if (request !== requestNumber) return;
                const { count, rows } = response.message;
                status.textContent = count ? __('Showing {0} of {1} active opportunities', [rows.length, count])
                    : __('No active opportunities for this Company.');
                const data = response.message;
                const summary = document.createElement('p');
                summary.textContent = __('Lead statuses (creation-period filter): {0} · Distinct Leads linked to opportunities in transaction period: {1} · Administrator follow-ups due today: {2}, overdue: {3}, completed: {4}',
                    [JSON.stringify(data.lead_statuses), data.linked_leads, data.follow_up_counts.due_today,
                        data.follow_up_counts.overdue, data.follow_up_counts.completed]);
                results.append(summary);
                const forecastNote = document.createElement('p');
                forecastNote.textContent = __('Expected-closing forecasts are weighted estimates from selected active Opportunities, not booked, invoiced or collected revenue.')
                    + ' ' + (data.qualification_history_available
                        ? __('Native Lead tracking is prospective; earlier qualification history remains incomplete.')
                        : __('Native Lead change tracking is disabled; historical qualification transitions are unavailable.'));
                results.append(forecastNote);
                for (const forecast of data.forecasts) {
                    const text = document.createElement('p');
                    text.textContent = __('Expected closing {0}: {1} opportunities · weighted estimate {2} {3}', [forecast.closing_month, forecast.count, forecast.currency, forecast.weighted_estimate]);
                    results.append(text);
                }
                for (const stage of data.stages) {
                    const text = document.createElement('p');
                    text.textContent = __('{0}: {1} active · weighted estimate {2} {3}', [stage.stage, stage.count, stage.currency, stage.weighted_estimate]);
                    results.append(text);
                }
                for (const task of data.follow_ups) {
                    const link = document.createElement('a');
                    link.href = '/desk/todo/' + encodeURIComponent(task.name);
                    link.textContent = __('Follow-up {0} · {1} · due {2} · last changed {3}', [task.name, task.status, task.date || __('Not recorded'), task.modified]);
                    results.append(link);
                }
                for (const row of rows) {
                    const link = document.createElement('a');
                    link.className = 'btn btn-default';
                    link.href = '/desk/opportunity/' + encodeURIComponent(row.name);
                    link.addEventListener('click', event => {
                        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
                        event.preventDefault();
                        frappe.set_route('Form', 'Opportunity', row.name);
                    });
                    link.textContent = __('{0} · {1} · weighted estimate {2} {3}', [
                        row.name, row.sales_stage || __('No stage'), row.currency || '', row.weighted_estimate,
                    ]) + (row.next_follow_up ? __(' · Follow-up {0}', [row.next_follow_up]) : '');
                    results.append(link);
                }
            } catch {
                if (request === requestNumber) {
                    selectedCompany = undefined;
                    status.textContent = __('The pipeline could not be loaded.');
                }
            }
        },
    });
    status.textContent = __('Select a Company.');
};
