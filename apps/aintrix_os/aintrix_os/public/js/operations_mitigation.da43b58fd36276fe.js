frappe.ui.form.on('Aintrix Operations Issue', {
    refresh(frm) {
        if (frappe.boot.sitename !== 'aintrix-phase2-workflow.localhost' || frappe.session.user !== 'Administrator'
            || frm.is_new() || frm.doc.kind !== 'Risk' || !frm.doc.task) return;
        for (const action of (frm.doc.status === 'Resolved' ? ['Reopen'] : ['Start', 'Complete'])) {
            frm.add_custom_button(__(action + ' Mitigation'), () => {
                if (frm.is_dirty()) return frappe.msgprint(__('Save or reload the risk before transitioning mitigation.'));
                frappe.prompt({ fieldname: 'reason', label: __('Evidence or reason'), fieldtype: 'Small Text',
                    reqd: action !== 'Start' }, async values => {
                    await frappe.call({ method: 'aintrix_os.mitigation.transition', type: 'POST',
                        args: { issue: frm.doc.name, action, expected_modified: frm.doc.modified, reason: values.reason || '' }, freeze: true });
                    await frm.reload_doc();
                    frappe.show_alert({ message: __('Mitigation state saved.'), indicator: 'green' });
                }, __(action + ' Mitigation'), __('Save Transition'));
            });
        }
    },
});
