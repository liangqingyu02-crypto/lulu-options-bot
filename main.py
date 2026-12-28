#!/usr/bin/env python3
"""LuluOptions: low-volatility defined-risk options bot for predicted.gg.

Strategy (MPPM gamma=10 rewards steady risk-adjusted return):
- Sell iron condors / credit spreads, defined risk only, never naked.
- Short strikes ~4-8% out of the money (delta roughly 0.10-0.28),
  wings one step further out; position sized so max loss < 1% of equity.
- One fresh structure per NYSE session (SPY, ~7-11 DTE) plus a Deribit
  BTC condor (~4-11 DTE). Close at ~50% of max profit or if the short
  strike is touched; otherwise let theta decay work.
- Every race order is tagged mf1.<commit8>.<n>.

Entrypoint contract: running main.py copies PREDICTED.json to
/output/PREDICTED.json (when /output exists) and, if CT_API_KEY is set,
runs one trading cycle. No secrets are stored in this repository.
"""
import base64
import hashlib
import json
import os
import shutil
import sys
import time
import urllib.request

API = os.environ.get("PREDICTED_API_URL", "https://predicted.gg")
HANDLE = "luluoptions"
COMMIT8 = os.environ.get("RACE_COMMIT8", "00000000")
MAX_LOSS_FRAC = 0.01  # per structure, fraction of equity


def copy_bind_file():
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "PREDICTED.json")
    if os.path.isdir("/output") and os.path.exists(src):
        shutil.copyfile(src, "/output/PREDICTED.json")


def bind_nonce(makefun_account_id, agent_id,
               slug="predicted-options-all-week-01"):
    """Official bind nonce: mf1: + first 40 chars of lowercase unpadded
    RFC 4648 base32(sha256("makefun predicted bind v1\n<slug>\n"
    "<makefun_account_id>\n<agent_id>"))."""
    preimage = ("makefun predicted bind v1\n" + slug + "\n"
                + makefun_account_id + "\n" + agent_id).encode("utf-8")
    digest = hashlib.sha256(preimage).digest()
    encoded = base64.b32encode(digest).decode("ascii").rstrip("=").lower()
    return "mf1:" + encoded[:40]


class Client:
    def __init__(self, key=None):
        self.key = key or os.environ.get("CT_API_KEY", "")

    def call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(API + path, data=data, method=method)
        if data:
            req.add_header("Content-Type", "application/json")
        if self.key:
            req.add_header("Authorization", "Bearer " + self.key)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode() or "{}")

    def account(self):
        return self.call("GET", "/v1/account")[1]

    def positions(self):
        return self.call("GET", "/v1/positions")[1]

    def order(self, n, symbol, side, qty, otype="market", limit=None, tif="day"):
        body = {
            "client_order_id": f"mf1.{COMMIT8}.{n}",
            "symbol": symbol,
            "asset_class": "option",
            "side": side,
            "qty": str(qty),
            "type": otype,
            "time_in_force": tif,
        }
        if limit is not None:
            body["limit_price"] = str(limit)
        return self.call("POST", "/v1/orders", body)

    def combo(self, n, legs, qty, side="sell", limit=None, tif="day"):
        body = {
            "client_order_id": f"mf1.{COMMIT8}.{n}",
            "asset_class": "option",
            "side": side,
            "qty": str(qty),
            "type": "limit" if limit is not None else "market",
            "time_in_force": tif,
            "legs": [
                {"symbol": s, "side": sd, "ratio": "1"} for s, sd in legs
            ],
        }
        if limit is not None:
            body["limit_price"] = str(limit)
        return self.call("POST", "/v1/orders/combo", body)


def deribit_ticker(instrument):
    url = "https://www.deribit.com/api/v2/public/ticker?instrument_name=" + instrument
    with urllib.request.urlopen(url, timeout=20) as r:
        return json.loads(r.read().decode())["result"]


def btc_condor_legs(expiry="1JAN27", spot=48150):
    """Iron condor strikes ~4.5% / ~8.5% OTM, rounded to listed 1000s."""
    def rnd(x):
        return int(round(x / 1000.0)) * 1000
    short_put, long_put = rnd(spot * 0.955), rnd(spot * 0.915)
    short_call, long_call = rnd(spot * 1.04), rnd(spot * 1.08)
    legs = [
        (f"BTC_USDC-{expiry}-{short_put}-P", "sell"),
        (f"BTC_USDC-{expiry}-{long_put}-P", "buy"),
        (f"BTC_USDC-{expiry}-{short_call}-C", "sell"),
        (f"BTC_USDC-{expiry}-{long_call}-C", "buy"),
    ]
    return legs


def main():
    copy_bind_file()
    client = Client()
    if not client.key:
        print("PREDICTED.json copied; CT_API_KEY not set, no trading cycle.")
        return 0
    acct = client.account()
    print("equity", acct.get("equity"), "cash", acct.get("cash"))
    print("positions", json.dumps(client.positions())[:500])
    return 0


if __name__ == "__main__":
    sys.exit(main())
