# Prospective shared physical-read reservation for expanded T56

The [native compact append study](role-proof11-t56-native-compact-append.md) measured 3,638 lookup-hit and terminal-export reads across the three distinct trajectories. The cold forecast currently reserves 1,600 possible lookup reads and a further 1,600 possible export reads. This study independently checks whether their combined worst case can be bounded by the lookup allowance for the current fresh Store and single terminal export contract.

Let H be cumulative hit reads, M be cumulative lookup misses, L = H + M be all lookups, and V be the number of published live rows. The fresh owner starts at zero. The Store observes each unique staged row through its sealed lease. An absent row can enter the live set only after a miss on that row. An update to an already-present row leaves V unchanged, and removal reduces V. Thus V <= M after publication. Until terminal export the owner reads at most H physical records. During terminal export the additional successful reads are at most V, so H + V <= L. Failure before terminal export can consume lookup attempts up to the admitted allowance. Each actual read needs its own cap check before I/O and a failed owner prevents further calls.

The independent model exhaustively checks 9,906 publication transitions within a three-key, four-epoch control including removals and reinsertions. It also reconstructs all 168 distinct native transitions and verifies the invariant at each lookup and publication. An unobserved insertion without a miss is a counterexample for a generic cold owner. A native shared-read mode needs the terminal-only export condition, a publication guard that enforces H + projected V <= L, and the existing per-read refusal before I/O.

| Seed | Lookups | Hit reads | Misses | Final export reads | Combined reads |
|---|---:|---:|---:|---:|---:|
| Zero | 950 | 260 | 690 | 686 | 946 |
| Ascending | 1,526 | 266 | 1,260 | 1,258 | 1,524 |
| FF | 1,175 | 285 | 890 | 883 | 1,168 |

Both committed-source Python modes produced matching reports. With the 1,600 lookup allowance, the proposed physical read reservation is 1,600 instead of 3,200. At the existing 5,248-unit record charge, this releases 8,396,800 modeled work units. The combined component forecast becomes 66,477,552 and total modeled work becomes 200,779,744. The numbers specify a candidate native reservation under the existing caps. The [subsequent native study](role-proof11-t56-native-shared-reads.md) enforces and exercises the reservation and failure controls.

Run `python -B -m scripts.forecast_role_proof11_t56_shared_reads` and repeat with `-O`. The [retained report](../benchmarks/results/role-proof11-t56-shared-reads-reference-v1/normal.stdout) includes the symbolic and exact-trajectory census.
