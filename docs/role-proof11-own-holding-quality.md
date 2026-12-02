# Exact own-holding quality evaluation

The eleven-card evaluator now computes the fixed-policy expectation and both legal best responses in fresh processes bounded by known own holding. The best-response partition fixes the responding player's private cards. Each action still sums over the compatible hidden opponent hands and future cards before maximizing. The fixed-policy expectation can be partitioned by either seat's own holding by linearity. Every part carries an integer numerator over the same global denominator. The recombiner checks complete, disjoint holdings and exact global chance mass before computing exploitability.

The original eleven-card scope has 1,260 physical worlds. The expanded scope has three holdings per seat, seven compatible private pairs, and 2,940 physical worlds. The original per-scalar resource forecast refused the expanded monolithic traversal. The largest expanded partition contains 1,260 worlds and reserves 359,233,052 work units, 13,755,235,840 created bits and 7,472,832 entries. The existing per-process limits are 500 million work units, 16 billion created bits and 8 million entries. The budget describes a single scalar contribution. The certificate uses several serial contributions.

The evaluator groups boards by unordered five-card set only for hand ranking. Visible game keys preserve the ordered flop, turn and river. Each compatible pair uses 42 seven-card rank calls for its 420 ordered runouts, down from 840 in ordered-world enumeration. The largest observed partition used 1,392,300 world-occurrence visits. The supplementary literal replay uses visible action and reveal tokens and ranks every ordered world for all nine parts of one expanded average-policy certificate.

The normal and optimized controllers each completed 90 fresh scalar processes. The six original narrow certificates matched their archived exact profile values, best responses, gains and exploitability. All six expanded evaluations inherited the archived native policy rows and used Q52 uniform defaults for all additional rows, including the third holdings. Both controllers produced identical reports. Six invalid recombinations were refused, covering missing and duplicated parts, denominators, policy identity, phase identity and payoff extent.

| Seed | Expanded current exploitability (BB) | Expanded average exploitability (BB) |
|---|---:|---:|
| Zero | 2.221018 | 2.312352 |
| Ascending | 2.658667 | 2.511786 |
| FF | 2.411041 | 2.222030 |

All six expanded policy evaluations missed the 0.1 BB quality target. The latest expanded policies here come from the narrow-range native trainer. Native training over the expanded range remains a separate admission and replay milestone.

Both saved replays passed with identical 218,020-byte reports. Each authenticated 180 original scalar exits and independently reproduced all nine expanded average-policy contributions for seed zero.

Fresh runs use `python -B -m scripts.run_role_proof11_factored_quality ../proof11-factored-current` and the optimized equivalent with a separate output directory. Saved replay uses `python -B -m scripts.replay_role_proof11_own_holding_quality` or its `-O` equivalent. [Original source and process packet](../benchmarks/results/role-proof11-own-holding-quality-v1/manifest.json).
