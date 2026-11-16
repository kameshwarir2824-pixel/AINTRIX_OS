frappe.ui.form.on("Aintrix Entity Profile", {
    refresh(frm) {
        frm.set_df_property("company", "read_only", !frm.is_new());
        frm.set_df_property("entity_code", "read_only", !frm.is_new());
        frm.set_df_property(
            "inactive",
            "description",
            __("Applies only to this registry profile. The linked Company and its transactions stay active.")
        );

        const form = $(frm.layout.wrapper);
        form.find(".aintrix-registry-actions").remove();
        if (frappe.session.user !== "Administrator") return;

        const actions = $("<nav>", { class: "aintrix-registry-actions", "aria-label": __("Registry navigation") });
        if (!frm.is_new() && frm.doc.company) {
            $("<button>", { type: "button", text: __("Linked Company") })
                .on("click", () => frappe.set_route("Form", "Company", frm.doc.company))
                .appendTo(actions);
        }
        $("<button>", { type: "button", text: __("Company Hierarchy") })
            .on("click", () => frappe.set_route("Tree", "Company"))
            .appendTo(actions);
        form.prepend(actions);
    },
});
