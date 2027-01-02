'use strict';
(()=>{
 const DAY=86400000, GAP=150000,KEY='parl-observed-runtime-v1',DEADLINE='2027-01-28T23:59:00.000Z';
 const weekStart=t=>{const d=new Date(t);d.setUTCHours(0,0,0,0);d.setUTCDate(d.getUTCDate()-(d.getUTCDay()+6)%7);return +d};
 const device=k=>k.gpu===true?'GPU':k.tpu===true?'TPU':k.gpu===false&&k.tpu===false?'CPU':'Unknown';
 function observe(state,k){
  const t=Date.parse(k.checkedAt),week=weekStart(t);
  if(!Number.isFinite(t))return state;
  if(!state||state.week!==week||!state.total||!Number.isFinite(state.run))state={week,total:{CPU:0,GPU:0,TPU:0,Unknown:0},run:0,last:null};
  const prev=state.last,d=device(k),same=prev&&prev.version===k.version&&prev.device===d;
  if(!same)state.run=0;
  // Only count continuous observations of the same running version; never fill offline gaps.
  if(same&&prev.status==='RUNNING'&&k.status==='RUNNING'&&t>prev.at&&t-prev.at<=GAP){const n=(t-prev.at)/1000;state.total[d]+=n;state.run+=n}
  if(!prev||t>prev.at)state.last={at:t,status:k.status,version:k.version,device:d};
  return state;
 }
 function duration(s,seconds=false){s=Math.max(0,Math.floor(s));let d=Math.floor(s/86400),h=Math.floor(s/3600)%24,m=Math.floor(s/60)%60;return (d?d+'d ':'')+(h?h+'h ':'')+m+'m'+(seconds?' '+String(s%60).padStart(2,'0')+'s':'')}
 if(typeof module!=='undefined'){module.exports={weekStart,observe,duration,device};return}
 const el=id=>document.getElementById(id), card=el('quota-card'),ist=window.PARLTime.ist;
 let data=null,state=null,busy=false,error='',generation=0,serverOffset=0;
 function mount(){const slot=el(location.hash==='#outputs'?'telemetry-outputs':'telemetry-overview');if(slot){slot.append(card);card.hidden=false}else{card.hidden=true;document.body.append(card)}render()}
 function loadState(){try{state=JSON.parse(localStorage.getItem(KEY)||'null')}catch{state=null}}
 function render(){
  const unlocked=window.PARLMission?.isUnlocked(),n=Date.now()+serverOffset,reset=(Math.floor(n/DAY)+1)*DAY,deadline=Date.parse(data?.deadline||DEADLINE);
  el('quota-reset').textContent='Reset '+ist(new Date(reset))+' · '+duration((reset-n)/1000,true);
  el('quota-deadline').textContent=n>=deadline?'Closed':duration((deadline-n)/1000);
  el('quota-close').textContent=ist(new Date(deadline))+' · '+(data?.deadlineSource||'Published competition timeline');
  const s=data?.submissions, valid=unlocked&&s?.checkedAt&&Date.parse(s.checkedAt)>=reset-DAY;
  el('quota-used').textContent=valid?'Used today: '+s.used+' / '+s.limit:'Used today: — / 5';
  el('quota-remaining').textContent=valid?(s.officialRemaining!=null?'Kaggle remaining: '+s.officialRemaining:s.remaining+' slots left (list-based)')+(s.officialToday!=null&&s.officialToday!==s.used?' · Kaggle count differs ('+s.officialToday+')':''):'Live submission count unavailable';
  const k=unlocked?data?.kernel:null;
  el('quota-kernel').textContent=k?'v'+k.version+' · '+k.status:'Not checked';
  const flag=(v,name)=>name+' '+(v===null?'unknown':v?'ON':'OFF');
  el('quota-hardware').textContent=k?(device(k)==='CPU'?'CPU Only · ':'')+flag(k.internet,'Internet')+' · '+flag(k.gpu,'GPU')+' · '+flag(k.tpu,'TPU'):'Hardware not verified';
  const current=state?.last?.version===k?.version&&state?.run>0?state.run:null;
  const actual=k?.elapsedSeconds,elapsed=actual!=null?actual+(k.status==='RUNNING'&&!error?Math.max(0,Math.min(120,(n-Date.parse(k.checkedAt))/1000)):0):current;
  el('quota-runtime').textContent=elapsed==null?'Elapsed runtime unavailable / 60m cap':(actual==null?'Observed ≥ ':'Elapsed ~ ')+duration(elapsed)+' / 60m cap'+(elapsed>=3600?' · cap reached':'');
  el('quota-week').textContent=unlocked&&state?.week===weekStart(n)?'CPU '+duration(state.total.CPU)+' · GPU '+duration(state.total.GPU)+' · TPU '+duration(state.total.TPU)+(state.total.Unknown?' · Unknown '+duration(state.total.Unknown):''):'No observations this week';
  el('quota-week-start').textContent='Week from '+ist(new Date(weekStart(n)))+' · this browser only; gaps excluded';
  el('quota-source').textContent=!unlocked?'Unlock in Kaggle Outputs to see private account telemetry.':error?'Refresh failed · '+error: data?'Checked '+ist(data.checkedAt)+(s?.used===null||!k?' · partial API data':''):'Waiting for Kaggle';
  el('quota-unlock').hidden=!!unlocked;el('quota-refresh').hidden=!unlocked;el('quota-refresh').disabled=busy;
 }
 async function refresh(){
  if(busy||!window.PARLMission?.isUnlocked()||document.hidden||card.hidden)return;
  const g=generation;busy=true;render();
  try{const r=await fetch('/api/kaggle-telemetry',{method:'POST',headers:{Authorization:'Bearer '+el('access-key').value,'Content-Type':'application/json'},cache:'no-store',body:'{}',signal:AbortSignal.timeout(60000)});if(!r.ok)throw Error('Kaggle API unavailable ('+r.status+')');
   const j=await r.json();if(g!==generation||!window.PARLMission?.isUnlocked())return;
   if(!Number.isFinite(Date.parse(j.checkedAt))||!j.submissions)throw Error('Unexpected telemetry');
   serverOffset=0;data=j;error='';
   if(j.kernel){if(!state)loadState();state=observe(state,j.kernel);try{localStorage.setItem(KEY,JSON.stringify(state))}catch{}}
  }catch(e){if(g===generation)error=e.message}finally{busy=false;render()}
 }
 el('access-key').addEventListener('input',()=>{generation++;data=null;state=null;error='';serverOffset=0;render()});
 el('quota-refresh').onclick=refresh;
 window.PARLTelemetry={mount,refresh,detach:()=>{card.hidden=true;document.body.append(card)}};
 window.addEventListener('hashchange',()=>{mount();refresh()});
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh()});
 setInterval(render,1000);setInterval(refresh,60000);mount();render();
})();
