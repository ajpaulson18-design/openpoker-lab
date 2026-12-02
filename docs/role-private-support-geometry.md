# Exact non-enumerative private-support geometry

This is a **geometry-only** foundation contract. It determines the legal physical chance support and the visible-information row/slot census of the declared fixed four-street betting template without enumerating board worlds, policy rows, or a dense matrix. The native sampled walk and its exact numerical state remain the existing role/Store path. No additional range has been admitted to native training or a quality run by this study.

## Independent exact counting contract

For an own two-card holding, remove its cards from the deck and retain only compatible opposing two-card holdings (positive integer relative weights). A residual board-card subset is legal precisely when at least one compatible opposing holding remains disjoint from it; the invalid subsets are the fixed-size vertex covers of the compatible opposing-card graph.

At any uncovered graph edge, a cover includes its first available endpoint, or excludes that endpoint and includes the other. The cases are disjoint. An unavailable uncovered edge is impossible; when all graph edges are covered, count the remaining unassigned choices using a binomial coefficient. Each nonterminal recursion adds a distinct included card, so the depth is at most the board subset size (0, 3, 4 or 5). Thus each holding uses at most 1+15+31+63 = 110 recursion nodes across all prefix sizes. An unordered board set of size 3/4/5 has respectively 1/4/20 visible ordered flop/turn/river prefixes. The chance denominator is the exact globally blocker-conditioned private weight sum times the runout count; no per-holding or per-board renormalization is introduced. Template row and action-slot counts are weighted sums of these visible prefix counts over the authenticated literal betting occurrences.

The geometry function validates domain, card identities, distinct holdings, positive exact weights (64-bit relative integers), and the declared fixed-template menu multiplicities before counting. It does not admit a training request or interpret a forecast as a policy.

## Actual paired verification

The earlier nine- and eleven-card physical censuses are reproduced exactly. A separate literal combination-based oracle checks every small-domain prefix and weighted compatible pair. 299 deterministic randomized compatible two-range cases match exactly; the zero-compatible case and 12 malformed input controls refuse. Both original isolated Python modes produced byte-identical reports. For the fully populated 52-card two-seat range, **every 1,326 physical holding on each seat** is checked by the non-enumerative counter against the independent closed symmetry formula.

| Fixed physical support (same betting template) | Compatible pairs | Joint worlds | Information rows | Action slots |
|---|---:|---:|---:|---:|
| 9 cards, original 2x2 | 3 | 60 | 24,420 | 58,164 |
| 11 cards, original 2x2 | 3 | 1,260 | 380,172 | 892,910 |
| 11 cards, proposed 3x3 | 7 | 2,940 | 850,866 | 1,997,617 |
| 52 cards, all physical holdings on both seats | 1,624,350 | 55,627,620,048,000 | 15,875,591,230,356 | 36,989,542,282,290 |

The full52 row count uses the **same bounded betting template**, not unrestricted action sizes or every realistic HUNL game tree. For that huge logical support, the actual geometry computation bills the following counted operations and retained prefix entries, not solver iteration work, elapsed-time shares or process RSS:

| Counting category | Actual | Closed bound |
|---|---:|---:|
| Private compatibility checks | 3,516,552 | 3,516,552 |
| Cover-recursion nodes | 124,644 | 291,720 |
| Cover edge inspections | 8,597,784 | 357,357,000 |
| Edge descriptor checks | 12,994,800 | 12,994,800 |
| Peak compatible opponent edges for one holding | 1,225 | 1,326 |
| Retained prefix-count entries | 10,608 | 10,608 |

The first two saved-only replay attempts refused at the replay script checkout-byte bootstrap (one final CRLF in an otherwise LF file). The failure receipts and exact offending source bytes are preserved. The checkout was normalized without changing the geometry algorithm. The three original captured geometry source files with the same terminal line ending are authenticated by their explicit raw SHA-256 and committed Git blob identities and an exact one-terminal-CRLF equivalence check; no general source-authentication relaxation was made.

The corrected paired saved-only replays passed with identical 15,855-byte outputs (SHA-256 fc2808af3c151d0808e3446a561b32e713fa365f554ba4f74cdd9452bd21e583), empty stderr and zero native calls.

## Larger private-support candidate and quality forecast

The proposed eleven-card 3x3 ranges use original hands `((43,48),(32,43))` with relative weights `(1,6)` and `((24,37),(16,32))` with `(3,8)`. Add `(1,17)` with weight 3 to the first seat and `(0,32)` with weight 5 to the second. These are fixed physical identities independent of sampled policy outcomes, with seven compatible pairs, normalizer 82 and exact global chance denominator 34,440. The original two holdings retain their relative weights.

Projecting the **existing enumerative independent scalar model** to this domain gives 3,248,700 world-occurrence visits and the following forecast:

| Reference scalar resource | Projected | Existing cap | Fits |
|---|---:|---:|---|
| Work | 633,686,860 | 500,000,000 | No |
| Created bits | 30,382,502,912 | 16,000,000,000 | No |
| Entries | 7,572,160 | 8,000,000 | Yes |

This is a prospective **refusal**, not an executed scalar or completed training. Future exact certification may split a profile expectation linearly by a seat's own holding and split best response by the responding seat's known own holding, preserving the same global mass, full visible history and all compatible hidden opponent/board worlds in each maximization. It must never independently maximize by hidden opponent holdings or unrevealed boards. Any factored scalar admission needs its own measured resource ledger and independent replay. The next native storage experiment should separately measure walk and final export on the proof11 contract; do not optimize a presumed bottleneck solely from total ledger counts. Neither target should raise global ceilings.

Evidence: [frozen source and actual paired report](../benchmarks/results/role-private-support-geometry-v1/manifest.json). Saved-only replay `python -B -m scripts.replay_role_private_support_geometry` or its `-O` variant. Fresh source-frozen paired run `python -B -m scripts.run_role_private_support_geometry ../private-support-geometry-current`.
