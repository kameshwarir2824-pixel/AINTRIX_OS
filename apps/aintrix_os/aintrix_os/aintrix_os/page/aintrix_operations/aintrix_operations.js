frappe.pages['aintrix-operations'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __('Synthetic Operations'), single_column: true });
    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    const section = document.createElement('section');
    section.className = 'aintrix-registry-actions';
    section.setAttribute('aria-label', __('Tasks, risks and blockers'));
    page.main.append(status, section);
    page.add_field({ label: __('Company'), fieldname: 'company', fieldtype: 'Link', options: 'Company' });
    page.add_field({ label: __('Assignee or Issue Owner'), fieldname: 'assignee', fieldtype: 'Link', options: 'User' });
    const link = (label, view, type, options) => {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'btn btn-default';
        button.textContent = label;
        button.addEventListener('click', () => frappe.set_route(view, type, options));
        section.append(button);
    };
    let sequence = 0;
    for (const file_type of ['CSV', 'XLSX']) page.add_inner_button(__('Export {0}', [file_type]), () => {
        const filters = Object.fromEntries(Object.entries(page.get_form_values()).filter(([, value]) => value));
        if (!filters.company) return frappe.msgprint(__('Select a Company.'));
        window.open('/api/method/aintrix_os.aintrix_os.page.aintrix_operations.aintrix_operations.export_operations?'
            + new URLSearchParams({ ...filters, file_type }), '_blank', 'noopener');
    }, __('Export'));
    status.textContent = __('Select a Company.');
    page.add_inner_button(__('Show Operations'), async () => {
        const { company, assignee } = page.get_form_values();
        const request = ++sequence;
        section.replaceChildren();
        status.textContent = company ? __('Loading operations…') : __('Select a Company.');
        if (!company) return;
        try {
            const { message } = await frappe.call({
                method: 'aintrix_os.aintrix_os.page.aintrix_operations.aintrix_operations.get_operations',
                type: 'GET', args: { company, assignee },
            });
            if (request !== sequence) return;
            const { tasks, issues, risk_matrix, projects } = message;
            status.textContent = __('{0} Tasks · {1} overdue · {2} risks and blockers', [
                tasks.length, tasks.filter(task => task.overdue).length, issues.length,
            ]);
            for (const task of tasks) {
                const label = __('{0} · {1} · {2}', [task.subject, task.status, task.assignees.join(', ') || __('Unassigned')]);
                link(label, 'Form', 'Task', task.name);
            }
            for (const project of projects) {
                link(__('{0} · {1}/{2} Tasks completed · {3} overdue', [
                    project.name, project.completed, project.tasks, project.overdue,
                ]) + (project.completion_percent === null ? __(' · No eligible Tasks')
                    : __(' · {0}% completed excluding cancelled Tasks', [project.completion_percent])),
                'Form', 'Project', project.name);
            }
            for (const issue of issues) {
                link(__('{0} · {1} · {2}', [issue.kind, issue.title, issue.status]),
                    'Form', 'Aintrix Operations Issue', issue.name);
                if (issue.task && issue.mitigation_status) link(
                    __('Linked Task · {0} · {1}', [issue.mitigation_status, issue.mitigation_due_date || __('No due date')]),
                    'Form', 'Task', issue.task);
                if (issue.mitigation_overdue || issue.completion_mismatch) {
                    const warning = document.createElement('p');
                    warning.textContent = issue.completion_mismatch ? __('Resolved issue has an incomplete linked Task; review required.') : __('Mitigation Task overdue.');
                    section.append(warning);
                }
            }
            for (const row of risk_matrix) {
                const text = document.createElement('p');
                text.textContent = __('Open risks · likelihood {0} · impact {1} · {2}', [row.likelihood, row.impact, row.count]);
                section.append(text);
            }
        } catch {
            if (request === sequence) status.textContent = __('Operations could not be loaded.');
        }
    });
    window.aintrixAurora.prepare(page, 'Keep projects, tasks, risks and mitigations in view.', 'Select a company, then choose Show Operations to review actionable work.', { invalidate: () => { ++sequence; } });
};
