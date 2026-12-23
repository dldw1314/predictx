from pathlib import Path
from types import SimpleNamespace as N
import json,unittest
class FootballTests(unittest.TestCase):
 def setUp(self):
  self.f=json.loads(Path('fixtures.json').read_text())[1]
  e,i,c,h,a,k,home,away=self.f
  self.row=dict(event=int(e),id=int(i),code=int(c),team_h=int(h),team_a=int(a),kickoff_time=k,started=False,finished=False)
  teams=[dict(id=int(h),name=home),dict(id=int(a),name=away)]
  identity=lambda f:f
  gl=N(contract=N(Contract=object),message=N(sender_address='a'),vm=N(UserError=ValueError),public=N(write=identity,view=identity),eq_principle=N(strict_eq=lambda f:f()))
  env=dict(gl=gl,TreeMap=dict)
  exec(Path('Football.py').read_text().replace('import genlayer as gl','').replace('from genlayer.storage import TreeMap',''),env)
  env['fetch']=lambda path:[self.row] if 'fixtures' in path else dict(teams=teams)
  self.ts=int(env['datetime'].fromisoformat(k).timestamp())-600
  env['now']=lambda:self.ts
  self.m=env['Football']()
  self.m.ids={}
  self.m.markets={}
  self.key='LIVE-'+c
  self.m.create(self.f,'LIVE')
 def test_cutoff(self):
  self.m.play(self.key,'YES')
  with self.assertRaises(ValueError):self.m.play(self.key,'NO')
  with self.assertRaises(ValueError):self.m.play(self.key,'SETTLE')
  self.ts+=600
  with self.assertRaises(ValueError):self.m.play(self.key,'NO')
  with self.assertRaises(ValueError):self.m.play(self.key,'SETTLE')
 def settle(self,x,y):
  self.ts+=9000
  self.row.update(started=True,finished=True,team_h_score=x,team_a_score=y)
  self.m.play(self.key,'SETTLE')
  return json.loads(self.m.get(self.key))['winner']
 def test_home(self):
  self.assertEqual(self.settle(2,1),'YES')
  with self.assertRaises(ValueError):self.settle(0,1)
 def test_draw(self):self.assertEqual(self.settle(2,2),'NO')
 def test_away(self):self.assertEqual(self.settle(0,2),'NO')
 def test_reschedule(self):
  self.row['kickoff_time']='changed'
  with self.assertRaises(ValueError):self.settle(2,1)
 def test_opponent(self):
  self.row['team_a']=999
  with self.assertRaises(ValueError):self.settle(2,1)
 def test_no_replay(self):
  with self.assertRaises(ValueError):self.m.create(self.f,'REPLAY')

