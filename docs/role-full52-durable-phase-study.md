# Direct native phase observation for full52 split-batch training

The integrated [32+16 native continuation](role-full52-durable-training-native.md) established exact numerical equivalence and identified a high modeled cold-owner cost on the terminal continuation. This study fixes the same three seeds, complete chance law, persistent generations and two native batches. It measures actual elapsed time inside separate native process calls with disjoint steady-clock timestamps.

Four predefined blocks rotate the seeds and alternate baseline/timed chain order. Every chain performs a fresh 32-transition call and an authenticated 16-transition continuation on the same backing. All 48 actual calls reproduce the previously independently verified native stdout, manifest, compact backing and private output spools byte for byte. The timed target adds one bounded diagnostic line on stderr and its eight phase durations sum exactly to the inclusive native duration.

## Observed elapsed time

The following statistics are medians and ranges across twelve timed calls per batch. Milliseconds are displayed to three decimals. Median phase durations are computed individually, so their sum need not equal the median inclusive duration.

| Phase | Fresh T32 median (range) | Resumed T16 median (range) |
|---|---:|---:|
| Request/admission and manifest authentication | 2.176 (1.675–8.286) | 2.775 (2.309–3.043) |
| Cold owner open and prior record validation | 0.406 (0.335–0.582) | 6.197 (5.208–9.636) |
| Schedule, chance, History, Catalog and role setup | 3.929 (2.694–4.420) | 4.144 (2.986–5.123) |
| Training walk and staging | 16.786 (13.788–19.268) | 6.715 (5.558–8.319) |
| Terminal export and receipt | 0.018 (0.016–0.028) | 8.755 (7.125–11.191) |
| Cold close and snapshot hash | 1.380 (1.130–2.055) | 2.312 (1.668–2.619) |
| Candidate encode, hash and write | 1.369 (1.012–1.773) | 1.922 (1.694–2.264) |
| Remaining publication and cleanup | 3.028 (2.860–3.845) | 3.463 (2.914–3.914) |
| Inclusive native time | 29.983 (24.565–34.780) | 37.023 (33.089–41.168) |

The predeclared complete-chain observation overhead gate requires a median timed/baseline parent elapsed ratio at most 1.05 and at most three of twelve ratios above 1.10. The observed median was 1.0235625464 and two exceeded 1.10. All observations remain in the packet, including the low ratio 0.742 and high ratio 1.170. Parent elapsed includes process startup and bounded stream collection. The gate passed for this Windows observation and is not a general instrumentation or cross-machine performance guarantee.

Terminal full-policy export is the largest median native phase of the resumed call. The fresh call spends most observed time in the walk. Before pursuing a more complex index, the next concrete optimization is a named intermediate successor that publishes the same cold state without terminal numeric export on every batch. Exact policy export remains a separate lifecycle stage. The cold-open interval includes full-prefix hashing, metadata reconstruction and live-record decoding; more granular attribution can determine whether sequential authentication and validation reduces repeated I/O. The low observed numerical row recurrence and lifetime arithmetic and index bounds remain separate algorithmic and storage constraints.

[Original 48-process evidence](../benchmarks/results/role-full52-durable-phase-study-v1/manifest.json)

Both [saved-only replays](../benchmarks/results/role-full52-durable-phase-study-replay-v1/manifest.json) authenticated the 48 original native calls and reproduced the complete exact observation report and passing predeclared gate.

The subsequent [intermediate continuation witness](role-full52-durable-intermediate-native.md) verifies unchanged live state without terminal output and preserves both its matched elapsed-time gate pass and native consistency miss.
