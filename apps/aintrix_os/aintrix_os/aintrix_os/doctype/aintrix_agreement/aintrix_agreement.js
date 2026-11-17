frappe.ui.form.on('Aintrix Agreement', {
    async refresh(frm) {
        if (frm.is_new() || frappe.session.user !== 'Administrator' ||
            frappe.boot.sitename !== 'aintrix-phase2-workflow.localhost') return;

        const type = 'Aintrix Agreement Revision';
        const agreement = frm.doc.name;
        frm.add_custom_button(__('Revision History'), () => frappe.set_route('List', type, { agreement }));
        try {
            const rows = await frappe.db.get_list(type, {
                filters: { agreement }, fields: ['name', 'version_number'], order_by: 'version_number desc', limit: 1,
            });
            if (frm.doc.name !== agreement || frm.is_dirty()) return;
            const latest = rows[0];
            if (latest) {
                frm.add_custom_button(__('Current Revision {0}', [latest.version_number]),
                    () => frappe.set_route('Form', type, latest.name));
            }
            if (frm.doc.agreement_status === 'Draft') {
                frm.add_custom_button(__('Record Revision'), () => {
                    frappe.new_doc(type, { agreement, previous_revision: latest?.name });
                });
            }
        } catch {
            if (frm.doc.name === agreement) frm.dashboard.set_headline_alert(__('Revision history unavailable.'));
        }
    },
});
