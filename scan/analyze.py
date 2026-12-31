#!/usr/bin/env python3
"""Aggregate one or more sample files written by sample_traces.py.

    python3 analyze.py data/sample-a.jsonl [data/sample-b.jsonl ...]

Prints aggregates only: no address is printed. For each sample and each
precompile: calls, transactions that reach it, share of all transactions,
distinct direct callers, distinct transaction targets, and the share of the
transactions that goes to the 1, 5 and 20 most frequent transaction targets.
For the two pairing checks it also prints how many pairs each call carries.
With several samples it prints the ratio of each per-block rate to the first.
"""
import collections
import json
import sys

NAMES = {
    "01": "ECRECOVER", "06": "BN254 add", "07": "BN254 mul", "08": "BN254 pairing",
    "0a": "KZG point eval", "0b": "BLS G1 add", "0c": "BLS G1 MSM", "0d": "BLS G2 add",
    "0e": "BLS G2 MSM", "0f": "BLS pairing", "10": "BLS map Fp", "11": "BLS map Fp2",
}
PAIR_BYTES = {"08": 192, "0f": 384}
GROUPS = {"any BN254 (06-08)": {"06", "07", "08"}, "any BLS12-381 (0b-11)": {"0b", "0c", "0d", "0e", "0f", "10", "11"}}


def load(path):
    blocks = 0
    txs = 0
    calls = collections.Counter()
    failed = collections.Counter()
    tx_sets = collections.defaultdict(set)          # precompile -> {(block, index)}
    callers = collections.defaultdict(set)
    targets = collections.defaultdict(collections.Counter)  # precompile -> tx target -> txs
    pairs = collections.defaultdict(collections.Counter)
    for line in open(path):
        b = json.loads(line)
        blocks += 1
        txs += b["txs"]
        seen = set()
        for ti, tx_to, caller, p, size, err in b["calls"]:
            calls[p] += 1
            if err:
                failed[p] += 1
            callers[p].add(caller)
            key = (b["n"], ti)
            tx_sets[p].add(key)
            if (p, key) not in seen:
                seen.add((p, key))
                targets[p][tx_to] += 1
            if p in PAIR_BYTES:
                pairs[p][size // PAIR_BYTES[p] if size % PAIR_BYTES[p] == 0 else -1] += 1
        for name, members in GROUPS.items():
            keys = {}
            for ti, tx_to, caller, p, size, err in b["calls"]:
                if p in members:
                    keys[(b["n"], ti)] = tx_to
            for key, tx_to in keys.items():
                tx_sets[name].add(key)
                targets[name][tx_to] += 1
    return dict(blocks=blocks, txs=txs, calls=calls, failed=failed, tx_sets=tx_sets,
                callers=callers, targets=targets, pairs=pairs)


def top_share(counter, k):
    total = sum(counter.values())
    return sum(n for _, n in counter.most_common(k)) / total if total else 0.0


def report(path, s):
    print(f"\n== {path}: {s['blocks']} blocks, {s['txs']} transactions ==")
    print(f"{'precompile':24}{'calls':>8}{'failed':>7}{'txs':>7}{'% txs':>8}{'tx/blk':>8}"
          f"{'callers':>8}{'targets':>8}{'top1':>6}{'top5':>6}{'top20':>6}")
    rows = sorted(s["calls"]) + list(GROUPS)
    for p in rows:
        n_tx = len(s["tx_sets"][p])
        if not n_tx:
            continue
        t = s["targets"][p]
        calls = s["calls"][p] if p in NAMES else ""
        failed = s["failed"][p] if p in NAMES else ""
        callers = len(s["callers"][p]) if p in NAMES else ""
        print(f"{NAMES.get(p, p):24}{calls:>8}{failed:>7}{n_tx:>7}{100 * n_tx / s['txs']:>7.2f}%"
              f"{n_tx / s['blocks']:>8.2f}{callers:>8}{len(t):>8}"
              f"{100 * top_share(t, 1):>5.0f}%{100 * top_share(t, 5):>5.0f}%{100 * top_share(t, 20):>5.0f}%")
    for p in PAIR_BYTES:
        if s["pairs"][p]:
            dist = ", ".join(f"{k} pairs: {v}" if k >= 0 else f"odd length: {v}"
                             for k, v in sorted(s["pairs"][p].items()))
            print(f"{NAMES[p]} input sizes: {dist}")


def main():
    samples = [(p, load(p)) for p in sys.argv[1:]]
    for path, s in samples:
        report(path, s)
    if len(samples) > 1:
        base = samples[0][1]
        print("\n== per-block transaction rate, ratio to the first sample ==")
        for p in sorted(base["calls"]) + list(GROUPS):
            a = len(base["tx_sets"][p]) / base["blocks"]
            if not a:
                continue
            ratios = [len(s["tx_sets"][p]) / s["blocks"] / a for _, s in samples[1:]]
            print(f"{NAMES.get(p, p):24}" + "".join(f"{r:>8.2f}" for r in ratios))


if __name__ == "__main__":
    main()
