# v0.4.0
# { "Depends": "py-genlayer:kzybg95x1gn21dw72m7hyg0maaap04n4nx55j9yt6fkdqxtz6bz0" }
import genlayer as gl
from genlayer.storage import TreeMap
from datetime import datetime, timezone
import json
import re


def require(ok):
    if not ok:
        raise gl.vm.UserError("Invalid prediction, deadline or duplicate action")


ROOT="https://fantasy.premierleague.com/api/"

def now():
    return int(datetime.now(timezone.utc).timestamp())

def fetch(path):
    r=gl.nondet.web.get(ROOT+path)
    if r.status!=200:
        raise ValueError()
    return json.loads(r.body.decode())

def observe(args):
    event,fid,code,h,a,k,home,away=args
    rows=[f for f in fetch("fixtures/?event="+event) if str(f["id"])==fid]
    require(len(rows)==1)
    f=rows[0]
    require([str(f[x]) for x in ("event","id","code","team_h","team_a","kickoff_time")]==args[:6])
    teams={str(x["id"]):x["name"] for x in fetch("bootstrap-static/")["teams"]}
    require([teams[h],teams[a]]==[home,away])
    if f["finished"] is True:
        scores=[f["team_h_score"],f["team_a_score"]]
        require(all(type(v) is int and v>=0 for v in scores))
        return json.dumps(scores)
    require(f["started"] is False and f["finished"] is False)
    return "null"

class Football(gl.contract.Contract):
    markets: TreeMap[str,str]
    ids: TreeMap[str,str]
    count: str

    def __init__(self):
        self.count="0"

    @gl.public.view
    def page(self,before:str)->str:
        require(re.fullmatch("[0-9]{1,10}",before))
        n=min(int(before) or int(self.count),int(self.count))
        return json.dumps([json.loads(self.markets[self.ids[str(i)]]) for i in range(n,max(n-10,0),-1)])

    @gl.public.view
    def get(self,key:str)->str:
        return self.markets[key] if key in self.markets else "{}"

    @gl.public.write
    def create(self, fixture:list[str], mode:str):
        require(len(fixture)==8 and mode in ("LIVE","REPLAY"))
        require(all(re.fullmatch("[1-9][0-9]{0,9}",v) for v in fixture[:5]))
        require(all(0<len(v)<=50 and v.isprintable() for v in fixture[6:]))
        require(re.fullmatch(r"20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",fixture[5]))
        t=int(datetime.fromisoformat(fixture[5]).timestamp())
        key=mode+"-"+fixture[2]
        require(key not in self.markets)
        replay=mode=="REPLAY"
        require(t<now() if replay else t>now()+120)
        result=json.loads(gl.eq_principle.strict_eq(lambda:observe(fixture)))
        require((result is not None)==replay)
        self.count=str(int(self.count)+1)
        self.ids[self.count]=key
        self.markets[key]=json.dumps(dict(index=self.count,key=key,fixture=fixture,replay=replay,hour=now()+240 if replay else t,votes={},winner=""))

    @gl.public.write
    def play(self,key:str,action:str):
        require(key in self.markets)
        m=json.loads(self.markets[key])
        require(not m["winner"])
        user=str(gl.message.sender_address).lower()
        if action in ("YES","NO"):
            require(now()<m["hour"] and user not in m["votes"] and len(m["votes"])<100)
            m["votes"][user]=action
        else:
            require(action=="SETTLE" and now()>=m["hour"])
            args=m["fixture"]
            score=json.loads(gl.eq_principle.strict_eq(lambda:observe(args)))
            require(score is not None)
            m["score"]=score
            m["winner"]="YES" if score[0]>score[1] else "NO"
        self.markets[key]=json.dumps(m)
