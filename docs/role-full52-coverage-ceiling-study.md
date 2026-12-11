# Full52 exact tabular chance-coverage ceilings

The [native exact suit-orbit geometry](role-full52-suit-orbit-study.md) removes redundant global suit images but does not make the remaining tabular information support small. The full52 T48 [durable native continuation](role-full52-durable-training-native.md) observes low retained-row recurrence, and the [coupled response certificate](role-full52-coupled-response-study.md) proves the average-policy quality misses. This study quantifies the representational and sample-coverage pressure independently of the betting walk, policy update, CPU, storage and rank evaluation. Coverage is **not** a required quality threshold or an exploitability bound.

## Exact chance-mass geometry

For uniform compatible holdings and ordered public chance, each legal physical own-holding/visible-prefix carrier has the same marginal at its street. Suits are globally permuted, not independently transformed across holding and board. A suit stabilizes the carrier with another suit exactly when the two suit columns have the same membership labels at every rank: unused, own holding, flop, turn, river. Turn and river are separate singleton labels. A partition of the four suit columns into equality classes has stabilizer size equal to the product of the block-size factorials.

The exact reference counts all carriers satisfying each of the 15 set partitions by assigning whole column blocks to disjoint membership labels at each rank. Subtracting the exact strict coarsenings yields the exact equality partition census. Dividing each physical count by its orbit size produces the following inventory. Both the independently implemented Burnside geometry and literal enumeration of every legal carrier of the corresponding 12-card deck agree at every street; no full-deck worlds or rows are enumerated.

| Street | Physical chance carriers per seat | Orbits of size 4 | Size 6 | Size 12 | Size 24 |
|---|---:|---:|---:|---:|---:|
| Preflop | 1,326 | 78 | 13 | 78 | 0 |
| Flop | 25,989,600 | 13,884 | 0 | 384,644 | 888,264 |
| Turn | 1,221,511,200 | 114,114 | 0 | 8,398,286 | 46,678,138 |
| River | 56,189,515,200 | 832,260 | 0 | 172,728,140 | 2,254,727,020 |

## Necessary draw counts for illustrative *chance coverage*

One sampled physical world supplies at most one own carrier orbit per seat and street, even with full enumeration of betting actions on the world. A union of T observed carriers is bounded above by the mass of the T largest distinct orbits. The ceiling applies even to a hypothetically optimal adaptive or deterministic selector; it assumes perfect distinct selection and ignores reach. Under the separate mathematical model of independent uniform physical draws, the expected observed mass after T draws is the sum over size classes of class mass times [1 - (1 - size / physical_carriers)^T]. Integer directed rounding at scale 10^36 encloses this exact expression using exponentiation by squaring. Exact small-deck rational controls check the enclosures. Monotone integer search certifies each reported threshold by opposite inequalities at adjacent draw counts.

| Street | Optimal distinct selection: 50% | 90% | 99% | IID expected: 50% | 90% | 99% |
|---|---:|---:|---:|---:|---:|---:|
| Preflop | 56 | 136 | 166 | 99 | 397 | 1,064 |
| Flop | 541,450 | 1,060,956 | 1,255,878 | 840,044 | 2,959,270 | 6,795,490 |
| Turn | 25,448,150 | 45,806,670 | 54,096,536 | 37,108,290 | 126,755,859 | 273,669,357 |
| River | 1,170,614,900 | 2,107,106,820 | 2,380,907,984 | 1,659,372,050 | 5,581,860,477 | 11,575,789,993 |

The fixed process ticket sequence is not asserted to be IID. The deterministic ceiling does not require independence. These are not iteration recommendations, convergence estimates, or native resource admissions. Even full carrier coverage alone cannot guarantee adequate updates at every decision, nor does low coverage alone imply high exploitability.

## Actual three-seed T48 carrier union

The independently reconstructed saved native checkpoint confirms all retained rows and their canonical keys, with private/public carriers deduplicated across betting occurrences. The observed retained union is not identical to all sampled carriers or to chance-conditioned betting reach; it is an upper bound for retained carrier support of any individual occurrence. Mass is exact per seat, with the following ranges across the six seed/seat combinations.

| Street | Retained chance mass range | Maximum possible mass at 48 draws |
|---|---:|---:|
| Preflop | 0.292609–0.313725 | 0.434389 |
| Flop | 3.371e-5–3.832e-5 | 4.433e-5 |
| Turn | 5.993e-7–8.056e-7 | 9.431e-7 |
| River | 1.175e-8–1.559e-8 | 2.050e-8 |

## Architecture implications

The native store, carrier cache, and exact suit quotient address legitimate costs, but even ideal I/O and complete action traversal per sampled world leave this exposure pressure. Increasing the same tabular batch quotas is not a credible route to meaningful broad later-street coverage. Future work should investigate state-sharing or structured policies that generalize across related visible states, perhaps a public-history baseline with private/card-aware residuals, coupled conditional samples, or controlled abstraction. Such representations change the learning contract unless they are proven game symmetries; they need explicit information/recall constraints, unbiased or bounded-bias updates, legal independent best-response evidence, and precise approximation/error accounting. The separate live-storage and arithmetic lifecycle remains necessary but not sufficient.

[Source-frozen study](../benchmarks/results/role-full52-coverage-ceiling-study-v1/manifest.json). Saved replay uses `python -B -m scripts.replay_role_full52_coverage_ceiling_study` and the optimized equivalent.

Both [saved-only replays](../benchmarks/results/role-full52-coverage-ceiling-study-replay-v1/manifest.json) authenticate the committed sources and original paired reports, and reproduce the exact coverage counts, threshold inequalities and retained native carrier unions byte for byte.

Complete public-board sampling could expose river carriers roughly a thousand times sooner by coupling all compatible own holdings, but the literal tabular action walk would require more than 300,000 river rows for one board. [Exact public-board sampling forecast](role-full52-public-board-sampling-forecast.md).
