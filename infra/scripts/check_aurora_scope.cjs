const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');const {chromium}=require('playwright');
const base='http://127.0.0.1:18088',dir=path.join(process.env.LOCALAPPDATA,'AINTRIX/phase2');
(async()=>{const b=await chromium.launch({channel:'chrome'});const observations=[];try{const c=await b.newContext(),p=await c.newPage();p.setDefaultTimeout(60000);await p.request.post(base+'/api/method/login',{form:{usr:'Administrator',pwd:fs.readFileSync(path.join(dir,'workflow-admin'),'utf8').trim()}});
for(const [route,button,method,dates] of [
 ['aintrix-operations','Show Operations','get_operations'],
 ['aintrix-budget-inspection','Compare','compare',['2090-01-01','2101-12-31']],
 ['aintrix-access-review','Show Access Review','get_review'],
 ['aintrix-kpi-portfolio','Compare','get_portfolio',['2026-11-17','2026-12-01']],
 ['aintrix-organization','Show Organization','get_directory',['2026-11-18','2026-11-23']],
]){
 await p.goto(base+'/desk/'+route,{waitUntil:'domcontentloaded'});await p.waitForFunction(r=>frappe.pages[r]?.page?.fields_dict?.company,route);
 await p.evaluate(async({route,dates})=>{const page=frappe.pages[route].page;await page.fields_dict.company.set_value('Workflow Test Venture');if(dates){await page.fields_dict.from_date.set_value(dates[0]);await page.fields_dict.to_date.set_value(dates[1]);}},{route,dates});
 const response=p.waitForResponse(r=>r.url().includes('.'+method));await p.getByRole('button',{name:button,exact:true}).click();assert.equal((await response).status(),200);
 await p.waitForFunction(()=>[...document.querySelectorAll('.page-container:not(.hide) .aintrix-registry-actions')].some(e=>e.childElementCount>0));
 await p.evaluate(async r=>{await frappe.pages[r].page.fields_dict.company.set_value('Workflow Setup Company');},route);
 const cleared=await p.locator('.page-container:visible .aintrix-registry-actions').evaluateAll(nodes=>nodes.every(e=>e.childElementCount===0));
 // Hold a real response across a Company change; it must never repaint the old scope.
 await p.evaluate(async r=>{await frappe.pages[r].page.fields_dict.company.set_value('Workflow Test Venture');},route);
 let release;const gate=new Promise(resolve=>{release=resolve;});
 const predicate=url=>url.pathname.endsWith('.'+method);
 await p.route(predicate,async route=>{const response=await route.fetch();await gate;await route.fulfill({response});});
 const started=p.waitForRequest(r=>new URL(r.url()).pathname.endsWith('.'+method));
 await p.getByRole('button',{name:button,exact:true}).click();await started;
 await p.evaluate(async r=>{await frappe.pages[r].page.fields_dict.company.set_value('Workflow Setup Company');},route);
 const finished=p.waitForResponse(r=>new URL(r.url()).pathname.endsWith('.'+method));release();await finished;
 await p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
 const staleSuppressed=await p.locator('.page-container:visible .aintrix-registry-actions').evaluateAll(nodes=>nodes.every(e=>e.childElementCount===0));
 await p.unroute(predicate);
 observations.push({route,changedCompanyClearsResults:cleared,staleResponseSuppressed:staleSuppressed});console.log(route,cleared&&staleSuppressed?'PASS':'FAIL');
}
fs.writeFileSync(path.join(dir,'aurora-controls/scope.json'),JSON.stringify(observations,null,2));assert.ok(observations.every(r=>r.changedCompanyClearsResults&&r.staleResponseSuppressed),'Previous-company results remain visible after scope changes');
}finally{await b.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
