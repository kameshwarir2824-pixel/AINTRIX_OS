frappe.pages['aintrix-procurement'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __('Draft Procurement Comparison'), single_column: true });

    const aurora = window.aintrixAurora || {};
    const el = aurora.el || ((t, text, c) => {
        const n = document.createElement(t);
        if (text) n.textContent = __(text);
        if (c) n.className = c;
        return n;
    });
    const icons = aurora.icons || {};

    // Executive Procurement Hero
    const hero = el('section', null, 'aurora-hero');
    const heroTag = el('div', null, 'aurora-hero-tagline');
    heroTag.innerHTML = (icons.procurement || '') + '<span>' + __('SUPPLIER QUOTATIONS & SOURCING') + '</span>';

    const heroTitle = el('h1', 'Procurement Comparison & Governance');
    const heroDesc = el('p', 'Inspect supplier quotation variances, missing RFQ responses, unquoted inventory items, and audit vendor qualification history.', 'aurora-hero-desc');

    const heroActions = el('div', null, 'aurora-hero-actions');
    const btnCmd = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnCmd.href = '/desk/aintrix-command';
    btnCmd.innerHTML = (icons.command || '') + '<span>' + __('Command Centre') + '</span>';

    const btnAcc = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnAcc.href = '/desk/aintrix-accounting';
    btnAcc.innerHTML = (icons.accounting || '') + '<span>' + __('Accounting Lab') + '</span>';

    const btnBudget = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnBudget.href = '/desk/aintrix-budget-inspection';
    btnBudget.innerHTML = (icons.budget || '') + '<span>' + __('Budget & Runway') + '</span>';

    heroActions.append(btnCmd, btnAcc, btnBudget);
    hero.append(heroTag, heroTitle, heroDesc, heroActions);
    page.main.append(hero);

    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    status.className = 'aurora-status-pill';
    status.textContent = __('Select a Company and a draft Purchase request.');

    const secHeader = el('div', null, 'aurora-section-header');
    secHeader.append(
        el('h3', 'Supplier Quotations & Comparative Analysis', 'aurora-section-title'),
        el('p', 'Material request line comparisons, currency conversions, and vendor audit trails.', 'aurora-section-subtitle')
    );
    page.main.append(secHeader);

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
    for (const file_type of ['CSV', 'XLSX']) page.add_inner_button(__('Review History {0}', [file_type]), () => {
        const filters = page.get_form_values();
        if (!filters.company || !filters.request_name) return frappe.msgprint(__('Select a Company and a draft Purchase request.'));
        window.open('/api/method/aintrix_os.aintrix_os.page.aintrix_procurement.aintrix_procurement.export_review_history?'
            + new URLSearchParams({ ...filters, file_type }), '_blank', 'noopener');
    }, __('Reports'));
    for (const file_type of ['CSV', 'XLSX']) page.add_inner_button(__('Export {0}', [file_type]), () => {
        const filters = page.get_form_values();
        if (!filters.company || !filters.request_name) return frappe.msgprint(__('Select a Company and a draft Purchase request.'));
        window.open('/api/method/aintrix_os.aintrix_os.page.aintrix_procurement.aintrix_procurement.export_comparison?'
            + new URLSearchParams({ ...filters, file_type }), '_blank', 'noopener');
    }, __('Export'));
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
            for (const review of message.vendor_reviews) {
                const article = document.createElement('article');
                const link = document.createElement('a');
                link.href = '/desk/aintrix-vendor-review/' + encodeURIComponent(review.name);
                link.textContent = __('{0} · {1} · {2} · Owner: {3}',
                    [review.name, review.supplier, review.review_status, review.review_owner]);
                article.append(link);
                const history = document.createElement('p');
                history.textContent = review.audit_events.length
                    ? __('Recorded review events: {0}', [review.audit_events.length])
                    : __('No recorded review transitions; initial state is not reconstructed.');
                article.append(history);
                for (const event of review.audit_events) {
                    const detail = document.createElement('p');
                    const labels = { review_status: __('Review status'), review_owner: __('Review owner'),
                        purchase_request: __('Draft purchase request'), notes: __('Review notes') };
                    detail.textContent = [event.recorded_at, event.actor,
                        ...event.changes.map(([field, previous, current]) => `${labels[field]}: ${previous ?? ''} → ${current ?? ''}`)].join(' · ');
                    article.append(detail);
                }
                section.append(article);
            }
        } catch {
            if (current === sequence) status.textContent = __('Quote comparison could not be loaded.');
        }
    });
    window.aintrixAurora.prepare(page, 'Compare supplier responses and draft quotations. Financial execution remains gated.', 'Select a company and the relevant request to compare recorded supplier responses.', { invalidate: field => { ++sequence; if(field === 'company') request.set_value(''); } });
};
