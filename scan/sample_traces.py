#!/usr/bin/env python3
"""Sample mainnet blocks and record every call to a pairing-related precompile.

  python3 sample_traces.py <first_block> <last_block> <step> <offset> <out.jsonl>

For each sampled block (first + offset, then every <step>) it asks an RPC endpoint
for `debug_traceBlockByNumber` with the call tracer (Parity-style `trace_block`
leaves precompile calls out on the endpoint tried) and writes one JSON line:

  {"n": block, "txs": transactions, "traces": calls in the block,
   "calls": [[tx_index, tx_to, caller, precompile, input_bytes, error], ...]}

Precompiles recorded: 0x01 (ECRECOVER, as a yardstick), 0x06 0x07 0x08 (BN254 add,
multiply, pairing check), 0x0a (KZG point evaluation, BLS12-381), 0x0b to 0x11
(BLS12-381, EIP-2537). The endpoint comes from TRACE_RPC_URL (default: dRPC's public
endpoint). Blocks already in the output file are skipped, so it can be restarted.
"""
import json
import os
import sys
import time
import urllib.request

URL = os.environ.get("TRACE_RPC_URL", "https://eth.drpc.org")
PAUSE = float(os.environ.get("TRACE_PAUSE", "0"))
WANT = {"01", "06", "07", "08", "0a", "0b", "0c", "0d", "0e", "0f", "10", "11"}
PREFIX = "0x" + "00" * 19


def rpc(method, params, tries=8):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    for k in range(tries):
        try:
            req = urllib.request.Request(URL, body, {"content-type": "application/json",
                                                     "user-agent": "pairing-census"})
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.load(r)
            if "result" in d and d["result"] is not None:
                return d["result"]
            err = d.get("error")
        except Exception as e:  # network or rate limit
            err = e
        time.sleep(min(30, 1.5 * 2 ** k))
    raise RuntimeError(f"{method} {params}: {err}")


def main():
    first, last, step, offset = (int(x) for x in sys.argv[1:5])
    out = sys.argv[5]
    done = set()
    if os.path.exists(out):
        with open(out) as f:
            done = {json.loads(line)["n"] for line in f if line.strip()}
    with open(out, "a") as f:
        for n in range(first + offset, last + 1, step):
            if n in done:
                continue
            res = rpc("debug_traceBlockByNumber", [hex(n), {"tracer": "callTracer"}])
            calls, ncalls = [], 0
            for pos, t in enumerate(res):
                top = t["result"]
                stack = [top]
                while stack:
                    x = stack.pop()
                    ncalls += 1
                    to = x.get("to") or ""
                    if len(to) == 42 and to.startswith(PREFIX) and to[-2:] in WANT:
                        calls.append([pos, top.get("to"), x["from"], to[-2:],
                                      (len(x.get("input", "0x")) - 2) // 2, x.get("error")])
                    stack.extend(x.get("calls", []))
            txs = range(len(res))
            traces = range(ncalls)
            time.sleep(PAUSE)
            f.write(json.dumps({"n": n, "txs": len(txs), "traces": len(traces), "calls": calls}) + "\n")
            f.flush()


if __name__ == "__main__":
    main()
