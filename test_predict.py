from types import SimpleNamespace as N
import json,unittest
from pathlib import Path
class Tests(unittest.TestCase):
 def setUp(self):
  i=lambda f:f
  gl=N(public=N(view=i,write=i),vm=N(UserError=ValueError),message=N(sender_address='A'),contract=N(Contract=object),eq_principle=N(strict_eq=lambda f:f()))
  e=dict(gl=gl,TreeMap=dict)
  exec(Path('PredictX.py').read_text().replace('import genlayer as gl','').replace('from genlayer.storage import TreeMap',''),e)
  self.t=1704067200
  self.clock=self.t-500
  e['now']=lambda:self.clock
  e['observe']=lambda t,step:json.dumps(self.q)
  self.c=e['PredictX']()
  self.c.markets={};self.c.ids={}
  self.c.create(str(self.t),'100')
  self.key=str(self.t)+'-100'
  self.q=[10000,10000,10000]
 def test_lock(self):
  self.c.play(self.key,'YES')
  with self.assertRaises(ValueError):self.c.play(self.key,'NO')
 def test_close(self):
  self.clock=self.t
  for op in ['YES','SETTLE']:
   with self.assertRaises(ValueError):self.c.play(self.key,op)
 def test_equal(self):
  self.clock+=7700
  self.c.play(self.key,'SETTLE')
  self.assertEqual(json.loads(self.c.get(self.key))['winner'],'NO')
  with self.assertRaises(ValueError):self.c.play(self.key,'SETTLE')
 def test_retry(self):
  self.clock+=7700
  for q in ([None,None,10000],[10000,10040,10080],[9000,11000,None],[10100,10102,50000]):
   self.q=q
   self.c.play(self.key,'SETTLE')
   self.assertEqual(json.loads(self.c.get(self.key))['winner'],'YES' if q[0]==10100 else '')
 def test_minute(self):
  key="m-"+self.key
  self.c.minute(str(self.t),"100")
  self.c.play(key,"YES")
  self.clock=self.t+119
  with self.assertRaises(ValueError): self.c.play(key,"SETTLE")
  self.clock+=1
  self.c.play(key,"SETTLE")
  m=json.loads(self.c.get(key))
  self.assertEqual(m["winner"],"NO")
  self.assertEqual(m["votes"],{"a":"YES"})
  self.assertIn("granularity=60",m["sources"][0])
  self.assertIn("step=60",m["sources"][1])
  self.assertIn("1m:",m["sources"][2])
 def test_pages(self):
  for i in range(11): self.c.minute(str(self.t),str(i+1))
  first=json.loads(self.c.page("0"))
  rest=json.loads(self.c.page("2"))
  self.assertEqual([int(m["index"]) for m in first+rest],list(range(12,0,-1)))
 def test_duplicate(self):
  with self.assertRaises(ValueError): self.c.create(str(self.t),"100")
 def test_invalid(self):
  for n in ["0","-5","100.4","1e3"]:
   with self.assertRaises(ValueError):self.c.minute(str(self.t),n)
  for start in [self.t+1,self.t-600,self.t+31*86400]:
   with self.assertRaises(ValueError):self.c.minute(str(start),"100")
