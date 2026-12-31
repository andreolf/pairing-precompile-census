# pairing-precompile-census

How much of Ethereum L1 reaches the pairing precompiles: a sampled count of the transactions that call the BN254 precompiles (0x06, 0x07, 0x08), the KZG point evaluation precompile (0x0a) and the BLS12-381 precompiles (0x0b to 0x11), and of how many contracts they go through. ECRECOVER (0x01) is counted as a yardstick.

## Result

Every 50th block of the 50,400 blocks up to 26,750,000 (about 24 to 31 December 2026), taken as two separate samples of 504 blocks (offsets 0 and 50 in steps of 100). 1,008 blocks, 244,597 transactions.

| Precompile | Transactions | Share of all transactions | Per block | Destination addresses | Direct callers | Top 5 / top 20 share | Samples agree within |
|---|---:|---:|---:|---:|---:|---:|---:|
| ECRECOVER (0x01) | 20,832 | 8.5% | 20.7 | 3,710 | 7,639 | 28% / 50% | 1% |
| BN254 pairing (0x08) | 415 | 0.17% | 0.41 | 61 | 35 | 42% / 80% | 5% |
| KZG point evaluation (0x0a) | 188 | 0.08% | 0.19 | 10 | 6 | 89% / 100% | 2% |

- BN254 pairing: about one transaction in 600, about 20,700 a week when scaled (19,000 to 23,000 given a sample of 415). The largest destination has 11% of the transactions. 34 destinations appear in both samples and carry 91% of the transactions in each.
- Every BN254 pairing call carries 2 or 4 pairs (247 and 216 calls). 397 of the 415 transactions make one pairing call.
- Every transaction that calls BN254 addition or multiplication also calls the pairing check. The median such transaction makes 15 multiplications.
- BLS12-381 pairing (0x0f): 90 transactions to 3 destination addresses, one with 96%. The two samples differ by 24% (51 and 39), so it has no row.

"Destination address" is the `to` of the transaction; "direct caller" is the contract that makes the call to the precompile. "Top 5 / top 20 share" is the share of the transactions that goes to the 5 and 20 most frequent destinations.

## Not measured

Value secured by the contracts, gas spent, L2s, BN254 arithmetic done in contract code without the precompiles, the consensus layer's own BLS12-381 signatures, and more than one week. The sample is 2% of the week's blocks.

## No addresses

This repository has the scanner and the aggregates, not the sample files and not a list of contracts. A ranked list of contracts that depend on a curve now described as insecure reads as a target list, and labels would have to come from each project. Running the scanner rebuilds the data.

## Run it

Python 3, standard library only. The endpoint must serve `debug_traceBlockByNumber` with the call tracer (Parity-style `trace_block` left precompile calls out on the endpoint tried). The default is dRPC's public endpoint, which is rate limited (the two samples took about eight hours with restarts); set `TRACE_RPC_URL` to use another.

```
mkdir data
python3 scan/sample_traces.py 26699601 26750000 100 0  data/sample-a.jsonl
python3 scan/sample_traces.py 26699601 26750000 100 50 data/sample-b.jsonl
python3 scan/analyze.py data/sample-a.jsonl data/sample-b.jsonl
```

The scanner skips blocks already in its output file, so it can be restarted. `analyze.py` prints counts, shares and concentration per sample and the ratio between samples; it prints no address.

## Disclosure

I work at MetaMask (Consensys). This is my own measurement, not a company position.
