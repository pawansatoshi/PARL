"""PARL agent lifecycle. Data-only curricula, no model-generated execution.

The verified private SQLite ledger is the source of scores. Historical trials
are NOT unseen holdouts. No agent may change verification, budget, or champions.
"""
import hashlib,json,math,sqlite3
from pathlib import Path

# These are research mandates, not claims of historical attribution or affiliation.
# A mandate without an executable, evaluated arm remains a research-only role.
ROLES=(
 ('aryabhata','integer decomposition and kuttaka','group'),
 ('brahmagupta','algebraic identities',None),
 ('bhaskara','cyclic integer search',None),
 ('ramanujan','identity and pattern hypotheses',None),
 ('vedic','study documented shortcuts; prove legality and provenance',None),
 ('euclid','GCD and exact quotient decomposition',None),
 ('euler','number-theoretic transformations',None),
 ('gauss','modular structure',None),
 ('fermat','modular arithmetic and factor search',None),
 ('lagrange','constrained optimization',None),
 ('isro','review public ISRO scientific optimization publications',None),
 ('nasa','review NASA NTRS public scientific computing publications',None),
 ('scientific-computing','efficient scientific computation',None),
 ('deepmind-methods','evaluator-driven discovery literature',None),
 ('funsearch','program evolution with fixed evaluator',None),
 ('evolution','bounded mutation and portfolio search',None),
 ('sat-smt','exact finite-domain synthesis',None),
 ('egraph','equivalence saturation and cost extraction',None),
 ('addition-chain','joint arithmetic chains',None),
 ('register','register-aware bank scheduling','bank'),
 ('pattern','latent multi-target generator discovery','geometry'),
 ('lower-bound','sound scoped lower bounds',None),
 ('hybrid','combine independently effective legal methods',None),
 ('failure','preserve negative experiments',None),
 ('critic','challenge mathematical assumptions',None),
 ('distillation','reusable verified discoveries',None),
)
MIN_TRIALS=16
MIN_RATE=.05

def digest(obj):
 return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def split(dataset_hash,puzzle):
 """Freeze split before any new trial. Used prospectively; retrospect is not a qualification."""
 return 'holdout' if int(digest([dataset_hash,puzzle]),16)%5==0 else 'training'

def score(rows):
 """Rows are measured ledger outcomes (not agent self-reports).
 100-point provisional fitness, never a replacement for proof or holdout.
 """
 if not rows:return {'fitness':None,'status':'UNTESTED','trust':None,'trials':0}
 n=len(rows);saved=sum(r[0] for r in rows);cost=sum(r[1] for r in rows)
 reliability=sum(r[2]=='done' for r in rows)/n
 rate=saved/cost if cost>0 else 0
 fit=round(40*min(saved/10,1)+35*min(rate/MIN_RATE,1)+25*reliability,2)
 status='EVIDENCE_BACKED' if n>=MIN_TRIALS and rate>=MIN_RATE and reliability==1 else 'NURSERY' if n<MIN_TRIALS else 'REVIEW'
 return {'fitness':fit,'status':status,'trust':round(.2+2.3*fit/100,3),'trials':n,'saved':saved,'charged_cpu':round(cost,6),'rate':round(rate,6),'reliability':reliability,'promotion':'PROSPECTIVE_HOLDOUT_REQUIRED'}

def inspect(db,identities):
 """Read actual arm/version/family evidence; do not count zero-CPU imports."""
 arms={k:json.loads(s) for k,s in db.execute('select id,spec from arms')}
 records={}
 for arm,engine,family,puzzle,status,charge,saved,prior,candidate,win in db.execute("""
 select j.arm,j.enginehash,j.family,j.puzzle,j.status,j.charge,j.saved,j.prior,j.candidate,
 case when exists(select 1 from wins w where w.job_id=j.jid and w.puzzle=j.puzzle
 and w.prior=j.prior and w.score=j.candidate) then 1 else 0 end
 from jobs j where j.status in ('done','error') and j.charge>0
 """):
  mode=arms.get(arm,{}).get('mode')
  if identities.get(mode)!=engine:continue
  if not isinstance(charge,(int,float)) or not math.isfinite(charge) or charge<=0:raise ValueError('invalid charge')
  saved=max(0,int(saved or 0))
  if saved and (status!='done' or not win or not isinstance(prior,int) or not isinstance(candidate,int) or prior-candidate!=saved):
   raise ValueError('unverified saving')
  records.setdefault((arm,mode,family),[]).append((saved,charge,status,puzzle))
 out=[]
 for (arm,mode,family),rows in sorted(records.items()):
  out.append({'arm':arm,'mode':mode,'family':family,**score(rows)})
 dataset=db.execute("select v from meta where k='dataset'").fetchone()[0]
 roster=[]
 for name,mandate,mode in ROLES:
  # Operational engine evidence is associated with a method, never credited to a mathematician.
  evidence=[x for x in out if x['mode']==mode] if mode else []
  roster.append({'id':name,'mandate':mandate,'backend':mode,'status':'METHOD_EVIDENCE_AVAILABLE' if evidence else 'RESEARCH_ONLY','observed_arms':len(evidence)})
 eligible=sorted((x for x in out if x['status']=='EVIDENCE_BACKED'),key=lambda x:(-x['rate'],x['arm'],x['family']))
 proposals=[]
 # Hybrid candidates use two distinct existing, measured mechanisms. No arbitrary code,
 # no auto promotion, no new resource: the governor must admit an actual holdout job.
 for i,a in enumerate(eligible):
  for b in eligible[i+1:]:
   if a['mode']==b['mode']:continue
   parents=sorted([(a['arm'],a['mode'],a['family']),(b['arm'],b['mode'],b['family'])])
   spec={'parents':parents,'dataset_sha256':dataset,'kind':'sequential-portfolio','status':'NURSERY','budget':'existing caps only','train_split':'sha256 mod 5 != 0','holdout_split':'sha256 mod 5 == 0','promotion':'fresh matched holdout and independent strict replay'}
   spec['id']='hybrid-'+digest(parents)[:20]
   proposals.append(spec)
   break
  if proposals:break
 return {'schema':1,'roster':roster,'arm_evidence':out,'proposals':proposals,'note':'Historical evidence only; no new code or proven holdout promotion.'}

def persist(root,identities):
 """Persist in existing private authoritative ledger. No additional I/O or remote call."""
 p=Path(root)/'autonomous/state/research.sqlite3'
 with sqlite3.connect(p) as db:
  snapshot=inspect(db,identities)
  db.execute('CREATE TABLE IF NOT EXISTS parl_agent_lifecycle(id TEXT PRIMARY KEY,payload TEXT NOT NULL)')
  payload=json.dumps(snapshot,separators=(',',':'),sort_keys=True)
  db.execute('INSERT INTO parl_agent_lifecycle VALUES(?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload',('current',payload))
  db.commit()
  db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
 return snapshot
