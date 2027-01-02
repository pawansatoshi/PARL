'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),{createHash}=require('node:crypto');
const {makeHandler,_test:t}=require('../api/kaggle-mission');
const {zip}=require('../api/kaggle-outputs')._test;
const env={PARL_KEY_HASH:createHash('sha256').update('owner').digest('hex'),KAGGLE_API_TOKEN:'mock'};
const target='pawansatoshi/notebookdb19519001', csv=Buffer.from('id,output\n1,2\n'), local={kind:'submit-local',name:'submission.csv',data:csv.toString('base64'),description:'test'}, output={kind:'submit-output',kernel:target+'/5',name:'submission.csv',description:'output'}, push={kind:'push',name:'solver.py',code:'print("test")'};
const meta={ref:target,id:77,title:'notebookdb19519001',currentVersionNumber:5,language:'python',kernelType:'notebook',isPrivate:true,datasetDataSources:['owner/dataset'],competitionDataSources:['santa-2026'],kernelDataSources:['owner/kernel'],modelDataSources:['owner/model/framework/variant/1'],categoryIds:['math']};
function fixture({m=meta,run='COMPLETE',uploadStatus=200,pushError=null,startStatus=200,startBody={token:'mock-upload-token',createUrl:'https://storage.googleapis.com/upload'},uploadFailure=false,createStatus=200}={}){
 const calls=[];let submissions=[],version=5;
 const handler=makeHandler(env,async(url,opts)=>{
  const method=opts.method==='PUT'?'upload':url.split('/').at(-1);let body=typeof opts.body==='string'?JSON.parse(opts.body):null;calls.push({method,body,opts,url});
  if(method==='GetKernel')return Response.json({metadata:{...m,currentVersionNumber:version}});
  if(method==='GetKernelSessionStatus')return Response.json({status:run});
  if(method==='ListSubmissions')return Response.json({submissions});
  if(method==='ListKernelSessionOutput')return Response.json({files:[{fileName:'submission.csv',url:'https://storage.googleapis.com/output'}]});
  if(method==='ListKernelFiles')return Response.json({files:[{name:'submission.csv',size:csv.length,creationDate:'2026-12-28T06:18:23Z'}]});
  if(method==='output')return new Response(csv);
  if(method==='StartSubmissionUpload')return typeof startBody==='string'?new Response(startBody,{status:startStatus}):Response.json(startBody,{status:startStatus});
  if(method==='upload'){if(uploadFailure)throw Error('signed URL secret should never leak');return new Response(null,{status:uploadStatus,headers:uploadStatus>=300&&uploadStatus<400?{Location:'https://127.0.0.1/private'}:{}});}
  if(method==='CreateSubmission'){if(createStatus!==200)return Response.json({message:'private raw error'}, {status:createStatus});submissions=[{ref:123,status:'PENDING',description:body.submissionDescription}];return Response.json({ref:123})}
  if(method==='SaveKernel'){if(pushError)return Response.json({error:pushError});version++;return Response.json({ref:target,versionNumber:version})}
  throw Error('Unexpected mock call '+method)
 });
 async function request(body,authorization='Bearer owner'){const r={code:200,setHeader(){},status(c){this.code=c;return this},json(x){this.body=x;return this}};await handler({method:'POST',headers:{authorization},body},r);return r}
 const prepare=op=>request({action:'prepare',...op});
 const execute=(op,token,confirm=op.kind==='push'?'PUSH AND RUN':'SUBMIT TO SANTA 2026')=>request({action:'execute',...op,token,confirm});
 return {request,prepare,execute,calls,setVersion:v=>version=v,setSubmissions:s=>submissions=s};
}
test('owner authentication precedes all upstream calls',async()=>{const f=fixture();for(const action of ['prepare','execute','submissions','kernel-status','submission-status'])assert.equal((await f.request({action,...local},'Bearer wrong')).code,401);assert.equal(f.calls.length,0)});
test('prepare and cancellation never call write endpoints; explicit confirmation required',async()=>{let f=fixture(),p=await f.prepare(local);assert.equal(p.code,200);assert.equal(f.calls.length,0);assert.equal((await f.execute(local,p.body.token,'NO')).code,400);assert.equal(f.calls.length,0)});
test('local CSV performs official upload and create sequence, returns exact reference; replay rejected',async()=>{let f=fixture(),p=await f.prepare(local),r=await f.execute(local,p.body.token);assert.deepEqual(r.body,{ref:123,status:'ACCEPTED',publicScore:null});assert.deepEqual(f.calls.map(c=>c.method),['ListSubmissions','StartSubmissionUpload','upload','CreateSubmission']);assert.equal(f.calls[1].body.contentLength,csv.length);assert.equal(f.calls[2].opts.method,'PUT');assert.equal(f.calls[2].opts.headers.Authorization,undefined);assert.equal(f.calls[3].body.competitionName,'santa-2026');assert.equal((await f.execute(local,p.body.token)).code,409);assert.equal(f.calls.filter(c=>c.method==='CreateSubmission').length,1)});
test('output submission pins notebook version, refuses other notebooks and binaries',async()=>{let f=fixture();for(const op of [{...output,kernel:target},{...output,kernel:'other/notebook/5'},{...output,name:'parl_v7_basis'}])assert.equal((await f.prepare(op)).code,400);let p=await f.prepare(output),r=await f.execute(output,p.body.token);assert.equal(r.body.ref,123);assert.equal(f.calls.find(c=>c.method==='ListKernelSessionOutput').body.versionLabel,'v5')});
test('file extension and content validation rejects disguised binaries and corrupt archives',()=>{for(const [name,data] of [['x.exe',csv],['x.csv',Buffer.from([0,255,4])],['x.zip',Buffer.from('fake')],['x.zip',zip([{name:'payload.exe',data:csv}])],['x.zip',zip([{name:'../x.csv',data:csv}])]])assert.throws(()=>t.validateFile(name,data));assert.doesNotThrow(()=>t.validateFile('submission.zip',zip([{name:'submission.csv',data:csv}])));assert.doesNotThrow(()=>t.validateFile('submission.csv',csv))});
test('signed token binds exact payload; changed description, forged token and missing confirmation fail closed',async()=>{let f=fixture(),p=await f.prepare(local);assert.equal((await f.execute({...local,description:'changed'},p.body.token)).code,400);assert.equal((await f.execute(local,p.body.token+'x')).code,400);assert.equal((await f.execute(local,null)).code,400);assert.equal(f.calls.length,0)});
test('failed signed upload never creates a submission',async()=>{let f=fixture({uploadStatus:503}),p=await f.prepare(local);assert.equal((await f.execute(local,p.body.token)).code,502);assert.equal(f.calls.some(c=>c.method==='CreateSubmission'),false)});
test('status uses exact ref, hides pending scores, returns official completed score',async()=>{let f=fixture();f.setSubmissions([{ref:123,status:'PENDING',publicScore:'1'},{ref:124,status:'COMPLETE',publicScore:'150937',privateScore:'secret'},{ref:125,status:'ERROR',errorDescription:'invalid'}]);assert.equal((await f.request({action:'submission-status',ref:123})).body.publicScore,null);let completed=(await f.request({action:'submission-status',ref:124})).body;assert.equal(completed.publicScore,'150937');assert.equal(completed.privateScore,undefined);assert.equal((await f.request({action:'submission-status',ref:125})).body.error,'invalid');assert.equal((await f.request({action:'submission-status',ref:126})).body.status,'NOT_VISIBLE')});
test('push preserves all inputs and existing notebook type, CPU only and private, no submit',async()=>{let f=fixture(),p=await f.prepare(push);assert.equal(p.body.version,5);assert.equal(f.calls.some(c=>c.method==='SaveKernel'),false);let r=await f.execute(push,p.body.token);assert.equal(r.body.version,6);let b=f.calls.find(c=>c.method==='SaveKernel').body;for(const k of ['datasetDataSources','competitionDataSources','kernelDataSources','modelDataSources','categoryIds'])assert.deepEqual(b[k],meta[k]);assert.equal(b.id,77);assert.equal(b.slug,target);assert.equal(b.enableGpu,false);assert.equal(b.enableTpu,false);assert.equal(b.enableInternet,false);assert.equal(b.isPrivate,true);assert.equal(b.sessionTimeoutSeconds,3600);assert.equal(JSON.parse(b.text).cells[0].source,push.code);assert.equal(f.calls.some(c=>c.method==='CreateSubmission'),false)});
test('push blocks active job, wrong metadata and changed version',async()=>{let a=fixture({run:'RUNNING'});assert.equal((await a.prepare(push)).code,409);let b=fixture({m:{...meta,competitionDataSources:[]}});assert.equal((await b.prepare(push)).code,409);let f=fixture(),p=await f.prepare(push);f.setVersion(6);assert.equal((await f.execute(push,p.body.token)).code,409);assert.equal(f.calls.some(c=>c.method==='SaveKernel'),false)});
test('kernel status pins version and reports terminal states; validates signed upload hosts',async()=>{let f=fixture({run:'QUEUED'}),r=await f.request({action:'kernel-status',version:5});assert.deepEqual(r.body,{version:5,status:'QUEUED',error:null});assert.equal(f.calls[0].body.versionLabel,'v5');assert.equal(t.uploadHost('https://storage.googleapis.com.evil.test/upload'),false);assert.equal(t.uploadHost('http://storage.googleapis.com/upload'),false)});
test('local ZIP completes mocked submission and script kernel stays script',async()=>{const f=fixture(),op={...local,name:'submission.zip',data:zip([{name:'submission.csv',data:csv}]).toString('base64')},p=await f.prepare(op);assert.equal((await f.execute(op,p.body.token)).body.ref,123);const g=fixture({m:{...meta,kernelType:'script'}}),q=await g.prepare(push);assert.equal((await g.execute(push,q.body.token)).body.version,6);assert.equal(g.calls.find(x=>x.method==='SaveKernel').body.text,push.code)});
test('large valid CSV under local upload cap does not overflow base64 parser',async()=>{const f=fixture(),data=Buffer.from('id,out\n'+'1,2\n'.repeat(630000)),p=await f.prepare({...local,data:data.toString('base64')});assert.equal(p.code,200);assert.equal(f.calls.length,0)});


test('shared unlock validates key without contacting Kaggle',async()=>{let f=fixture();assert.equal((await f.request({action:'auth-check'},'Bearer bad')).code,401);assert.deepEqual((await f.request({action:'auth-check'})).body,{unlocked:true});assert.equal(f.calls.length,0)});


test('official signed upload hosts and known URL field aliases preserve exact URL and token',async()=>{
 for(const [key,url] of [
  ['createUrl','https://www.googleapis.com/upload/storage/v1/b/example/o?upload_id=SECRET%2Babc'],
  ['create_url','https://storage.googleapis.com/upload?signature=SECRET'],
  ['uploadUrl','https://upload.kaggle.com/upload?session=SECRET'],
  ['upload_url','https://example.storage.googleapis.com/file?signature=SECRET'],
  ['createUrl','/api/upload?session=SECRET']
 ]){
  const f=fixture({startBody:{token:'mock-opaque-token',[key]:url},uploadStatus:201});
  const p=await f.prepare(local),r=await f.execute(local,p.body.token);
  assert.equal(r.code,200);assert.equal(r.body.ref,123);
  const put=f.calls.find(c=>c.method==='upload');
  assert.equal(put.url,url.startsWith('/')?'https://www.kaggle.com'+url:url);
  assert.equal(put.opts.redirect,'manual');assert.deepEqual(Object.keys(put.opts.headers),['Content-Length']);
  assert.deepEqual(put.opts.body,csv);assert.equal(put.opts.headers['Content-Length'],String(csv.length));
  const create=f.calls.find(c=>c.method==='CreateSubmission');
  assert.equal(create.body.blobFileTokens,'mock-opaque-token');assert.equal(create.body.competitionName,'santa-2026');
 }
});
test('denies SSRF, URL injection, credentials, unexpected ports and redirects without revealing signed query',async()=>{
 for(const url of [
  'http://storage.googleapis.com/upload','https://localhost/upload?secret=SECRET',
  'https://127.0.0.1/upload?secret=SECRET','https://169.254.169.254/upload','https://[::1]/upload',
  'https://10.0.0.1/upload','https://storage.googleapis.com.evil.test/upload',
  'https://evil.googleapis.com/upload','https://www.googleapis.com@evil.test/upload',
  'https://user:password@storage.googleapis.com/upload','https://storage.googleapis.com:444/upload',
  '//evil.test/upload','https://storage.googleapis.com/upload#SECRET','https://storage.googleapis.com/upload\r\n'
 ]){
  const f=fixture({startBody:{token:'SECRET-token',createUrl:url}}),p=await f.prepare(local),r=await f.execute(local,p.body.token);
  assert.equal(r.code,502,url);assert.match(r.body.error,/host:/);assert.doesNotMatch(r.body.error,/SECRET|password|\/upload/);
  assert.equal(f.calls.some(c=>c.method==='upload'||c.method==='CreateSubmission'),false);
 }
 for(const uploadStatus of [302,307,308,403,503]){
  const f=fixture({uploadStatus}),p=await f.prepare(output),r=await f.execute(output,p.body.token);
  assert.equal(r.code,502);assert.match(r.body.error,new RegExp('HTTP '+uploadStatus));assert.match(r.body.error,/storage.googleapis.com/);
  assert.equal(f.calls.filter(c=>c.method==='upload').length,1);
  assert.equal(f.calls.some(c=>c.method==='CreateSubmission'),false);
 }
});
test('start errors and malformed responses return precise sanitized reasons and never upload',async()=>{
 for(const [startStatus,startBody,expected] of [
  [403,{createUrl:'https://storage.googleapis.com/?secret=SECRET'},/StartSubmissionUpload HTTP 403/],
  [429,{message:'SECRET'},/StartSubmissionUpload HTTP 429/],
  [200,'<html>SECRET</html>',/HTTP 200 returned invalid JSON/],
  [200,{token:'SECRET'},/missing the upload URL/],
  [200,{createUrl:'https://www.googleapis.com/upload?secret=SECRET'},/missing a valid upload token/],
  [200,{token:'SECRET',createUrl:'https://www.googleapis.com/upload',create_url:'https://evil.test/upload'},/conflicting/],
  [200,{token:'SECRET',createUrl:'https://unexpected.test/path?signature=SECRET'},/host: unexpected.test/]
 ]){
  const f=fixture({startStatus,startBody}),p=await f.prepare(local),r=await f.execute(local,p.body.token);
  assert.equal(r.code,502);assert.match(r.body.error,expected);assert.doesNotMatch(r.body.error,/SECRET|signature=/);
  assert.equal(f.calls.some(c=>c.method==='upload'||c.method==='CreateSubmission'),false);
 }
});
test('transport and CreateSubmission failure report phase, never leak upstream error or retry',async()=>{
 for(const [config,expected] of [[{uploadFailure:true},/upload transport failed/],[{createStatus:429},/CreateSubmission HTTP 429/]]){
  const f=fixture(config),p=await f.prepare(local),r=await f.execute(local,p.body.token);
  assert.equal(r.code,502);assert.match(r.body.error,expected);assert.doesNotMatch(r.body.error,/secret|private raw/);
  assert.equal((await f.execute(local,p.body.token)).code,409);
  assert.equal(f.calls.filter(c=>c.method==='CreateSubmission').length,config.createStatus?1:0);
 }
});
