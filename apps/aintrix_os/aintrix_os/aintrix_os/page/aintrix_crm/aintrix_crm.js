frappe.pages['aintrix-crm'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __('Synthetic CRM Pipeline'), single_column: true });
    const results = document.createElement('section');
    results.className = 'aintrix-registry-actions';
    results.setAttribute('aria-label', __('Opportunities'));
    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    page.main.append(status, results);
    page.add_inner_button(__('Leads'), () => frappe.set_route('List', 'Lead'));
    let requestNumber = 0;
    let selectedCompany;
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
                    type: 'GET', args: { company },
                });
                if (request !== requestNumber) return;
                const { count, rows } = response.message;
                status.textContent = count ? __('Showing {0} of {1} active opportunities', [rows.length, count])
                    : __('No active opportunities for this Company.');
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
