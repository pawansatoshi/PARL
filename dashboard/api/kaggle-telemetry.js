'use strict';
const {authorized,rpc}=require('./kaggle-outputs')._mission;
const C='competitions.CompetitionApiService',K='kernels.KernelsApiService',COMP='santa-2026',OWNER='pawansatoshi',SLUG='notebookdb19519001';
const DAILY=5,DAY=86400000,DEADLINE='2027-01-28T23:59:00.000Z';
function stamp(v){let n;if(typeof v==='string'&&/T.*(?:Z|[+-]\d\d:\d\d)$/i.test(v))n=Date.parse(v);else if(v&&typeof v==='object'&&/^\d+$/.test(String(v.seconds)))n=Number(v.seconds)*1000+Math.floor(Number(v.nanos||0)/1e6);return Number.isFinite(n)&&n>0?n:null}
const nonneg=v=>(typeof v==='number'||typeof v==='string'&&/^\d+$/.test(v))&&Number.isSafeInteger(Number(v))&&Number(v)>=0?Number(v):null;
const iso=n=>new Date(n).toISOString();
const dayStart=n=>Math.floor(n/DAY)*DAY;
const status=v=>String(v||'').split('.').pop().toUpperCase();
function makeHandler(env=process.env,fetcher=fetch,now=Date.now){
 let cached=null,inflight=null;
 const call=(s,m,b)=>rpc(s,m,b,env,fetcher);
 const comp={competitionName:COMP},kernel={userName:OWNER,kernelSlug:SLUG};
 async function submissions(at){
  let next='',seen=new Set(),refs=new Set(),count=0;const began=Date.now();
  for(let i=0;i<10;i++){
   const j=await call(C,'ListSubmissions',{...comp,pageSize:100,pageToken:next});
   if(!Array.isArray(j.submissions))throw Error('Submission list unavailable');
   for(const s of j.submissions){
    const ref=nonneg(s.ref),date=stamp(s.date);
    if(!ref||date===null)throw Error('Submission identity or timestamp unavailable');
    if(refs.has(ref))continue;refs.add(ref);
    if(date>=dayStart(at)&&date<dayStart(at)+DAY)count++;
   }
   next=j.nextPageToken||'';if(!next)return count;
   if(seen.has(next))throw Error('Repeated page token');seen.add(next);if(Date.now()-began>20000)throw Error('Submission scan time limit');
  }
  throw Error('Submission history incomplete');
 }
 async function notebook(at){
  const m=(await call(K,'GetKernel',kernel)).metadata;
  const version=nonneg(m?.currentVersionNumber);
  if(!version||m.ref!==OWNER+'/'+SLUG)throw Error('Notebook identity unavailable');
  const j=await call(K,'GetKernelSessionStatus',{...kernel,versionLabel:'v'+version});
  const state=status(j.status), flag=k=>typeof m[k]==='boolean'?m[k]:null;
  const gpu=flag('enableGpu'),tpu=flag('enableTpu'),internet=flag('enableInternet');
  const start=stamp(j.executionStartedAt??j.runStartedAt??j.startedAt??j.sessionStartTime??j.startTime);
  const end=stamp(j.executionFinishedAt??j.runFinishedAt??j.finishedAt??j.sessionEndTime??j.endTime);
  const running=state==='RUNNING',finished=['COMPLETE','ERROR','FAILED','CANCELED','CANCELLED'].includes(state);
  const elapsed=start!==null&&start<=at&&(running||finished&&end!==null&&end>=start&&end<=at)?Math.floor(((running?at:end)-start)/1000):null;
  return {version,status:state||'UNKNOWN',gpu,tpu,internet,elapsedSeconds:elapsed,elapsedSource:elapsed===null?null:'Kaggle session timestamp',capSeconds:3600,checkedAt:iso(at)};
 }
 async function load(){
  const at=now(),[s,l,c,k]=await Promise.allSettled([
   submissions(at), call(C,'GetSubmissionLimits',comp),
   call(C,'ListCompetitions',{search:COMP,pageSize:20}),notebook(at)
  ]);
  const entry=c.status==='fulfilled'&&Array.isArray(c.value.competitions)?c.value.competitions.find(x=>x.ref===COMP||typeof x.url==='string'&&x.url.replace(/\/$/,'').endsWith('/'+COMP)):null;
  const deadline=stamp(entry?.deadline);
  const limit=nonneg(entry?.maxDailySubmissions)||DAILY;
  const official=l.status==='fulfilled'?nonneg(l.value.numAllowedNow):null;
  const officialToday=l.status==='fulfilled'?nonneg(l.value.numToday):null;
  const used=s.status==='fulfilled'?s.value:null;
  return {checkedAt:iso(at),resetAt:iso(dayStart(at)+DAY),deadline:deadline?iso(deadline):DEADLINE,deadlineSource:deadline?'Kaggle API':'Published competition timeline',
   submissions:{used,limit,remaining:used===null?null:Math.max(0,limit-used),officialRemaining:official,officialToday,checkedAt:used===null?null:iso(at)},
   kernel:k.status==='fulfilled'?k.value:null};
 }
 return async(req,res)=>{res.setHeader('Cache-Control','private, no-store');res.setHeader('X-Content-Type-Options','nosniff');
  if(req.method!=='POST')return res.status(405).json({error:'POST required'});
  if(!authorized(req,env))return res.status(401).json({error:'Owner access required'});
  try{
   if(cached&&now()-Date.parse(cached.checkedAt)<20000&&dayStart(now())===dayStart(Date.parse(cached.checkedAt)))return res.json(cached);
   if(!inflight)inflight=load().then(x=>{cached=x;return x}).finally(()=>{inflight=null});
   return res.json(await inflight);
  }catch{return res.status(503).json({error:'Kaggle telemetry unavailable'})}
 };
}
module.exports=makeHandler();module.exports.makeHandler=makeHandler;module.exports._test={dayStart,stamp,DEADLINE};
