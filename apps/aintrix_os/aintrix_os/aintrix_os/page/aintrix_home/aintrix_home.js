frappe.pages['aintrix-home'].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __('AINTRIX Home'), single_column: true });
    const {el} = window.aintrixAurora;
    const intro=el('section',null,'aurora-home-intro');
    intro.append(el('h2','Your workspace, in focus'),el('p','Review company activity, open the work that matters, and keep decisions grounded in recorded evidence.'));
    const region=el('section',null,'aintrix-registry-actions aurora-module-grid');region.setAttribute('aria-label','Available modules');
    const status=el('p','Loading your workspace…');status.setAttribute('role','status');page.main.append(intro,status,region);
    const attention=el('section',null,'aintrix-registry-actions');attention.setAttribute('aria-label','Company attention and activity');
    page.main.prepend(attention);intro.after(attention);
    let sequence=0;
    const company=page.add_field({label:__('Company'),fieldname:'company',fieldtype:'Link',options:'Company',async change(){
        const selected=this.get_value(),request=++sequence;attention.replaceChildren();
        if(!selected){attention.append(el('p','Choose a company above to see its pending reviews, deadlines and recent activity.'));return;}
        attention.append(el('p','Loading company activity...'));
        try{
            const {message}=await frappe.call({method:'aintrix_os.aintrix_os.page.aintrix_command.aintrix_command.get_summary',type:'GET',args:{company:selected}});
            if(request!==sequence)return;
            attention.replaceChildren();attention.append(el('h2','Needs attention'),el('p',__('{0} - recorded sources as of {1}',[selected,message.as_of])));
            const targets={'Pending access reviews':'aintrix-access-review','Due agreement renewals':'aintrix-agreement','Open risks':'aintrix-operations','Due compliance reviews':'aintrix-compliance-obligation','Funding intake awaiting review':'aintrix-funding-request','Continuity reviews due':'aintrix-continuity-record'};
            const pending=message.panels.filter(row=>targets[row.label]&&row.count>0);
            for(const row of pending){const a=el('a',__('{0}: {1}',[row.label,row.count]));a.href='/desk/'+targets[row.label];attention.append(a);}
            if(!pending.length)attention.append(el('p','No pending reviews or due exceptions were found in the recorded sources.'));
            attention.append(el('h2','Recent company activity'));
            for(const row of message.recent){const p=el('p'),a=el('a',row.name);a.href='/desk/'+frappe.router.slug(row.doctype)+'/'+encodeURIComponent(row.name);p.append(a,document.createTextNode(' - '+frappe.datetime.str_to_user(row.modified)));attention.append(p);}
            if(!message.recent.length)attention.append(el('p','No recorded company activity yet.'));
        }catch{if(request===sequence){attention.replaceChildren(el('p','Company activity could not be loaded. Select the company again to retry.'));}}
    }});
    company.df.change.call(company);
    window.aintrixAurora.context().then(context=>{
        if(context.companies.length===1)company.set_value(context.companies[0]);
        const overview=el('p');overview.textContent=__('{0} authorized companies · {1}',[context.companies.length,context.environment]);intro.append(overview);
        const preferred=['Command Centre','CRM Pipeline','Organization','Accounting Inspection','Budget Inspection','Access Review','Agreement Register','Funding Intake','KPI Portfolio','Operations','Procurement Comparison'];
        const descriptions={
            'Command Centre':'Company indicators, exceptions and recent activity.',
            'CRM Pipeline':'Leads, opportunities and upcoming follow-ups.',
            'Organization':'Companies, people and resource capacity.',
            'Accounting Inspection':'Recorded actuals and reconciliation evidence.',
            'Budget Inspection':'Scenario comparisons and cash projections.',
            'Access Review':'Review proposals and preview authority.',
            'Agreement Register':'Agreement status, revisions and renewal readiness.',
            'Funding Intake':'Intake and review readiness. Execution remains gated.',
            'KPI Portfolio':'Goals, measures and period comparisons.',
            'Operations':'Projects, tasks, risks and mitigations.',
            'Procurement Comparison':'Supplier quotations and missing responses.',
            'Compliance Obligations':'Recorded obligations and follow-up deadlines.',
            'Continuity Records':'Readiness and incident follow-up.',
        };
        for(const label of preferred){const m=context.modules.find(m=>m.label===label);if(!m)continue;
            const item=el('article',null,'aurora-module');const link=el('a',m.label);link.href=m.route||'/desk/'+frappe.router.slug(m.doctype);item.append(link,el('small',descriptions[label]));
            if(m.total!==undefined)item.append(el('small',__('{0} recorded',[m.total])));
            if(m.recent?.length)item.append(el('small',__('Updated {0}',[frappe.datetime.str_to_user(m.recent[0].modified)])));
            region.append(item);
        }
        status.textContent=region.childElementCount?'Choose a workspace below. Each report requires its own company and period context.':'No modules are available for your account.';
    }).catch(()=>{status.textContent=__('Your workspace could not be loaded. Reload to retry.');});
};
