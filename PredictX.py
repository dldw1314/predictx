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


def cents(value):
    # Reject unsupported precision instead of silently rounding a price.
    m = re.fullmatch(r"([0-9]{1,9})(?:\.([0-9]{1,2})0*)?", str(value))
    if not m:
        raise ValueError()
    n = int(m[1])*100 + int((m[2] or "").ljust(2, "0"))
    if not n:
        raise ValueError()
    return n


def urls(t, step=3600):
    def iso(s):
        return datetime.fromtimestamp(s, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return [
        f"https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity={step}&start={iso(t)}&end={iso(t+step)}",
        f"https://www.bitstamp.net/api/v2/ohlc/btcusd/?step={step}&limit=1&start={t}&end={t+step-1}",
        f"https://api-pub.bitfinex.com/v2/candles/trade:{'1m' if step==60 else '1h'}:tBTCUSD/hist?start={t*1000}&end={(t+step)*1000-1}&limit=1"
    ]


HEADERS = {"User-Agent":"PredictX/1.0", "Accept":"application/json"}


def price(i, body, t):
    if i == 1:
        if body["data"]["pair"] != "BTC/USD":
            raise ValueError()
        rows = body["data"]["ohlc"]
        matches = [(r["low"], r["close"], r["high"]) for r in rows if r["timestamp"] == str(t)]
    else:
        stamp = t if i == 0 else t*1000
        matches = [(r[1], r[4], r[2]) if i == 0 else (r[4], r[2], r[3]) for r in body
                   if type(r) is list and len(r) == 6 and type(r[0]) is int and r[0] == stamp]
    if len(matches) != 1:
        raise ValueError()
    low, close, high = map(cents, matches[0])
    if not low <= close <= high:
        raise ValueError()
    return close


def observe(t,step=3600):
    values = []
    for i, url in enumerate(urls(t,step)):
        try:
            r = gl.nondet.web.get(url, headers=HEADERS)
            if r.status != 200:
                raise ValueError()
            values.append(price(i, json.loads(r.body.decode(), parse_float=str), t))
        except Exception:
            values.append(None)
    return json.dumps(values)


def aggregate(values):
    a = sorted(x for x in values if x is not None)
    if len(a) < 2:
        return "INSUFFICIENT", None
    # Spread measured against lower price. Reject competing two-source clusters.
    if (a[-1]-a[0])*200 <= a[0]:
        return "FULL" if len(a)==3 else "PAIR", (a[0]+a[1])//2 if len(a)==2 else a[1]
    pairs = [(x+y)//2 for x,y in zip(a,a[1:]) if (y-x)*200 <= x]
    if len(pairs)==1:
        return "PAIR", pairs[0]
    return ("AMBIGUOUS" if pairs else "DIVERGENT"), None


def now():
    return int(datetime.now(timezone.utc).timestamp())


class PredictX(gl.contract.Contract):
    markets: TreeMap[str,str]

    ids: TreeMap[str,str]
    count: str

    def __init__(self):
        self.count="0"

    @gl.public.view
    def page(self, before: str) -> str:
        require(re.fullmatch("[0-9]{1,10}",before))
        n=min(int(before) or int(self.count),int(self.count))
        return json.dumps([json.loads(self.markets[self.ids[str(i)]]) for i in range(n,max(n-10,0),-1)])

    @gl.public.view
    def get(self, key: str) -> str:
        return self.markets[key] if key in self.markets else "{}"

    @gl.public.write
    def create(self, hour: str, dollars: str):
        self._open(hour,dollars,3600)

    @gl.public.write
    def minute(self, start: str, dollars: str):
        self._open(start,dollars,60)

    def _open(self,hour,dollars,step):
        require(re.fullmatch("[1-9][0-9]{9}",hour) and re.fullmatch("[1-9][0-9]{0,6}",dollars))
        t = int(hour)
        require(t%step==0 and now()+120<=t<=now()+30*86400)
        key=("m-" if step==60 else "")+hour+"-"+dollars
        require(key not in self.markets)
        self.count=str(int(self.count)+1)
        self.ids[self.count]=key
        self.markets[key]=json.dumps(dict(key=key,index=self.count,step=step,hour=t,dollars=int(dollars),votes={},winner="",sources=urls(t,step)))

    @gl.public.write
    def play(self, key: str, action: str):
        require(key in self.markets)
        m=json.loads(self.markets[key])
        user=str(gl.message.sender_address).lower()
        t=m["hour"]
        require(not m["winner"])
        if action in ("YES","NO"):
            require(now()<t and user not in m["votes"] and len(m["votes"])<100)
            m["votes"][user]=action
        else:
            require(action=="SETTLE" and now()>=t+2*m["step"])
            values=json.loads(gl.eq_principle.strict_eq(lambda: observe(t,m["step"])))
            status,value=aggregate(values)
            m.update(status=status,quotes=values,price=value)
            if value is not None:
                m["winner"]="YES" if value>m["dollars"]*100 else "NO"
        self.markets[key]=json.dumps(m)
