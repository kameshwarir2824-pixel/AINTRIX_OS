frappe.pages['aintrix-crm'].on_page_load = wrapper => {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __('CRM Pipeline'), single_column: true });

    const aurora = window.aintrixAurora || {};
    const el = aurora.el || ((t, text, c) => {
        const n = document.createElement(t);
        if (text) n.textContent = __(text);
        if (c) n.className = c;
        return n;
    });
    const icons = aurora.icons || {};

    // Executive CRM Hero
    const hero = el('section', null, 'aurora-hero');
    const heroTag = el('div', null, 'aurora-hero-tagline');
    heroTag.innerHTML = (icons.crm || '') + '<span>' + __('COMMERCIAL DEAL VELOCITY & PIPELINE') + '</span>';

    const heroTitle = el('h1', 'Commercial CRM Pipeline');
    const heroDesc = el('p', 'Manage enterprise leads, inspect 9-stage opportunity velocity, track weighted revenue estimates, and steer sales follow-ups.', 'aurora-hero-desc');

    const heroActions = el('div', null, 'aurora-hero-actions');
    const btnCmd = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnCmd.href = '/desk/aintrix-command';
    btnCmd.innerHTML = (icons.command || '') + '<span>' + __('Command Centre') + '</span>';

    const btnProc = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnProc.href = '/desk/aintrix-procurement';
    btnProc.innerHTML = (icons.procurement || '') + '<span>' + __('Procurement') + '</span>';

    const btnKpi = el('a', null, 'aurora-btn aurora-btn-secondary');
    btnKpi.href = '/desk/aintrix-kpi-portfolio';
    btnKpi.innerHTML = (icons.kpi || '') + '<span>' + __('KPI Portfolio') + '</span>';

    heroActions.append(btnCmd, btnProc, btnKpi);
    hero.append(heroTag, heroTitle, heroDesc, heroActions);
    page.main.append(hero);

    const results = document.createElement('section');
    results.className = 'aintrix-registry-actions';
    results.setAttribute('aria-label', __('Opportunities'));
    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    status.className = 'aurora-status-pill';
    results.classList.add('aurora-crm');
    const description=el('p','Manage leads, review opportunities and keep follow-ups moving. Isolated development uses synthetic records.','aurora-description');
    page.main.append(description, status, results);
    let context;
    window.aintrixAurora.context().then(async value=>{
        context=value;
        if(value.can_create_lead) page.set_primary_action(__('New Lead'),()=>frappe.new_doc('Lead',{company:page.fields_dict.company.get_value()}));
        const saved=sessionStorage.getItem('aintrix-crm-company');
        if(saved && value.companies.includes(saved)) await page.fields_dict.company.set_value(saved);
        else if(value.companies.length===1) await page.fields_dict.company.set_value(value.companies[0]);
        if(!value.companies.length) status.textContent=__('No authorized companies are available. Ask your administrator to review company access.');
    }).catch(()=>{status.textContent=__('Company access could not be loaded. Reload to retry.');});
    page.add_inner_button(__('Leads'), () => frappe.set_route('List', 'Lead'), __('Records'));
    page.add_inner_button(__('Qualification History'), async () => {
        const filters = Object.fromEntries(Object.entries(page.get_form_values()).filter(([, value]) => value));
        if (!filters.company || !filters.from_date || !filters.to_date) return frappe.msgprint(__('Select Company, From Date and To Date for recorded changes.'));
        const { message } = await frappe.call({ method: 'aintrix_os.crm_audit.get_history', type: 'GET', args: filters });
        if (frappe.get_route()[0] !== 'aintrix-crm' || frappe.session.user !== 'Administrator'
            || JSON.stringify(filters) !== JSON.stringify(Object.fromEntries(Object.entries(page.get_form_values()).filter(([, value]) => value)))) return;
        const dialog = new frappe.ui.Dialog({ title: __('Recorded Qualification History'), fields: [{ fieldname: 'history', fieldtype: 'HTML' }] });
        const section = document.createElement('section'); section.className = 'aintrix-registry-actions';
        const notice = document.createElement('p'); notice.setAttribute('role', 'status');
        notice.textContent = __('Prospective audit configuration recorded: {0}. Earlier qualification history is incomplete; no conversion rate is inferred. Owner filtering uses current Lead owner.',
            [message.tracking_config_recorded_at || __('Unknown')]);
        section.append(notice);
        for (const file_type of ['CSV', 'XLSX']) {
            const link = document.createElement('a'); link.className = 'btn btn-default'; link.textContent = __('Export {0}', [file_type]);
            link.href = '/api/method/aintrix_os.crm_audit.export_history?' + new URLSearchParams({ ...filters, file_type });
            section.append(link);
        }
        for (const row of message.rows) {
            const link = document.createElement('a'); link.href = '/desk/lead/' + encodeURIComponent(row.lead); link.textContent = row.lead;
            const detail = document.createElement('p');
            detail.textContent = [row.recorded_at, row.actor, row.field === 'status' ? __('Status') : __('Owner'), row.previous, 'to', row.current].join('  -  ');
            section.append(link, detail);
        }
        if (!message.rows.length) { const empty = document.createElement('p'); empty.textContent = __('No recorded changes in this event period.'); section.append(empty); }
        dialog.fields_dict.history.$wrapper.append(section); dialog.show();
    }, __('Reports'));
    let requestNumber = 0;
    let selectedCompany = null;
    for (const field of [
        { label: __('Owner'), fieldname: 'owner', fieldtype: 'Link', options: 'User' },
        { label: __('From Date'), fieldname: 'from_date', fieldtype: 'Date' },
        { label: __('To Date'), fieldname: 'to_date', fieldtype: 'Date' },
    ]) page.add_field({ ...field, change() { selectedCompany = undefined; page.fields_dict.company?.df.change.call(page.fields_dict.company); } });
    page.add_inner_button(__('Refresh'), () => { selectedCompany = undefined; page.fields_dict.company.df.change.call(page.fields_dict.company); });
    for (const file_type of ['CSV', 'XLSX']) page.add_inner_button(__('Export {0}', [file_type]), () => {
        const filters = page.get_form_values();
        if (!filters.company) return frappe.msgprint(__('Select a Company.'));
        window.open('/api/method/aintrix_os.aintrix_os.page.aintrix_crm.aintrix_crm.export_pipeline?'
            + new URLSearchParams({ ...Object.fromEntries(Object.entries(filters).filter(([, value]) => value)), file_type }), '_blank', 'noopener');
    }, __('Export'));
    page.add_field({
        label: __('Company'), fieldname: 'company', fieldtype: 'Link', options: 'Company',
        async change() {
            const company = this.get_value();
            if (company && company === selectedCompany) return;
            selectedCompany = company;
            if(context) sessionStorage.setItem('aintrix-crm-company',company || '');
            const request = ++requestNumber;
            results.replaceChildren();
            status.textContent = company ? __('Loading pipeline...') : '';
            if (!company) {
                const empty=el('div',null,'aurora-empty');
                empty.append(el('h2','Choose a company to open your pipeline'),el('p','Select an authorized company above to review its leads, opportunities and follow-ups. Company data stays separate.'));
                results.append(empty);
            }
            if (!company) return;
            const filters=page.get_form_values();
            if (Boolean(filters.from_date) !== Boolean(filters.to_date)) {
                selectedCompany=undefined;
                status.textContent=__('Enter both reporting dates to filter the pipeline.');
                return;
            }
            if (filters.from_date && filters.from_date > filters.to_date) {
                selectedCompany=undefined;
                status.textContent=__('From Date must be on or before To Date.');
                return;
            }
            try {
                const response = await frappe.call({
                    method: 'aintrix_os.aintrix_os.page.aintrix_crm.aintrix_crm.get_pipeline',
                    type: 'GET', args: { ...filters, company },
                });
                if (request !== requestNumber) return;
                const { count, rows } = response.message;
                status.textContent = count ? __('Showing {0} of {1} active opportunities', [rows.length, count])
                    : __('No active opportunities for this Company.');
                const data = response.message;
                const metrics=el('div',null,'aurora-stats');
                for(const [label,value] of [['Active opportunities',count],['Leads',Object.values(data.lead_statuses).reduce((a,b)=>a+b,0)],['Follow-ups overdue',data.follow_up_counts.overdue],['Due today',data.follow_up_counts.due_today]]){
                    const metric=el('div',null,'aurora-stat');metric.append(el('strong',String(value)),el('span',label));metrics.append(metric);
                }results.append(metrics);
                const provenance=el('p',null,'aurora-source-note');
                provenance.textContent=__('{0} · {1} · Fetched {2}',[company,
                    filters.from_date ? filters.from_date+' — '+filters.to_date : __('All recorded dates'),
                    frappe.datetime.str_to_user(frappe.datetime.now_datetime())]);
                provenance.title=__('Sources: Lead creation dates, Opportunity transaction dates and assigned follow-ups.');
                results.append(provenance);
                const leadSummary=el('p');leadSummary.textContent=__('Lead status · {0}',[Object.entries(data.lead_statuses).map(([key,value])=>key+': '+value).join(' · ')||__('No leads in this period')]);results.append(leadSummary);
                if(!rows.length){const empty=el('div',null,'aurora-empty');empty.append(el('h2','No active opportunities'),el('p','This company has no active opportunities matching your filters. Review Leads from the Records menu or create a lead to begin.'));results.append(empty);}
                const evidence=el('details',null,'aurora-evidence');evidence.append(el('summary','Estimates and follow-up evidence'));
                const forecastNote = document.createElement('p');
                forecastNote.textContent = __('Expected-closing forecasts are weighted estimates from selected active Opportunities, not booked, invoiced or collected revenue.')
                    + ' ' + (data.qualification_history_available
                        ? __('Native Lead tracking is prospective; earlier qualification history remains incomplete.')
                        : __('Native Lead change tracking is disabled; historical qualification transitions are unavailable.'));
                evidence.append(forecastNote);
                for (const forecast of data.forecasts) {
                    const text = document.createElement('p');
                    text.textContent = __('Expected closing {0}: {1} opportunities  -  weighted estimate {2} {3}', [forecast.closing_month, forecast.count, forecast.currency, forecast.weighted_estimate]);
                    evidence.append(text);
                }
                for (const stage of data.stages) {
                    const text = document.createElement('p');
                    text.textContent = __('{0}: {1} active  -  weighted estimate {2} {3}', [stage.stage, stage.count, stage.currency, stage.weighted_estimate]);
                    evidence.append(text);
                }
                for (const task of data.follow_ups) {
                    const link = document.createElement('a');
                    link.href = '/desk/todo/' + encodeURIComponent(task.name);
                    link.textContent = __('Follow-up {0}  -  {1}  -  due {2}  -  last changed {3}', [task.name, task.status, task.date || __('Not recorded'), task.modified]);
                    evidence.append(link);
                }
                if(rows.length){
                    const label=el('label','Search opportunities','aurora-crm-search');const input=el('input');input.type='search';input.className='form-control';label.append(input);results.append(label);
                    const scroll=el('div',null,'aurora-table-wrap');scroll.tabIndex=0;scroll.setAttribute('role','region');scroll.setAttribute('aria-label','Opportunity table');
                    const table=el('table',null,'aurora-table');const caption=el('caption','Active opportunities · weighted estimates, not revenue');table.append(caption);
                    const head=el('thead'),headers=el('tr');for(const title of ['Opportunity','Stage','Owner','Weighted estimate','Follow-up']){const th=el('th',title);th.scope='col';headers.append(th);}head.append(headers);table.append(head);
                    const body=el('tbody');table.append(body);scroll.append(table);results.append(scroll);
                    const draw=()=>{body.replaceChildren();const query=input.value.toLowerCase();for(const row of rows.filter(row=>[row.name,row.contact_display,row.sales_stage,row.opportunity_owner].join(' ').toLowerCase().includes(query))){
                        const tr=el('tr');const name=el('td'),link=el('a',row.contact_display||row.name);link.href='/desk/opportunity/'+encodeURIComponent(row.name);name.append(link);tr.append(name);
                        for(const value of [row.sales_stage||__('No stage'),row.opportunity_owner||'—',(row.currency||'')+' '+row.weighted_estimate,row.next_follow_up||__('Not scheduled')])tr.append(el('td',String(value)));body.append(tr);
                    }if(!body.children.length){const tr=el('tr'),td=el('td','No matching opportunities. Try another search.');td.colSpan=5;tr.append(td);body.append(tr);}};
                    input.addEventListener('input',draw);draw();
                }

                results.append(evidence);
            } catch {
                if (request === requestNumber) {
                    selectedCompany = undefined;
                    status.textContent = __('The pipeline could not be loaded.');
                }
            }
        },
    });
    selectedCompany = null;
    page.fields_dict.company.df.change.call(page.fields_dict.company);
};
