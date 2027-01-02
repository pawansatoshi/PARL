'use strict';
(()=>{
const dateFormat=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Kolkata',day:'numeric',month:'short',year:'numeric',hour:'numeric',minute:'2-digit',second:'2-digit',hour12:true});
function ist(iso){return iso?dateFormat.format(new Date(iso)).replace(/\b(am|pm)\b/gi,x=>x.toUpperCase())+' IST':'Time not supplied by Kaggle'}
function size(n){if(n==null)return 'Size unavailable';if(n<1000)return n+' B';return n<1000000?(n/1000).toFixed(n%1000?1:0).replace(/\.0$/,'')+' KB':(n/1000000).toFixed(2)+' MB'}
const el=id=>document.getElementById(id),desk=el('output-desk'),list=el('file-list'),status=el('output-status');let pinned='',busy=false;
function page(){const visible=location.hash==='#outputs';desk.hidden=!visible;document.querySelector('main').hidden=visible;}
window.addEventListener('hashchange',page);page();
function selected(){return [...list.querySelectorAll('input:checked')].map(x=>x.value)}
function buttons(){let boxes=[...list.querySelectorAll('input')],n=selected().length;el('tick-all').disabled=busy||!boxes.length;el('tick-all').textContent=n===boxes.length&&n?'Unselect All':'Tick All';for(const id of ['download-selected','save-drive'])el(id).disabled=busy||!n;for(const id of ['fetch-outputs','fetch-score','check-drive','repair-drive'])el(id).disabled=busy}
async function request(action,extra={}){const r=await fetch('/api/kaggle-outputs',{method:'POST',cache:'no-store',headers:{'Content-Type':'application/json','Authorization':'Bearer '+el('access-key').value},body:JSON.stringify({action,kernel:pinned||el('kernel').value.trim(),...extra}),signal:AbortSignal.timeout(60000)});if(!r.ok){let j=await r.json().catch(()=>({}));throw Error(j.error||'Request failed ('+r.status+')')}return r}
async function run(fn){if(busy)return;busy=true;buttons();try{await fn()}catch(e){status.textContent=e.message;if(el('official').textContent==='Checking Kaggle competition account…')el('official').textContent='Official score not confirmed.'}finally{busy=false;buttons()}}
el('kernel').addEventListener('input',()=>{pinned='';list.replaceChildren();buttons()});
el('fetch-outputs').onclick=()=>run(async()=>{
pinned='';list.replaceChildren();status.textContent='Reading notebook outputs…';let j=await (await request('list')).json();pinned=j.kernel;const pending=[];
for(const f of j.files){const label=document.createElement('label'),box=document.createElement('input');box.type='checkbox';box.value=f.name;box.checked=true;box.onchange=buttons;const info=document.createElement('span'),title=document.createElement('strong'),meta=document.createElement('small'),time=document.createElement('small');title.textContent=f.name;
const showSize=n=>meta.textContent='v'+f.version+' · '+size(n)+(n==null?'':' · '+n.toLocaleString()+' bytes');
const verify=f.timeSource!=='kaggle-created'||f.size==null;
if(verify){meta.textContent='v'+f.version+' · Checking file size…';pending.push({f,showSize})}else showSize(f.size);
time.textContent=(f.timeSource==='kaggle-created'?'Generated: ':f.timeSource==='storage-modified'?'Storage modified: ':f.timeSource==='kaggle-modified'?'Modified: ':'')+ist(f.generatedAt);info.append(title,meta,time);label.append(box,info);const row=document.createElement('div');row.className='output-row';row.append(label);
if(j.kernel.startsWith('pawansatoshi/notebookdb19519001/')&&/\.csv$/i.test(f.name)&&!f.name.includes('/')){const submit=document.createElement('button');submit.type='button';submit.className='mission-file-submit';submit.textContent='Submit '+f.name+' to Santa 2026';submit.addEventListener('click',()=>window.PARLMission?.reviewOutput(j.kernel,f.name));row.append(submit)}list.append(row)}
// When official creation metadata is missing, the actual attachment is authoritative.
// Keep the mobile operation bounded; do not persist private report contents.
if(pending.length)status.textContent='Verifying exact file sizes…';
for(const [i,item] of pending.entries()){if(pinned!==j.kernel)break;if(i>=6){item.showSize(null);continue}try{let r=await request('download',{kernel:j.kernel,files:[item.f.name]});item.showSize((await r.blob()).size)}catch{item.showSize(null)}}
if(pinned!==j.kernel)return;
const latest=j.files.filter(f=>f.timeSource==='kaggle-created').map(f=>f.generatedAt).sort().at(-1);status.textContent=j.files.length+' outputs · '+pinned+(latest?' · Latest output generated '+ist(latest):'');});
el('tick-all').onclick=()=>{let boxes=[...list.querySelectorAll('input')],all=boxes.every(b=>b.checked);boxes.forEach(b=>b.checked=!all);buttons()};
el('fetch-score').onclick=()=>run(async()=>{el('official').textContent='Checking Kaggle competition account…';let j=await (await request('score')).json();el('official').textContent=j.best===null?'No completed score for this authenticated account.':'Official best: '+j.best.toLocaleString()+' instructions'+(j.latest===null?'':' · latest completed: '+j.latest.toLocaleString())+' · checked '+new Date(j.checkedAt).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})+' IST';status.textContent='Score and notebook outputs are separate.'});
el('check-drive').onclick=()=>run(async()=>{status.textContent='Checking Google Drive…';let r=await (await request('drive-check')).json();status.textContent=r.result;});
el('repair-drive').onclick=()=>run(async()=>{status.textContent='Checking app folder access…';let r=await (await request('drive-provision')).json();status.textContent=r.result+' · '+r.id+' · configure PARL_DRIVE_FOLDER_ID to use this folder.'});
el('download-selected').onclick=()=>run(async()=>{let names=selected(),r=await request('download',{files:names}),blob=await r.blob(),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;const disposition=r.headers.get('Content-Disposition')||'',match=/filename="([^"]+)"/.exec(disposition);if(!match){URL.revokeObjectURL(url);throw Error('Server did not return a versioned filename')}a.download=match[1];document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);status.textContent='Download requested for '+names.length+' output(s).'});
el('save-drive').onclick=()=>run(async()=>{let names=selected(),done=[];for(let name of names){try{let r=await (await request('save',{files:[name]})).json();done.push((r.filename||name)+' — '+r.result)}catch(e){status.textContent='Saved: '+done.join(', ')+'\nStopped: '+e.message;return}}status.textContent=done.join('\n')});
})();

