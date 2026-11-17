frappe.listview_settings['Aintrix Compliance Obligation'] = {
    onload(list) {
        list.page.add_inner_button(__('Overdue Reviews'), async () => {
            await list.filter_area.clear();
            await list.filter_area.add([
                [list.doctype, 'status', '=', 'Pending'],
                [list.doctype, 'due_date', '<', frappe.datetime.get_today()],
            ]);
        });
    },
};
