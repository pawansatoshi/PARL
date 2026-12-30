#!/usr/bin/env python3
"""Public-safe transport for bounded research. Private code/data stay in Drive.

No secret, private program, score, or subprocess output is printed.
Only an explicitly authorized OAuth drive.file grant may be used.
"""
import csv,datetime,hashlib,io,json,math,os,pathlib,re,sqlite3,subprocess,sys,tempfile,time,urllib.parse,urllib.request,uuid,zipfile
MAX_ZIP=12*1024*1024
MAX_UNPACKED=48*1024*1024
API='https://www.googleapis.com/drive/v3'
UPLOAD='https://www.googleapis.com/upload/drive/v3/files'
TOKEN='https://oauth2.googleapis.com/token'
SCOPE='https://www.googleapis.com/auth/drive.file'
MARKER='parl_private_state_v1'
INBOX_MARKER='parl_private_candidate_v1'
MAX_INBOX=4*1024*1024
ALLOWED={
 'puzzles.csv','phase2/bounds_final.csv','phase4/champion.csv','solver/verify.py',
 'autonomous/group.cpp','autonomous/generative.cpp','autonomous/worker.py',
 'autonomous/supervisor.sh','autonomous/test_worker.py','autonomous/state/research.sqlite3',
 'autonomous/state/champion.csv','autonomous/state/manifest.json',
 'phase6/latent.cpp','phase6/audit_latent.py','phase6/latent_profile.json',
 'phase6/pair_seeds.cpp','phase6/pair_seeds.json','phase6/seed_tournament.py',
 'phase6/manifest.json','phase6/families_bound.csv','phase6/evidence.zip','README_PRIVATE.txt',
 'phase7/bank_closure.cpp','phase7/bank_tournament.py','phase7/potential.json','phase7/manifest.json','phase7/evidence.zip',
}
REQUIRED={'puzzles.csv','phase2/bounds_final.csv','phase4/champion.csv','solver/verify.py',
 'autonomous/group.cpp','autonomous/generative.cpp','autonomous/worker.py',
 'autonomous/state/research.sqlite3','autonomous/state/champion.csv','autonomous/state/manifest.json'}
# Earlier private-repository deployment bundles may contain these inert files.
IGNORE={'.github/workflows/private-research.yml','.gitignore'}
FIELDS='id,name,mimeType,size,sha256Checksum,ownedByMe,shared,parents,permissions(type,role),createdTime,appProperties'
def sha(data):return hashlib.sha256(data).hexdigest()
def fail(msg):raise RuntimeError(msg)
def request(url,method='GET',data=None,headers=None,limit=MAX_ZIP):
 r=urllib.request.Request(url,data=data,method=method,headers=headers or {})
 with urllib.request.urlopen(r,timeout=35) as response:
  data=response.read(limit+1)
 if len(data)>limit:fail('response too large')
 return data
def query(base,**params):return base+'?'+urllib.parse.urlencode(params)
def private(meta):
 # Refuse all shared objects, including domain/anyone access and collaborator grants.
 return meta.get('ownedByMe') is True and meta.get('shared') is False and bool(meta.get('permissions')) and all(p.get('type')=='user' and p.get('role')=='owner' for p in meta['permissions'])
def validate_id(value):
 if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9_-]{10,128}',value):fail('invalid file id')
 return value
class Drive:
 def __init__(self,cfg):
  if set(cfg.get('scopes',[]))!={SCOPE}:fail('dedicated drive.file grant required')
  self.folder=validate_id(cfg['folder_id']);self.bootstrap=validate_id(cfg['bootstrap_file_id'])
  self.bootstrap_hash=cfg['bootstrap_sha256']
  if not re.fullmatch(r'[0-9a-f]{64}',self.bootstrap_hash):fail('missing bootstrap hash')
  body=urllib.parse.urlencode(dict(client_id=cfg['client_id'],client_secret=cfg['client_secret'],refresh_token=cfg['refresh_token'],grant_type='refresh_token')).encode()
  response=json.loads(request(TOKEN,'POST',body,{'Content-Type':'application/x-www-form-urlencoded'},limit=8192))
  if set(response.get('scope','').split())!={SCOPE}:fail('unexpected or unverified OAuth scope')
  self.headers={'Authorization':'Bearer '+response['access_token']}
  folder=self.meta(self.folder)
  if not private(folder) or folder.get('mimeType')!='application/vnd.google-apps.folder':fail('folder is not owner-only')
 def api(self,path,**params):return json.loads(request(query(API+path,**params),headers=self.headers))
 def meta(self,fid):return self.api('/files/'+validate_id(fid),fields=FIELDS)
 def latest(self,require_marker=False):
  r=self.api('/files',q=f"'{self.folder}' in parents and trashed = false and appProperties has {{ key='parl_state' and value='{MARKER}' }}",fields='files('+FIELDS+'),nextPageToken',pageSize=1,orderBy='createdTime desc')
  if r.get('files'):
   meta=r['files'][0]
  else:
   if require_marker:fail('manual authorization preflight required')
   meta=self.meta(self.bootstrap)
   if meta.get('sha256Checksum')!=self.bootstrap_hash:fail('bootstrap hash mismatch')
  if not private(meta) or self.folder not in meta.get('parents',[]) or meta.get('mimeType')!='application/zip':fail('state is not an owner-only private zip')
  data=request(query(API+'/files/'+validate_id(meta['id']),alt='media'),headers=self.headers)
  if not meta.get('sha256Checksum') or sha(data)!=meta['sha256Checksum']:fail('state hash mismatch')
  return data
 def inbox(self):
  # Data-only mailbox, created by this same restricted app so drive.file can
  # read it. It is NOT a state archive and may be updated by the owner.
  result=self.api('/files',q=f"'{self.folder}' in parents and trashed = false and appProperties has {{ key='parl_candidate' and value='{INBOX_MARKER}' }}",fields='files('+FIELDS+'),nextPageToken',pageSize=2)
  files=result.get('files',[])
  if result.get('nextPageToken') or len(files)>1:fail('ambiguous private candidate mailbox')
  if not files:
   q=self.api('/about',fields='storageQuota').get('storageQuota',{})
   if not q.get('limit') or int(q['limit'])-int(q.get('usage',q['limit']))<=10*1024*1024:fail('insufficient storage for mailbox')
   data=b'{"schema":1,"candidates":{}}';boundary=uuid.uuid4().hex
   meta={'name':'PARL_candidate_inbox.json','mimeType':'application/json','parents':[self.folder],'appProperties':{'parl_candidate':INBOX_MARKER}}
   body=(f'--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n'.encode()+json.dumps(meta).encode()+f'\r\n--{boundary}\r\nContent-Type: application/json\r\n\r\n'.encode()+data+f'\r\n--{boundary}--\r\n'.encode())
   x=json.loads(request(query(UPLOAD,uploadType='multipart',fields='id'),'POST',body,{**self.headers,'Content-Type':'multipart/related; boundary='+boundary},8192))
   files=[self.meta(x['id'])]
  m=files[0]
  if not private(m) or self.folder not in m.get('parents',[]) or m.get('mimeType')!='application/json' or m.get('appProperties',{}).get('parl_candidate')!=INBOX_MARKER:fail('candidate mailbox permission/type mismatch')
  raw=request(query(API+'/files/'+validate_id(m['id']),alt='media'),headers=self.headers,limit=MAX_INBOX)
  if sha(raw)!=m.get('sha256Checksum'):fail('candidate mailbox checksum mismatch')
  return raw
 def upload(self,data):
  # Drive storage is not unbounded. Fail closed if a bounded quota is unavailable.
  q=self.api('/about',fields='storageQuota').get('storageQuota',{})
  if not q.get('limit') or int(q['limit'])-int(q.get('usage',q['limit']))<len(data)+10*1024*1024:fail('insufficient or unverified Drive headroom')
  if len(data)>MAX_ZIP:fail('state exceeds transfer budget')
  boundary=uuid.uuid4().hex
  meta={'name':'PARL_private_state_'+time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())+'.zip','mimeType':'application/zip','parents':[self.folder],'appProperties':{'parl_state':MARKER}}
  body=(f'--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n'.encode()+json.dumps(meta).encode()+f'\r\n--{boundary}\r\nContent-Type: application/zip\r\n\r\n'.encode()+data+f'\r\n--{boundary}--\r\n'.encode())
  hdr={**self.headers,'Content-Type':f'multipart/related; boundary={boundary}'}
  result=json.loads(request(query(UPLOAD,uploadType='multipart',fields='id'),'POST',body,hdr,8192))
  m=self.meta(result['id'])
  if not private(m) or self.folder not in m.get('parents',[]) or m.get('sha256Checksum')!=sha(data):fail('uploaded state verification failed')
  readback=request(query(API+'/files/'+validate_id(m['id']),alt='media'),headers=self.headers)
  if sha(readback)!=sha(data):fail('uploaded state content mismatch')
def unpack(data,root):
 if len(data)>MAX_ZIP:fail('zip too large')
 with zipfile.ZipFile(io.BytesIO(data)) as z:
  seen=set();total=0
  for x in z.infolist():
   if x.filename in seen or x.filename not in ALLOWED|IGNORE or x.is_dir() or (x.external_attr>>16)&0o170000==0o120000:fail('unexpected zip entry')
   seen.add(x.filename);total+=x.file_size
   if total>MAX_UNPACKED:fail('archive expansion exceeds limit')
   if x.filename in ALLOWED:
    p=root/x.filename;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(x))
  if not REQUIRED<=seen:fail('incomplete state bundle')
def quiet(cmd,root,timeout):
 # The research payload never sees OAuth credentials or other repository secrets.
 env={k:os.environ[k] for k in ('PATH','HOME','LANG','LC_ALL','TMPDIR') if k in os.environ}
 p=subprocess.run(cmd,cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=timeout)
 if p.returncode:fail('private computation failed')
 return p.stdout
def verified(root):
 cp=root/'autonomous/state/champion.csv';m=json.loads((root/'autonomous/state/manifest.json').read_text())
 if sha(cp.read_bytes())!=m['sha256']:fail('champion hash mismatch')
 if sha((root/'puzzles.csv').read_bytes())!=m['dataset_sha256']:fail('dataset hash mismatch')
 result=quiet([sys.executable,'solver/verify.py','puzzles.csv','autonomous/state/champion.csv'],root,20).strip()
 match=re.fullmatch(r'valid 1000 total (\d+)',result)
 if not match or int(match[1])!=m['score'] or m['puzzles']!=1000:fail('independent verification failed')
 with sqlite3.connect(root/'autonomous/state/research.sqlite3') as db:
  if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':fail('ledger integrity failure')
  n,total,bad=db.execute('select count(*),sum(score),sum(score>original) from best').fetchone()
  if n!=1000 or total!=m['score'] or bad:fail('ledger regression or score mismatch')
  with cp.open(newline='') as f:rows={r['id']:json.loads(r['program']) for r in csv.DictReader(f)}
  for k,p,score in db.execute('select id,program,score from best'):
   if k not in rows or rows[k]!=json.loads(p) or len(rows[k])!=score:fail('ledger and champion disagree')
  db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
 return m['score']
def merge_proposals(root,raw):
 # Never execute or extract anything from the mailbox. Input is JSON programs
 # plus bounded provenance. Independently replay a complete merged CSV first.
 if len(raw)>MAX_INBOX:fail('candidate packet too large')
 packet=json.loads(raw)
 digest=sha(raw);tag='private-proposal-'+digest
 if not isinstance(packet,dict) or set(packet)-{'schema','dataset_sha256','candidates','evidence'} or packet.get('schema')!=1:
  # Older compatible transports consumed historical envelopes. Only an exact
  # digest previously recorded as verified by the private ledger is a no-op.
  if ledger_path(root).is_file():
   with sqlite3.connect(ledger_path(root)) as db:
    if db.execute("SELECT 1 FROM research_hypotheses WHERE id=? AND status='verified-private-proposal'",(tag,)).fetchone():return False
  fail('invalid candidate packet')
 candidates=packet.get('candidates')
 if not isinstance(candidates,dict) or len(candidates)>1000:fail('invalid candidate list')
 if not candidates:return False
 manifest_path=root/'autonomous/state/manifest.json';manifest=json.loads(manifest_path.read_text())
 if packet.get('dataset_sha256')!=manifest['dataset_sha256']:fail('candidate dataset mismatch')
 evidence=json.dumps(packet.get('evidence',{}),separators=(',',':'),sort_keys=True)
 if len(evidence.encode())>65536:fail('candidate evidence too large')
 with sqlite3.connect(ledger_path(root)) as db:
  if db.execute('SELECT 1 FROM research_hypotheses WHERE id=?',(tag,)).fetchone():return False
  rows={k:(json.loads(p),score,original) for k,p,score,original in db.execute('SELECT id,program,score,original FROM best')}
  if set(candidates)-set(rows):fail('unknown candidate id')
  accepted={}
  for k,program in candidates.items():
   if not isinstance(program,list) or len(program)>4096:fail('invalid candidate program')
   if len(program)<rows[k][1]:accepted[k]=program
  if accepted:
   trial=root/'autonomous/state/proposal.tmp'
   with trial.open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['id','program'])
    for k,(old,_,_) in sorted(rows.items()):w.writerow([k,json.dumps(accepted.get(k,old),separators=(',',':'))])
   expected=sum(len(accepted.get(k,v[0])) for k,v in rows.items())
   if quiet([sys.executable,'solver/verify.py','puzzles.csv',str(trial)],root,20).strip()!=f'valid 1000 total {expected}':fail('candidate independent replay rejected')
   with db:
    for k,new in accepted.items():
     old,prior,original=rows[k];assert len(new)<prior<=original
     enc=lambda v:json.dumps(v,separators=(',',':'),sort_keys=True)
     jid=db.execute('INSERT INTO jobs(day,arm,family,puzzle,inputhash,enginehash,status,charge,cpu,prior,candidate,saved) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(utc_day(),'private-proposal','external',k,sha(enc(old).encode()),digest,'done',0,0,prior,len(new),prior-len(new))).lastrowid
     db.execute('INSERT INTO wins VALUES(?,?,?,?,?,?)',(k,jid,prior,len(new),enc(old),enc(new)))
     db.execute('UPDATE best SET program=?,score=? WHERE id=?',(enc(new),len(new),k))
    db.execute('INSERT INTO research_hypotheses VALUES(?,?,?)',(tag,'verified-private-proposal',evidence))
   cp=root/'autonomous/state/champion.csv';os.replace(trial,cp)
   manifest.update(score=expected,sha256=sha(cp.read_bytes()),reason='independently verified private proposal',completed=db.execute("SELECT count(*) FROM jobs WHERE status in ('done','error')").fetchone()[0],updated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
   manifest_path.write_text(json.dumps(manifest,separators=(',',':'),sort_keys=True))
  else:
   with db:db.execute('INSERT INTO research_hypotheses VALUES(?,?,?)',(tag,'no-new-shorter-program',evidence))
  db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
 return True
def pack(root):
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for name in sorted(ALLOWED):
   p=root/name
   if p.is_file():z.write(p,name)
 return b.getvalue()
# Compute admission before compiling anything. The private ledger, not a
# public parameter list, determines whether an evidence-backed arm can fit.
# Four bounded development/benchmark runs per UTC day on the standard runner.
# 3 workers leave one advertised Linux vCPU for verifier/I/O; 450 CPU s
# fits within 180 s of test wall time plus checkpoint and compiler overhead.
# These are engineering safety ceilings, not a provider entitlement.
DAILY_SEARCH_CPU=1800.0
BATCH_SEARCH_CPU=450.0
WORKERS=3
SEARCH_WALL=180
MAX_JOBS=200
MIN_RATE=.05
RECENT_WINDOW=24
MIN_RECENT_TRIALS=16
def ledger_path(root):return root/'autonomous/state/research.sqlite3'
def utc_day():return datetime.datetime.now(datetime.timezone.utc).date().isoformat()
def usage(db,day):
 charge=0.0
 for table in ('jobs','external_cpu'):
  value=float(db.execute('SELECT coalesce(sum(charge),0) FROM '+table+' WHERE day=?',(day,)).fetchone()[0])
  if not math.isfinite(value) or value<0:fail('invalid private budget ledger')
  charge+=value
 return charge
def identities(root):
 pairs={'group':('autonomous/group.cpp',),'geometry':('autonomous/generative.cpp',),'bank':('phase7/bank_closure.cpp','phase7/bank_tournament.py')}
 return {m:sha(b'cpp17/O3\0'+b''.join((root/p).read_bytes() for p in paths)) for m,paths in pairs.items() if all((root/p).is_file() for p in paths)}
def admission(root,day):
 engines=identities(root)
 # Budget follows the count of genuinely new input/engine pairs and their measured
 # recent cost. Exhausted cohorts and poor recent returns do not justify more CI.
 fpath=root/'phase6/families_bound.csv'
 if not fpath.is_file():fpath=root/'phase2/bounds_final.csv'
 with fpath.open(newline='') as f:families={r['id']:r['family'] for r in csv.DictReader(f)}
 with sqlite3.connect(ledger_path(root)) as db:
  spent=usage(db,day);remaining=min(BATCH_SEARCH_CPU,DAILY_SEARCH_CPU-spent)
  if remaining<=0:return 0.0,spent
  dbhash=db.execute("SELECT v FROM meta WHERE k='dataset'").fetchone()[0]
  best=[(k,sha(json.dumps(json.loads(p),sort_keys=True,separators=(',',':')).encode()),families.get(k)) for k,p in db.execute('SELECT id,program FROM best')]
  minimum=math.inf;demand=0.0
  for arm,spec in db.execute('SELECT id,spec FROM arms'):
   a=json.loads(spec);key=engines.get(a['mode'])
   if key is None:continue
   cap=float(a['cpu'])*1.35
   if not math.isfinite(cap) or cap<=0:fail('invalid arm reservation')
   evidence=db.execute("SELECT family,coalesce(sum(saved),0),coalesce(sum(charge),0),count(*),sum(status='error') FROM jobs WHERE arm=? AND enginehash=? GROUP BY family",(arm,key)).fetchall()
   tried={(k,h) for k,h in db.execute('SELECT puzzle,inputhash FROM jobs WHERE arm=? AND enginehash=?',(arm,key))}
   for fam,saved,charge,count,errors in evidence:
    if saved<=0 or saved/max(.02,charge)<MIN_RATE or (count>=4 and errors>=count*.75):continue
    recent=db.execute("SELECT coalesce(saved,0),charge,status FROM jobs WHERE arm=? AND enginehash=? AND family=? AND status IN ('done','error') ORDER BY jid DESC LIMIT ?",(arm,key,fam,RECENT_WINDOW)).fetchall()
    if len(recent)>=MIN_RECENT_TRIALS and (sum(x[0] for x in recent)/max(.02,sum(x[1] for x in recent))<MIN_RATE or sum(x[2]=='error' for x in recent)>=len(recent)*.75):continue
    untried=sum((k,h if a['mode'] in ('group','bank') else dbhash) not in tried for k,h,f in best if f==fam)
    if not untried:continue
    measured=sum(x[1] for x in recent)/len(recent) if recent else charge/count
    estimate=max(.02,min(cap,2*measured))
    demand+=max(cap,untried*estimate)
    minimum=min(minimum,cap)
  amount=min(remaining,demand)
  return (amount if amount>=minimum else 0.0),spent
def reserve(root,day,lease,amount):
 with sqlite3.connect(ledger_path(root)) as db:
  with db:
   if amount<=0 or usage(db,day)+amount>DAILY_SEARCH_CPU+1e-8:fail('daily research budget exceeded')
   db.execute('INSERT INTO external_cpu(day,phase,charge) VALUES(?,?,?)',(day,lease,amount))
  db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
def release(root,day,lease):
 with sqlite3.connect(ledger_path(root)) as db:
  with db:
   if db.execute('DELETE FROM external_cpu WHERE day=? AND phase=?',(day,lease)).rowcount!=1:fail('reservation missing')
  db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
def job_snapshot(root,day):
 with sqlite3.connect(ledger_path(root)) as db:
  n,cpu=db.execute("SELECT count(*),coalesce(sum(cpu),0) FROM jobs WHERE day=? AND status IN ('done','error')",(day,)).fetchone()
  return n,float(cpu),usage(db,day)
STAGE='startup'
def set_stage(value):
 global STAGE
 STAGE=value
def record_agent_evidence(root):
 # Load only checked-in, reviewed code; Python -I deliberately excludes local imports.
 import importlib.util
 path=pathlib.Path(__file__).with_name('agent_lifecycle.py')
 spec=importlib.util.spec_from_file_location('parl_agent_lifecycle',path)
 mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 mod.persist(root,identities(root))
def run():
 set_stage('repository-preflight')
 if os.environ.get('GITHUB_REPOSITORY')!='pawansatoshi/PARL' or os.environ.get('GITHUB_REF')!='refs/heads/main':fail('disallowed repository/ref')
 preflight=os.environ.get('PARL_PREFLIGHT_ONLY')=='1' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch'
 if not preflight and os.environ.get('PARL_ZERO_OVERAGE_VERIFIED')!='1':fail('zero-overage authorization absent')
 if os.environ.get('RUNNER_DEBUG')=='1':fail('debug logging is not permitted')
 from datetime import datetime,timezone
 if datetime.now(timezone.utc)>=datetime(2027,1,28,23,59,tzinfo=timezone.utc):fail('competition deadline')
 set_stage('config-parse')
 cfg=json.loads(os.environ['PARL_DRIVE_CONFIG'])
 set_stage('drive-oauth-and-permissions')
 store=Drive(cfg)
 # Do not expose the credential to subprocesses even if malicious environment output occurs.
 del os.environ['PARL_DRIVE_CONFIG']
 with tempfile.TemporaryDirectory(prefix='parl-private-') as p:
  root=pathlib.Path(p)
  set_stage('private-state-download')
  original=store.latest(require_marker=not preflight)
  set_stage('archive-validation')
  unpack(original,root)
  set_stage('checkpoint-verification')
  before=verified(root)
  if preflight:
   # Manual-only authorization check: no solver compilation or research.
   store.upload(original)
   print('PASS: restricted offline authorization, owner-only state, quota, independent checkpoint validation and private read/write. No research executed.')
   return
  set_stage('candidate-mailbox-read')
  raw=store.inbox()
  set_stage('candidate-validation-and-merge')
  if merge_proposals(root,raw):
   after_proposal=verified(root)
   if after_proposal>before:fail('proposal regression')
   record_agent_evidence(root)
   store.upload(pack(root));before=after_proposal
   print('Private candidate packet independently checked and state preserved.')
  set_stage('research-admission')
  day=utc_day()
  batch,spent=admission(root,day)
  if not batch:
   print('No research executed: daily budget or evidence-backed arm admission is closed.');return
  # Immutable pessimistic reservation is durable even if the runner crashes.
  # Only the local working copy releases it until a validated successor is uploaded.
  lease='remote-search-reservation-'+uuid.uuid4().hex
  reserve(root,day,lease,batch)
  verified(root)
  set_stage('reservation-checkpoint-upload')
  store.upload(pack(root))
  release(root,day,lease)
  prior_jobs,prior_cpu,prior_charge=job_snapshot(root,day)
  with (root/'autonomous/state/champion.csv').open(newline='') as f:before_rows={r['id']:len(json.loads(r['program'])) for r in csv.DictReader(f)}
  set_stage('bounded-research-execution')
  for stem in ('group','generative'):
   quiet(['g++','-O3','-std=c++17','autonomous/'+stem+'.cpp','-o','autonomous/'+stem],root,35)
  if (root/'phase7/bank_closure.cpp').is_file() and (root/'phase7/bank_tournament.py').is_file():
   quiet(['g++','-O3','-std=c++17','phase7/bank_closure.cpp','-o','phase7/bank_closure'],root,35)
  args=[sys.executable,'autonomous/worker.py','--evidence-only','--workers',str(WORKERS),'--batch-cpu',str(batch),'--daily-cpu',str(DAILY_SEARCH_CPU),'--wall',str(SEARCH_WALL),'--max-jobs',str(MAX_JOBS)]
  if (root/'phase6/families_bound.csv').is_file():args+=['--families','phase6/families_bound.csv']
  quiet(args,root,240)
  set_stage('final-independent-verification')
  after=verified(root)
  jobs,cpu,charged=job_snapshot(root,day)
  if utc_day()!=day or charged>DAILY_SEARCH_CPU+1e-8 or charged-prior_charge>batch+1e-8:
   fail('budget transaction exceeded reservation')
  if jobs<prior_jobs or cpu<prior_cpu:fail('job ledger regression')
  if after>before:fail('regression')
  with (root/'autonomous/state/champion.csv').open(newline='') as f:after_rows={r['id']:len(json.loads(r['program'])) for r in csv.DictReader(f)}
  if before_rows.keys()!=after_rows.keys() or any(after_rows[k]>v for k,v in before_rows.items()):fail('per-puzzle regression')
  set_stage('final-private-state-upload')
  record_agent_evidence(root)
  data=pack(root);store.upload(data)
 if jobs>prior_jobs and cpu>prior_cpu:
  print('Private computational jobs executed; state independently verified and preserved.')
 else:
  print('No research executed: no completed positive-CPU job; verified state preserved.')
def main():
 try:run()
 except Exception as exc:
  # Emit only a non-sensitive stage, exception class and optional HTTP status.
  # Never print exception text, URLs, response bodies, solver output or secrets.
  kind=type(exc).__name__;status=getattr(exc,'code',None)
  suffix=f' http_status={status}' if isinstance(status,int) else ''
  print(f'Private research stopped safely; stage={STAGE}; error={kind}{suffix}',file=sys.stderr);sys.exit(1)
if __name__=='__main__':main()

