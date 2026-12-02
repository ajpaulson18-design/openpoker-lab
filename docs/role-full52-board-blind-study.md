# Full-deck exact board-blind response lower bounds

This study provides a rigorous quality **failure certificate** for the six saved full52 T32 policies. The responder may use its own known holding and the complete betting history, but is deliberately restricted to ignore the public cards. The opponent retains its actual saved policy, including exact Q52 uniform defaults and card-dependent rows. All such deterministic responses are legal in the original game. The optimal response within this restriction lower-bounds each full visible-information best response.

For each compatible physical pair and literal betting occurrence the evaluator propagates opponent-only action reach as sparse integer coefficients of **ordered visible-prefix predicates**. A default opponent action multiplies existing coefficients by its grid unit. An explicit opponent row adds its local deviation times the actual preceding opponent reach on that prefix. Target actions and public reveals do not multiply opponent reach. Exact zero reach can be pruned.

At each literal terminal, the coefficients contract with the independently validated conditional ordered-board count (folds) or showdown sign sum. Terminal values aggregate all compatible hidden opponent holdings and all physically possible boards for the responding player's known holding. Only after aggregation does the backward walk sum opponent actions and maximize target actions. Every chosen action is stored as a witness keyed solely by known own holding and literal betting occurrence. An independently implemented sparse-profile telescoping calculation re-evaluates all twelve complete deterministic witnesses and matches the exact restricted response numerator.

The complete common denominator and global weighted private law are preserved. The exact profile values come from the [independently verified full-deck rank/profile study](role-full52-rank-profile-study.md).

## Validation

The six policies and two response orientations require 108 unique conditional rank queries across the complete experiment. Seventy-four match the original independently validated rank inventory; the additional 34 are 24 flop, seven turn and three river queries, each independently matched by the same bounded native literal oracle. No new full-deck preflop literal rank scan is needed. Both original matrices complete all 34 supplemental native exits.

All twelve restricted-response values on the previous eleven-card policies are at most the independently computed exact legal response values. Separate ten-card controls independently enumerate ordered worlds and reproduce the exact restricted maxima and complete chosen strategy values, including interacting opponent rows, swapped river reveal history, and zero reach. The restricted maximum also dominates the independently evaluated fixed-response rules. Witness mutations keyed by hidden opponent holding or future board are refused.

## Exact scoped miss

With SB-signed saved profile value p and responder-oriented restricted values r0 and r1, the certified lower bound on exploitability is (max(0,r0-p) + max(0,r1+p))/2. Taking the positive part is valid because the original strategy itself remains an available legal response. Each own-holding contribution has its global conditional weight; no unweighted holding average or hidden-information maximum is used.

| Seed | Current exploitability lower bound (BB) | Average exploitability lower bound (BB) |
|---|---:|---:|
| Zero | 0.559225 | 0.726683 |
| Ascending | 0.661517 | 0.927566 |
| FF | 1.176617 | 1.307276 |

All six exact lower bounds exceed the 0.1 BB target. These are proven misses, regardless of the unknown full visible-information response value. The actual exploitability could be larger. The complete restricted witnesses, exact rational values, gain bounds, integer coefficients' hashes and normalized records remain in the source-frozen evidence. The result says nothing about unrestricted NLHE quality or convergence at longer lifetimes.

The next architectural bottleneck is the full visible-information best response across ordered public prefixes and broad private ranges. The restriction avoids that chance-state expansion; it does not justify treating the restricted result as an exact full-game exploitability certificate. The failure evidence makes sustained training and principled resource improvements necessary.

[Original evidence](../benchmarks/results/role-full52-board-blind-study-v1/manifest.json). Saved replay uses `python -B -m scripts.replay_role_full52_board_blind_study` and the optimized equivalent. Fresh reproduction builds the literal rank oracle using `scripts.build_role_full52_literal_rank_census` and runs `scripts.run_role_full52_board_blind_study`.

Both [saved-only replays](../benchmarks/results/role-full52-board-blind-study-replay-v1/manifest.json) pass with byte-identical exact reports and authenticate all 68 original supplemental native exits, without rerunning the native oracle.
