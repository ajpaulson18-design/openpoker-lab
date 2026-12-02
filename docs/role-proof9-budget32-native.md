# Native bounded 32-world training: exact shared four-street proof

This is the actual execution of the [prospective cumulative T32 envelope](role-proof9-budget32-forecast.md), inside the existing shared sampled-role trainer and append-backed sparse Store. It is a fixed nine-card, two-holding-per-seat proof9 experiment over the same ordered four-street betting source. It is **not** an unrestricted heads-up NLHE solution or a quality pass.

## Admitted contract

The native preflight exactly equals the independently frozen forecast: 32 epochs; cumulative ceilings 1,800 encounters, 1,600 row visits, 4,200 slot visits and 640 quantizations; per-world limits 204 / 203 / 546 / 76. No global resource ceiling or per-operation work allowance was increased or silently reduced. The combined Store/role guard is 74,729,968 of 75,000,000 work units; the standalone component forecast is 71,046,768; complete request work 188,693,776. The native output/file upper bounds are 993,184 and 473,600 bytes respectively.

The shared role facade enforces encounters, rows and slots before their corresponding cache/Store operations; the Store separately meters row reads, staged rows and slots and refuses before a surplus quantization. The same exact Stage arithmetic uses lifetime signed regret width 375 and average width 58, with the prior fixed Q52 grid and D=2^365 scale. Producer geometry remains checked every world. Cold records are immutable append writes; committed offsets become visible only after checked flush and census. The existing maps retain no complete numerical strategy. Requested typed-cell counters describe logical committed/pending families, not physical residency.

Raw transcript frames stream to a fresh bounded private file using the fixed spool buffer allowance (12,288 bytes including the final copy buffer). The complete footer is written only after final checkpoint, seed, quota, owner and extent validation. Only then is the spool copied to stdout. An unsuccessful quota attempt publishes no stdout and no complete frame. This is not a crash-recovery or restart protocol.

## Independently verified native outcomes

The source-frozen native executable completed 32 worlds for each of the three fixed seeds, under normal and optimized independent Python. The literal independent Fraction-based role walk reconstructed **every raw frame**, including chance selectors, both target traversals, raw roots, ordered histories, choices, centered regrets, average increments and exact Q52 policies. A separate integer stage replay reconstructed the full ordered checkpoint and each immutable append record, including obsolete physical records; it checked owner and seed work/byte/census receipts. Published stdout was byte-identical to the private spool. Every final checkpoint matched the previously preserved independent T32 policies; exact visible-information best-response calculation was rerun from the saved policy.

| Seed | Encounters / row visits / slots / quantized | Final rows | Peak active record cache | Actual component work | Append bytes | Published spool bytes |
|---|---:|---:|---:|---:|---:|---:|
| zero | 1,132 / 1,016 / 2,650 / 407 | 757 | 87 | 31,270,968 | 300,144 | 457,528 |
| ascending | 1,681 / 1,537 / 4,015 / 605 | 1,184 | 85 | 47,052,642 | 453,768 | 690,952 |
| FF | 1,159 / 1,055 / 2,726 / 419 | 758 | 73 | 32,520,884 | 311,392 | 464,464 |

One append seek per nonempty epoch (32 each). These are 96 **unique** complete training transitions, independently repeated twice, not 192 unique learning steps. Average-policy exploitability was 2.521309, 2.826336 and 2.450292 BB: all missed the 0.1 BB threshold. Successful capacity and exactness do not imply learning quality. The fresh legacy T5 two-bank trainer also rebuilt and matched its complete original numerical and physical evidence.

### Actual refusals (not hypothetical checks)

Each reduced cumulative quota was run against the ascending seed. Independent replay simulated the first rejected operation and matched every actual counter and partial byte; every refusal published **zero stdout bytes**. Row, slot and encounter controls completed four prior epochs, then refused the next raw walk; their private spool contained only the prior four worlds and their append files retained the exact prior committed history. The quantizer limit of one accepted only the first staged record, then refused the next regret-producing stage with zero commits (private log 296 bytes, committed extent zero). The owner remained poisoned. Seven additional pre-admission request or scratch guards ran in each mode. Total formal native exits 28, plus ten fresh legacy regression exits and one initial actual smoke.

## Scope and next foundation milestone

This closes the native T32 *bounded sampled training* admission and independently verified exact policy lifecycle on proof9. The earlier forecast's status remains historically correct for its own observation; it is now superseded by this native evidence for these fixed trajectories. The eleven-card exhaustive resource refusal and realistic full-deck NLHE quality remain unresolved. The next milestone should examine extending the shared sampled joint-world carrier to a larger physical deck/range while retaining exact chance normalization and independent whole-game reference/quality checks, instead of simply raising exhaustive resource limits or optimizing only proof9 iteration count.

Evidence [frozen archive](../benchmarks/results/role-proof9-budget32-native-v1/manifest.json). Saved-only replay `python -B -m scripts.replay_role_proof9_budget32_native` and its `-O` variant; fresh compile `scripts.build_role_proof9_budget32` and matrix `scripts.run_role_proof9_budget32_matrix`.
