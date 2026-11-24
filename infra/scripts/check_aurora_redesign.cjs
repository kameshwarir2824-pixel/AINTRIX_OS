const assert=require('node:assert/strict');const fs=require('fs');const path=require('path');const {chromium}=require('playwright');const Axe=require('@axe-core/playwright').default;
const base=process.env.AINTRIX_AURORA_URL||'http://127.0.0.1:18088', dir=path.join(process.env.LOCALAPPDATA,'AINTRIX/phase2');
const output=path.join(dir,'aurora-evidence');fs.mkdirSync(output,{recursive:true});
async function login(page,user,file){const pwd=fs.readFileSync(path.join(dir,file),'utf8').trim();assert.equal((await page.request.post(base+'/api/method/login',{form:{usr:user,pwd}})).status(),200);}
(async()=>{const browser=await chromium.launch({channel:'chrome'});const results=[];try{
const context=await browser.newContext({viewport:{width:1440,height:1000}});const page=await context.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
await login(page,'Administrator','workflow-admin');await page.goto(base+'/desk',{waitUntil:'domcontentloaded'});await page.getByText('AINTRIX OS',{exact:true}).waitFor();await page.screenshot({path:path.join(output,'launcher.png')});
await page.getByText('AINTRIX OS',{exact:true}).click();await page.waitForURL(/aintrix-home/);await page.locator('.aurora-module').first().waitFor();assert.ok(await page.locator('#aurora-nav').isVisible());
const links=await page.locator('#aurora-nav section a, #aurora-nav details a').evaluateAll(nodes=>nodes.map(a=>({label:a.textContent,href:a.getAttribute('href')})).filter(a=>a.href!=='/desk'));assert.equal(new Set(links.map(l=>l.href)).size,links.length);
for(const link of links){console.log('Route',link.href);await page.goto(base+link.href,{waitUntil:'domcontentloaded'});await page.waitForFunction(()=>document.body.classList.contains('aurora-active'));await page.locator('.page-container:visible').waitFor();assert.ok(!/Not found|Page not found|Server Error/.test(await page.locator('body').innerText()),link.href);results.push({route:link.href,status:'PASS'});}
await page.goto(base+'/desk/aintrix-crm');await page.getByRole('heading',{name:'Choose a company to open your pipeline'}).waitFor();
const method='aintrix_os.aintrix_os.page.aintrix_crm.aintrix_crm.get_pipeline';
await page.evaluate(async()=>{const c=frappe.pages['aintrix-crm'].page;await c.fields_dict.company.set_value('Workflow Test Venture');});
await page.getByRole('table').waitFor();const count=await page.locator('.aurora-table tbody tr').count();assert.ok(count>0);
await page.getByRole('searchbox',{name:'Search opportunities'}).fill('no-match-aurora');await page.getByText('No matching opportunities. Try another search.').waitFor();await page.getByRole('searchbox',{name:'Search opportunities'}).fill('');
await page.evaluate(async()=>{const p=frappe.pages['aintrix-crm'].page;await p.fields_dict.from_date.set_value('2099-01-01');await p.fields_dict.to_date.set_value('2099-12-31');});
await page.getByRole('heading',{name:'No active opportunities',exact:true}).waitFor();
await page.evaluate(async()=>{const p=frappe.pages['aintrix-crm'].page;await p.fields_dict.from_date.set_value('');await p.fields_dict.to_date.set_value('');});await page.getByRole('table').waitFor();
await page.reload();await page.getByRole('table').waitFor();
const appearance=page.locator('#aurora-nav').getByRole('button',{name:'Switch appearance',exact:true});await appearance.click();const chosen=await page.evaluate(()=>document.documentElement.dataset.theme);await page.reload();await page.waitForFunction(t=>document.documentElement.dataset.theme===t,chosen);
for(const type of ['CSV','XLSX']){const res=await page.request.get(base+'/api/method/aintrix_os.aintrix_os.page.aintrix_crm.aintrix_crm.export_pipeline',{params:{company:'Workflow Test Venture',file_type:type}});assert.equal(res.status(),200);assert.ok((await res.body()).length>10);}
for(const route of ['aintrix-home','aintrix-crm','aintrix-command','aintrix-organization','aintrix-accounting','aintrix-budget-inspection','aintrix-access-review','aintrix-kpi-portfolio','aintrix-operations','aintrix-procurement','aintrix-search']){
await page.goto(base+'/desk/'+route,{waitUntil:'domcontentloaded'});await page.waitForFunction(()=>document.body.classList.contains('aurora-active'));await page.locator('#aurora-nav section a').first().waitFor({state:'attached'});
if(route==='aintrix-crm'){await page.evaluate(async()=>{await frappe.pages['aintrix-crm'].page.fields_dict.company.set_value('Workflow Test Venture');});await page.getByRole('table').waitFor();}
if(route==='aintrix-home'){
 await page.evaluate(async()=>{await frappe.pages['aintrix-home'].page.fields_dict.company.set_value('Workflow Test Venture');});
 await page.getByRole('heading',{name:'Recent company activity'}).waitFor();
}
console.log('Scanning',route);for(const width of [1440,1280,768,390,320]){await page.setViewportSize({width,height:1000});for(const theme of ['light','dark']){
await page.evaluate(t=>document.documentElement.dataset.theme=t,theme);
const scan=await new Axe({page}).include('.layout-main-section').include('#aurora-nav').include('.aurora-global-header').withTags(['wcag2a','wcag2aa','wcag21aa','wcag22aa']).analyze();
const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1);
results.push({route,width,theme,violations:scan.violations.map(v=>({id:v.id,targets:v.nodes.map(n=>n.target)})),overflow});
fs.writeFileSync(path.join(output,'results.json'),JSON.stringify({results,errors},null,2));
if([1440,390].includes(width)&&theme==='light')await page.screenshot({path:path.join(output,route+'-'+width+'.png'),fullPage:true});
}}
}
await page.setViewportSize({width:390,height:850});await page.getByRole('button',{name:'Modules',exact:true}).click();await page.getByRole('button',{name:'Close navigation',exact:true}).waitFor();await page.keyboard.press('Escape');assert.equal(await page.locator('#aurora-menu').getAttribute('aria-expanded'),'false');
const guest=await browser.newPage();const restricted=await browser.newPage();await login(restricted,'phase2-workflow-restricted@example.invalid','restricted');for(const actor of [guest,restricted])for(const endpoint of ['aintrix_os.aurora.get_context','aintrix_os.aintrix_os.page.aintrix_home.aintrix_home.get_modules',method]){const r=await actor.request.get(base+'/api/method/'+endpoint,{params:endpoint===method?{company:'Workflow Test Venture'}:{}});assert.equal(r.status(),403);}
fs.writeFileSync(path.join(output,'results.json'),JSON.stringify({results,errors},null,2));console.log(JSON.stringify({routes:links.length,scans:results.filter(r=>r.width).length,violations:results.filter(r=>r.violations?.length),overflow:results.filter(r=>r.overflow),errors},null,2));
assert.ok(results.every(r=>!r.violations?.length&&!r.overflow));assert.equal(errors.length,0);
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
