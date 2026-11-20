function update_person_capacity(frm) {
    const person = Boolean(frm.doc.employee);
    for (const field of ['capacity_pool', 'capacity_hours', 'allocated_hours']) {
        frm.toggle_enable(field, !person);
    }
    if (!person || !frm.is_new()) return;
    const days = frm.doc.period_start && frm.doc.period_end
        ? frappe.datetime.get_diff(frm.doc.period_end, frm.doc.period_start) + 1 : 0;
    frm.set_value({
        capacity_pool: 'Employee ' + frm.doc.employee,
        capacity_hours: days > 0 ? Number(frm.doc.daily_capacity || 0) * days : 0,
        allocated_hours: days > 0 ? Number(frm.doc.daily_allocated || 0) * days : 0,
    });
}

frappe.ui.form.on('Aintrix Capacity Allocation', {
    refresh(frm) {
        update_person_capacity(frm);
        if (!frm.is_new() && frm.doc.employee && frappe.session.user === 'Administrator'
            && frappe.boot.sitename === 'aintrix-phase2-workflow.localhost') {
            frm.add_custom_button(__('Record Correction'), () => {
                const fields = ['company', 'project', 'employee', 'period_start', 'period_end', 'daily_capacity', 'daily_allocated'];
                const values = Object.fromEntries(fields.map(field => [field, frm.doc[field]]));
                frappe.new_doc('Aintrix Capacity Allocation', { ...values, supersedes: frm.doc.name });
            });
            const name = frm.doc.name;
            frappe.db.get_value('Aintrix Capacity Allocation', { supersedes: name }, 'name').then(({ message }) => {
                if (frm.doc.name !== name || !message?.name) return;
                frm.remove_custom_button(__('Record Correction'));
                frm.add_custom_button(__('View Replacement'), () => frappe.set_route('Form', 'Aintrix Capacity Allocation', message.name));
            });
        }
        if (frm.doc.supersedes) {
            for (const field of ['company', 'project', 'employee', 'period_start', 'period_end', 'supersedes']) frm.toggle_enable(field, false);
        }
    },
    employee: update_person_capacity,
    period_start: update_person_capacity,
    period_end: update_person_capacity,
    daily_capacity: update_person_capacity,
    daily_allocated: update_person_capacity,
});
