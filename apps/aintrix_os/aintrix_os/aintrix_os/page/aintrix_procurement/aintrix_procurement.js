frappe.pages['aintrix-procurement'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __('Draft Procurement Comparison'), single_column: true });
    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    status.textContent = __('Select a Company and a draft Purchase request.');
    const section = document.createElement('section');
    section.className = 'aintrix-registry-actions';
    section.setAttribute('aria-label', __('Draft quote lines'));
    page.main.append(status, section);
    const company = page.add_field({ label: __('Company'), fieldname: 'company', fieldtype: 'Link', options: 'Company' });
    const request = page.add_field({
        label: __('Purchase Request'), fieldname: 'request_name', fieldtype: 'Link', options: 'Material Request',
    });
    request.get_query = () => ({
        filters: { company: company.get_value(), material_request_type: 'Purchase', docstatus: 0 },
    });
    let sequence = 0;
    for (const file_type of ['CSV', 'XLSX']) page.add_inner_button(__('Export {0}', [file_type]), () => {
        const filters = page.get_form_values();
        if (!filters.company || !filters.request_name) return frappe.msgprint(__('Select a Company and a draft Purchase request.'));
        window.open('/api/method/aintrix_os.aintrix_os.page.aintrix_procurement.aintrix_procurement.export_comparison?'
            + new URLSearchParams({ ...filters, file_type }), '_blank', 'noopener');
    });
    page.add_inner_button(__('Compare Quotes'), async () => {
        const filters = page.get_form_values();
        const current = ++sequence;
        section.replaceChildren();
        if (!filters.company || !filters.request_name) {
            status.textContent = __('Select a Company and a draft Purchase request.');
            return;
        }
        status.textContent = __('Loading draft quotes…');
        try {
            const { message } = await frappe.call({
                method: 'aintrix_os.aintrix_os.page.aintrix_procurement.aintrix_procurement.compare_request',
                type: 'GET', args: filters,
            });
            if (current !== sequence) return;
            status.textContent = message.rows.length ? __('Draft lines for {0}', [message.request])
                : __('No draft quote lines linked to this request.');
            status.textContent += __(' · Missing responses from linked vendor reviews: {0} · Items without a response: {1}',
                [message.missing_responses.join(', ') || __('None'), message.unquoted_items.join(', ') || __('None')]);
            for (const row of message.rows) {
                const link = document.createElement('button');
                link.className = 'btn btn-default';
                link.type = 'button';
                link.textContent = __('{0} · {1} · {2} {3} · {4} {5} · {6}', [
                    row.supplier, row.item_code, row.qty, row.uom,
                    row.currency, row.net_amount, row.comparable ? __('Comparable scope') : __('Review scope or currency'),
                ]);
                link.addEventListener('click', () => frappe.set_route('Form', 'Supplier Quotation', row.parent));
                section.append(link);
            }
        } catch {
            if (current === sequence) status.textContent = __('Quote comparison could not be loaded.');
        }
    });
};
