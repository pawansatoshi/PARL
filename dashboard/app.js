const $=s=>document.querySelector(s), k='https://www.kaggle.com/competitions/santa-2026', f='https://frontieror-challenge.com',p='https://proximityprize.org',repo='https://github.com/pawansatoshi/PARL'
const campaigns=[
['elf','02','Elf Calculator','Kaggle · Santa 2026','Minimize arithmetic instructions across 1,000 puzzles. Each accepted program must pass independent replay.','Active solver','2027-01-28T23:59Z',[['Entry closes','2027-01-21T23:59Z'],['Final submission','2027-01-28T23:59Z']],{'Submit on Kaggle':k+'/submit','Leaderboard':k+'/leaderboard','Rules':k+'/rules','Competition':k},'Official rank is based on matched submissions only. A local score does not enter the leaderboard.'],
['frontier','01','FrontierOR','Operations research','Stage 1 qualification · Round 1. Build one complete archive for the ten newly released problems.','Round 1 upcoming','2027-01-09T04:59:00Z',[['Round 1 opens','2027-01-04T05:00:00Z'],['Round 1 closes','2027-01-09T04:59:00Z']],{'Official problems':f+'/problems','Leaderboard':f+'/leaderboard','Submission format':f+'/docs/main/submission-format','Challenge':f},'Team AXIOM · Main track verified 2 Jan 2027. Stage 1 opening still pending.'],
['prize','03','Proximity Prize','Ethereum Foundation','Track the published mathematical challenge, eligibility requirements and official submission process.','Monitoring','2027-12-31T23:59Z',[['Prize closes','2027-12-31T23:59Z']],{'Email organizers':'mailto:proximityprize@ethereum.org','Program terms':p+'/terms/','Official brief':p},'No proof or submission recorded. The organizers request a human-reviewed PDF by email.']]
const roles=['Nested','V14','Schedule','Deep'], desc=['Searches backwards from arithmetic targets.','Rebuilds shared arithmetic expressions.','Reorders operations to reuse registers.','Searches larger alternatives and tests new scheduling settings.']
const snapshot={"waves":[["2026-12-28",1,1,151053,151025,4,6,4,14,null,null],["2026-12-28",1,2,151025,151006,4,4,4,7,null,null],["2026-12-28",2,1,151006,150993,0,6,3,4,null,null],["2026-12-28",2,2,150993,150981,1,5,1,5,null,null],["2026-12-29",3,1,150981,150974,1,2,0,4,null,null],["2026-12-29",3,2,150974,150970,0,2,1,1,null,null],["2026-12-29",4,1,150970,150970,0,0,0,0,16,0],["2026-12-29",4,2,150970,150966,0,3,0,1,16,0]],"trials":[[4,[[0,0],[0,0]],false]],source:'saved snapshot',board:{at:'2026-12-29T03:09:36Z',scores:[118117,118118,119117,119150],rank:'unranked',count:7993,full:true,id:52438640408,cached:true}}
let reportState='Loading report…';
let data=snapshot,runs=[],checked='',error='',page
const boardTime=window.PARLTime.ist
let live=null,liveError='',livePromise=null;
try{const saved=JSON.parse(localStorage.getItem('parl-public-score-v1')||'null');if(saved&&Number.isFinite(Date.parse(saved.checkedAt)))live={...saved,stale:true}}catch{}
const val=n=>Number.isFinite(n)?fmt(n):'—';
function current(){const x=live||{best:null,scores:[],rank:null,teamCount:null,history:[],stale:true};if(!x.boardAt&&data.board?.scores?.length)return {...x,scores:data.board.scores,boardAt:data.board.at,stale:true};return x}
function cockpit(){
 const b=current(),score=b.best,start=161030,goal=99999,done=score==null?null:Math.max(0,start-score),pct=done==null?0:Math.max(0,Math.min(100,done*100/(start-goal))),rank=b.rank?'#'+fmt(b.rank)+(b.teamCount?' / '+fmt(b.teamCount):''):'Not confirmed',gap=score!=null&&b.scores?.[0]!=null?Math.max(0,score-b.scores[0]+1):null,next=score==null?150000:[150000,140000,125000,110000,99999].find(n=>n<score);
 return '<div class="row title"><div><small>KAGGLE · SANTA 2026</small><h1>Elf Calculator</h1></div><span class="tag '+(b.stale?'alt':'')+'">'+(b.stale?'Last synced / unavailable':'Live Kaggle')+'</span></div>'+
 '<div class="cockpit"><section class="score"><div><small>OFFICIAL BEST SCORE</small><strong>'+val(score)+'</strong><p>1,000 valid · verified research checkpoint</p><small>'+ (b.scoreAt?'Score synced '+boardTime(b.scoreAt):'Awaiting official score')+'</small></div><div class="progress"><div class="row"><b>'+val(done)+' saved</b><span>'+ (done==null?'—':pct.toFixed(2)+'%')+' of gap closed</span></div><div class="bar"><i style="width:'+pct+'%"></i></div><div class="row dim"><span>Start 161,030</span><span>Goal 99,999</span></div></div></section>'+
 '<article><div class="row"><h3>Official leaderboard</h3><small>'+ (b.teamCount?fmt(b.teamCount)+' TEAMS':'Team count unavailable')+'</small></div><div class="ranking">'+[0,1,2,3].map(i=>row('#'+(i+1),val(b.scores?.[i]))).join('')+'</div><div class="row"><b>Official rank · pawansatoshi</b><b class="accent">'+rank+'</b></div><p class="note">'+(b.rankAt?'Rank synced '+boardTime(b.rankAt)+ ' · ':'')+(b.boardAt?'Leaderboard synced '+boardTime(b.boardAt):'Awaiting leaderboard')+'</p>'+(liveError?'<p class="note">Live sync unavailable; last verified values retained.</p>':'')+'</article></div>'+
 '<div class="grid detail compact">'+[['To beat #1',val(gap)],['To reach 99,999',score==null?'—':val(Math.max(0,score-goal))],[next?'Next milestone · '+fmt(next):'Goal reached',score==null?'—':next?fmt(score-next)+' left':'Verified']].map(([s,v])=>'<article><p>'+s+'</p><b>'+v+'</b></article>').join('')+'</div>'+
 '<div class="links"><a class="btn primary" href="#outputs">Kaggle Mission Control</a></div><h2>Milestones</h2><article class="track">'+[161030,160000,155000,150000,140000,125000,110000,99999].map(n=>'<div class="'+(score!=null&&score<=n?'done':n===next?'next':'')+'"><i>'+(score!=null&&score<=n?'✓':n===next?'→':'·')+'</i>'+fmt(n)+'</div>').join('')+'</article>'+officialTrend(b)
}
function officialTrend(b){
 const points=(b.history||[]).filter(x=>Number.isFinite(x.score));const clean=points.length?points:b.best!=null?[{score:b.best,at:b.scoreAt}]:[];
 if(!clean.length)return '<h2>Instruction history</h2><article><p>Waiting for official submitted scores.</p></article>';
 const max=Math.max(...clean.map(x=>x.score)),min=Math.min(...clean.map(x=>x.score)),coords=clean.map((x,i)=>[20+560*i/Math.max(1,clean.length-1),12+86*(max-x.score)/Math.max(1,max-min)]);
 return '<h2>Instruction history</h2><article class="detail"><div class="row"><b>Official best submitted scores</b><small>'+fmt(max)+' → '+fmt(min)+'</small></div><svg class="plot" viewBox="0 0 600 110" role="img" aria-label="Official best instruction scores; lower is better"><polyline stroke="#a8f2cc" stroke-width="3" fill="none" points="'+coords.map(x=>x.join(',')).join(' ')+'"/>'+coords.map(([x,y])=>'<circle cx="'+x+'" cy="'+y+'" r="4" fill="#a8f2cc"/>').join('')+'</svg><div class="row dim"><span>'+boardTime(clean[0].at)+'</span><span>'+boardTime(clean.at(-1).at)+'</span></div></article>'
}
async function refreshLive(force=false){
 if(livePromise)return force?livePromise.then(()=>refreshLive(true)):livePromise;
 livePromise=(async()=>{try{let key=document.getElementById('access-key')?.value,auth=force&&key&&window.PARLMission?.isUnlocked();
 const r=await fetch('/api/kaggle-overview',{method:auth?'POST':'GET',headers:auth?{Authorization:'Bearer '+key}:{},cache:'no-store',signal:AbortSignal.timeout(60000)});if(!r.ok)throw Error();let j=await r.json();if(!Array.isArray(j.scores)||!Array.isArray(j.history))throw Error();
 const old=live||{};let stale=j.stale;if(!j.scoreAt&&old.scoreAt){j.best=old.best;j.history=old.history;j.scoreAt=old.scoreAt;stale=true}if(!j.boardAt&&old.boardAt){j.scores=old.scores;j.boardAt=old.boardAt;stale=true}if(j.rank==null&&old.rank!=null){j.rank=old.rank;j.rankAt=old.rankAt;j.rankSource=old.rankSource;stale=true}if(j.teamCount==null&&old.teamCount!=null)j.teamCount=old.teamCount;
 live={...j,stale};liveError='';try{localStorage.setItem('parl-public-score-v1',JSON.stringify(live))}catch{}
 }catch{liveError='Kaggle unavailable';if(live)live.stale=true}finally{livePromise=null;show();window.PARLMission?.updateOverview(current());}})();return livePromise
}
window.PARLOverview={refresh:refreshLive,current};
function infrastructure(){
 const q=data.compute
 const fmtDevice=x=>!x?'No verified run':/^pass\d+$/.test(x)?'Passed · '+Number(x.slice(4))+' ms':({identity:'Identity not confirmed',quota:'Quota unavailable',denied:'Permission denied',queued:'Queued by Kaggle',running:'Running',pending:'Pending allocation',starting:'Starting',initializing:'Initializing',submitted:'Submitted',timeout:'Timed out',failed:'Execution failed',error:'Check failed',noresult:'Output missing',unavailable:'Hardware unverified'})[x]||'Unknown'
 return '<h2>Compute</h2><article><p>Backend checks use synthetic integers. Timings include setup and do not measure solver speed.</p>'+row('C++ solver','Local CPU · verified')+['CPU','GPU · T4','TPU · v5e'].map((n,i)=>row('Kaggle '+n,fmtDevice(q?.devices[i]))).join('')+(q?'<small>'+(q.cached?'SAVED · ':'CHECKED · ')+boardTime(q.at)+'</small>':'')+'</article>'
}
function decisions(){
 return '<h2>Manager decisions</h2><article>'+campaigns.map(c=>row(c[2],data.projects?.[c[0]]?.decision||'Waiting for current report')).join('')+'<p class="note">Based on the last recorded results. Research runs separately from these recommendations.</p></article>'
}
async function loadReport(){
 try{const r=await fetch('/api/report',{cache:'no-store',signal:AbortSignal.timeout(12000)});if(!r.ok)throw Error();let d=await r.json();if(!d.waves?.length||!d.board?.scores)throw Error();data=d;reportState=d.source||'Report received'}
 catch{data.board.cached=true;reportState='Report unavailable — showing saved snapshot'}
 show()
}
const fmt=x=>x.toLocaleString('en-US'),date=boardTime
const link=(s,u)=>'<a class="btn" rel="noopener noreferrer" target="_blank" href="'+u+'">'+s+' ↗</a>'
const row=(s,v)=>'<div class="line row"><span>'+s+'</span><p>'+v+'</p></div>'
function cards(){return '<div class="grid">'+campaigns.map(([id,n,name,org,about,status,end])=>'<a href="#'+id+'"><article><div class="row"><small>PARL / '+n+'</small><span class="tag alt">'+status+'</span></div><h3>'+name+'</h3><p>'+org+'</p><div class="bottom row">'+(Date.parse(end)<Date.now()?'Closed':'Deadline')+' · '+date(end)+' <b class="accent">↗</b></div></article></a>').join('')+'</div>'}
function hero(a,b,c,d){return '<section><canvas aria-hidden="true"></canvas><div><small>'+a+'</small><h1>'+b+'</h1><p>'+c+'</p>'+d+'</div></section>'}
function stats(){
 
 const h=data.waves,x=h.at(-1),scores=[h[0][3],...h.map(w=>w[4])],gap=Math.max(0,x[4]-99999)
 return '<div class="grid">'+[['Verified instructions',fmt(x[4])],['Remaining to 99,999',fmt(gap)],['Valid puzzles','1,000 / 1,000']].map(([s,v])=>'<article><p>'+s+'</p><div class="num">'+v+'</div></article>').join('')+'</div><article class="detail"><div class="row"><b>Instruction history</b><small>−'+fmt(scores[0]-x[4])+' IN VIEW</small></div><svg class="plot" viewBox="0 0 600 110" preserveAspectRatio="none" role="img" aria-label="Score by wave, lower is better"><polyline stroke="#a8f2cc" stroke-width="3" vector-effect="non-scaling-stroke" fill="none" points="'+scores.map((v,i)=>[600*i/h.length,10+90*(scores[0]-v)/Math.max(1,scores[0]-x[4])].join(',')).join(' ')+'"/></svg><div class="row dim">'+fmt(scores[0])+' → '+fmt(x[4])+'<span>Batch '+x[1]+' · '+date(x[0])+' · 0 regressions</span></div></article>'
}
function agents(){
 const h=data?.waves, latest=h?.filter(x=>x[1]===h.at(-1)[1]),gain=roles.map((_,i)=>latest?.reduce((a,b)=>a+b[i+5],0)||0)
 return '<div class="grid two">'+roles.map((a,i)=>'<article><small>0'+(i+1)+' / SOLVER</small><h3>'+a+'</h3><p>'+desc[i]+'</p>'+(data?'<b>'+gain[i]+' saved in latest batch</b><div class="bar"><i style="width:'+100*gain[i]/Math.max(1,...gain)+'%"></i></div>':'')+'</article>').join('')+'</div>'
}
function brief(){
 const end=data.waves.at(-1),batch=data.waves.filter(x=>x[1]===end[1])
 const totals=roles.map((name,i)=>({name,gain:batch.reduce((a,x)=>a+x[i+5],0)})).sort((a,b)=>b.gain-a.gain)
 const saved=batch[0][3]-end[4]
 return '<article><small>MANAGER REPORT · BATCH '+end[1]+'</small><h3>'+saved+' instructions saved</h3><p>'+(saved?totals.filter(a=>a.gain===totals[0].gain).map(a=>a.name).join(' and ')+' led the batch with '+totals[0].gain+' saved per leading solver.':'No verified improvement in this batch.')+' '+(end[10]==null?'Handoff counts were not recorded in this version.':end[10]+' programs passed to a second specialist in the last wave.')+'</p><div class="row"><span class="tag">Verified batch · '+date(end[0])+'</span><a class="accent" href="#agents">Agent roles ↗</a></div></article><h2>Wave results</h2>'
}
function log(){
 return brief()+'<article>'+data.waves.slice().reverse().map(x=>row(date(x[0])+' · Batch '+x[1]+' / Wave '+x[2]+' · <b class="accent">'+(x[3]-x[4])+' saved</b>',roles.map((a,i)=>a+' '+x[5+i]).join(' · ')+(x[9]!=null?' · '+x[9]+' pairs · '+x[10]+' handoffs':''))).join('')+'</article><h2>Engine decisions</h2><article>'+(data.trials.map(([n,results,win])=>row('Batch '+n+' · '+(win?'Adopted':'Retained control'),results.map(([a,b])=>a+' vs '+b).join(' / '))).join('')||'No V18 comparison recorded yet.')+'</article>'}
function show(){
 page=location.hash.slice(1)||'overview'
 let c=campaigns.find(x=>x[0]===page),out=''
 if(c){let [id,n,name,org,about,status,end,dates,links,note]=c
 out=(id==='elf'?cockpit():hero('PARL / '+n+'　·　'+org,name,about,'<span class="tag">'+status+'</span>'))+'<div class="links">'+Object.entries(links).map(([s,u])=>link(s,u)).join('')+'</div><h2>Campaign desk</h2><article><p>'+note+' All submissions require owner review.</p>'+dates.map(([s,d])=>row(s,date(d))).join('')+'</article>'+(id==='elf'?'<h2>Local results</h2>'+stats()+infrastructure()+'<h2>Solver team</h2>'+agents():'')
 }else if(page==='agents')out=hero('RESEARCH TEAM','Engine manager','V18 assigns puzzles, passes improved programs to another solver and audits results. V18 compares scheduling settings across two waves.','<a class="btn" href="#activity">View evidence →</a>')+'<h2>Four C++ specialists</h2>'+agents()+infrastructure()+'<h2>Integration status</h2><article>'+row('AI fallback',data.projects?.elf?.hint?.source||'Local rules')+row('Antigravity','No connected runtime')+row('Cloudflare V16','Independent setup pending')+row('Kaggle','API connected · manual submissions')+'</article>'
 else if(page==='activity')out='<small>OPERATIONS</small><h1>Activity</h1><p>Results show the latest synchronized batch. This page checks every three minutes. Public GitHub checks are separate from solver progress.</p>'+log()
 else if(page==='campaigns')out='<small>MISSION DIRECTORY</small><h1>Campaigns</h1><p>Open a campaign for official dates, submission routes and current research status.</p>'+cards()
 else out=cockpit()+'<h2>Latest batch</h2>'+brief().replace('<h2>Wave results</h2>','')+'<h2>Agent gains</h2>'+agents()+'<h2>Campaigns</h2>'+cards()+decisions()+infrastructure()+'<h2>Local research history</h2>'+stats()
 if(page==='campaigns')out+=decisions()+'<h2>Project APIs</h2><article>'+campaigns.map(c=>row(c[2],link('JSON','/api/projects?id='+c[0]))).join('')+'</article>'
 if(page==='frontier'){
 const r=data.projects?.frontier?.round1||{opens:'2027-01-04T05:00:00Z',closes:'2027-01-09T04:59:00Z',problems:10,daily:1,track:'Main · Team AXIOM'};
 out+='<h2>Stage 1 · Round 1</h2><article>'+row('Track',r.track)+row('Starts',date(r.opens))+row('Closes',date(r.closes))+row('Problems',r.problems+' · one complete archive')+row('Submissions',r.daily+' per day · Mon–Fri (EST)')+row('Daily reset','10:30 AM IST')+row('Eligibility check',r.verifiedAt?date(r.verifiedAt):'See official dashboard')+'<p class="note">No automatic submission. The official problem slugs are released when the round opens. Testing scores below are historical.</p></article>';
 const t=data.projects?.frontier?.testBoard
 if(t)out+='<h2>Testing stage · public standings</h2><article>'+row('Teams',fmt(t.teams))+row('Leading score',t.lead)+row('PARL rank','Not verified')+row('Source', (t.cached?'Saved · ':'Checked · ')+date(t.at))+'<div class="links">'+link('Official leaderboard',f+'/leaderboard')+'</div></article>'
 }
 if(page==='prize')out+='<h2>Participation</h2><article>'+row('Format','Research prize')+row('Submission','No verified entry')+row('Ranking','No comparable team score')+'</article>'
 if(['overview','agents'].includes(page)&&data.projects?.elf?.hint){
 const a=data.projects.elf.hint
 out+='<h2>Research advisor</h2><article>'+row('Active provider',a.source)+row('Suggested test',a.idea)+'<p class="note">Suggestions are evaluated separately from validated program changes.</p></article>'
 }
 if(page==='activity')out+=infrastructure()
 if(page==='agents')out+='<h2>Provider settings</h2><article><p>Production variables belong in Vercel. Never enter credentials on this public dashboard.</p>'+row('OpenRouter','OPENROUTER_API_KEY')+row('Gemini','GEMINI_API_KEY')+row('Unbilled Gemini project only','PARL_GEMINI_UNBILLED = 1')+'<div class="links">'+link('Open Vercel settings','https://vercel.com/pawansatoshis-projects/parl-mission/settings/environment-variables')+'</div></article>'
 if(['agents','activity','overview'].includes(page)){
 const t=new Date();t.setUTCMinutes(5,0,0);if(t<=Date.now())t.setUTCHours(t.getUTCHours()+1)
 const active=false
 out+='<article class="detail">'+row('V18 · '+(active?'Hourly research':'Window closed'),active?'Next scheduled · '+boardTime(t):'Research schedule: check GitHub Actions')+'<p class="note">Historical wave snapshot; current private research runs are separate. Batch '+data.waves.at(-1)[1]+' is the last synchronized result. Scheduled times do not confirm execution.</p></article>'
 }
 if(['activity','overview'].includes(page))out+='<h2>GitHub workflows</h2><article id="jobs"></article>'
 window.PARLTelemetry?.detach();
 if(page==='overview')out='<div id="telemetry-overview"></div>'+out;
 $('main').innerHTML='<p class="note" id="report-state"></p>'+out+'<p class="detail">Campaign sources reviewed 29 Dec 2026 · Check organizer pages for changes.</p>'
 $('#report-state').textContent=page==='overview'||page==='elf'?'':reportState;$('#owner').textContent='↻ Refresh'
 $('#owner').onclick=()=>{$('#owner').textContent='Refreshing…';loadReport();refresh();if(window.PARLMission?.isUnlocked()){window.PARLMission.refreshAll();window.PARLTelemetry?.refresh()}else refreshLive()}
 document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#'+(c?'campaigns':page)))
 draw();jobs();window.PARLTelemetry?.mount()
}
function jobs(){if(!$('#jobs'))return
 $('#jobs').innerHTML='<div class="row"><p id="stamp"></p><button id="refresh">Refresh ↻</button></div><div id="list"></div><div class="links">'+link('Open Actions',repo+'/actions')+'</div>'
 $('#refresh').onclick=refresh;$('#stamp').textContent=error||checked||'Checking GitHub…'
 runs.forEach(r=>{const a=document.createElement('a');a.className='line row';a.href=repo+'/actions/runs/'+Number(r.id);a.textContent=r.name+' · '+(r.conclusion||r.status)+' · '+date(r.created_at)+' ↗';$('#list').append(a)})}
async function refresh(){try{let r=await fetch('https://api.github.com/repos/pawansatoshi/PARL/actions/runs?per_page=4',{signal:AbortSignal.timeout(9000)});if(!r.ok)throw Error();runs=(await r.json()).workflow_runs;error='';checked='Checked '+date(new Date().toISOString())}catch{error='GitHub feed unavailable. Check Actions directly.';runs=[]}jobs()}
function draw(){const c=$('canvas');if(!c)return
 c.width=940;c.height=490;const ctx=c.getContext('2d')
 for(let y=0;y<52;y++){ctx.beginPath();for(let x=0;x<=940;x+=5){
 let h=260+4*y-218*Math.exp(-(((x-555-y*4)/142)**2))*(1-y/85)-90*Math.exp(-(((x-340+y*3)/125)**2))+32*Math.sin(x/83+y/8)
 ctx.lineTo(x,h)}ctx.strokeStyle='hsla('+(162+y*1.65)+',77%,72%,'+(.72-y*.009)+')';ctx.lineWidth=1.55;ctx.stroke()}}
sessionStorage.removeItem('parl')
onhashchange=()=>{show();scrollTo(0,0)}
show();loadReport();refresh();refreshLive()
setInterval(()=>{if(!document.hidden){if($('#jobs'))refresh();loadReport();refreshLive()}},180000)


