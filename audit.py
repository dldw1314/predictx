"""Read-only StudioNet audit. No account funding or wallet signing."""
import json
from concurrent.futures import ThreadPoolExecutor
from studio import log, read
from genlayer_py import create_client,create_account
from genlayer_py.chains import studionet

def audit(row):
    c=create_client(chain=studionet,account=create_account())
    r=c.wait_for_transaction_receipt(row["hash"],wait_until="finalized",interval=3000,retries=20)
    assert r["lifecycle"]["state"]=="finalized" and r["lifecycle"]["outcome"]=="accepted"
    assert r["txExecutionResultName"]=="FINISHED_WITH_RETURN"

if __name__=="__main__":
    rows=log["transactions"]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(audit,rows))
    m=read()
    assert m==log["final"] and m["votes"]==log["voted"]["votes"]
    assert log["created"]["votes"]=={} and not log["voted"]["winner"]
    assert m["votes"]=={row["sender"].lower():row["args"][1] for row in rows[2:4]}
    assert len(m["votes"])==2 and m["winner"] in ["YES","NO"]
    assert m["winner"]==("YES" if m["price"]>m["dollars"]*100 else "NO")
    print(len(rows),"finalized",m["winner"],m["price"],m["quotes"])
