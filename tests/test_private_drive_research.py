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
if __name__=='__main__':unittest.main()
