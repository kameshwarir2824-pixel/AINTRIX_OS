const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const base = process.env.AINTRIX_AURORA_URL || 'http://127.0.0.1:18088';
const privateDir = path.join(process.env.LOCALAPPDATA, 'AINTRIX/phase2');
const evidenceDir = path.join(privateDir, 'aurora-controls');
fs.mkdirSync(evidenceDir, {recursive:true});
(async () => {
 const browser = await chromium.launch({channel:'chrome'});
 const findings = [], inventory = [];
 try {
  const context = await browser.newContext({viewport:{width:1440,height:1000}});
  const page = await context.newPage();page.setDefaultTimeout(60000);
  const pwd = fs.readFileSync(path.join(privateDir,'workflow-admin'),'utf8').trim();
  assert.equal((await page.request.post(base+'/api/method/login',{timeout:120000,form:{usr:'Administrator',pwd}})).status(),200);
  const identity=(await (await page.request.get(base+'/api/method/aintrix_os.lab_reporting.environment_identity')).json()).message;
  assert.equal(identity.site,'aintrix-phase2-workflow.localhost');assert.equal(identity.baseline_distinct,true);
  const visit=async route=>{await page.goto(base+'/desk/'+route,{waitUntil:'domcontentloaded'});await page.waitForFunction(route=>frappe.pages[route]?.page?.main?.length,route);await page.locator('#aurora-nav section a').first().waitFor();};
  const check=(id,pass,details)=>{findings.push({id,status:pass?'PASS':'FAIL',details});console.log(id,pass?'PASS':'FAIL');};
  await visit('aintrix-home');
  await page.locator('.aurora-global-header summary').click();
  check('profile-menu-does-not-resize-header',await page.locator('.aurora-global-header').evaluate(e=>e.getBoundingClientRect().height<=60));
  await page.locator('.aurora-global-header summary').click();
  await page.locator('.aurora-nav-tools').getByRole('button',{name:'Collapse sidebar',exact:true}).click();
  await page.getByRole('button',{name:'Modules',exact:true}).click();
  check('desktop-expand-does-not-disable-content',await page.locator('.main-section').getAttribute('inert')===null);
  check('desktop-expand-updates-toggle',await page.locator('.aurora-nav-tools button').last().getAttribute('aria-expanded')==='true');
  await page.keyboard.press('Escape');
  await page.setViewportSize({width:390,height:850});
  await page.getByRole('button',{name:'Modules',exact:true}).click();
  await page.setViewportSize({width:1440,height:1000});
  check('desktop-resize-releases-drawer-inert',await page.locator('.main-section').getAttribute('inert')===null);
  await page.keyboard.press('Escape');
  await page.goto(base+'/desk/aintrix-financial-import',{waitUntil:'domcontentloaded'});
  await page.locator('#aurora-nav details a').first().waitFor({state:'attached'});
  check('administration-route-has-active-label',await page.locator('#aurora-nav a[href="/desk/aintrix-financial-import"]').getAttribute('aria-current')==='page');
  for(const route of ['aintrix-home','aintrix-command','aintrix-accounting','aintrix-budget-inspection','aintrix-access-review','aintrix-crm','aintrix-kpi-portfolio','aintrix-operations','aintrix-organization','aintrix-procurement','aintrix-search']){
   await visit(route);
   for(const width of [1440,1280,768,390,320]){
    await page.setViewportSize({width,height:1000});
    const controls=await page.locator('.page-container:visible button:visible,.page-container:visible a.btn:visible,.aurora-global-header button:visible').evaluateAll(nodes=>nodes.map(e=>{const r=e.getBoundingClientRect();return {name:e.getAttribute('aria-label')||e.title||e.innerText.trim(),disabled:e.disabled||false,width:Math.round(r.width),height:Math.round(r.height),outside:r.left<0||r.right>innerWidth+1,clipped:e.scrollWidth>e.clientWidth+2};}));
    inventory.push({route,width,controls,overflow:await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1)});
    if([1440,390].includes(width))await page.screenshot({path:path.join(evidenceDir,route+'-'+width+'.png'),fullPage:true});
   }
   await page.setViewportSize({width:1440,height:1000});
  }
  fs.writeFileSync(path.join(evidenceDir,'controls.json'),JSON.stringify({findings,inventory},null,2));
  assert.ok(findings.every(f=>f.status==='PASS'),JSON.stringify(findings.filter(f=>f.status==='FAIL')));
  assert.ok(inventory.every(row=>!row.overflow&&row.controls.every(c=>!c.outside)),'Page or controls overflow viewport');
 } finally { await browser.close(); }
})().catch(error=>{console.error(error);process.exitCode=1;});
