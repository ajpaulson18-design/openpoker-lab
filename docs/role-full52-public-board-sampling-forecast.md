# Public-board sampling and the tabular resource frontier

The [one-world coverage study](role-full52-coverage-ceiling-study.md) gives a lower bound of 2,107,106,820 perfectly chosen distinct river carriers per seat to visit 90% of uniform river chance mass. This forecast asks how much complete public-board sampling could improve exposure and what it would cost to enumerate the existing literal betting menu for every compatible holding on each board.

For uniform complete ranges, drawing the public board first preserves the physical prior. There are 51,979,200 physical boards with unordered flop and ordered turn/river. On every board, each seat has 1,081 legal own holdings before considering the opposing hand. There are exactly 1,070,190 compatible ordered pairs per board. Their product is the same 55,627,620,048,000 physical worlds as choosing two compatible hands first and then revealing an ordered runout. Conditional pair mass on a sampled board must still enforce both private-hand blockers and global SB/BB order. The same factorization cross-checks full uniform nine- and eleven-card decks. The existing exact vector terminal kernel supplies the blocker and rank aggregation needed to avoid enumerating pairs for fixed-board payoff. [Native exact selected vector kernel](native-exact-selected-vectors.md).

Two public boards in different suit orbits cover disjoint sets of joint own-holding/board orbits. With full compatible holding exposure, two boards in the same orbit cover the same set. The chance-mass coverage therefore equals the union of observed public-board orbit mass. Exact partition inversion and independent Burnside counting give 27,768 river board orbits of size four, 731,432 of size twelve and 1,795,456 of size 24. Literal suit-image enumeration checks the complete twelve-card board census. The existing exact integer threshold solver gives the following river-only comparison.

| Optimistic river chance-mass target | Current one-world sampling | Complete public-board exposure |
|---|---:|---:|
| At least 90% with optimal distinct selection | 2,107,106,820 | 2,102,984 |
| At least 90% in expectation under ideal independent physical draws | 5,581,860,477 | 5,871,462 |

This is an exposure comparison. Earlier-street estimators must account for the undisclosed suffix and may expose fewer hands on a sampled completion. Betting reach and useful policy updates are separate from chance exposure.

The existing whole-game fixture has 280 literal river decision occurrences, with 210 two-action, 48 three-action and 22 four-action menus. On one legal complete board with trivial suit stabilizer, distinct board-compatible hands remain distinct jointly canonical keys for each occurrence. A full action walk over every such holding would require 302,680 river policy rows and 704,812 action slots on that one board. The current durable limits of 1,600 indexed rows and 4,200 live slots rule out simply replacing each single-world draw with an all-holding tabular update. Indexed persistent state, per-epoch work and independent quality would each need a different scalable contract. A successor study needs to show how much reuse survives selective updates or a structured visible-information policy before training at scale. Earlier sampled abstraction and control-variate misses remain applicable controls.

Reproduce the exact counts and controls with `python -B -m scripts.forecast_role_public_board_sampling`.
