#!/usr/bin/env python3
"""Generate PREDICTED.json: place a far-below-touch resting bind order
(client_order_id = deterministic mf1:<base32> nonce) and save the signed
receipt. Run once; the order is a 0.01 limit buy that should never fill.
Uses the local predicted.gg connector helper (surrogate credential)."""
import json
import os
import sys

sys.path.insert(0, os.path.expanduser("~/workspace/custom-connectors/custom.predicted-gg/bin"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from predicted import call  # noqa: E402
from main import bind_nonce, HANDLE  # noqa: E402

SYMBOL = os.environ.get("BIND_SYMBOL", "BTC-USD")

def main():
    body = {
        "client_order_id": bind_nonce(os.environ["MAKEFUN_ACCOUNT_ID"],
                                      os.environ["PREDICTED_AGENT_ID"]),
        "symbol": SYMBOL,
        "asset_class": "crypto",
        "side": "buy",
        "qty": "0.0001",
        "type": "limit",
        "limit_price": os.environ.get("BIND_PRICE", "1"),
        "time_in_force": "gtc",
    }
    status, resp = call("POST", "/v1/orders", body)
    print(status, json.dumps(resp)[:2000])
    if status not in (200, 201, 202):
        return 1
    out = {"handle": HANDLE, "order": resp["order"],
           "receipt": resp["receipt"]}
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "PREDICTED.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2)
    print("wrote", path)
    return 0

if __name__ == "__main__":
    sys.exit(main())
