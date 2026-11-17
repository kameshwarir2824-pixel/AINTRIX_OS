frappe.listview_settings['Aintrix Agreement'] = {
    onload(list) {
        const renewalQueue = async operator => {
            await list.filter_area.clear();
            await list.filter_area.add([
                [list.doctype, 'agreement_status', '=', 'Draft'],
                [list.doctype, 'renewal_reviewed', '=', 0],
                [list.doctype, 'renewal_date', operator, frappe.datetime.get_today()],
            ]);
        };
        list.page.add_inner_button(__('Upcoming Renewal Reviews'), () => renewalQueue('>='));
        list.page.add_inner_button(__('Overdue Renewal Reviews'), () => renewalQueue('<'));
    },
};
