frappe.ui.form.on('Aintrix Mock Signature', {
    refresh(frm) {
        if (frm.is_new()) return;
        frm.disable_save();
        if (frm.doc.status !== 'Pending') return;
        for (const [label, action] of [[__('Record Mock Completion'), 'complete'], [__('Cancel Mock Request'), 'cancel']]) {
            frm.add_custom_button(label, async () => {
                await frappe.call({
                    method: 'aintrix_os.aintrix_os.doctype.aintrix_mock_signature.aintrix_mock_signature.transition',
                    args: { name: frm.doc.name, action },
                });
                await frm.reload_doc();
            });
        }
    },
});
