frappe.ui.form.on("Aintrix Brand Assignment", {
    refresh(frm) {
        frm.set_df_property("company", "read_only", !frm.is_new());
    },
});
