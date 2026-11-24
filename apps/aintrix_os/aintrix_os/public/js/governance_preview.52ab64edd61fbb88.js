window.aintrix_show_governance_preview = async frm => {
    const selected = { doctype: frm.doctype, name: frm.doc.name };
    const { message } = await frappe.call({ method: 'aintrix_os.lab_governance.preview', type: 'GET',
        args: selected });
    if (window.cur_frm !== frm || frm.doc.name !== selected.name || frappe.session.user !== 'Administrator') return;
    const dialog = new frappe.ui.Dialog({ title: __('Governance Readiness'), fields: [{ fieldname: 'preview', fieldtype: 'HTML' }] });
    const region = document.createElement('section');
    region.className = 'aintrix-registry-actions';
    const notice = document.createElement('p');
    notice.setAttribute('role', 'status');
    notice.textContent = __('Execution is disabled in this synthetic lab. Review states do not authorize Company grants, approvals, posting or transfers.');
    region.append(notice);
    const rows = [
        [__('Record'), message.resource], [__('Requested actions remain disabled'), message.disabled_actions.join(', ')],
        [__('Business authority verified'), __('No')],
    ];
    if (frm.doctype === 'Aintrix Access Proposal') {
        rows.push([__('Review status'), message.review_status],
            [__('Exact Company permission records'), message.matching_company_permission_records],
            [__('Effective access evaluated'), __('No')]);
    } else {
        rows.push([__('Intake status'), message.status], [__('Requested currency'), message.requested_currency],
            [__('Source / destination currencies'), message.source_currency + ' / ' + message.destination_currency],
            [__('Currency matches both Companies'), message.currency_matches_both_companies ? __('Yes') : __('No')],
            [__('Currency conversion performed'), __('No')],
            [__('Evidence reference present'), message.evidence_reference_present ? __('Yes') : __('No')]);
    }
    const list = document.createElement('dl');
    for (const [label, value] of rows) {
        const term = document.createElement('dt'); term.textContent = label;
        const detail = document.createElement('dd'); detail.textContent = String(value ?? __('Unknown'));
        list.append(term, detail);
    }
    region.append(list); dialog.fields_dict.preview.$wrapper.append(region); dialog.show();
};
