frappe.ui.form.on('Aintrix Access Proposal', {
    refresh(frm) {
        if (!frm.is_new() && frappe.session.user === 'Administrator' && frappe.boot.sitename === 'aintrix-phase2-workflow.localhost') {
            frm.add_custom_button(__('Governance Readiness'), async () => {
                await frappe.require('/assets/aintrix_os/js/governance_preview.js');
                await window.aintrix_show_governance_preview(frm);
            });
        }
    },
});
