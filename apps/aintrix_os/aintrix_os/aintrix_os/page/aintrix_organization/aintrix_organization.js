frappe.pages['aintrix-organization'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __('Synthetic Organization'), single_column: true });
    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    status.textContent = __('Select a Company.');
    const results = document.createElement('section');
    results.className = 'aintrix-registry-actions';
    results.setAttribute('aria-label', __('Organization and project capacity'));
    page.main.append(status, results);
    const company = page.add_field({ label: __('Company'), fieldname: 'company', fieldtype: 'Link', options: 'Company' });
    const department = page.add_field({ label: __('Department'), fieldname: 'department', fieldtype: 'Link', options: 'Department' });
    department.get_query = () => ({ filters: { company: company.get_value() } });
    page.add_field({ label: __('From Date'), fieldname: 'from_date', fieldtype: 'Date' });
    page.add_field({ label: __('To Date'), fieldname: 'to_date', fieldtype: 'Date' });
    let sequence = 0;
    function link(label, type, name) {
        const button = document.createElement('button');
        button.className = 'btn btn-default';
        button.type = 'button';
        button.textContent = label;
        button.addEventListener('click', () => frappe.set_route('Form', type, name));
        results.append(button);
    }
    page.add_inner_button(__('Show Organization'), async () => {
        const filters = page.get_form_values();
        const request = ++sequence;
        results.replaceChildren();
        status.textContent = filters.company ? __('Loading organization…') : __('Select a Company.');
        if (!filters.company) return;
        try {
            const { message } = await frappe.call({
                method: 'aintrix_os.aintrix_os.page.aintrix_organization.aintrix_organization.get_directory',
                type: 'GET', args: filters,
            });
            if (request !== sequence) return;
            status.textContent = __('{0} Departments · {1} synthetic Employees · {2} recorded project capacity windows', [
                message.departments.length, message.employees.length, message.project_allocations.length,
            ]);
            for (const row of message.departments) link(row.department_name, 'Department', row.name);
            for (const row of message.employees) {
                link(__('{0} · {1} · {2}', [row.employee_name, row.status, row.department || __('No Department')]), 'Employee', row.name);
                if (row.reports_to) link(__('Manager of {0}', [row.employee_name]), 'Employee', row.reports_to);
            }
            for (const row of message.project_allocations) link(
                __('{0} · {1} · {2} to {3} · {4}/{5} hours', [
                    row.project, row.capacity_pool, row.period_start, row.period_end, row.allocated_hours, row.capacity_hours,
                ]), 'Aintrix Capacity Allocation', row.name);
            for (const person of message.person_capacity) {
                const text = document.createElement('p');
                text.textContent = person.summary
                    ? __('{0} · Recorded capacity {1} h · Allocated {2} h · Remaining {3} h', [
                        person.employee, person.summary.capacity_hours, person.summary.allocated_hours, person.summary.remaining_hours,
                    ]) : __('{0} · Capacity unknown for the selected dates', [person.employee]);
                results.append(text);
            }
            for (const [name, totals] of Object.entries(message.department_capacity)) {
                const text = document.createElement('p');
                text.textContent = __('{0} · Recorded person capacity {1} h · Allocated {2} h', [
                    name || __('No Department'), totals.capacity_hours, totals.allocated_hours,
                ]);
                results.append(text);
            }
        } catch {
            if (request === sequence) status.textContent = __('Organization could not be loaded.');
        }
    });
};
