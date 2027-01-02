const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const base='http://parl.test',at='2027-01-02T06:30:15Z',overview={account:'pawansatoshi',best:150937,scoreAt:at,rank:120,rankAt:at,teamCount:8000,scores:[117976,117977,118876,119026],boardAt:at,checkedAt:at,history:[{score:150965,at:'2026-12-29T00:00:00Z'},{score:150937,at}],stale:false};
test('mocked responsive browser, shared unlock, live overview, and cancel-only flow',{skip:process.env.PARL_BROWSER_TEST!=='1'?'Set PARL_BROWSER_TEST=1 with Playwright Chromium installed':false},async()=>{
 const {chromium}=require('playwright');
 const browser=await chromium.launch({...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),headless:true,args:['--no-sandbox']});let writes=0;const errors=[];
 try{for(const width of [360,390,430,1280,1440,1920]){
  const page=await browser.newPage({viewport:{width,height:850}});page.on('pageerror',e=>errors.push(e.message));await page.route('**/*',async route=>{let u=new URL(route.request().url()),p=u.pathname;const json=x=>route.fulfill({json:x});
   if(u.hostname!=='parl.test')return json({workflow_runs:[]});
   if(p==='/api/kaggle-overview')return json(overview);
   if(p==='/api/kaggle-telemetry')return json({checkedAt:at,resetAt:'2027-01-03T00:00:00Z',deadline:'2027-01-28T23:59:00Z',deadlineSource:'Kaggle API',submissions:{used:3,limit:5,remaining:2,officialRemaining:2,officialToday:3,checkedAt:new Date().toISOString()},kernel:{version:5,status:'COMPLETE',gpu:false,tpu:false,internet:false,elapsedSeconds:1200,checkedAt:at}});
   if(p==='/api/report')return route.fulfill({status:503});
   if(p==='/api/kaggle-mission'){const b=route.request().postDataJSON();if(b.action==='execute'){writes++;return route.fulfill({status:500})}if(b.action==='auth-check')return json({unlocked:true});if(b.action==='submissions')return json({submissions:[{ref:1,status:'COMPLETE',publicScore:'150937',date:at,fileName:'submission.csv'}]});if(b.action==='kernel-status')return json({version:5,status:'COMPLETE'});if(b.action==='prepare')return json({token:'mock',version:5,target:b.kind==='push'?'pawansatoshi/notebookdb19519001':'santa-2026'});}
   if(p==='/api/kaggle-outputs'){const b=route.request().postDataJSON();if(b.action==='list')return json({kernel:'pawansatoshi/notebookdb19519001/5',files:[{name:'submission.csv',version:5,size:2470963,generatedAt:at,timeSource:'kaggle-created'},{name:'parl_v7_basis',version:5,size:61536,generatedAt:at,timeSource:'kaggle-created'}]});if(b.action==='drive-check')return json({result:'Drive OAuth and private folder verified'});}
   const file=p==='/'?'index.html':p.slice(1);const data=fs.readFileSync(path.join(__dirname,'..',file));return route.fulfill({body:data,contentType:file.endsWith('.js')?'application/javascript':file.endsWith('.css')?'text/css':'text/html'});
  });
  await page.goto(base+'/#overview');await page.getByText('150,937',{exact:true}).first().waitFor();assert.ok(await page.getByText('#120 / 8,000',{exact:true}).isVisible());
  const check=async()=>{let m=await page.evaluate(()=>({scroll:document.documentElement.scrollWidth,view:innerWidth,short:[...document.querySelectorAll('button')].filter(x=>x.getClientRects().length&&x.getBoundingClientRect().height<43.9).map(x=>x.id||x.textContent)}));assert.ok(m.scroll<=m.view+1,'overflow '+width+' '+m.scroll);assert.deepEqual(m.short,[],'small buttons '+width)};
  await page.getByRole('heading',{name:'Quotas, Limits & Compute Telemetry'}).waitFor();await check();await page.getByRole('link',{name:'Kaggle outputs'}).click();assert.equal(await page.getByRole('heading',{name:'Upload & run solver'}).isVisible(),false);
  await page.getByLabel('PARL access key').fill('mock-owner');await page.getByRole('button',{name:'Unlock',exact:true}).click();await page.getByText('Unlocked',{exact:true}).waitFor();await page.locator('#mission-run-badge').filter({hasText:'v5 · COMPLETE'}).waitFor();await page.getByText('Used today: 3 / 5',{exact:true}).waitFor();await page.getByRole('link',{name:'Overview',exact:true}).click();await page.getByText('Used today: 3 / 5',{exact:true}).waitFor();await check();await page.getByRole('link',{name:'Kaggle outputs'}).click();await page.getByRole('button',{name:'Fetch Latest Outputs'}).click();await page.getByText(/2.47 MB/).waitFor();
  assert.ok(await page.getByText(/2 Jan 2027, 12:00:15 PM IST/).first().isVisible());await check();
  await page.getByRole('button',{name:'Submit latest submission.csv to Santa 2026'}).click();await page.getByRole('button',{name:'Confirm Submit to Santa 2026'}).waitFor();await page.getByRole('button',{name:'Cancel',exact:true}).click();
  await page.getByLabel('Or paste Python code').fill('print(1)');await page.getByRole('button',{name:'Review Push & Run on Kaggle'}).click();await page.getByRole('button',{name:'Confirm Push & Run'}).waitFor();await page.getByRole('button',{name:'Cancel',exact:true}).click();await check();
  await page.close();console.log('Viewport '+width+'px: Overview + 3-step owner workflow passed');
 }}finally{await browser.close()}assert.equal(writes,0);assert.deepEqual(errors,[]);
});

