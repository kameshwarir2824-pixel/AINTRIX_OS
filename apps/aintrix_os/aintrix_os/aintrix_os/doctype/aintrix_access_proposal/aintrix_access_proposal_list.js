frappe.listview_settings['Aintrix Access Proposal'] = {
    onload(list) {
        list.page.add_inner_button(__('Pending Review'), () => {
            list.filter_area.clear();
            list.filter_area.add([
                [list.doctype, 'review_status', '=', 'Pending'],
                [list.doctype, 'withdrawn', '=', 0],
                [list.doctype, 'valid_until', '>=', frappe.datetime.get_today()],
            ]);
        });
        list.page.add_inner_button(__('Expired'), () => {
            list.filter_area.clear();
            list.filter_area.add([
                [list.doctype, 'withdrawn', '=', 0],
                [list.doctype, 'valid_until', '<', frappe.datetime.get_today()],
            ]);
        });
        list.page.add_inner_button(__('Withdrawn'), () => {
            list.filter_area.clear();
            list.filter_area.add([[list.doctype, 'withdrawn', '=', 1]]);
        });
    },
};
