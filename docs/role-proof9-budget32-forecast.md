# Prospective bounded native 32-world lifetime

The prior [append-layout experiment](role-proof9-cold-append-study.md) measured actual native training speed and preserved all mathematical states. The next bottleneck is pre-admission: reserving the product of the worst-case per-world geometry and all 32 epochs exceeds the unchanged owner caps although the independently reconstructed observed paths are much smaller.

This is a **prospective contract**, not native admission. The proposed attempt is allowed to refuse before any operation that would exceed a cumulative allowance. One must not use the historical observations to choose a policy, skip a step, permit overflow or promise completion of every possible 32-world trajectory. Each future admitted trajectory must use the same exact frozen-policy Store and role walk and independently pass saved-policy validation.

| Cumulative quantity | Proposed hard quota | Largest independently observed (three fixed T32 seeds) | Headroom over that observation |
|---|---:|---:|---:|
| Role encounters | 1,800 | 1,681 | 119 |
| Unique row visits across epochs | 1,600 | 1,537 | 63 |
| Action-slot visits | 4,200 | 4,015 | 185 |
| Regret-producing quantizations | 640 | 605 | 35 |

Per-world structural guards remain 204 encounters, 203 rows, 546 slots and 76 quantizations. The reference replay independently reconstructed all 96 transitions, checked the exact earlier transcript census and full saved final policies, and observed visits 1,132/1,016/2,650/407, 1,681/1,537/4,015/605, and 1,159/1,055/2,726/419 (encounters/rows/slots/quantizations). No native calls were made.

## Complete proposed resource ledger

| Resource | Proposed worst-case | Unchanged cap |
|---|---:|---:|
| Combined Store/role incl. borrowed work | 74,729,968 | 75,000,000 |
| Standalone component (no borrowed double-count) | 71,046,768 | 75,000,000 |
| Whole request work | 188,693,776 | 500,000,000 |
| Catalog work | 3,152,928 | 42,000,000 |
| History work | 5,828,480 | 42,000,000 |
| Chance work | 544,768 | 110,000,000 |
| Parent work | 33,273,408 | 115,000,000 |
| Modeled entries | 613,264 | 2,000,000 |
| Payload bits | 60,755,876 | 1,073,741,824 |

Cold append file at most 473,600 bytes; backing/cache/scratch reservation 390,640 bytes. The physical output cap is 993,184 bytes and a separate proposed streaming spool reserve is 12,288 bytes (complete additional spool-pass work charged). The combined role guard has only 270,032 units of headroom. No per-operation charge is reduced. The key difference is metered cumulative rather than product-of-maxima counts: read, stage, quantizer, enumeration, commit, export, codec and backing bounds all use an explicit lifetime budget. The implementation must enforce the same total row, slot and encounter checks before work, use 375-bit cumulative regrets and 58-bit averages for the longer exact lifetime, maintain checked per-world geometry and never retain a full numerical strategy image.

The previous independently saved T32 average-policy quality misses remain. The eleven-card exhaustive refusal remains unresolved. The next milestone is actual native bounded-attempt implementation with full 32-world raw and policy replay, no cap relaxation.

Source-only reproduction: `python -B -m scripts.forecast_role_proof9_budget32`. Historical paired receipts in [the saved forecast folder](../benchmarks/results/role-proof9-budget32-forecast-v1). Authenticate and reconstruct them with `python -B -m scripts.replay_role_proof9_budget32_forecast` and its `-O` variant.
