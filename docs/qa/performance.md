# Performance regression | 12 December 2026

| Service | Phase 10 final | Phase 11 initial | Phase 11 final | Statements in each run |
|---|---:|---:|---:|---:|
| Customer order history | 229.9 ms | 188.1 ms | 145.5 ms | 2 |
| Catalogue category page | 105.0 ms | 70.5 ms | 65.6 ms | 1 |

scripts/benchmark.py verified smartcommerce_test at revision 10c0a1010001. Each run created twelve single-line orders and products, fetched ten rows, discarded one warmup, measured seven service calls and rolled back fixture data. No Redis, frontend rendering or API authentication was timed.

Final order samples in ms were 140.8, 113.6, 145.5, 134.5, 247.2, 272.6 and 203.2. Catalogue samples were 56.4, 83.0, 57.4, 69.0, 175.2, 65.6 and 55.1.

No query-count regression was observed. Latency varied across runs and is affected by network and database state. Lower medians do not establish a causal Phase 11 speedup. The backend suite also includes the bounded eight-request stock contention test, two-client races and injected rollback. No sustained-load or live Redis throughput claim.
