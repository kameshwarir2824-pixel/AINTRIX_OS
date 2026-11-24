frappe.pages['aintrix-organization'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __('Synthetic Organization'), single_column: true });

    const aurora = window.aintrixAurora || {};
    const el = aurora.el || ((t, text, c) => {
        const n = document.createElement(t);
        if (text) n.textContent = __(text);
        if (c) n.className = c;
        return n;
    });
    const icons = aurora.icons || {};

    // Executive Organization Hero
    const hero = el('section', null, 'aurora-hero');
    const heroTag = el('div', null, 'aurora-hero-tagline');
    heroTag.innerHTML = (icons.organization || '') + '<span>' + __('CORPORATE STRUCTURE & CAPACITY') + '</span>';

    const heroTitle = el('h1', 'Entity & Organization Hub');
    const heroDesc = el('p', 'Inspect corporate hierarchy, statutory entity taxonomy, departments, headcount capacity, and project resource allocation.', 'aurora-hero-desc');

    const heroActions = el('div', null, 'aurora-hero-actions');

    const btnNewCompany = el('button', null, 'aurora-btn aurora-btn-primary');
    btnNewCompany.type = 'button';
    btnNewCompany.innerHTML = (icons.plus || '+') + '<span>' + __('New Company') + '</span>';
    btnNewCompany.onclick = () => frappe.new_doc('Company');

    const btnNewProfile = el('button', null, 'aurora-btn aurora-btn-secondary');
    btnNewProfile.type = 'button';
    btnNewProfile.innerHTML = (icons.plus || '+') + '<span>' + __('New Entity Profile') + '</span>';
    btnNewProfile.onclick = () => frappe.new_doc('Aintrix Entity Profile');

    const btnTree = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnTree.href = '/desk/company/view/tree';
    btnTree.innerHTML = (icons.organization || '') + '<span>' + __('Company Tree') + '</span>';

    const btnCmd = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnCmd.href = '/desk/aintrix-command';
    btnCmd.innerHTML = (icons.command || '') + '<span>' + __('Command Centre') + '</span>';

    const btnAccess = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnAccess.href = '/desk/aintrix-access-review';
    btnAccess.innerHTML = (icons.access || '') + '<span>' + __('Access Review') + '</span>';

    const btnOps = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnOps.href = '/desk/aintrix-operations';
    btnOps.innerHTML = (icons.operations || '') + '<span>' + __('Operations') + '</span>';

    heroActions.append(btnNewCompany, btnNewProfile, btnTree, btnCmd, btnAccess, btnOps);
    hero.append(heroTag, heroTitle, heroDesc, heroActions);
    page.main.append(hero);

    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    status.className = 'aurora-status-pill';
    status.textContent = __('Select a Company.');

    const secHeader = el('div', null, 'aurora-section-header');
    secHeader.append(
        el('h3', 'Directory & Resource Allocation', 'aurora-section-title'),
        el('p', 'Headcount, project capacity pools, and utilization window evidence.', 'aurora-section-subtitle')
    );
    page.main.append(secHeader);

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
                    ? __('{0} · Recorded capacity {1} h · Allocated {2} h · Remaining {3} h · Known days {4} · Unknown days {5}', [
                        person.employee, person.summary.capacity_hours, person.summary.allocated_hours, person.summary.remaining_hours,
                        person.summary.known_days, person.summary.unknown_days,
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
            if (message.company_capacity) {
                const totals = message.company_capacity;
                const summary = document.createElement('p');
                summary.textContent = __('Selected Company/Department scope · Recorded capacity {0} h · Allocated {1} h · Remaining {2} h · Known person-days {3} · Unknown person-days {4}', [
                    totals.capacity_hours, totals.allocated_hours, totals.remaining_hours, totals.known_person_days, totals.unknown_person_days,
                ]);
                results.append(summary);
                const basis = document.createElement('p');
                basis.textContent = message.capacity_basis;
                results.append(basis);
                for (const project of message.project_capacity) {
                    link(__('Project {0} · Allocated person hours {1} · Unprorated pooled windows {2}', [
                        project.project, project.allocated_person_hours, project.pooled_window_count,
                    ]), 'Project', project.project);
                    for (const name of project.source_names) link(__('Allocation evidence {0}', [name]), 'Aintrix Capacity Allocation', name);
                }
                for (const file_type of ['CSV', 'XLSX']) {
                    const button = document.createElement('button');
                    button.type = 'button';
                    button.className = 'btn btn-default';
                    button.textContent = __('Export recorded capacity {0}', [file_type]);
                    button.addEventListener('click', () => {
                        const params = new URLSearchParams({ ...filters, file_type });
                        window.open('/api/method/aintrix_os.aintrix_os.page.aintrix_organization.aintrix_organization.export_capacity?' + params, '_blank', 'noopener');
                    });
                    results.append(button);
                }
            }
        } catch {
            if (request === sequence) status.textContent = __('Organization could not be loaded.');
        }
    });
    window.aintrixAurora.prepare(page, 'Review companies, departments, people and recorded resource capacity.', 'Select a company and reporting dates, then choose Show Organization.', { invalidate: field => { ++sequence; if(field === 'company') department.set_value(''); } });
};
