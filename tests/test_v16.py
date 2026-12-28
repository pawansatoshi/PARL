import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from tools import v16

class Vault:
    def __init__(self):
        self.items={'state':b'old','engine':b'bad'}
    def latest_item(self,k):return self.items.get(k)
    def put(self,k,data):self.items[k]=data

class Checks(unittest.TestCase):
    def test_host(self):
        for url in ['localhost','parl-v16.a.workers.dev/other','parl-v16.test.workers.dev.evil','a@b']:
            with self.assertRaises(ValueError):v16.signal(url)
    def test_bad_pin(self):
        with self.assertRaises(ValueError):v16.cycle(Vault(),None,True)
    def test_not_running(self):
        for pre,score,reserved in [(True,150000,{}),(False,99999,{}),(False,150000,{v16.now().date().isoformat():1})]:
            store=Vault()
            with patch.object(v16,'load',return_value=dict(reserved=reserved,score=score)):
                v16.cycle(store,None,pre)
                self.assertNotIn('lease',store.items)
    def test_transport(self):
        for delta in [-1,1]:
            store=Vault()
            def fake(cmd,root,timeout):
                if 'run' in cmd:
                    (root/'state.json').write_text(json.dumps(dict(seq=2,score=150000+delta,
                        reserved={'2027-01-04':1},history=[dict(seq=2,hash='test')])))
                return json.dumps(dict(valid=1000,regressions=int(delta>0),score=150000+delta,sha256='test'))
            date=v16.dt.datetime(2027,1,4,1,tzinfo=v16.dt.timezone.utc)
            with TemporaryDirectory() as tmp, patch.object(v16,'now',return_value=date),patch.object(
                v16,'load',return_value=dict(seq=1,reserved={},score=150000)),patch.object(v16.drive,'quiet',side_effect=fake):
                root=Path(tmp)
                (root/'champion.csv').touch()
                if delta>0:
                    with self.assertRaises(ValueError):v16.cycle(store,root,False)
                    self.assertEqual(store.items['state'],b'old')
                else:
                    v16.cycle(store,root,False)
                    self.assertEqual(json.loads(store.items['state'])['score'],149999)
                self.assertIn('Closed',v16.cycle(store,root,False))
