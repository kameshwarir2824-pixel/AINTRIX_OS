(() => {
    'use strict';
    const groups = [
        ['Overview', [['Home','aintrix-home'],['Command Centre','aintrix-command']]],
        ['Organization', [['Companies & People','aintrix-organization']]],
        ['Finance', [['Accounting','aintrix-accounting'],['Budgets','aintrix-budget-inspection'],['Funding','aintrix-funding-request']]],
        ['Governance', [['Access Governance','aintrix-access-review'],['Agreements','aintrix-agreement'],['Compliance','aintrix-compliance-obligation']]],
        ['Operations', [['Projects & Risks','aintrix-operations'],['Continuity','aintrix-continuity-record']]],
        ['Commercial', [['CRM','aintrix-crm'],['Procurement','aintrix-procurement']]],
        ['Strategy', [['Goals & KPIs','aintrix-kpi-portfolio']]],
    ];
    const el = (tag, text, cls) => {
        const node = document.createElement(tag);
        if (text) node.textContent = __(text);
        if (cls) node.className = cls;
        return node;
    };
    let contextPromise;
    window.aintrixAurora = {
        el,
        prepare(page, description, empty, filters) {
            for (const control of Object.values(page.fields_dict)) control.$input?.attr('aria-label', control.df.label || control.df.fieldname);
            const intro=el('p',description,'aurora-description');page.main.prepend(intro);
            page.main.find('.aintrix-registry-actions').each(function(){this.dataset.emptyMessage=__(empty);});
            if (!filters) return;
            const regions=filters.regions || page.main.find('.aintrix-registry-actions').toArray();
            const statuses=filters.statuses || page.main.find('[role="status"]').toArray();
            let selection=JSON.stringify(page.get_form_values());
            for (const [fieldname, control] of Object.entries(page.fields_dict)) {
                const previous=control.df.change;
                control.df.change=function(...args) {
                    const next=JSON.stringify(page.get_form_values());
                    if (next !== selection) {
                        selection=next;
                        filters.invalidate(fieldname);
                        for (const region of regions) region.replaceChildren();
                        for (const status of statuses) status.textContent=__('Filters changed. Run a report to refresh this view.');
                    }
                    return previous?.apply(this,args);
                };
            }
        },
        context() {
            return contextPromise ||= frappe.call({method:'aintrix_os.aurora.get_context',type:'GET'})
                .then(r => r.message).catch(error => { contextPromise = undefined; throw error; });
        },
    };
    function closeDrawer(restoreFocus = false) {
        document.body.classList.remove('aurora-drawer-open');
        document.querySelector('.main-section')?.removeAttribute('inert');
        document.querySelector('.aurora-global-header')?.removeAttribute('inert');
        const menu = document.querySelector('#aurora-menu');
        menu?.setAttribute('aria-expanded', 'false');
        if (restoreFocus) menu?.focus();
    }
    function update() {
        if (frappe.boot?.sitename !== 'aintrix-phase2-workflow.localhost' || frappe.session.user !== 'Administrator') return;
        const route = frappe.get_route();
        const active = route[0] || '';
        const native = route[1] && String(route[1]).startsWith('Aintrix ');
        const appRoute = active.startsWith('aintrix-') || native;
        const nativeModules = {
            Lead: 'aintrix-crm', Opportunity: 'aintrix-crm', ToDo: 'aintrix-crm',
            Company: 'aintrix-organization', Department: 'aintrix-organization', Employee: 'aintrix-organization',
            Project: 'aintrix-operations', Task: 'aintrix-operations',
            Supplier: 'aintrix-procurement', 'Material Request': 'aintrix-procurement', 'Supplier Quotation': 'aintrix-procurement',
            Account: 'aintrix-accounting', 'Cost Center': 'aintrix-accounting',
        };
        const inWorkflow = sessionStorage.getItem('aintrix-native-workflow') === '1';
        const workflowModule = inWorkflow && ['List','Form'].includes(active) ? nativeModules[route[1]] : null;
        const accountingReport = inWorkflow && active === 'query-report' && ['General Ledger','Trial Balance'].includes(route[1]);
        const owned = appRoute || Boolean(workflowModule) || accountingReport;
        if (appRoute) sessionStorage.setItem('aintrix-native-workflow','1');
        else if (!owned) sessionStorage.removeItem('aintrix-native-workflow');
        const selectedRoute = workflowModule || (accountingReport ? 'aintrix-accounting' : native ? frappe.router.slug(route[1]) : active);
        document.body.classList.toggle('aurora-active', owned);
        closeDrawer();
        if (!owned) return;
        if (!document.getElementById('aurora-nav')) build();
        const titles = Object.fromEntries(groups.flatMap(([, links]) => links.map(([label, route]) => [route, label])));
        const page = frappe.pages[active]?.page;
        if (page && titles[active]) page.set_title(active === 'aintrix-crm' ? __('CRM Pipeline') : __(titles[active]));
        document.querySelectorAll('#aurora-nav a').forEach(a => {
            const selected = a.dataset.route === selectedRoute;
            if (selected) { a.setAttribute('aria-current','page'); const group=a.closest('details'); if(group)group.open=true; } else a.removeAttribute('aria-current');
        });

    }
    async function build() {
        const nav = el('nav',null,'aurora-nav'); nav.id='aurora-nav'; nav.setAttribute('aria-label','AINTRIX modules');
        const brand = el('a',null,'aurora-brand'); brand.href='/desk/aintrix-home';
        const logo = el('img'); logo.src='/assets/aintrix_os/images/aintrix.svg'; logo.alt='';
        brand.append(logo,el('strong','AINTRIX OS')); nav.append(brand);
        const notice=el('p','Isolated development','aurora-environment'); nav.append(notice);
        const close=el('button','Close navigation','aurora-mobile-close'); close.type='button';
        close.onclick=()=>closeDrawer(true); nav.append(close);
        const container=el('div'); nav.append(container);
        const tools=el('div',null,'aurora-nav-tools');
        const theme=el('button','Switch appearance'); theme.type='button';
        theme.onclick=()=>{const next=document.documentElement.dataset.theme==='dark'?'light':'dark'; frappe.ui.set_theme?.(next); document.documentElement.dataset.theme=next; localStorage.setItem('aintrix-appearance',next);};
        const collapse=el('button','Collapse sidebar'); collapse.type='button'; collapse.onclick=()=>{
            closeDrawer();
            const collapsed=document.body.classList.toggle('aurora-collapsed');
            collapse.setAttribute('aria-expanded',String(!collapsed));
            if (collapsed) document.querySelector('#aurora-menu').focus();
        };collapse.setAttribute('aria-expanded','true'); tools.append(theme,collapse);nav.append(tools);document.body.append(nav);
        const menu=el('button','Modules','aurora-menu');menu.id='aurora-menu';menu.type='button';menu.setAttribute('aria-controls','aurora-nav');menu.setAttribute('aria-expanded','false');
        const mobile = window.matchMedia('(max-width: 767px)');
        menu.onclick=()=>{
            document.body.classList.remove('aurora-collapsed');
            collapse.setAttribute('aria-expanded','true');
            if (!mobile.matches) { closeDrawer(); collapse.focus(); return; }
            const open = !document.body.classList.contains('aurora-drawer-open');
            if (!open) { closeDrawer(true); return; }
            document.body.classList.add('aurora-drawer-open');
            menu.setAttribute('aria-expanded','true');
            document.querySelector('.main-section')?.setAttribute('inert','');
            document.querySelector('.aurora-global-header')?.setAttribute('inert','');
            close.focus();
        };
        mobile.addEventListener('change',()=>{
            closeDrawer();
            if (document.activeElement === close) (mobile.matches ? menu : collapse).focus();
        });
        document.body.append(menu);
        document.addEventListener('keydown',e=>{if(e.key==='Escape'&&document.body.classList.contains('aurora-drawer-open'))close.click();});
        const header=el('header',null,'aurora-global-header');header.setAttribute('aria-label','Workspace tools');
        const search=el('a','Search');search.href='/desk/aintrix-search';
        const notifications=el('a','Notifications');notifications.href='/desk/notification-log';
        const profile=el('details');const summary=el('summary',frappe.session.user);profile.append(summary);
        const account=el('a','My profile');account.href='/desk/user/'+encodeURIComponent(frappe.session.user);
        const appearance=el('button','Switch appearance');appearance.type='button';appearance.onclick=theme.onclick;
        const profilePanel=el('div',null,'aurora-profile-panel');
        profilePanel.append(account,appearance);profile.append(profilePanel);
        header.append(search,notifications,profile);document.body.append(header);
        document.addEventListener('click',event=>{if(!profile.contains(event.target))profile.open=false;});
        document.addEventListener('keydown',event=>{if(event.key==='Escape'&&profile.open){profile.open=false;summary.focus();}});
        const saved=localStorage.getItem('aintrix-appearance');if(['dark','light'].includes(saved)) document.documentElement.dataset.theme=saved;
        try {
            const context=await window.aintrixAurora.context();
            const routes=new Set(context.modules.map(m => m.route?.split('/').pop() || frappe.router.slug(m.doctype)));
            for(const [title,links] of groups){
                const available=links.filter(([,r])=>r==='aintrix-home'||routes.has(r));if(!available.length)continue;
                const section=el('section');section.append(el('h2',title));
                for(const [label,r] of available){const a=el('a',label);a.href='/desk/'+r;a.dataset.route=r;section.append(a);}container.append(section);
            }
            const admin=el('details');admin.append(el('summary','Administration'));
            for(const m of context.modules.filter(m=>!m.route && ![...routesForGroups()].includes(frappe.router.slug(m.doctype)))){
                const a=el('a',m.label);a.href='/desk/'+frappe.router.slug(m.doctype);a.dataset.route=frappe.router.slug(m.doctype);admin.append(a);
            }
            const framework=el('a','ERPNext & Framework');framework.href='/desk';admin.append(framework);container.append(admin);update();
        } catch {container.append(el('p','Navigation could not be loaded. Reload to retry.'));}
    }
    function* routesForGroups(){for(const [,links] of groups)for(const [,route] of links)yield route;}
    $(document).on('page-change',update);
    frappe.after_ajax(()=>{frappe.router.on('change',()=>setTimeout(update,0));update();});
})();
