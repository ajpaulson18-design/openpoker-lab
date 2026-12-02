# Exact cold append-record layout: measured native training speed pass

This is an opt-in physical layout inside the **same existing native sparse Store**, role walk, integer Stage and Q52 quantizer. It addresses the write bottleneck measured by the previous [cold-kernel experiment](role-proof9-cold-kernel-study.md), which missed its speed gate. No codec variant is enabled in this comparison; both targets use the same established shift-based signed conversion.

Instead of reserving two physical banks per directory identity and seeking to an inactive bank for every stage, each nonempty next record is written once to the monotone end of a bounded immutable file. The current and pending offsets are small directory metadata, not numerical row images. A first write after a read or an epoch boundary positions the stream; subsequent appends reuse its write cursor. Frozen lookups consult only the committed offset and published extent. A complete validated epoch checks its projected census, flushes and checks physical extent, then publishes all selectors without I/O or allocations. There is no durable recovery or process-restart claim; a failed owner stays poisoned. Historical records consume disk until the bounded run ends, so longer lifetimes will require explicit generation reclamation or compaction.

## Independent exact proof and measured native work

The native matrix validated three fixed five-world trajectories. Independent Python reconstructed every integer update, the full ordered committed row image, each append in stage order and the complete physical file including obsolete records. All 78 timing calls reproduced the accepted full native transcript and physical file exactly; five storage/fault controls and seven pre-admission refusal controls also passed (89 actual exits). The synthetic controls include a lookup of the prior value after a pending write, a forced re-position after that read, an empty first commit, a rejected publication census leaving the committed extent unchanged, actual shortened-file failure, and malformed padding before write.

| Seed | Previous per-stage write seeks | Append write seeks | Previous file bytes | Append file bytes | Live bytes | Stale bytes |
|---|---:|---:|---:|---:|---:|---:|
| zero | 53 | 5 | 24,272 | 15,688 | 12,136 | 3,552 |
| ascending | 213 | 5 | 114,256 | 63,048 | 56,832 | 6,216 |
| FF | 81 | 5 | 39,664 | 23,976 | 18,944 | 5,032 |

These are counted successful C stdio seek calls, **not** disk-system-call counts. Each nonempty epoch had one write seek. Read-seek counts and per-record validation are unchanged. The cumulative append-file upper bound for this admitted T5 fixture is 300,440 bytes versus 600,880 two-bank bytes. Working cache reservation and modeled component work remain unchanged; only the additional 40-byte wire and 256-unit parent receipt allowance increase the composed estimate by 896 units (111,634,822 total).

Twelve timed pairs per seed, excluding one warm-up pair each, with alternating order on the same Windows/MSVC build and no phase observer:

| Seed | Prior two-bank walk median (ms) | Append walk median (ms) | Median paired ratio | Faster pairs |
|---|---:|---:|---:|---:|
| zero | 2.904 | 1.596 | 0.5844 | 10/12 |
| ascending | 7.226 | 3.829 | 0.5460 | 12/12 |
| FF | 4.593 | 2.813 | 0.5734 | 12/12 |

**Predeclared speed gate passed:** pooled median 0.56646 (43.35% lower), 34/36 pairs faster; all three seed medians satisfy the gate. Final export was separately measured and not included in the walk speed claim. This is specific to the bounded study, not a realistic-game throughput prediction.

## Next scalable contract

The independent 32-world reference census records 1,016 / 1,537 / 1,055 row visits; 2,650 / 4,015 / 2,726 slot visits; and 407 / 605 / 419 quantized rows. The old mandatory product (6,496 rows, 17,472 slots, 2,432 quantizer calls) is not required for a **bounded attempt**: the architecture can reserve explicit finite cumulative budgets, enforce them per operation while refusing admission to any unreserved work, and publish a quality result only if all 32 epochs and independent saved replay succeed. This is distinct from guaranteeing an arbitrary 32-world run. The cold directory and epoch lease must remain bounded, and raw output should stream rather than allocate the entire 32-world wire vector. Establish complete composed resource forecast before making this change; no global work or payload caps may be increased.

The existing T5 average-policy exploitability misses remain unchanged. Native T32 training is **not** admitted by this study. The eleven-card exhaustive resource refusal remains; the next goal is a genuinely composed budgeted 32-world run, not more isolated T5 speed claims.

Evidence: [frozen archive](../benchmarks/results/role-proof9-cold-append-study-v1/manifest.json). Saved-only replay `python -B -m scripts.replay_role_proof9_cold_append` or `python -O -B -m scripts.replay_role_proof9_cold_append`; fresh builds `scripts.build_role_proof9_cold_append` for variants baseline and append; paired study `scripts.run_role_proof9_cold_append_study`.
