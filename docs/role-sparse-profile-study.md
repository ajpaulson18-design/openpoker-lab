# Exact sparse-policy profile correction and full52 query forecast

A saved sparse profile represents every absent policy row by the same exact Q52 uniform default. Explicit row differences can be evaluated by a telescoping identity over the decisions along one complete history. For each reachable deviation at row r, multiply the actual preceding action reach by the local difference between saved and default action probabilities and the default continuation after that action. The default whole-profile value plus these differences equals the actual profile value. The identity holds even where actual action reach is zero and requires no division by reach.

The default continuation on the fixed betting template is a pair of exact integer coefficients for fold payoff and showdown sign, scaled to the common decision depth. For a known physical holding pair and visible prefix, multiply these coefficients by the number of compatible ordered board completions and the sum of their showdown signs. Rank depends on the final five-card set, so the sign census uses unordered suffix sets with multiplicities 20, 2, 1 and 1 for prefix lengths 0, 3, 4 and 5. Actual decision identity and preceding reach remain ordered. The evaluator only combines equal physical rank-census queries after computing the individual ordered-history coefficients.

## Exact reduced-domain comparison

Both committed-source studies reproduced all six previously certified expanded eleven-card profile values, including the independent own-holding partition results. Four synthetic nested, zero-reach, explicit-default and swapped-turn/river cases agree with literal ordered-world evaluation. Malformed sparse keys, hidden-card-blocked rows and unadmitted full52 literal reference execution are refused.

| Seed | Profile | Original observed world-occurrence visits | Corrective rank queries | Rank calls |
|---|---|---:|---:|---:|
| Zero | Current | 6,300 | 7 | 294 |
| Zero | Average | 3,248,700 | 7 | 294 |
| Ascending | Current | 381,057 | 20 | 414 |
| Ascending | Average | 3,099,600 | 9 | 318 |
| FF | Current | 204,336 | 21 | 438 |
| FF | Average | 3,248,700 | 7 | 294 |

The original rank cache used 294 seven-card rank calls per complete profile. The correction path avoids the original world-occurrence traversal and can rerank final sets across distinct prefixes. These are exact operation counts and numerical results, rather than a timed speed comparison. The earlier quality misses are unchanged.

## Full-deck support and actual saved policies

The independently counted full52 geometry for the fixed three-by-three weighted ranges gives 34,105,632,242 visible information rows and 79,465,539,423 action slots. The original factored scalar method would visit at most 264,893,428,800 world-occurrences. Its rank cache would require 23,972,256 seven-card rank calls across the seven compatible pairs. Correcting the old eleven-card cost projection's rank-cache term for the full deck gives 18,438,612,362,756 work units, 2,052,336,190,462,976 created bits and 15,349,627,840 entries for the full scalar. Every individual own-holding partition also exceeds all three existing scalar caps. No original evaluator admission is granted.

The new plan is constructed from the six saved policies of the independently verified [full52 native study](role-full52-sampled-native.md). It validates the actual native checkpoint and saved policies against the pinned packet.

| Seed | Profile | Nonzero-coefficient deviation rows | Aggregated queries | Projected rank calls |
|---|---|---:|---:|---:|
| Zero | Current | 119 | 14 | 23,980,354 |
| Zero | Average | 8 | 7 | 23,972,256 |
| Ascending | Current | 292 | 41 | 24,028,224 |
| Ascending | Average | 13 | 7 | 23,972,256 |
| FF | Current | 142 | 33 | 24,014,276 |
| FF | Average | 10 | 7 | 23,972,256 |

This is an exact finite query decomposition for profile values and removes the ordered-world and full betting-traversal expansion. The remaining full-deck rank workload is still substantial. The full52 rank operations were not executed here, and no full52 profile value or best-response certificate exists in this study. The visible-information maximum in best response cannot be replaced with a per-world maximum or the policy-profile identity.

The [source-frozen evidence](../benchmarks/results/role-sparse-profile-study-v1/manifest.json) retains the paired matching reports and independent control outputs. Replay with `python -B -m scripts.replay_role_sparse_profile_study` and `-O`.

Both original [saved replays](../benchmarks/results/role-sparse-profile-study-replay-v1/manifest.json) completed with byte-identical mathematical reports.

The subsequent [full-deck rank-pattern study](role-full52-rank-profile-study.md) resolves these saved-profile queries exactly. The earlier prospective report remains unchanged.
