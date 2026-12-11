# Exact full52 uniform suit-orbit geometry and prospective tied-policy training

This study examines a representation reduction for the [all-holding uniform full52 native domain](role-full52-uniform-native.md). It makes no new native solver or quality claim. The physical deck, full uniform private law, complete action template, payoff ledger and ordered reveal history are invariant under one common permutation of the four suits.

## Mathematical information boundary

The suit group acts simultaneously on both private holdings and all physical cards of a history, with original seat and complete betting history unchanged. Flop cards form an unordered set; turn and river remain distinct ordered reveals. The canonical policy observation uses the lexicographically least image of the player's **own** unordered holding and **currently visible** board prefix under the 24 common suit permutations. The actual seat and literal betting occurrence are retained. This preserves the player's past information and action sequence because a common suit image of a full visible history also maps all its prior prefixes with the same permutation. Independent canonicalization of the holding and board would erase relevant suit relationships; the controls distinguish those cases.

For a finite zero-sum perfect-recall game with this symmetry, the feasible sequence-form realization plans are convex and invariant under the group. Averaging a maximin or minimax plan over all suit images preserves its security value. An invariant equilibrium therefore exists in the ordinary continuous strategy space. Against an invariant opponent, a legal best response can be symmetrized without changing its value. This does not guarantee that an arbitrary physical policy is invariant, that the Q52 grid contains an exact equilibrium, or that a sampled training trajectory converges.

The sampled chance ticket, physical pair, ordered board, payoff and actual observation must remain physical. Only after validating the acting player's actual observation is the row mapped to an orbit representative. The tied-policy experiment applies each sampled increment once to the mapped row, using the original chance and action-ticket law. There is no implicit orbit-size multiplier. Original physical-row training and tied-policy training are different finite trajectories. An asymmetric weighted range or asymmetric saved policy cannot be silently quotiented. Conditional physical rank-query caching may use suit permutations independently of strategy symmetry, only after actual range and policy coefficients have been formed.

## Exact information geometry

Burnside's lemma counts visible carrier orbits as one twenty-fourth of the sum of the fixed carrier counts over the suit group. The dynamic program allocates complete suit cycles at each rank to the labelled unordered holding and flop sets. Ordered turn and river must be individually fixed cards outside those sets. A separate closed combinatorial formula agrees for every suit permutation and street. Literal exhaustive 12-card suit-closed controls agree at all four street depths.

| Visible cards | Orbit carriers per seat | Decision occurrences across both seats |
|---|---:|---:|
| Preflop | 169 | 6 |
| Flop | 1,286,792 | 32 |
| Turn | 55,190,538 | 116 |
| River | 2,428,287,420 | 280 |

The occurrence-lifted exact geometry contains 686,363,758,366 information rows and 1,599,246,365,847 action slots, compared with 15,875,591,230,356 physical rows and 36,989,542,282,290 physical slots. This is a 23.13-fold reduction in theoretical row support, and still far too many rows for a dense practical solver. The conditional seat-ordered private-pair census is 93,769 suit orbits versus 1,624,350 physical compatible pairs. These counts require no full52 world or information-row enumeration.

## Prospective actual sampled calculation

The independent literal Fraction walk, integer Stage and original domain-6 physical world sequences are preserved. A separate lift/transport adapter reads the tied policy using the actual physical observation and maps its exact sparse updates to the canonical row. Every first epoch matches the original physical Stage after pure rekeying. The frozen nonuniform tied policy also reproduces both complete traversal transcripts under all 24 global suit permutations for each of the three seeds, including payoff, opponent draws, numeric updates and valid prior-prefix recall.

The reference explicitly distinguishes static coalescence of the already saved physical trace from the altered tied-policy trajectory. In each seed the sampled world and private/board ticket sequences are identical; action paths can change when the tied policy learns from another physical member of an orbit.

| Seed | Original native final physical rows | Static coalescence of those same rows | Prospective tied final rows | Tied observation lookups | Cached carrier evaluations |
|---|---:|---:|---:|---:|---:|
| Zero | 792 | 789 | 789 | 800 | 210 |
| Ascending | 852 | 833 | 790 | 814 | 212 |
| FF | 983 | 974 | 992 | 1,010 | 236 |

Without changing the saved physical traces, coalescence removes 3, 19 and 9 final rows, all at preflop. Relearning with the tied policy changes which actions the opponent samples. In the FF trajectory it increases the retained row count despite the theoretical reduction. Every prospective trajectory fits the unchanged T32 quotas. The carrier cache reproduces the earlier direct adapter's complete numerical trajectory and physical-to-orbit mapping. Across the three traces it reduces representative constructions from 2,624 to 658, with at most eight live carriers per sampled world. This is a 3.99-fold count reduction in the proposed canonicalizer work, not an observed native timing improvement.

No native quotient is admitted. No new native code or resource cap change occurs here. Because the suit representative depends on the actual holding and visible prefix rather than the literal betting occurrence, its construction can be shared across all occurrences in the same sampled world. A bounded cache stores at most eight seat/street carriers. The eventual native adapter must preserve the actual role/certificate identity separately from the canonical storage identity and retain both physical and quotient receipts.

[Source-frozen original study](../benchmarks/results/role-full52-suit-orbit-study-v1/manifest.json). The saved replay independently reconstructs the paired exact geometry and tied-policy traces from the committed mathematical sources and immutable original full-range packet.

Replay with `python -B -m scripts.replay_role_full52_suit_orbit_study` and repeat under `-O`.

Both [saved-only replays](../benchmarks/results/role-full52-suit-orbit-study-replay-v1/manifest.json) passed with byte-identical reports, reconstructing the exact prospective geometry and tied-policy trajectories from committed sources.

The separate [native suit-orbit training witness](role-full52-suit-orbit-native.md) now implements and independently validates the proposed tied-policy adapter while preserving the original physical chance contract.
