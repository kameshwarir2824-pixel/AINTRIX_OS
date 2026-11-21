frappe.ui.form.on('Aintrix Agreement', {
    async refresh(frm) {
        if (frm.is_new() || frappe.session.user !== 'Administrator' ||
            frappe.boot.sitename !== 'aintrix-phase2-workflow.localhost') return;

        const type = 'Aintrix Agreement Revision';
        const agreement = frm.doc.name;
        frm.add_custom_button(__('Revision History'), () => frappe.set_route('List', type, { agreement }));
        frm.add_custom_button(__('Download History'), async () => {
            const res = await frappe.call({
                method: 'aintrix_os.aintrix_os.doctype.aintrix_agreement.aintrix_agreement.get_agreement_download_history',
                args: { agreement },
            });
            const records = res.message || [];
            const d = new frappe.ui.Dialog({
                title: __('Agreement Download History'),
                fields: [
                    {
                        fieldname: 'history_html',
                        fieldtype: 'HTML',
                    },
                ],
            });
            let html = '<div class="table-responsive"><table class="table table-bordered table-sm"><thead><tr><th>' +
                __('Revision') + '</th><th>' + __('User') + '</th><th>' + __('Timestamp') + '</th><th>' +
                __('File') + '</th><th>' + __('SHA-256') + '</th></tr></thead><tbody>';
            if (records.length === 0) {
                html += '<tr><td colspan="5" class="text-muted text-center">' + __('No downloads recorded.') + '</td></tr>';
            } else {
                for (const r of records) {
                    html += `<tr><td>Rev ${r.version_number || 1}</td><td>${frappe.utils.escape_html(r.user)}</td><td>${r.timestamp}</td><td>${frappe.utils.escape_html(r.file)}</td><td><small><code>${(r.integrity_sha256 || '').substring(0, 16)}...</code></small></td></tr>`;
                }
            }
            html += '</tbody></table></div>';
            d.fields_dict.history_html.$wrapper.html(html);
            d.show();
        });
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
