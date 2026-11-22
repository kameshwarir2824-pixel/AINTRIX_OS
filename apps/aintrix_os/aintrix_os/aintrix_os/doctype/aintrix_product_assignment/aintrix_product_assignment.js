frappe.ui.form.on("Aintrix Product Assignment", {
    refresh(frm) {
        frm.set_df_property("company", "read_only", !frm.is_new());
    },
});
