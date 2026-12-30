"""Synthetic security tests only; no private data or network access."""
import importlib.util,io,json,os,tempfile,unittest,zipfile,pathlib
P=pathlib.Path(__file__).resolve().parent.parent/'tools/drive_research.py'
spec=importlib.util.spec_from_file_location('drive_research',P);d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
def bundle(extra=None):
 b=io.BytesIO()
 with zipfile.ZipFile(b,'w') as z:
  for p in d.REQUIRED:z.writestr(p,'test')
  if extra:z.writestr(extra,'unsafe')
 return b.getvalue()
class Tests(unittest.TestCase):
 def test_owner_only(self):
  m={'ownedByMe':True,'shared':False,'permissions':[{'type':'user','role':'owner'}]}
  self.assertTrue(d.private(m));self.assertFalse(d.private({**m,'shared':True}));self.assertFalse(d.private({**m,'permissions':m['permissions']+[{'type':'anyone','role':'reader'}]}));self.assertFalse(d.private({**m,'permissions':[]}))
 def test_traversal_rejected(self):
  with tempfile.TemporaryDirectory() as t:
   with self.assertRaises(RuntimeError):d.unpack(bundle('../escape'),pathlib.Path(t))
 def test_whitelist_pack(self):
  with tempfile.TemporaryDirectory() as t:
   p=pathlib.Path(t);d.unpack(bundle(),p);(p/'secret.txt').write_text('not included')
   with zipfile.ZipFile(io.BytesIO(d.pack(p))) as z:self.assertEqual(set(z.namelist()),d.REQUIRED)
 def test_wrong_repo_fails_before_network(self):
  from unittest.mock import patch
  with patch.dict(os.environ,{'GITHUB_REPOSITORY':'other/repo','GITHUB_REF':'refs/heads/main','PARL_ZERO_OVERAGE_VERIFIED':'1'},clear=True):
   with patch.object(d,'request',side_effect=AssertionError('network forbidden')):
    with self.assertRaises(RuntimeError):d.run()
 def test_unverified_budget_fails_before_network(self):
  from unittest.mock import patch
  with patch.dict(os.environ,{'GITHUB_REPOSITORY':'pawansatoshi/PARL','GITHUB_REF':'refs/heads/main'},clear=True):
   with patch.object(d,'request',side_effect=AssertionError('network forbidden')):
    with self.assertRaises(RuntimeError):d.run()
 def test_overbroad_scope_rejected_before_network(self):
  from unittest.mock import patch
  with patch.object(d,'request',side_effect=AssertionError('network forbidden')):
   with self.assertRaises(RuntimeError):d.Drive({'scopes':['https://www.googleapis.com/auth/drive']})
class AuthorizationTests(unittest.TestCase):
 def test_manual_preflight_exactly_one_private_copy_no_engine(self):
  from unittest.mock import patch
  original=bundle();calls=[]
  class LocalStore:
   def latest(self,require_marker):calls.append(('read',require_marker));return original
   def upload(self,data):calls.append(('write',data==original))
  env={'GITHUB_REPOSITORY':'pawansatoshi/PARL','GITHUB_REF':'refs/heads/main','GITHUB_EVENT_NAME':'workflow_dispatch','PARL_PREFLIGHT_ONLY':'1','PARL_DRIVE_CONFIG':'{}'}
  with patch.dict(os.environ,env,clear=True),patch.object(d,'Drive',return_value=LocalStore()),patch.object(d,'verified',return_value=100),patch.object(d,'quiet',side_effect=AssertionError('no solver execution')):
   d.run()
  self.assertEqual(calls,[('read',False),('write',True)])
 def test_scheduled_preflight_cannot_override_budget(self):
  from unittest.mock import patch
  env={'GITHUB_REPOSITORY':'pawansatoshi/PARL','GITHUB_REF':'refs/heads/main','GITHUB_EVENT_NAME':'schedule','PARL_PREFLIGHT_ONLY':'1','PARL_DRIVE_CONFIG':'{}'}
  with patch.dict(os.environ,env,clear=True),patch.object(d,'Drive',side_effect=AssertionError('no network')):
   with self.assertRaises(RuntimeError):d.run()
 def test_starting_research_requires_private_marker(self):
  from unittest.mock import patch
  o=object.__new__(d.Drive);o.folder='abcdefghij';o.bootstrap='klmnopqrst';o.api=lambda *a,**kw:{'files':[]}
  with patch.object(o,'meta',side_effect=AssertionError('do not fall back to unverified bootstrap')):
   with self.assertRaises(RuntimeError):o.latest(require_marker=True)
 def test_token_response_scope_is_mandatory(self):
  from unittest.mock import patch
  cfg=dict(scopes=[d.SCOPE],folder_id='abcdefghij',bootstrap_file_id='klmnopqrst',bootstrap_sha256='a'*64,client_id='x',client_secret='x',refresh_token='x')
  with patch.object(d,'request',return_value=b'{"access_token":"dummy"}'):
   with self.assertRaises(RuntimeError):d.Drive(cfg)
 def test_setup_restricted_scope_and_config_permissions(self):
  import sys,contextlib,stat
  from unittest.mock import patch
  hpath=P.parent/'parl_oauth_setup.py';sp=importlib.util.spec_from_file_location('oauth_setup',hpath);h=importlib.util.module_from_spec(sp);sp.loader.exec_module(h)
  with self.assertRaises(h.SafeError):h.validate_token({'access_token':'dummy','scope':'https://www.googleapis.com/auth/drive'})
  with self.assertRaises(h.SafeError):h.validate_token({'access_token':'dummy'})
  class LocalDrive:
   def __init__(self,token):self.token=token
   def quota(self,n):return 'owner@example.invalid'
   def folder(self):return 'abcdefghij'
   def bootstrap(self,f,raw):self.raw=raw;return 'klmnopqrst'
   def check(self,*a):return b'synthetic'
  with tempfile.TemporaryDirectory() as td:
   td=pathlib.Path(td);client=td/'web.json';client.write_text(json.dumps({'web':{'client_id':'dummy.apps.googleusercontent.com','client_secret':'secret-synthetic'}}))
   archive=td/'bootstrap.zip';archive.write_bytes(bundle());config=td/'private'/'config.json'
   args=['helper','--credentials',str(client),'--bootstrap',str(archive),'--expected-sha256',h.sha(archive.read_bytes()),'--output',str(config)]
   out=io.StringIO()
   with patch.object(sys,'argv',args),patch.object(sys.stdin,'isatty',return_value=True),patch.object(h.getpass,'getpass',return_value='refresh-synthetic'),patch.object(h,'refresh',return_value='access-synthetic'),patch.object(h,'Drive',LocalDrive),patch('builtins.input',return_value='YES'),contextlib.redirect_stdout(out):
    h.main()
   self.assertEqual(stat.S_IMODE(config.stat().st_mode),0o600);v=json.loads(config.read_text())
   self.assertEqual(set(v['scopes']),{h.SCOPE});self.assertEqual(v['bootstrap_sha256'],h.sha(archive.read_bytes()))
   self.assertNotIn('refresh-synthetic',out.getvalue());self.assertNotIn('secret-synthetic',out.getvalue())
   with self.assertRaises(h.SafeError):h.save(config,v)
class BudgetTests(unittest.TestCase):
 def fixture(self,root,spent):
  import sqlite3
  for name in ('autonomous/group.cpp','autonomous/generative.cpp','phase7/bank_closure.cpp','phase7/bank_tournament.py'):
   p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('synthetic')
  dbp=d.ledger_path(root);dbp.parent.mkdir(parents=True)
  (root/'phase6').mkdir()
  (root/'phase6/families_bound.csv').write_text('id,family\n'+''.join('p'+str(i)+',synthetic\n' for i in range(5)))
  with sqlite3.connect(dbp) as db:
   db.executescript("CREATE TABLE arms(id TEXT,spec TEXT);CREATE TABLE best(id TEXT,program TEXT);CREATE TABLE meta(k TEXT,v TEXT);CREATE TABLE jobs(jid INTEGER PRIMARY KEY,day TEXT,arm TEXT,enginehash TEXT,family TEXT,saved INTEGER,charge REAL,status TEXT,cpu REAL,puzzle TEXT,inputhash TEXT);CREATE TABLE external_cpu(day TEXT,phase TEXT,charge REAL,PRIMARY KEY(day,phase));")
   db.execute('INSERT INTO arms VALUES(?,?)',('a',json.dumps({'mode':'bank','cpu':4})))
   db.execute('INSERT INTO meta VALUES(?,?)',('dataset','synthetic'))
   db.executemany('INSERT INTO best VALUES(?,?)',[('p'+str(i),'[]') for i in range(5)])
   db.execute('INSERT INTO jobs(day,arm,enginehash,family,saved,charge,status,cpu,puzzle,inputhash) VALUES(?,?,?,?,?,?,?,?,?,?)',('2000-01-01','a',d.identities(root)['bank'],'synthetic',2,4,'done',4,'p0',d.sha(b'[]')))
   db.execute('INSERT INTO external_cpu VALUES(?,?,?)',('2026-12-26','prior',spent))
 def test_admission_and_lease(self):
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td);self.fixture(root,1790)
   amount,spent=d.admission(root,'2026-12-26');self.assertEqual((amount,spent),(10,1790))
   d.reserve(root,'2026-12-26','test-lease',amount)
   self.assertEqual(d.admission(root,'2026-12-26'),(0.0,1800))
   d.release(root,'2026-12-26','test-lease')
   self.assertEqual(d.admission(root,'2026-12-26'),(10,1790))
   with self.assertRaises(RuntimeError):d.reserve(root,'2026-12-26','bad',11)
 def test_budget_below_evidence_reservation(self):
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td);self.fixture(root,1796)
   self.assertEqual(d.admission(root,'2026-12-26'),(0.0,1796))
   self.assertAlmostEqual(d.admission(root,'2026-12-27')[0],21.6)
 def test_recent_no_return_and_exhausted_cases_retire(self):
  import sqlite3
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td);self.fixture(root,0)
   with sqlite3.connect(d.ledger_path(root)) as db:
    for i in range(24):
     db.execute('INSERT INTO jobs(day,arm,enginehash,family,saved,charge,status,cpu,puzzle,inputhash) VALUES(?,?,?,?,?,?,?,?,?,?)',('2000-01-01','a',d.identities(root)['bank'],'synthetic',0,1,'done',1,'p0','older'))
   self.assertEqual(d.admission(root,'2026-12-26'),(0.0,0))
 def test_stale_engine_not_admitted(self):
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td);self.fixture(root,0)
   (root/'phase7/bank_closure.cpp').write_text('changed')
   self.assertEqual(d.admission(root,'2026-12-26'),(0.0,0))
 def test_noop_research_no_upload_or_compile(self):
  import contextlib
  from unittest.mock import patch
  original=bundle();calls=[]
  class LocalStore:
   def latest(self,require_marker):calls.append(('read',require_marker));return original
   def inbox(self):return b'{"schema":1,"candidates":{}}'
   def upload(self,data):raise AssertionError('no write for denied admission')
  env={'GITHUB_REPOSITORY':'pawansatoshi/PARL','GITHUB_REF':'refs/heads/main','GITHUB_EVENT_NAME':'schedule','PARL_ZERO_OVERAGE_VERIFIED':'1','PARL_DRIVE_CONFIG':'{}'}
  out=io.StringIO()
  with patch.dict(os.environ,env,clear=True),patch.object(d,'Drive',return_value=LocalStore()),patch.object(d,'verified',return_value=100),patch.object(d,'admission',return_value=(0,176)),patch.object(d,'quiet',side_effect=AssertionError('no compiler')),contextlib.redirect_stdout(out):
   d.run()
  self.assertEqual(calls,[('read',True)])
  self.assertIn('No research executed',out.getvalue())
class ProposalTests(unittest.TestCase):
 def test_empty_message_no_state_change(self):
  with tempfile.TemporaryDirectory() as td:self.assertFalse(d.merge_proposals(pathlib.Path(td),b'{"schema":1,"candidates":{}}'))
 def test_no_executable_input(self):
  with tempfile.TemporaryDirectory() as td:
   with self.assertRaises(RuntimeError):d.merge_proposals(pathlib.Path(td),b'{"schema":1,"candidates":{},"code":"anything"}')
 def test_dataset_mismatch(self):
  with tempfile.TemporaryDirectory() as td:
   p=pathlib.Path(td);m=p/'autonomous/state/manifest.json';m.parent.mkdir(parents=True);m.write_text('{"dataset_sha256":"proper"}')
   with self.assertRaises(RuntimeError):d.merge_proposals(p,b'{"schema":1,"dataset_sha256":"wrong","candidates":{"p":[]}}')
class DiagnosticTests(unittest.TestCase):
 def test_invalid_private_config_reports_safe_stage_only(self):
  import contextlib
  from unittest.mock import patch
  env={'GITHUB_REPOSITORY':'pawansatoshi/PARL','GITHUB_REF':'refs/heads/main','GITHUB_EVENT_NAME':'schedule','PARL_ZERO_OVERAGE_VERIFIED':'1','PARL_DRIVE_CONFIG':'not-json'}
  err=io.StringIO()
  with patch.dict(os.environ,env,clear=True),contextlib.redirect_stderr(err):
   with self.assertRaises(SystemExit):d.main()
  self.assertIn('stage=config-parse',err.getvalue())
  self.assertIn('error=JSONDecodeError',err.getvalue())
  self.assertNotIn('not-json',err.getvalue())
if __name__=='__main__':unittest.main()


class ReplayEnvelopeTests(unittest.TestCase):
 def test_consumed_legacy_packet_is_idempotent(self):
  import sqlite3
  raw=b'{"schema_version":1,"candidates":{"example":[]}}'
  with tempfile.TemporaryDirectory() as td:
   p=pathlib.Path(td);dbp=d.ledger_path(p);dbp.parent.mkdir(parents=True)
   with sqlite3.connect(dbp) as db:
    db.execute('CREATE TABLE research_hypotheses(id TEXT PRIMARY KEY,status TEXT)')
    db.execute('INSERT INTO research_hypotheses VALUES(?,?)',('private-proposal-'+d.sha(raw),'verified-private-proposal'))
   self.assertFalse(d.merge_proposals(p,raw))
   with self.assertRaises(RuntimeError):d.merge_proposals(p,raw+b' ')
