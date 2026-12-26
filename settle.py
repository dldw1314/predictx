"""StudioNet only. Default mode lists eligible markets without sending transactions."""
import argparse
import json
import time
from pathlib import Path


def eligible(m, now):
    return not m["winner"] and now >= m["hour"] + (0 if "fixture" in m else 2*m["step"])


def pages(read):
    cursor = 0
    while True:
        batch = read("page", str(cursor))
        yield from batch
        if len(batch) < 10 or int(batch[-1]["index"]) <= 1:
            return
        nxt = int(batch[-1]["index"]) - 1
        if cursor and nxt >= cursor:
            raise ValueError("Non-decreasing page cursor")
        cursor = nxt


def rotate(rows, now):
    # Prevent unavailable sources from blocking the entire queue.
    if len(rows) <= 4:
        return rows
    start = (int(now)//900 * 4) % len(rows)
    return rows[start:] + rows[:start]


def main(write):
    from genlayer_py import create_account, create_client
    from genlayer_py.chains import studionet
    addresses = json.loads(Path("network.json").read_text())
    account = create_account()
    c = create_client(chain=studionet, account=account)
    funded = False
    failed = False
    for category in ("address", "football"):
        address = addresses[category]
        def read(method, arg):
            return json.loads(c.read_contract(address=address, function_name=method, args=[arg]))
        try:
            rows = list(pages(read))
        except Exception as exc:
            print(category, "read failed", type(exc).__name__)
            failed = True
            continue
        due = sorted((m for m in rows if eligible(m, time.time())), key=lambda m:m["hour"], reverse=True)
        print(category, len(rows), "markets,", len(due), "due")
        attempts = 0
        for m in rotate(due, time.time()):
            key = m["key"]
            print("Checking", key)
            if not write:
                continue
            if attempts >= 4:
                break
            try:
                if not eligible(read("get", key), time.time()):
                    continue
                if "fixture" in m:
                    # The contract itself checks exact kickoff, teams and official final score.
                    try:
                        c.simulate_write_contract(address=address, function_name="play",
                            args=[key,"SETTLE"], leader_only=True)
                    except Exception as exc:
                        print(key, "fixture preflight unavailable, retry later",type(exc).__name__)
                        continue
                if not funded:
                    c.fund_account(account.address, 10**18)
                    funded = True
                est = c.estimate_transaction_fees()
                fees = {k:est[k] for k in ("distribution","feeValue","messageAllocations") if k in est}
                attempts += 1
                tx = c.write_contract(address=address, function_name="play", args=[key,"SETTLE"], fees=fees)
                print(key, "transaction", tx)
                r = c.wait_for_transaction_receipt(tx, wait_until="finalized", interval=4000, retries=60)
                if (r["lifecycle"]["state"],r["lifecycle"]["outcome"],r["txExecutionResultName"]) != ("finalized","accepted","FINISHED_WITH_RETURN"):
                    raise RuntimeError("Unsuccessful execution")
                after = read("get", key)
                print(key, "finalized", after["winner"] or "retry next run", after.get("status",""))
            except Exception as exc:
                failed = True
                print(key, "retry next run", type(exc).__name__)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--submit", action="store_true")
    main(parser.parse_args().submit)
