frappe.ui.form.on("Company", {
    refresh(frm) {
        if (frm.is_new() || frappe.session.user !== "Administrator") return;
        frm.add_custom_button(__("Entity Profile"), () => {
            frappe.route_options = { company: frm.doc.name };
            frappe.set_route("List", "Aintrix Entity Profile");
        });
    },
});
