frappe.ui.form.on("Aintrix Business Unit", {
    refresh(frm) {
        frm.set_df_property("company", "read_only", !frm.is_new());
        frm.set_df_property("unit_code", "read_only", !frm.is_new());
    },
});
