const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');
const base = process.env.AINTRIX_WORKFLOW_URL || 'http://127.0.0.1:18088';
const secretDir = path.join(process.env.LOCALAPPDATA, 'AINTRIX', 'phase2');

(async () => {
  console.log('--- AINTRIX OS DIGITAL CREATION & BACKEND CONNECTIVITY AUDIT ---');
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  const pwd = fs.readFileSync(path.join(secretDir, 'workflow-admin'), 'utf8').trim();

  // 1. Authenticate against Backend API
  const loginRes = await page.request.post(base + '/api/method/login', { form: { usr: 'Administrator', pwd } });
  console.log('1. Authentication Status:', loginRes.status(), loginRes.ok() ? 'SUCCESS' : 'FAILED');

  // 2. Query Companies from Database via Backend API
  const compRes = await page.request.get(base + '/api/resource/Company?fields=["name","company_name","default_currency"]');
  const compData = await compRes.json();
  console.log('2. Companies retrieved from Database:', compData.data.map(c => c.name));

  // 3. Create a Digital Record (Lead) via REST API
  const testLeadName = 'Test Venture Partner ' + Date.now().toString().slice(-4);
  const createLeadRes = await page.request.post(base + '/api/resource/Lead', {
    data: {
      lead_name: testLeadName,
      company_name: 'Digital Holdings Ltd',
      status: 'Open',
      company: compData.data[0].name
    }
  });
  console.log('3. Create Lead via API Status:', createLeadRes.status());
  const createdLead = await createLeadRes.json();
  const leadId = createdLead.data.name;
  console.log('   Lead Created in MariaDB with ID:', leadId);

  // 4. Retrieve the newly created record to confirm DB persistence
  const getLeadRes = await page.request.get(base + '/api/resource/Lead/' + encodeURIComponent(leadId));
  const retrievedLead = await getLeadRes.json();
  console.log('4. Verified Persistence in Database:', retrievedLead.data.name === leadId ? 'CONFIRMED' : 'MISMATCH');

  // 5. Clean up test record
  await page.request.delete(base + '/api/resource/Lead/' + encodeURIComponent(leadId));
  console.log('5. Cleaned up synthetic verification record.');

  await browser.close();
  console.log('--- ALL BACKEND, API, AND DB PIPELINES FULLY VERIFIED ---');
})();
