import json, hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from genlayer_py import create_account,create_client
from genlayer_py.chains import studionet
d=json.loads(Path("football.json").read_text())
assert d["sha256"]==hashlib.sha256(Path("Football.py").read_bytes()).hexdigest()
def client():
 return create_client(chain=studionet,account=create_account())
def verify(row):
 r=client().wait_for_transaction_receipt(row["hash"],wait_until="finalized",interval=3000,retries=10)
 assert r["lifecycle"]["state"]=="finalized" and r["lifecycle"]["outcome"]=="accepted" and r["txExecutionResultName"]=="FINISHED_WITH_RETURN"
with ThreadPoolExecutor(4) as pool:
 list(pool.map(verify,d["transactions"]))
for key in ["LIVE-2645355","REPLAY-2645349"]:
 m=json.loads(client().read_contract(address=d["address"],function_name="get",args=[key]))
 assert m["fixture"]==d[key]["created"]["fixture"]
 assert all(m["votes"].get(a)==v for a,v in d[key]["voted"]["votes"].items())
 if m["replay"]:
  assert m==d[key]["final"] and m["score"]==[0,2] and m["winner"]=="NO"
 print(key,m["winner"] or "OPEN",m.get("score"),len(m["votes"]))
print(len(d["transactions"]),"transactions verified")
