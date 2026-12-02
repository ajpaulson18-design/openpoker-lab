# Full-deck exact sparse-profile rank-pattern study

The [sparse-profile identity](role-sparse-profile-study.md) reduces the actual six saved full-deck policies to a union of 74 conditional showdown queries. This study resolves that union exactly without the candidate enumerating each physical board or traversing a public betting tree per world.

For each compatible fixed holding pair and public prefix, the rank-pattern evaluator enumerates suffix rank-count vectors. The exact number of corresponding suit selections is the product of binomial coefficients at each rank, with the four private cards and public prefix removed. Both players' suit-blind seven-card scores determine the initial sign for that mass. A flush is possible only if the five-card board contains at least three cards of one suit; at most one suit can meet a player's threshold. The evaluator enumerates exactly the rank subsets selected in that suit, counts all other suit choices combinatorially and corrects the sign to account for a flush or straight flush.

The corrections partition mutually exclusive physical assignments; the counts must be nonnegative and sum to the complete suffix-set count. Ordered reveal multiplicities are restored after the rank count. Sparse-profile coefficients retain each ordered betting history and actual preceding policy reach.

## Independent execution and numerical results

The separate strict native oracle enumerates each query's unordered complete board sets and calls the established native seven-card rank evaluator twice per board. It admits one checked pair and prefix per process, bounded to 1,712,304 unordered sets. Both matrices complete 92 calls (74 saved policy queries, five literal prefix controls, thirteen frontdoor refusals). Every win, tie and loss count matches exactly. Seventy-two varied reduced-deck cases and five full52 prefix cases also match an independent literal five-of-seven rank reference; all six earlier expanded eleven-card profile values are reproduced.

| Operation | Count across the 74-query union |
|---|---:|
| Literal native unordered board sets | 12,039,171 |
| Literal native seven-card rank calls | 24,078,342 |
| Candidate rank patterns | 47,750 |
| Candidate pattern recursion nodes | 217,786 |
| Candidate suit correction branches | 197,803 |
| Candidate suit-blind score calls | 95,500 |
| Candidate flush-score calls | 395,606 |
| Candidate rank and suit binomial-factor inspections | 3,192,189 |

The candidate's score-call count is approximately 49 times smaller than the native literal rank-call count on this exact inventory. These different operation types are not interchangeable clock or modeled-work units. The proof establishes the exact representation and counted computational decomposition; it does not claim a 49x speedup or admit full-range NLHE.

The actual saved policies now have exact full52 profile values. The table gives the SB's signed payoff in BB (BB receives the negative). Exact rational results and the integer numerator, denominator, baseline and sparse correction are retained in the packet.

| Seed | Current | Average |
|---|---:|---:|
| Zero | 0.189261 | 0.039093 |
| Ascending | 0.113113 | -0.065564 |
| FF | -0.530556 | 0.066348 |

The domain remains the fixed weighted three-by-three private ranges, 239,722,560 ordered physical worlds, 388-node and 1,105-occurrence action template, and 32 sampled training transitions. The values measure the saved strategy profile, not best responses or exploitability. Independently verified legal-response computation is the next mathematical requirement. No quality pass or realistic full-range support is claimed.

[Source-frozen native evidence](../benchmarks/results/role-full52-rank-profile-study-v1/manifest.json) contains all 184 original process exits. Saved replay uses `python -B -m scripts.replay_role_full52_rank_profile_study` and the optimized equivalent. Fresh reproduction builds `scripts.build_role_full52_literal_rank_census` and runs `scripts.run_role_full52_rank_profile_study`.

Both [saved-only replays](../benchmarks/results/role-full52-rank-profile-study-replay-v1/manifest.json) completed with byte-identical reports, authenticating all 184 original native exits and reconstructing the exact full-deck values without rerunning the literal native oracle.

The subsequent [exact board-blind restricted response study](role-full52-board-blind-study.md) establishes rigorous exploitability lower-bound misses for all six saved profiles. No full visible-information best response has been evaluated.
