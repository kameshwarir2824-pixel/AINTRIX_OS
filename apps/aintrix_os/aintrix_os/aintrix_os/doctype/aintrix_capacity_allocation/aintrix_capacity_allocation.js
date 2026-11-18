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
    refresh: update_person_capacity,
    employee: update_person_capacity,
    period_start: update_person_capacity,
    period_end: update_person_capacity,
    daily_capacity: update_person_capacity,
    daily_allocated: update_person_capacity,
});
