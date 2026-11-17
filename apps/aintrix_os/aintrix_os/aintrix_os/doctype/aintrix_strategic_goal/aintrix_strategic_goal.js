frappe.ui.form.on('Aintrix Strategic Goal', {
    async refresh(frm) {
        if (frm.is_new() || frappe.session.user !== 'Administrator' ||
            frappe.boot.sitename !== 'aintrix-phase2-workflow.localhost') return;

        const type = 'Aintrix Goal Measurement';
        const goal = frm.doc.name;
        frm.add_custom_button(__('Record Measurement'), () => {
            frappe.new_doc(type, { goal, company: frm.doc.company });
        });
        frm.add_custom_button(__('Measurement History'), () => {
            frappe.set_route('List', type, { goal });
        });

        try {
            const rows = await frappe.db.get_list(type, {
                filters: { goal },
                fields: ['actual', 'unit', 'period_start', 'period_end', 'progress_percent', 'method_snapshot'],
                order_by: 'period_end desc, period_start desc, creation desc, name desc',
                limit: 1,
            });
            if (frm.doc.name !== goal || frm.is_dirty()) return;
            const latest = rows[0];
            if (!latest) {
                frm.dashboard.set_headline_alert(__('No periodic measurements recorded.'));
                return;
            }
            const unit = frappe.utils.escape_html(latest.unit);
            const progress = latest.method_snapshot ? __(' · Synthetic progress {0}%', [latest.progress_percent]) : '';
            const earlier = await frappe.db.get_list(type, {
                filters: [['goal', '=', goal], ['period_end', '<', latest.period_start], ['unit', '=', latest.unit]],
                fields: ['actual', 'period_end'],
                order_by: 'period_end desc, period_start desc, creation desc, name desc',
                limit: 1,
            });
            if (frm.doc.name !== goal || frm.is_dirty()) return;
            const previous = earlier[0];
            const comparison = previous
                ? __(' · Previous period ending {0}: {1} {2}', [previous.period_end, previous.actual, unit])
                : __(' · No comparable earlier period');
            frm.dashboard.set_headline_alert(__('Latest period {0} to {1} · {2} {3}', [
                latest.period_start, latest.period_end, latest.actual, unit,
            ]) + progress + comparison);
        } catch {
            if (frm.doc.name === goal) frm.dashboard.set_headline_alert(__('Measurement summary unavailable.'));
        }
    },
});
