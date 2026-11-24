frappe.pages['aintrix-accounting'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __('Accounting Inspection'), single_column: true });

    const aurora = window.aintrixAurora || {};
    const el = aurora.el || ((t, text, c) => {
        const n = document.createElement(t);
        if (text) n.textContent = __(text);
        if (c) n.className = c;
        return n;
    });
    const icons = aurora.icons || {};

    // Executive Accounting Hero
    const hero = el('section', null, 'aurora-hero');
    const heroTag = el('div', null, 'aurora-hero-tagline');
    heroTag.innerHTML = (icons.accounting || '') + '<span>' + __('STATUTORY TREASURY & GENERAL LEDGER') + '</span>';

    const heroTitle = el('h1', 'Financial Accounting Lab');
    const heroDesc = el('p', 'Inspect 13 core statutory balances, native General Ledger entries, reconciliation evidence, and validate private financial source files.', 'aurora-hero-desc');

    const heroActions = el('div', null, 'aurora-hero-actions');
    const btnCmd = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnCmd.href = '/desk/aintrix-command';
    btnCmd.innerHTML = (icons.command || '') + '<span>' + __('Command Centre') + '</span>';

    const btnBudget = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnBudget.href = '/desk/aintrix-budget-inspection';
    btnBudget.innerHTML = (icons.budget || '') + '<span>' + __('Budget & Runway') + '</span>';

    const btnFunding = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnFunding.href = '/desk/aintrix-funding-request';
    btnFunding.innerHTML = (icons.funding || '') + '<span>' + __('Funding Governance') + '</span>';

    heroActions.append(btnCmd, btnBudget, btnFunding);
    hero.append(heroTag, heroTitle, heroDesc, heroActions);
    page.main.append(hero);

    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    status.className = 'aurora-status-pill';
    status.textContent = __('Select a Company.');

    const checksHeader = el('div', null, 'aurora-section-header');
    checksHeader.append(
        el('h3', 'Statutory Accounting Health Checks', 'aurora-section-title'),
        el('p', '13 core statutory balances, chart of accounts, and cost center configuration.', 'aurora-section-subtitle')
    );
    page.main.append(checksHeader);

    const checks = document.createElement('section');
    checks.className = 'aintrix-registry-actions';
    checks.setAttribute('aria-label', __('Company accounting checks'));
    page.main.append(status, checks);

    page.add_field({ label: __('From Date'), fieldname: 'from_date', fieldtype: 'Date' });
    page.add_field({ label: __('To Date'), fieldname: 'to_date', fieldtype: 'Date' });
    page.add_field({ label: __('Account'), fieldname: 'account', fieldtype: 'Link', options: 'Account' });
    page.add_field({ label: __('Cost Center'), fieldname: 'cost_center', fieldtype: 'Link', options: 'Cost Center' });

    const ledgerHeader = el('div', null, 'aurora-section-header');
    ledgerHeader.append(
        el('h3', 'Native General Ledger & Reconciliation Diagnostics', 'aurora-section-title'),
        el('p', 'Double-entry ledger inspects, debit/credit balance checks, and source validation evidence.', 'aurora-section-subtitle')
    );
    page.main.append(ledgerHeader);

    const ledger = document.createElement('section');
    ledger.className = 'aintrix-registry-actions';
    ledger.setAttribute('aria-label', __('Native GL inspection'));
    const ledgerStatus = document.createElement('p');
    ledgerStatus.setAttribute('role', 'status');
    ledgerStatus.className = 'aurora-status-pill';
    page.main.append(ledgerStatus, ledger);
    let ledgerSequence = 0;
    page.add_inner_button(__('Validate Financial Source'), () => {
        const opener = document.activeElement;
        const company = page.fields_dict.company.get_value();
        const from_date = page.fields_dict.from_date.get_value();
        const to_date = page.fields_dict.to_date.get_value();
        if (!company || !from_date || !to_date) return frappe.msgprint(__('Select a Company and reporting dates.'));
        const dialog = new frappe.ui.Dialog({
            title: __('Synthetic Financial Source Validation'),
            fields: [
                { fieldtype: 'HTML', fieldname: 'notice', options: '<p>' + __('Validate a private CSV or XLSX attached to the selected Company. Posting and approval remain disabled. Use the synthetic template headers in order.') + '</p>' },
                { fieldtype: 'Link', fieldname: 'source_file', label: __('Private source File'), options: 'File', reqd: 1,
                    get_query: () => ({ filters: { attached_to_doctype: 'Company', attached_to_name: company, is_private: 1, is_folder: 0 } }) },
                { fieldtype: 'HTML', fieldname: 'result' },
            ],
            primary_action_label: __('Validate Only'),
            async primary_action(values) {
                const target = dialog.fields_dict.result.$wrapper[0];
                const resultStatus = document.createElement('p');
                resultStatus.setAttribute('role', 'status');
                resultStatus.textContent = __('Validating source…');
                target.replaceChildren(resultStatus);
                dialog.disable_primary_action();
                try {
                    const args = { company, from_date, to_date, source_file: values.source_file };
                    const { message } = await frappe.call({ method: 'aintrix_os.financial_import.preview', type: 'POST', args });
                    resultStatus.textContent = message.parser_completed === false
                        ? __('REJECTED_SOURCE: the file could not be parsed. Row counts are unknown. Not approved or posted.')
                        : __('{0}: {1} valid rows; {2} invalid rows. Not approved or posted.', [message.status, message.valid_row_count, message.invalid_row_count]);
                    const checksum = document.createElement('p');
                    checksum.textContent = __('Source SHA256: {0}', [message.source_sha256]);
                    checksum.style.overflowWrap = 'anywhere';
                    target.append(checksum);
                    const limitation = document.createElement('p');
                    limitation.textContent = message.limitations;
                    target.append(limitation);
                    const stage = document.createElement('button');
                    stage.type = 'button'; stage.className = 'btn btn-default';
                    stage.textContent = __('Retain Validation Evidence');
                    const staged = document.createElement('p'); staged.setAttribute('role', 'status');
                    stage.addEventListener('click', async () => {
                        stage.disabled = true;
                        try {
                            const { message: saved } = await frappe.call({ method: 'aintrix_os.financial_import.stage', type: 'POST', args });
                            staged.replaceChildren();
                            const link = document.createElement('a');
                            link.href = '/desk/aintrix-financial-import/' + encodeURIComponent(saved.name);
                            link.textContent = __('{0} evidence retained; not approved or posted. Open immutable record.', [saved.status]);
                            staged.append(link);
                        } catch { staged.textContent = __('Validation evidence could not be retained.'); }
                        finally { stage.disabled = false; }
                    });
                    target.append(stage, staged);
                    const compare = document.createElement('button');
                    compare.type = 'button'; compare.className = 'btn btn-default';
                    compare.textContent = __('Compare Source with Native GL');
                    compare.disabled = message.parser_completed === false;
                    const matching = document.createElement('p'); matching.setAttribute('role', 'status');
                    compare.addEventListener('click', async () => {
                        compare.disabled = true;
                        matching.textContent = __('Comparing exact accounting fields…');
                        try {
                            const { message: report } = await frappe.call({ method: 'aintrix_os.financial_import.compare_ledger', type: 'POST', args });
                            matching.textContent = __('Exact field diagnostics; reconciliation is not established. {0}', [
                                report.rows.map(row => __('Row {0}: {1}', [row.source_row, row.status])).join('; ')]);
                        } catch { matching.textContent = __('Source-to-ledger diagnostics could not be loaded.'); }
                        finally { compare.disabled = false; }
                    });
                    target.append(compare, matching);
                    for (const file_type of ['CSV', 'XLSX']) {
                        const download = document.createElement('button');
                        download.type = 'button'; download.className = 'btn btn-default';
                        download.textContent = __('Export Errors {0}', [file_type]);
                        download.addEventListener('click', async () => {
                            download.disabled = true;
                            try {
                                const response = await fetch('/api/method/aintrix_os.financial_import.export_errors', {
                                    method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded', 'X-Frappe-CSRF-Token': frappe.csrf_token },
                                    body: new URLSearchParams({ ...args, file_type }),
                                });
                                if (!response.ok) throw new Error('Download denied');
                                const url = URL.createObjectURL(await response.blob());
                                const link = document.createElement('a'); link.href = url;
                                link.download = 'Synthetic Import Errors.' + file_type.toLowerCase(); link.click();
                                setTimeout(() => URL.revokeObjectURL(url), 1000);
                            } catch { frappe.msgprint(__('Validation errors could not be exported.')); }
                            finally { download.disabled = false; }
                        });
                        target.append(download);
                    }
                    const list = document.createElement('ul');
                    for (const error of message.source_errors || []) {
                        const item = document.createElement('li'); item.textContent = error; list.append(item);
                    }
                    for (const row of message.rows) {
                        const item = document.createElement('li');
                        item.textContent = __('Row {0}: {1}', [row.source_row, row.errors.length ? row.errors.join('; ') : __('Valid for preview only')]);
                        list.append(item);
                    }
                    target.append(list);
                } catch {
                    resultStatus.setAttribute('role', 'alert');
                    resultStatus.textContent = __('Source validation failed. Check the file, template and permissions.');
                } finally { dialog.enable_primary_action(); }
            },
        });
        dialog.show();
        dialog.fields_dict.source_file.$input.attr('aria-label', __('Private source File'));
        // A collapsed combobox must not retain a dangling ownership reference
        // when native Link asynchronously replaces its suggestion list.
        const syncSourcePopup = () => {
            const field = dialog.fields_dict.source_file;
            const input = field.$input[0];
            const popup = field.awesomplete?.ul;
            input.removeAttribute('aria-owns');
            if (input.getAttribute('aria-expanded') === 'true' && popup?.isConnected && popup.id) {
                input.setAttribute('aria-controls', popup.id);
            } else input.removeAttribute('aria-controls');
        };
        dialog.fields_dict.source_file.$input.on('awesomplete-open awesomplete-close blur', syncSourcePopup);
        syncSourcePopup();
        dialog.$wrapper.on('keydown.aintrix-import', event => {
            if (event.key !== 'Tab') return;
            const controls = [...dialog.$wrapper[0].querySelectorAll('button:not([disabled]), input:not([disabled]), a[href], select:not([disabled]), textarea:not([disabled]), [tabindex="0"]')]
                .filter(element => element.getClientRects().length && element.tabIndex >= 0 && getComputedStyle(element).visibility !== 'hidden');
            if (controls.length) {
                event.preventDefault();
                const current = controls.indexOf(document.activeElement);
                controls[(current + (event.shiftKey ? -1 : 1) + controls.length) % controls.length].focus();
            }
        });
        dialog.$wrapper.one('hidden.bs.modal', () => { if (opener?.isConnected) opener.focus(); });
    }, __('Sources'));
    for (const file_type of ['CSV', 'XLSX']) page.add_inner_button(__('Validation Template {0}', [file_type]), () => {
        const company = page.fields_dict.company.get_value();
        if (!company) return frappe.msgprint(__('Select a Company.'));
        window.open('/api/method/aintrix_os.financial_import.template?' + new URLSearchParams({ company, file_type }), '_blank', 'noopener');
    }, __('Sources'));
    page.add_inner_button(__('Import Validation History'), async () => {
        const args = { company: page.fields_dict.company.get_value(), from_date: page.fields_dict.from_date.get_value(), to_date: page.fields_dict.to_date.get_value() };
        if (!args.company || !args.from_date || !args.to_date) return frappe.msgprint(__('Select a Company and reporting dates.'));
        const request = ++ledgerSequence;
        const { message } = await frappe.call({ method: 'aintrix_os.financial_import.get_history', type: 'GET', args });
        if (request !== ledgerSequence) return;
        ledger.replaceChildren();
        ledgerStatus.textContent = __('{0} retained validation records. No financial posting is established.', [message.length]);
        for (const file_type of ['CSV', 'XLSX']) {
            const link = document.createElement('a'); link.className = 'btn btn-default';
            link.textContent = __('Export Import History {0}', [file_type]);
            link.href = '/api/method/aintrix_os.financial_import.export_history?' + new URLSearchParams({ ...args, file_type }); ledger.append(link);
        }
        for (const row of message) {
            const link = document.createElement('a');
            link.href = '/desk/aintrix-financial-import/' + encodeURIComponent(row.name);
            link.textContent = [row.status, row.period_start, row.period_end, row.owner, row.creation].join(' · ');
            ledger.append(link);
        }
    }, __('Sources'));
    page.add_inner_button(__('Review Cross-file Duplicates'), async () => {
        const args = { company: page.fields_dict.company.get_value(), from_date: page.fields_dict.from_date.get_value(), to_date: page.fields_dict.to_date.get_value() };
        if (!args.company || !args.from_date || !args.to_date) return frappe.msgprint(__('Select a Company and reporting dates.'));
        const request = ++ledgerSequence;
        ledger.replaceChildren(); ledgerStatus.textContent = __('Loading bounded duplicate candidates…');
        try {
            const { message } = await frappe.call({ method: 'aintrix_os.financial_duplicates.get_candidates', type: 'GET', args });
            if (request !== ledgerSequence) return;
            ledgerStatus.textContent = __('{0} potential duplicate groups from {1} retained imports. Review required; no merge or posting.', [message.candidate_group_count, message.source_import_count]);
            const limitation = document.createElement('p'); limitation.textContent = message.limitations; ledger.append(limitation);
            for (const file_type of ['CSV', 'XLSX']) {
                const link = document.createElement('a'); link.className = 'btn btn-default';
                link.textContent = __('Export Duplicate Candidates {0}', [file_type]);
                link.href = '/api/method/aintrix_os.financial_duplicates.export_candidates?' + new URLSearchParams({ ...args, file_type }); ledger.append(link);
            }
            for (const row of message.candidates) {
                const detail = document.createElement('p');
                detail.textContent = [row.reference, row.posting_date, row.account, row.cost_center, row.currency, row.debit, row.credit].join(' · ');
                detail.style.overflowWrap = 'anywhere'; ledger.append(detail);
                for (const source of row.occurrences) {
                    const link = document.createElement('a');
                    link.href = '/desk/aintrix-financial-import/' + encodeURIComponent(source.import_name);
                    link.textContent = __('Evidence {0} · source row {1}', [source.import_name, source.source_row]);
                    link.style.overflowWrap = 'anywhere'; ledger.append(link);
                }
            }
        } catch {
            if (request === ledgerSequence) ledgerStatus.textContent = __('Duplicate candidates unavailable. Check access and narrow the Company/date range; no zero-result assumption was made.');
        }
    }, __('Sources'));
    page.add_inner_button(__('Reconciliation Diagnostics'), async () => {
        const args = { company: page.fields_dict.company.get_value(), from_date: page.fields_dict.from_date.get_value(), to_date: page.fields_dict.to_date.get_value() };
        if (!args.company || !args.from_date || !args.to_date) return frappe.msgprint(__('Select a Company and reporting dates.'));
        const request = ++ledgerSequence;
        const { message } = await frappe.call({ method: 'aintrix_os.aintrix_os.page.aintrix_accounting.aintrix_accounting.get_reconciliation', type: 'GET', args });
        if (request !== ledgerSequence) return;
        ledger.replaceChildren();
        ledgerStatus.textContent = message.entry_count
            ? __('{0} native GL rows; reference reviews {1}; period debit/credit balanced: {2}. This does not establish bank reconciliation.',
                [message.entry_count, message.review_count, message.period_balanced ? __('Yes') : __('No')])
            : __('NO NATIVE GL DATA; reconciliation is not established.');
        for (const file_type of ['CSV', 'XLSX']) {
            const link = document.createElement('a'); link.className = 'btn btn-default'; link.textContent = __('Export Diagnostics {0}', [file_type]);
            link.href = '/api/method/aintrix_os.aintrix_os.page.aintrix_accounting.aintrix_accounting.export_reconciliation?' + new URLSearchParams({ ...args, file_type });
            ledger.append(link);
        }
        for (const row of message.rows) {
            const detail = document.createElement('p'); detail.textContent = [row.entry, ...row.issues,
                row.cost_center_unassigned ? __('Cost Center unassigned; policy not evaluated') : ''].filter(Boolean).join(' · ');
            ledger.append(detail);
        }
    }, __('Reports'));
    page.add_inner_button(__('Native Trial Balance'), () => {
        const company = page.fields_dict.company.get_value();
        if (!company) return frappe.msgprint(__('Select a Company.'));
        frappe.set_route('query-report', 'Trial Balance', { company,
            from_date: page.fields_dict.from_date.get_value(), to_date: page.fields_dict.to_date.get_value() });
    }, __('Reports'));
    page.set_primary_action(__('Inspect GL'), async () => {
        const filters = Object.fromEntries(Object.entries(page.get_form_values()).filter(([, value]) => value));
        const request = ++ledgerSequence;
        ledger.replaceChildren();
        if (!filters.company || !filters.from_date || !filters.to_date) {
            ledgerStatus.textContent = __('Select a Company and reporting dates.');
            return;
        }
        ledgerStatus.textContent = __('Loading native GL…');
        try {
            const { message } = await frappe.call({ method: 'aintrix_os.aintrix_os.page.aintrix_accounting.aintrix_accounting.get_ledger', type: 'GET', args: filters });
            if (request !== ledgerSequence) return;
            ledgerStatus.textContent = message.rows.length
                ? __('{0} native GL rows · {1} · debit {2} · credit {3}', [message.rows.length, message.currency, message.debit, message.credit])
                : __('NO NATIVE GL DATA in the selected period.');
            for (const row of message.rows) {
                const link = document.createElement('a');
                link.href = '/desk/gl-entry/' + encodeURIComponent(row.name);
                link.textContent = [row.posting_date, row.account, row.debit, row.credit, row.voucher_no].join(' · ');
                ledger.append(link);
            }
        } catch {
            if (request === ledgerSequence) ledgerStatus.textContent = __('Native GL could not be loaded.');
        }
    });
    for (const file_type of ['CSV', 'XLSX']) page.add_inner_button(__('Export GL {0}', [file_type]), () => {
        const filters = Object.fromEntries(Object.entries(page.get_form_values()).filter(([, value]) => value));
        if (!filters.company || !filters.from_date || !filters.to_date) return frappe.msgprint(__('Select a Company and reporting dates.'));
        window.open('/api/method/aintrix_os.aintrix_os.page.aintrix_accounting.aintrix_accounting.export_ledger?'
            + new URLSearchParams({ ...filters, file_type }), '_blank', 'noopener');
    }, __('Export'));
    let selected;
    const button = (label, open) => {
        const element = document.createElement('button');
        element.type = 'button';
        element.className = 'btn btn-default';
        element.textContent = label;
        element.addEventListener('click', open);
        checks.append(element);
    };
    page.add_field({
        label: __('Company'), fieldname: 'company', fieldtype: 'Link', options: 'Company',
        async change() {
            const company = this.get_value();
            ++ledgerSequence;
            ledger.replaceChildren();
            ledgerStatus.textContent = __('Select dates and inspect native GL for the current Company.');
            if (company === selected) return;
            selected = company;
            checks.replaceChildren();
            status.textContent = company ? __('Loading accounting checks…') : __('Select a Company.');
            if (!company) return;
            try {
                const { message } = await frappe.call({
                    method: 'aintrix_os.aintrix_os.page.aintrix_accounting.aintrix_accounting.inspect_company',
                    type: 'GET', args: { company },
                });
                if (selected !== company) return;
                status.textContent = __('Synthetic Company currency {0} · {1} active GL entries', [
                    message.currency, message.active_ledger_entry_count,
                ]);
                for (const row of message.checks) {
                    const label = __('{0}: {1}', [row.label, row.state]);
                    if (row.value && row.state === 'Valid Company link') {
                        button(label, () => frappe.set_route('Form', row.doctype, row.value));
                    } else {
                        const text = document.createElement('p');
                        text.textContent = label;
                        checks.append(text);
                    }
                }
                for (const [doctype, count] of [['Account', message.account_count], ['Cost Center', message.cost_center_count]]) {
                    button(__('{0} ({1})', [doctype, count]), () => frappe.set_route('List', doctype, { company }));
                }
                for (const report of ['General Ledger', 'Trial Balance']) {
                    button(__(report), () => frappe.set_route('query-report', report, { company }));
                }
            } catch {
                if (selected === company) {
                    selected = undefined;
                    status.textContent = __('Accounting checks could not be loaded.');
                }
            }
        },
    });
    window.aintrixAurora.prepare(page, 'Inspect recorded accounting actuals and reconciliation evidence. Forecasts remain separate.', 'Select a company and reporting dates, then run the relevant accounting report.', { invalidate: () => { ++ledgerSequence; }, regions: [ledger], statuses: [ledgerStatus] });
    checks.removeAttribute('data-empty-message');
};
