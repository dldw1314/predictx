from pathlib import Path
import json, hashlib, sys
from genlayer_py import create_client, create_account
from genlayer_py.chains import studionet

src=Path("PredictX.py").read_bytes()
file=Path("studio.json")
account=create_account()
c=create_client(chain=studionet,account=account)
digest=hashlib.sha256(src).hexdigest()
log=json.loads(file.read_text()) if file.exists() else dict(sha256=digest,transactions=[])
assert log["sha256"]==digest

def save():
    file.write_text(json.dumps(log,indent=2))

def finish(row):
    r=c.wait_for_transaction_receipt(row["hash"],wait_until="finalized",interval=4000,retries=100)
    row.update(state=r["lifecycle"]["state"],outcome=r["lifecycle"]["outcome"],execution=r["txExecutionResultName"])
    if row["method"]=="deploy" and row["execution"]=="FINISHED_WITH_RETURN":
        log["address"]=r["data"]["contract_address"]
    save()
    print(row["state"],row["outcome"],row["execution"],log.get("address"))
    if (row["state"],row["outcome"],row["execution"])!=("finalized","accepted","FINISHED_WITH_RETURN"):
        raise RuntimeError("Inspect receipt before proceeding")

import time

def send(method,args):
    est=c.estimate_transaction_fees()
    fees={k:est[k] for k in ("distribution","feeValue","messageAllocations") if k in est}
    if method=="deploy":
        h=c.deploy_contract(code=src,args=[],fees=fees)
    else:
        h=c.write_contract(address=log["address"],function_name=method,args=args,fees=fees)
    row=dict(method=method,args=args,hash=h,sender=account.address)
    log["transactions"].append(row)
    save()
    print(method,h)
    finish(row)

def read():
    return json.loads(c.read_contract(address=log["address"],function_name="get",args=[log["key"]]))

if __name__=="__main__":
    if sys.argv[1:]==["run"]:
        assert not file.exists()
        c.fund_account(account.address,10**18)
        send("deploy",[])
        t=(int(time.time())//60+6)*60
        log["key"]=f"m-{t}-95000"
        send("minute",[str(t),"95000"])
        log["created"]=read()
        save()
        send("play",[log["key"],"YES"])
        account=create_account()
        c=create_client(chain=studionet,account=account)
        c.fund_account(account.address,10**18)
        send("play",[log["key"],"NO"])
        log["voted"]=read()
        save()
        print(log["voted"])
        assert sorted(log["voted"]["votes"].values())==["NO","YES"]
        time.sleep(max(0,t+135-time.time()))
        send("play",[log["key"],"SETTLE"])
        log["final"]=read()
        save()
        print(log["final"])
