'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),{createHash}=require('node:crypto');
const {makeHandler}=require('../api/kaggle-telemetry');
const {observe,weekStart,duration}=require('../telemetry');
const now=Date.parse('2027-01-02T09:00:00Z'),env={PARL_KEY_HASH:createHash('sha256').update('owner').digest('hex'),KAGGLE_API_TOKEN:'mock'};
function fixture({bad=false,noTimes=false,partial=false}={}){
 const calls=[];const h=makeHandler(env,async(url,options)=>{
  const method=url.split('/').pop(),b=JSON.parse(options.body);calls.push({method,b});
  if(method==='ListSubmissions'){
   if(bad)return Response.json({message:'rate limited'},{status:429});
   if(b.pageToken)return Response.json({submissions:[{ref:2,date:'2027-01-02T00:00:00Z',status:'PENDING'},{ref:4,date:'2027-01-01T23:59:59Z'}]});
   return Response.json({submissions:[{ref:1,date:'2027-01-02T01:00:00Z',status:'ERROR'},{ref:2,date:'2027-01-02T00:00:00Z',status:'PENDING'},{ref:3,date:'2027-01-02T03:00:00Z',status:'COMPLETE'}],nextPageToken:'next'});
  }
  if(method==='GetSubmissionLimits')return Response.json({numToday:3,numAllowedNow:2});
  if(method==='ListCompetitions')return Response.json({competitions:partial?[]:[{ref:'santa-2026',deadline:'2027-01-28T23:59:00Z',maxDailySubmissions:5}]});
  if(method==='GetKernel')return Response.json({metadata:{ref:'pawansatoshi/notebookdb19519001',currentVersionNumber:8,enableGpu:false,enableTpu:false,enableInternet:false}});
  if(method==='GetKernelSessionStatus')return Response.json({status:'RUNNING',...(noTimes?{}:{startedAt:'2027-01-02T08:40:00Z'})});
  throw Error('Unexpected operation');
 },()=>now);
 async function request(authorization='Bearer owner'){let r={code:200,setHeader(){},status(c){this.code=c;return this},json(b){this.body=b;return this}};await h({method:'POST',headers:{authorization}},r);return r}
 return {request,calls};
}
test('auth before any Kaggle access',async()=>{const f=fixture();assert.equal((await f.request('Bearer invalid')).code,401);assert.equal(f.calls.length,0)});
test('UTC day boundary, all statuses, deduplicated paginated live count and actual kernel flags',async()=>{const f=fixture(),r=await f.request();assert.equal(r.code,200);assert.equal(r.body.submissions.used,3);assert.equal(r.body.submissions.remaining,2);assert.equal(r.body.submissions.officialRemaining,2);assert.equal(r.body.resetAt,'2027-01-03T00:00:00.000Z');assert.equal(r.body.deadline,'2027-01-28T23:59:00.000Z');assert.equal(r.body.deadlineSource,'Kaggle API');assert.deepEqual(r.body.kernel,{version:8,status:'RUNNING',gpu:false,tpu:false,internet:false,elapsedSeconds:1200,elapsedSource:'Kaggle session timestamp',capSeconds:3600,checkedAt:'2027-01-02T09:00:00.000Z'});assert.equal(f.calls.find(x=>x.method==='GetKernelSessionStatus').b.versionLabel,'v8');assert.equal(f.calls.filter(x=>x.method==='ListSubmissions').length,2);assert.ok(f.calls.every(x=>!['CreateSubmission','StartSubmissionUpload','SaveKernel'].includes(x.method)))});
test('no guessed count/runtime when API incomplete; published deadline fallback',async()=>{let r=await fixture({bad:true,noTimes:true,partial:true}).request();assert.equal(r.body.submissions.used,null);assert.equal(r.body.submissions.remaining,null);assert.equal(r.body.kernel.elapsedSeconds,null);assert.equal(r.body.deadlineSource,'Published competition timeline')});
test('observed runtime excludes queues, gaps, duplicate polls and version transitions, resets Monday UTC',()=>{const sample=(at,status='RUNNING',version=1)=>({checkedAt:at,status,version,gpu:false,tpu:false});let s=observe(null,sample('2027-01-02T01:00:00Z','QUEUED'));s=observe(s,sample('2027-01-02T01:01:00Z'));assert.equal(s.total.CPU,0);s=observe(s,sample('2027-01-02T01:02:00Z'));assert.equal(s.total.CPU,60);s=observe(s,sample('2027-01-02T01:02:00Z'));assert.equal(s.total.CPU,60);s=observe(s,sample('2027-01-02T02:00:00Z'));assert.equal(s.total.CPU,60);s=observe(s,sample('2027-01-02T02:01:00Z','RUNNING',2));assert.equal(s.run,0);s=observe(s,sample('2027-01-04T00:01:00Z'));assert.equal(s.total.CPU,0);assert.equal(weekStart(Date.parse('2027-01-02T02:00:00Z')),Date.parse('2026-12-28T00:00:00Z'));assert.equal(duration(90061,true),'1d 1h 1m 01s')});
