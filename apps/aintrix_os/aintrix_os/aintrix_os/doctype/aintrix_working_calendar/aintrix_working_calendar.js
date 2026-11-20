frappe.ui.form.on('Aintrix Working Calendar', {
    refresh(frm) {
        frm.set_intro(frm.is_new() ? '' : __('Saved calendar versions are immutable. Use Create Calendar Version for changes.'));
        if (frm.is_new() || frappe.session.user !== 'Administrator' || frappe.boot.sitename !== 'aintrix-phase2-workflow.localhost') return;
        frm.add_custom_button(__('Create Calendar Version'), () => {
            const fields = ['calendar_identifier', 'company', 'employee', 'department', 'effective_from', 'effective_to'];
            frappe.new_doc('Aintrix Working Calendar', {
                ...Object.fromEntries(fields.map(field => [field, frm.doc[field]])), supersedes: frm.doc.name,
                days: frm.doc.days.map(row => ({ day: row.day, capacity_hours: row.capacity_hours, is_exception: row.is_exception, note: row.note })),
            });
        });
        const name = frm.doc.name;
        frappe.db.get_value('Aintrix Working Calendar', { supersedes: name }, 'name').then(({ message }) => {
            if (frm.doc.name !== name || !message?.name) return;
            frm.remove_custom_button(__('Create Calendar Version'));
            frm.add_custom_button(__('View Replacement'), () => frappe.set_route('Form', 'Aintrix Working Calendar', message.name));
        });
        frm.add_custom_button(__('Inspect Availability'), () => {
            frappe.prompt([
                { fieldname: 'from_date', label: __('From Date'), fieldtype: 'Date', reqd: 1, default: frm.doc.effective_from },
                { fieldname: 'to_date', label: __('To Date'), fieldtype: 'Date', reqd: 1, default: frm.doc.effective_to },
            ], async dates => {
                const args = { company: frm.doc.company, calendar: frm.doc.name, ...dates };
                const { message } = await frappe.call({ method: 'aintrix_os.calendar_capacity.get_availability', type: 'GET', args });
                const dialog = new frappe.ui.Dialog({ title: __('Recorded Calendar Availability'), fields: [{ fieldname: 'report', fieldtype: 'HTML' }] });
                const section = document.createElement('section');
                section.className = 'aintrix-registry-actions';
                section.style.overflowX = 'auto';
                section.tabIndex = 0;
                section.setAttribute('role', 'region');
                section.setAttribute('aria-label', __('Recorded capacity by calendar date'));
                const summary = document.createElement('p');
                summary.setAttribute('role', 'status');
                summary.textContent = __('Selected {0} calendar version {1}: {2} known days, {3} unknown days, {4} conflict days. Calendar inheritance and workweek defaults are not applied.',
                    [message.scope, message.version, message.known_days, message.unknown_days, message.conflict_days]);
                if (message.replacement) summary.textContent += __(' Historical version; replacement {0}.', [message.replacement]);
                section.append(summary);
                for (const file_type of ['CSV', 'XLSX']) {
                    const link = document.createElement('a');
                    link.className = 'btn btn-default';
                    link.textContent = __('Export {0}', [file_type]);
                    link.href = '/api/method/aintrix_os.calendar_capacity.export_availability?' + new URLSearchParams({ ...args, file_type });
                    section.append(link);
                }
                const table = document.createElement('table');
                table.className = 'table';
                const caption = document.createElement('caption');
                caption.textContent = __('Inclusive calendar dates; capacity and allocation in hours. Unknown capacity differs from recorded zero.');
                const head = document.createElement('thead');
                const headers = document.createElement('tr');
                for (const label of ['Date', 'Recorded capacity', 'Allocated hours', 'Remaining hours', 'Conflict']) {
                    const th = document.createElement('th'); th.scope = 'col'; th.textContent = __(label); headers.append(th);
                }
                head.append(headers);
                const body = document.createElement('tbody');
                for (const row of message.days) {
                    const tr = document.createElement('tr');
                    for (const value of [row.date, row.capacity_hours ?? __('Unknown'), row.allocated_hours, row.remaining_hours ?? __('Unknown'), row.conflict === null ? __('Unknown') : row.conflict ? __('Yes') : __('No')]) {
                        const td = document.createElement('td'); td.textContent = String(value); tr.append(td);
                    }
                    body.append(tr);
                }
                table.append(caption, head, body); section.append(table);
                dialog.fields_dict.report.$wrapper.append(section);
                dialog.show();
            }, __('Inspect Availability'), __('Show Capacity'));
        });
    },
});
