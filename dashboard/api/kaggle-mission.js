'use strict';
const {createHash,createHmac,randomBytes,timingSafeEqual}=require('node:crypto');
const {inflateRawSync}=require('node:zlib');
const {authorized,kernelRef,safeName,rpc,listing,bytes,crc}=require('./kaggle-outputs')._mission;
const TARGET='pawansatoshi/notebookdb19519001', COMP='santa-2026';
const K='kernels.KernelsApiService',C='competitions.CompetitionApiService';
const UPLOAD=3*1024*1024, OUTPUT=4*1024*1024, CODE=512*1024, ZIP_EXPANDED=16*1024*1024;
const fail=(status,message)=>Object.assign(new Error(message),{status});
const digest=v=>createHash('sha256').update(v).digest('hex');
const int=v=>(typeof v==='number'||typeof v==='string'&&/^\d+$/.test(v))&&Number.isSafeInteger(Number(v))&&Number(v)>0?Number(v):null;
const utf8=b=>{try{return new TextDecoder('utf-8',{fatal:true}).decode(b)}catch{throw fail(400,'File must contain valid UTF-8 text')}};
function csv(b){let s=utf8(b);if(!s.trim()||/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/.test(s)||!s.split(/\r?\n/,1)[0].includes(','))throw fail(400,'CSV must be nonempty UTF-8 comma-separated text');}
function archive(b){
  // Parse central directory and verify each local entry, CRC and bounded expansion.
  let end=-1;for(let i=b.length-22;i>=Math.max(0,b.length-65557);i--)if(b.readUInt32LE(i)===0x06054b50&&i+22+b.readUInt16LE(i+20)===b.length){end=i;break}
  if(end<0)throw fail(400,'Invalid ZIP archive');
  const entries=b.readUInt16LE(end+10),size=b.readUInt32LE(end+12),offset=b.readUInt32LE(end+16);
  if(!entries||entries>10||b.readUInt16LE(end+4)||b.readUInt16LE(end+6)||b.readUInt16LE(end+8)!==entries||offset+size!==end)throw fail(400,'ZIP must contain 1–10 CSV files, without split or ZIP64 archives');
  let p=offset,total=0;const names=new Set();
  for(let i=0;i<entries;i++){
    if(p+46>end||b.readUInt32LE(p)!==0x02014b50)throw fail(400,'Invalid ZIP directory');
    const flags=b.readUInt16LE(p+8),method=b.readUInt16LE(p+10),checksum=b.readUInt32LE(p+16),compressed=b.readUInt32LE(p+20),expanded=b.readUInt32LE(p+24),nl=b.readUInt16LE(p+28),xl=b.readUInt16LE(p+30),cl=b.readUInt16LE(p+32),local=b.readUInt32LE(p+42);
    if(p+46+nl+xl+cl>end||local+30>offset||!nl||(flags&1)||![0,8].includes(method))throw fail(400,'Unsupported ZIP entry');
    const name=utf8(b.subarray(p+46,p+46+nl));if(!safeName(name)||!/^[-\w .()+]+\.csv$/i.test(name)||names.has(name.toLowerCase()))throw fail(400,'ZIP may contain only unique CSV files at its root');names.add(name.toLowerCase());
    if(b.readUInt32LE(local)!==0x04034b50||b.readUInt16LE(local+6)!==flags||b.readUInt16LE(local+8)!==method)throw fail(400,'Invalid ZIP local header');
    const lnl=b.readUInt16LE(local+26),lxl=b.readUInt16LE(local+28),start=local+30+lnl+lxl;
    if(start+compressed>offset||utf8(b.subarray(local+30,local+30+lnl))!==name||!expanded||(total+=expanded)>ZIP_EXPANDED)throw fail(400,'ZIP entry exceeds safe bounds');
    let data;try{data=method===0?b.subarray(start,start+compressed):inflateRawSync(b.subarray(start,start+compressed),{maxOutputLength:expanded})}catch{throw fail(400,'Invalid compressed CSV')}
    if(data.length!==expanded||crc(data)!==checksum)throw fail(400,'ZIP checksum or size mismatch');csv(data);p+=46+nl+xl+cl;
  }
  if(p!==end)throw fail(400,'Invalid ZIP directory length');
}
function decode(s,max){if(typeof s!=='string'||!s.length||s.length>Math.ceil(max/3)*4||s.length%4!==0||!/^[A-Za-z0-9+/]*={0,2}$/.test(s))throw fail(400,'Invalid or oversized base64 file');let b=Buffer.from(s,'base64');if(!b.length||b.length>max||b.toString('base64')!==s)throw fail(400,'Invalid or oversized file');return b}
function validateFile(name,b){if(!safeName(name)||name.includes('/')||! /\.(csv|zip)$/i.test(name))throw fail(400,'Only CSV or ZIP submissions are allowed');if(!b.length||b.length>OUTPUT)throw fail(413,'Submission exceeds file size limit');if(/\.csv$/i.test(name))csv(b);else archive(b)}
function input(body){const action=body.kind;
 if(action==='submit-output'){const ref=kernelRef(body.kernel);if(ref.owner+'/'+ref.slug!==TARGET||!ref.version||!safeName(body.name)||! /\.csv$/i.test(body.name)||body.name.includes('/'))throw fail(400,'Select a CSV from an explicit version of the PARL notebook');return {kind:action,kernel:TARGET+'/'+ref.version,name:body.name,description:description(body.description)}}
 if(action==='submit-local'){const data=decode(body.data,UPLOAD);validateFile(body.name,data);return {kind:action,name:body.name,data:body.data,description:description(body.description)}}
 if(action==='push'){if(typeof body.code!=='string'||!body.code.trim()||Buffer.byteLength(body.code)>CODE||/[\x00-\x08\x0B\x0C\x0E-\x1F]/.test(body.code))throw fail(400,'Provide a nonempty UTF-8 Python script (512 KiB maximum)');if(body.name&&(!safeName(body.name)||body.name.includes('/')||! /\.py$/i.test(body.name)))throw fail(400,'Only .py solver files are allowed');return {kind:action,name:body.name||'solver.py',code:body.code}}
 throw fail(400,'Unsupported mission operation')
}
function description(v){if(v==null)return '';if(typeof v!=='string'||v.length>160||/[\x00-\x1F]/.test(v))throw fail(400,'Description must be at most 160 characters, single line');return v.trim()}
function sign(obj,key){const payload=Buffer.from(JSON.stringify(obj)).toString('base64url');return payload+'.'+createHmac('sha256',key).update(payload).digest('hex')}
function verify(token,key,op){if(typeof token!=='string'||token.length>2048)throw fail(400,'Confirmation required');const [p,s,...rest]=token.split('.');if(rest.length||!p||! /^[a-f0-9]{64}$/.test(s||''))throw fail(400,'Invalid confirmation');const actual=createHmac('sha256',key).update(p).digest('hex');if(!timingSafeEqual(Buffer.from(s,'hex'),Buffer.from(actual,'hex')))throw fail(400,'Invalid confirmation');let j;try{j=JSON.parse(Buffer.from(p,'base64url').toString())}catch{throw fail(400,'Invalid confirmation')};if(j.exp<Date.now()||j.h!==digest(JSON.stringify(op))||! /^[a-f0-9]{24}$/.test(j.n||''))throw fail(400,'Confirmation expired or inputs changed');return j}
function status(s){return String(s||'').split('.').pop().toUpperCase()}
function submissionView(s){return {ref:int(s.ref),status:status(s.status)||'UNKNOWN',publicScore:status(s.status)==='COMPLETE'&&s.publicScore!=null?String(s.publicScore).slice(0,64):null,description:typeof s.description==='string'?s.description.slice(0,300):'',error:typeof s.errorDescription==='string'?s.errorDescription.slice(0,300):null,date:s.date||null,fileName:s.fileName||null}}
// Only the competition API may supply the destination. Never accept caller URLs,
 // forward Kaggle credentials, or follow redirects to arbitrary hosts.
const UPLOAD_ORIGINS=new Set(['storage.googleapis.com','www.googleapis.com','upload.kaggle.com','www.kaggle.com','kaggle.com','kaggleusercontent.com']);
function parseUploadUrl(value){
 if(typeof value!=='string'||!value||value.length>16384||/[\u0000-\u0020\u007f\\]/.test(value))return null;
 try{
  // Allow an origin-relative path only on Kaggle itself; reject protocol-relative URLs.
  if(value.startsWith('/')&&!value.startsWith('//'))return new URL(value,'https://www.kaggle.com');
  if(!/^https?:\/\//i.test(value))return null;
  return new URL(value);
 }catch{return null}
}
function publicHost(url){return url&&/^[a-z0-9.\-]{1,253}$/i.test(url.hostname)?url.hostname:'unparseable'}
function uploadHost(value){
 const u=parseUploadUrl(value);
 if(!u||u.protocol!=='https:'||u.username||u.password||u.port||u.hash)return false;
 // Google owns the DNS for these exact endpoints / virtual-hosted GCS buckets.
 // No wildcard googleapis.com, IP literals, local hosts or arbitrary origins.
 return UPLOAD_ORIGINS.has(u.hostname)||u.hostname.endsWith('.storage.googleapis.com')||u.hostname.endsWith('.kaggleusercontent.com');
}
function uploadDestination(start){
 if(!start||typeof start!=='object'||Array.isArray(start))throw fail(502,'Kaggle StartSubmissionUpload returned an unexpected response');
 const values=['createUrl','create_url','uploadUrl','upload_url'].filter(k=>Object.hasOwn(start,k)&&start[k]!=null&&start[k]!=='').map(k=>start[k]);
 if(!values.length)throw fail(502,'Kaggle StartSubmissionUpload response is missing the upload URL (createUrl/create_url)');
 if(values.some(v=>typeof v!=='string'||v!==values[0]))throw fail(502,'Kaggle StartSubmissionUpload returned conflicting or non-string upload URLs');
 const url=values[0],parsed=parseUploadUrl(url);
 if(!uploadHost(url))throw fail(502,'Kaggle StartSubmissionUpload rejected upload destination (host: '+publicHost(parsed)+')');
 if(typeof start.token!=='string'||!start.token.trim()||start.token.length>16384)throw fail(502,'Kaggle StartSubmissionUpload response is missing a valid upload token (host: '+publicHost(parsed)+')');
 return {url:url.startsWith('/')?parsed.href:url,host:parsed.hostname,token:start.token};
}
async function putSubmission(destination,data,fetcher){
 let response;
 try{response=await fetcher(destination.url,{method:'PUT',body:data,headers:{'Content-Length':String(data.length)},redirect:'manual',signal:AbortSignal.timeout(25000)})}
 catch{throw fail(502,'Kaggle file upload transport failed (host: '+destination.host+'); CreateSubmission was not called')}
 // Kaggle CLI only accepts HTTP 200 or 201 as completed uploads. A GCS 308
 // means incomplete/resumable, not a completed file. Never submit it or follow it.
 if(![200,201].includes(response.status))throw fail(502,'Kaggle file upload HTTP '+response.status+' (host: '+destination.host+'); CreateSubmission was not called');
}
function metadata(m){
 if(!m||m.ref!==TARGET||!int(m.id)||!int(m.currentVersionNumber)||typeof m.title!=='string'||m.title.length<5||String(m.language).toLowerCase()!=='python'||!['script','notebook'].includes(String(m.kernelType).toLowerCase()))throw fail(409,'Cannot safely identify existing Python notebook metadata');
 const arrays={};for(const k of ['datasetDataSources','competitionDataSources','kernelDataSources','modelDataSources','categoryIds']){let v=m[k]??[];if(!Array.isArray(v)||v.some(x=>typeof x!=='string')||v.length>100)throw fail(409,'Unsupported existing notebook metadata');arrays[k]=v}
 if(!arrays.competitionDataSources.includes(COMP))throw fail(409,'Existing Santa competition input is not verified; refusing to modify notebook');
 return {id:int(m.id),slug:TARGET,newTitle:m.title,language:'python',kernelType:String(m.kernelType).toLowerCase(),isPrivate:true,enableGpu:false,enableTpu:false,enableInternet:false,sessionTimeoutSeconds:3600,...arrays,...(typeof m.dockerImage==='string'&&m.dockerImage?{dockerImage:m.dockerImage}:{})}
}
function makeHandler(env=process.env,fetcher=fetch){
 const used=new Map();
 const call=(svc,method,data)=>rpc(svc,method,data,env,fetcher);
 const get=()=>call(K,'GetKernel',{userName:'pawansatoshi',kernelSlug:'notebookdb19519001'});
 const kernelStatus=async version=>{let j=await call(K,'GetKernelSessionStatus',{userName:'pawansatoshi',kernelSlug:'notebookdb19519001',...(version?{versionLabel:'v'+version}:{})});return {version,status:status(j.status)||'UNKNOWN',error:typeof j.failureMessage==='string'?j.failureMessage.slice(0,300):null}};
 const submissions=async()=>{let rows=[],next='',seen=new Set();for(let i=0;i<3;i++){let j=await call(C,'ListSubmissions',{competitionName:COMP,pageSize:100,pageToken:next});if(!Array.isArray(j.submissions))throw fail(502,'Unexpected submission history');rows.push(...j.submissions.map(submissionView));next=j.nextPageToken||'';if(!next||seen.has(next))break;seen.add(next)}return rows};
 const pushPreflight=async()=>{let m=(await get()).metadata;let settings=metadata(m),version=int(m.currentVersionNumber),state=await kernelStatus(version);if(!['COMPLETE','ERROR','CANCELLED','CANCELED','FAILED'].includes(state.status))throw fail(409,'Latest notebook is not confirmed idle: '+state.status);return {settings,version}};
 return async(req,res)=>{res.setHeader('Cache-Control','private, no-store');res.setHeader('X-Content-Type-Options','nosniff');try{
 if(req.method!=='POST')throw fail(405,'POST required');if(!authorized(req,env))throw fail(401,'Owner access key required');const body=typeof req.body==='string'?JSON.parse(req.body):req.body||{};
 if(body.action==='auth-check')return res.json({unlocked:true});
 if(body.action==='submissions'){const rows=await submissions();return res.json({submissions:rows.slice(0,20)})}
 if(body.action==='submission-status'){const ref=int(body.ref);if(!ref)throw fail(400,'Submission reference required');const s=(await submissions()).find(x=>x.ref===ref);return res.json(s||{ref,status:'NOT_VISIBLE',publicScore:null})}
 if(body.action==='kernel-status'){let version=body.version==null?int((await get()).metadata?.currentVersionNumber):int(body.version);if(!version)throw fail(400,'Invalid notebook version');return res.json(await kernelStatus(version))}
 if(!['prepare','execute'].includes(body.action))throw fail(400,'Unsupported action');
 const op=input(body);
 if(body.action==='prepare'){let version=null;if(op.kind==='push')version=(await pushPreflight()).version;
 return res.json({token:sign({h:digest(JSON.stringify(op)),exp:Date.now()+120000,n:randomBytes(12).toString('hex'),version},env.PARL_KEY_HASH),version,kind:op.kind,target:op.kind==='push'?TARGET:COMP})}
 if(body.confirm!== (op.kind==='push'?'PUSH AND RUN':'SUBMIT TO SANTA 2026'))throw fail(400,'Explicit confirmation required');
 const ticket=verify(body.token,env.PARL_KEY_HASH,op);for(const [n,expiry] of used)if(expiry<Date.now())used.delete(n);if(used.has(ticket.n))throw fail(409,'Already attempted; refresh status rather than retry');if(used.size>=500)throw fail(429,'Busy; retry later');used.set(ticket.n,ticket.exp);
 if(op.kind==='push'){
 let {settings,version}=await pushPreflight();if(version!==ticket.version)throw fail(409,'Notebook version changed; review before a new push');
 const code=settings.kernelType==='notebook'?JSON.stringify({nbformat:4,nbformat_minor:5,metadata:{kernelspec:{display_name:'Python 3',language:'python',name:'python3'}},cells:[{cell_type:'code',id:'parl-solver',metadata:{},source:op.code,outputs:[],execution_count:null}]}):op.code;
 const j=await call(K,'SaveKernel',{...settings,text:code});if(j.error||['invalidTags','invalidDatasetSources','invalidCompetitionSources','invalidKernelSources','invalidModelSources'].some(k=>j[k]?.length))throw fail(502,'Kaggle reported a push or source validation error; check notebook version before retrying');
 const v=int(j.versionNumber);if(!v||v<=version||j.ref&&j.ref!==TARGET)throw fail(502,'Push result uncertain; refresh notebook status before retrying');return res.json({version:v,status:'ACCEPTED',target:TARGET})
 }
 const marker='[PARL '+ticket.n+']';const prior=(await submissions()).find(s=>s.description.includes(marker));if(prior)return res.json(prior);
 let data;if(op.kind==='submit-local')data=decode(op.data,UPLOAD);else{const ref=kernelRef(op.kernel);const file=(await listing(ref,env,fetcher)).find(f=>f.name===op.name);if(!file)throw fail(404,'Pinned output no longer exists');data=await bytes(file,fetcher)}
 validateFile(op.name,data);
 const start=await call(C,'StartSubmissionUpload',{competitionName:COMP,fileName:op.name,contentLength:data.length,lastModifiedEpochSeconds:Math.floor(Date.now()/1000)});
 const destination=uploadDestination(start);
 await putSubmission(destination,data,fetcher);
 const j=await call(C,'CreateSubmission',{competitionName:COMP,blobFileTokens:destination.token,submissionDescription:[op.description,marker].filter(Boolean).join(' ')});
 const ref=int(j.ref);if(!ref)throw fail(502,'Submission result uncertain; refresh submissions before retrying');return res.json({ref,status:'ACCEPTED',publicScore:null})
 }catch(e){return res.status(e.status||502).json({error:e.status?e.message:'Request failed or outcome uncertain; refresh status before retrying'})}}
}
module.exports=makeHandler();module.exports.makeHandler=makeHandler;module.exports._test={validateFile,archive,csv,input,metadata,sign,verify,uploadHost,uploadDestination};


