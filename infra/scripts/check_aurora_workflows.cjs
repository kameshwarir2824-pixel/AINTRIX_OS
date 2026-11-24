const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {spawnSync} = require('node:child_process');
const {request} = require('playwright');
const root = path.resolve(__dirname,'../..');
const privateDir = process.env.AINTRIX_PHASE2_SECRET_DIR || path.join(process.env.LOCALAPPDATA,'AINTRIX/phase2');
const output = path.join(privateDir,'aurora-controls','workflows',new Date().toISOString().replace(/[:.]/g,'-'));
const suites = [
 'check_governance_boundaries.cjs','check_finance_governance.cjs','check_authority_governance.cjs',
 'check_signing_governance.cjs','check_agreement_lifecycle.cjs','check_funding_governance.cjs',
 'check_commercial_governance.cjs','check_operations_governance.cjs','check_enterprise_governance.cjs',
 'check_organization.cjs','check_kpi_periods.cjs','check_integrated_reports.cjs',
 'check_financial_import.cjs','check_counterparty_portal.cjs','check_phase2_background_export.cjs',
 'check_commercial_lab.cjs','check_budget_scenario.cjs','check_accounting_lab.cjs','check_command_centre.cjs','check_import_completion.cjs',
];
(async()=>{
 fs.mkdirSync(output,{recursive:true});
 const api=await request.newContext({baseURL:'http://127.0.0.1:18088',timeout:120000});
 try {
  assert.equal((await api.post('/api/method/login',{form:{usr:'Administrator',pwd:fs.readFileSync(path.join(privateDir,'workflow-admin'),'utf8').trim()}})).status(),200);
  const identity=(await (await api.get('/api/method/aintrix_os.lab_reporting.environment_identity')).json()).message;
  assert.equal(identity.site,'aintrix-phase2-workflow.localhost');assert.equal(identity.baseline_distinct,true);
 }finally{await api.dispose();}
 const requested=process.argv.slice(2);
 const selected=requested.length ? suites.filter(name=>requested.includes(name)) : suites;
 assert.ok(selected.length>0&&(!requested.length||selected.length===requested.length),'Unknown suite selection');
 const results=[];
 // Sequential: suites create synthetic records and must not race each other.
 for(const suite of selected){
  console.log('RUN',suite);const start=Date.now();
  const child=spawnSync(process.execPath,[path.join(__dirname,suite)],{cwd:root,env:{...process.env,AINTRIX_PHASE2_SECRET_DIR:privateDir},encoding:'utf8',timeout:300000,maxBuffer:12*1024*1024,windowsHide:true});
  fs.writeFileSync(path.join(output,suite+'.log'),(child.stdout||'')+'\n'+(child.stderr||''));
  const record={suite,status:child.status===0?'PASS':'FAIL',exitCode:child.status,seconds:Math.round((Date.now()-start)/1000),error:child.error?.message};results.push(record);
  fs.writeFileSync(path.join(output,'results.json'),JSON.stringify(results,null,2));console.log(record.status,suite,record.seconds+'s');
 }
 console.log('Evidence',output);
 assert.ok(results.every(row=>row.status==='PASS'),'Workflow failures remain; inspect private evidence logs');
})().catch(error=>{console.error(error);process.exitCode=1;});
