frappe.ui.form.on('Opportunity', {
    refresh(frm) {
        if (frm.is_new() || frappe.boot.sitename !== 'aintrix-phase2-workflow.localhost' ||
            frappe.session.user !== 'Administrator') return;
        frm.add_custom_button(__('Schedule Synthetic Follow-up'), () => {
            frappe.prompt([{ fieldname: 'due_date', label: __('Follow-up Date'), fieldtype: 'Date', reqd: 1 }],
                async ({ due_date }) => {
                    const { message } = await frappe.call({
                        method: 'aintrix_os.aintrix_os.page.aintrix_crm.aintrix_crm.record_follow_up',
                        args: { opportunity: frm.doc.name, due_date },
                    });
                    frappe.set_route('Form', 'ToDo', message);
                }, __('Synthetic CRM Follow-up'), __('Save Follow-up'));
        });
    },
});
