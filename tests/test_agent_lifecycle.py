import importlib.util,pathlib,sqlite3,unittest,json
p=pathlib.Path(__file__).resolve().parents[1]/'tools/agent_lifecycle.py'
s=importlib.util.spec_from_file_location('lifecycle',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Lifecycle(unittest.TestCase):
 def test_roster(self):
  self.assertEqual(len(m.ROLES),26)
  self.assertEqual(len(set(r[0] for r in m.ROLES)),26)
 def test_no_fabricated_score(self):
  self.assertIsNone(m.score([])['fitness'])
  self.assertEqual(m.score([(0,1,'done','p')]*16)['status'],'REVIEW')
 def test_positive_receipt_is_provisional(self):
  self.assertEqual(m.score([(1,1,'done','p')]*16)['status'],'EVIDENCE_BACKED')
  self.assertEqual(m.score([(1,1,'done','p')]*16)['promotion'],'PROSPECTIVE_HOLDOUT_REQUIRED')
 def test_split_stable(self):
  self.assertEqual(m.split('x','p'),m.split('x','p'))
  self.assertEqual(set(m.split('x',str(i)) for i in range(100)),{'training','holdout'})
 def test_real_ledger_join_and_spawn(self):
  with sqlite3.connect(':memory:') as db:
   db.executescript("create table arms(id,spec);create table meta(k,v);create table jobs(jid,arm,enginehash,family,puzzle,status,charge,saved,prior,candidate);create table wins(job_id,puzzle,prior,score);")
   db.execute("insert into meta values('dataset','synthetic')")
   for arm,mode in [('a','group'),('b','bank')]:
    db.execute('insert into arms values(?,?)',(arm,json.dumps({'mode':mode})))
    for i in range(16):
     j=arm+str(i)
     db.execute('insert into jobs values(?,?,?,?,?,?,?,?,?,?)',(j,arm,mode,'f',j,'done',1,1,5,4))
     db.execute('insert into wins values(?,?,?,?)',(j,j,5,4))
   snap=m.inspect(db,{'group':'group','bank':'bank'})
   self.assertEqual(len(snap['proposals']),1)
   self.assertEqual(snap['proposals'][0]['status'],'NURSERY')
   self.assertEqual(snap,m.inspect(db,{'group':'group','bank':'bank'}))
   db.execute("delete from wins where job_id='a0'")
   with self.assertRaises(ValueError):m.inspect(db,{'group':'group','bank':'bank'})
