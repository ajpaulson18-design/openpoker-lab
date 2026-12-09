# Exact sparse legal response lower bounds for full52 T48

This study evaluates the actual saved full-deck uniform suit-orbit current and average policies from the independently verified [32+16 native trainer](role-full52-durable-training-native.md). It proves one-sided quality bounds without evaluating all physical worlds, computing ranks or materializing the full private-pair law.

## Legal response construction and certificate

For each seat, choose a complete deterministic response using betting history alone against an implicit uniform Q52 opponent. Both policies ignore private and public cards, so their betting reach is independent of the physical chance draw. The uniform compatible-hand and board law is invariant under exchanging the two seat holdings. The mean signed showdown outcome is zero at every card-blind betting path. Fold utility and showdown payoff ranges follow the same complete 1,105-occurrence public betting tree. Backward exact Fraction optimization constructs each legal 217-decision witness, and independent forward enumeration of its betting paths confirms its value and unit terminal reach. The approximate uniform-opponent values are 1.250000 and 1.001953 BB for the two seats.

For a specified own holding and ordered visible prefix, the exact chance marginal equals one over the number of legal own-holding and prefix carriers. There are 1,326 own holdings. For a visible flop multiply by C(50,3), for turn multiply also by 47, and for river multiply also by 46. Equivalently, count compatible opposing hands and full ordered-board completions explicitly and divide by the complete joint-world count. A canonical suit orbit contributes its number of distinct physical images times this marginal. The calculation independently expands each sparse altered orbit and checks the stabilizer relation and disjoint per-occurrence support.

Fix the legal deterministic responder and couple its baseline play with play against the actual saved sparse opponent. Draw the same physical world and maximally couple opposing actions at a common history. At the first differing decision, the excess baseline action masses are the positive parts of default minus saved units, and the excess saved action masses are the positive parts of saved minus default units. For each action, compute the lower and upper possible terminal payoff of its subtree with the fixed responder. An upper bound on baseline utility minus actual utility at that first difference is the sum of excess baseline masses times their child upper bounds minus excess saved masses times their child lower bounds. Clamp this local bound at zero because common-history probability is bounded above by baseline reach. This directional bound is no larger than the local total-variation distance times the common-subtree payoff range.

Multiplying each local directional error by the exact baseline betting reach and exact orbit chance marginal, then summing the sparse altered opponent rows, bounds the full response value lost from the uniform baseline. Histories and chance need not be enumerated jointly. Since poker is zero-sum, the sum of the two legal unilateral response values is a lower bound on NashConv. Half that sum, clamped at zero, is a valid lower bound on the project's exploitability in BB. This works against the complete visible-information opponent because the deterministic card-blind witness is itself legal in that game.

The reference authenticates the exact T48 state, complete canonical Q52 current and average policies and prior native report against the independent Fraction trajectory. Literal exhaustive enumeration of 15,120 nine-card ordered worlds verifies the explicit chance marginal at all four depths. A separate two-decision finite experiment checks the directional coupling inequality against exact expected payoffs for 125 altered policies. The full52 calculation enumerates no joint worlds or ranks.

## Exact finite-game quality results

| Seed | Current-policy certified lower bound (BB) | Average-policy certified lower bound (BB) | Average target 0.1 BB |
|---|---:|---:|---|
| Zero | 0 | 1.075724731 | Proven miss |
| Ascending | 0 | 1.016767756 | Proven miss |
| FF | 0 | 1.022438963 | Proven miss |

The rational values, complete deterministic action witnesses, all nonzero-reach altered row contributions, their exact error bounds and contribution digests are retained. The directional error makes the current-policy bounds inconclusive, yielding only the nonnegative trivial lower bound. None of these results supplies an upper bound or the exact full visible-information best response.

The average policies provably remain far from the fixed-menu finite-game target after 48 sampled transitions, even with exact full-deck chance and suit tying. Across this small experiment, low retained-row recurrence and absent average-policy coverage motivate direct work on sample efficiency and practical longer-lived training, with independent legal response evaluation. Continued storage improvements make larger evidence possible but cannot replace a quality certificate.

[Original source-frozen bound study](../benchmarks/results/role-full52-coupled-response-study-v1/manifest.json)

Both [saved-only replays](../benchmarks/results/role-full52-coupled-response-study-replay-v1/manifest.json) authenticate the original source-frozen studies and reproduce identical exact rational certificates, controls and quality-target outcomes.
