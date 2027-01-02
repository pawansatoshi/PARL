'use strict';
const {rpc,authorized}=require('./kaggle-outputs')._mission;
const C='competitions.CompetitionApiService',COMP='santa-2026',OWNER='pawansatoshi',TTL=90000;
const norm=x=>typeof x==='string'?x.trim().toLowerCase():'';
const integer=x=>typeof x==='number'||typeof x==='string'&&/^\d+$/.test(x)?Number.isSafeInteger(Number(x))&&Number(x)>0?Number(x):null:null;
const score=x=>{let n=Number(x);return x!=null&&String(x).trim()!==''&&Number.isSafeInteger(n)&&n>0&&n<=4096000?n:null};
const complete=x=>String(x.status||'').split('.').pop().toUpperCase()==='COMPLETE';
const iso=x=>typeof x==='string'&&/T.*(?:Z|[+-]\d\d:\d\d)$/.test(x)&&Number.isFinite(Date.parse(x))?new Date(x).toISOString():null;
function leaderboardRows(j){if(!Array.isArray(j?.submissions))throw Error('Unexpected leaderboard');return j.submissions}
function summary(rows,env){
 const verified=norm(env.KAGGLE_USERNAME)===OWNER||rows.some(x=>norm(x.submittedByRef)===OWNER||norm(x.submittedBy)===OWNER);
 // Never expose raw submission metadata, names, IDs or private scores.
 const teams=new Set(rows.filter(x=>norm(x.submittedByRef)===OWNER||norm(x.submittedBy)===OWNER||verified).map(x=>norm(x.teamName)).filter(Boolean));teams.add(OWNER);
 const valid=rows.filter(complete).map(x=>({score:score(x.publicScore),at:iso(x.date)})).filter(x=>x.score!==null);
 const best=valid.length?Math.min(...valid.map(x=>x.score)):null;let previous=Infinity,history=[];
 for(const x of valid.filter(x=>x.at).sort((a,b)=>a.at.localeCompare(b.at)||b.score-a.score)){if(x.score<previous){previous=x.score;history.push(x)}}
 return {verified,teams,best,history:history.slice(-100)};
}
function makeHandler(env=process.env,fetcher=fetch,now=Date.now){let cached=null,inflight=null;
 const call=(method,data)=>rpc(C,method,data,env,fetcher);
 async function load(){
  const checkedAt=new Date(now()).toISOString();
  const submissions=(async()=>{let rows=[],next='',seen=new Set();for(let i=0;i<5;i++){let j=await call('ListSubmissions',{competitionName:COMP,pageSize:100,pageToken:next});if(!Array.isArray(j.submissions))throw Error('Unexpected submissions');rows.push(...j.submissions);next=j.nextPageToken||'';if(!next)return rows;if(seen.has(next))throw Error('Repeated token');seen.add(next)}throw Error('Submission history incomplete')})();
  const competition=call('ListCompetitions',{search:COMP,pageSize:20}).then(j=>(j.competitions||[]).find(x=>norm(x.ref)===COMP||typeof x.url==='string'&&x.url.replace(/\/$/,'').endsWith('/'+COMP))).catch(()=>null);
  const first=call('GetLeaderboard',{competitionName:COMP,pageSize:1000,overridePublic:true,pageToken:''});
  const [rows,comp,initial]=await Promise.allSettled([submissions,competition,first]);
  const s=rows.status==='fulfilled'?summary(rows.value,env):null;
  let result={account:OWNER,best:s?.verified?s.best:null,history:s?.verified?s.history:[],scoreAt:s?.verified?checkedAt:null,scores:[],rank:null,teamCount:null,rankSource:null,boardAt:null,stale:false};
  const c=comp.status==='fulfilled'?comp.value:null;
  if(c){result.teamCount=integer(c.teamCount);if(s?.verified&&integer(c.userRank)&&(!result.teamCount||c.userRank<=result.teamCount)){result.rank=integer(c.userRank);result.rankSource='Kaggle authenticated account'}}
  if(initial.status==='fulfilled'){
   try{let page=initial.value,list=leaderboardRows(page),next=page.nextPageToken||'',seen=new Set(),count=0,rank=null,matched=0;const ids=new Set();
    result.scores=list.slice(0,4).map(x=>score(x.score)).filter(x=>x!==null);if(result.scores.length!==4)throw Error('Invalid top four');result.boardAt=checkedAt;
    // Use exact team name (from authenticated submissions) or username, never score matching.
    const consume=items=>{for(const x of items){const id=integer(x.teamId);if(id&&ids.has(id))continue;if(id)ids.add(id);count++;if(s?.verified&&s.teams.has(norm(x.teamName))){rank=count;matched++}}};
    consume(list);let pages=1;const start=now();
    while(!result.rank&&next&&pages<10&&now()-start<15000&&!seen.has(next)){
      seen.add(next);page=await call('GetLeaderboard',{competitionName:COMP,pageSize:1000,overridePublic:true,pageToken:next});consume(leaderboardRows(page));next=page.nextPageToken||'';pages++;
    }
    if(!next&&count>=4&&(!result.teamCount||count>=result.teamCount))result.teamCount=count;
    if(!result.rank&&matched===1&&(!next||rank!==null)){result.rank=rank;result.rankSource='Exact leaderboard team match'}
   }catch{/* Preserve authenticated rank and validated top four if scan is incomplete. */}
  }
  if(!result.scoreAt&&cached?.scoreAt){result.best=cached.best;result.history=cached.history;result.scoreAt=cached.scoreAt;result.stale=true}
  if(!result.boardAt&&cached?.boardAt){result.scores=cached.scores;result.boardAt=cached.boardAt;result.stale=true}
  if(!result.rank&&cached?.rank){result.rank=cached.rank;result.rankSource=cached.rankSource;result.rankAt=cached.rankAt;result.stale=true}else if(result.rank)result.rankAt=checkedAt;
  if(!result.teamCount&&cached?.teamCount){result.teamCount=cached.teamCount;result.stale=true}
  if(!result.scoreAt||!result.boardAt)result.stale=true;
  return {...result,checkedAt};
 }
 return async(req,res)=>{res.setHeader('Cache-Control','no-store');const force=req.method==='POST';if(req.method!=='GET'&&!force)return res.status(405).json({error:'GET required'});if(force&&!authorized(req,env))return res.status(401).json({error:'Owner access required'});try{
  if(!force&&cached&&now()-Date.parse(cached.checkedAt)<TTL)return res.json(cached);
  if(!inflight)inflight=load().then(x=>{cached=x;return x}).finally(()=>{inflight=null});
  return res.json(await inflight);
 }catch{return res.status(503).json({error:'Kaggle temporarily unavailable'})}};
}
module.exports=makeHandler();module.exports.makeHandler=makeHandler;module.exports._test={summary,score,iso};
