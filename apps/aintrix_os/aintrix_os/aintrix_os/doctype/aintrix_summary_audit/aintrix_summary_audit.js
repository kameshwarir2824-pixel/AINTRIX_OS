frappe.ui.form.on('Aintrix Summary Audit', {
    refresh(frm) {
        if (frm.is_new() || frappe.boot.sitename !== 'aintrix-phase2-workflow.localhost' ||
            frappe.session.user !== 'Administrator') return;
        frm.add_custom_button(__('Verify Source Snapshot'), async () => {
            const { message } = await frappe.call({
                method: 'aintrix_os.aintrix_os.page.aintrix_command.aintrix_command.verify_summary',
                type: 'GET', args: { name: frm.doc.name },
            });
            frappe.msgprint({
                title: __('Source Snapshot Verification'),
                message: message.matches_snapshot
                    ? __('Summary matches its recorded source snapshot. SHA-256 {0}', [message.snapshot_sha256])
                    : __('Summary and recorded source snapshot do not match.'),
                indicator: message.matches_snapshot ? 'green' : 'red',
            });
        });
    },
});
