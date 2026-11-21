frappe.ui.form.on('Aintrix Continuity Record', {
    refresh(frm) {
        frm.set_intro(frm.is_new() ? '' : __('Saved continuity evidence is immutable. Use Record Plan Revision to update it.'));
        if (frm.is_new() || frappe.session.user !== 'Administrator' || frappe.boot.sitename !== 'aintrix-phase2-workflow.localhost') return;
        const name = frm.doc.name;
        frm.add_custom_button(__('Record Plan Revision'), () => {
            const fields = ['company', 'title', 'project', 'recovery_owner', 'dependencies', 'review_date', 'exercise_date', 'exercise_outcome'];
            frappe.new_doc(frm.doctype, { ...Object.fromEntries(fields.map(field => [field, frm.doc[field]])), supersedes: name });
        });
        frappe.db.get_value(frm.doctype, { supersedes: name }, 'name').then(({ message }) => {
            if (frm.doc.name !== name || !message?.name) return;
            frm.remove_custom_button(__('Record Plan Revision'));
            frm.add_custom_button(__('View Replacement'), () => frappe.set_route('Form', frm.doctype, message.name));
        });
        frm.add_custom_button(__('Plan History'), async () => {
            const { message } = await frappe.call({ method: 'aintrix_os.continuity.get_history', type: 'GET', args: { name } });
            if (window.cur_frm !== frm || frm.doc.name !== name) return;
            const dialog = new frappe.ui.Dialog({ title: __('Continuity Plan History'), fields: [{ fieldname: 'history', fieldtype: 'HTML' }] });
            const section = document.createElement('section');
            section.className = 'aintrix-registry-actions';
            section.setAttribute('aria-label', __('Recorded continuity revisions'));
            const notice = document.createElement('p');
            notice.setAttribute('role', 'status');
            notice.textContent = __('Current record: {0}. Business readiness is not evaluated. Review due: {1}. Exercise evidence recorded: {2}.',
                [message.current, message.review_due ? __('Yes') : __('No'), message.exercise_evidence_recorded ? __('Yes') : __('No')]);
            section.append(notice);
            for (const file_type of ['CSV', 'XLSX']) {
                const link = document.createElement('a');
                link.className = 'btn btn-default'; link.textContent = __('Export {0}', [file_type]);
                link.href = '/api/method/aintrix_os.continuity.export_history?' + new URLSearchParams({ name, file_type });
                section.append(link);
            }
            for (const row of message.rows) {
                const link = document.createElement('a');
                link.href = '/desk/aintrix-continuity-record/' + encodeURIComponent(row.name);
                link.textContent = row.name;
                const detail = document.createElement('p');
                detail.textContent = [row.version_number || __('Legacy version unknown'), row.recorded_at || __('Historical recording time unknown'),
                    row.recovery_owner, row.revision_reason, row.dependencies, row.exercise_date, row.exercise_outcome].filter(Boolean).join(' · ');
                section.append(link, detail);
            }
            dialog.fields_dict.history.$wrapper.append(section); dialog.show();
        });
    },
});
