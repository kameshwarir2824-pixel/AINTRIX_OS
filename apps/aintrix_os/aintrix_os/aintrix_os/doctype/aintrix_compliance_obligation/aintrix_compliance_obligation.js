frappe.ui.form.on('Aintrix Compliance Obligation', {
    refresh(frm) {
        if (frm.is_new() || frappe.boot.sitename !== 'aintrix-phase2-workflow.localhost' ||
            frappe.session.user !== 'Administrator') return;
        frm.add_custom_button(__('Reminder History'), () => {
            frappe.set_route('List', 'Aintrix Compliance Reminder', { obligation: frm.doc.name });
        });
        frm.add_custom_button(__('Related Meetings'), () => {
            frappe.set_route('List', 'Aintrix Meeting Record', { compliance_obligation: frm.doc.name });
        });
    },
});
