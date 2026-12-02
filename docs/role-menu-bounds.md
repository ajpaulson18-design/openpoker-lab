# Menu-weighted bounds for the seeded role walk

The fixed four-street template permits at most 203 distinct rows and 546
action slots per world across the two target passes. It permits at most
129 opponent tickets. This replaces the earlier lifetime projection's
conservative 204 rows and 816 slots with bounds that account for actual
menu sizes and target expansion rules. The current native requests still
use their original conservative reservations.

## Structural proof

For each target and each objective, compute the maximum independently.
At a terminal, the contribution is zero. A reveal continues to its single
child. A decision contributes one row and its actual menu width. Own
decisions then sum the child maxima because every action remains expanded.
Opponent decisions contribute one ticket and keep the maximum child because
only one action is selected. This is an upper bound even if the optimizing
opponent action has zero support in an actual frozen policy.

| Target | Row visits | Action slots visited | Opponent tickets |
| --- | ---: | ---: | ---: |
| SB | 86 | 238 | 57 |
| BB | 118 | 312 | 72 |
| Sum | 204 | 550 | 129 |
| Distinct row and slot bounds | 203 | 546 | 129 |

The passes always visit the same four-action root with the same chance
world and original holding. Deduplicating that known shared row removes
one row and four slots, while ticket counts still add. No other overlap
is assumed. The three maxima per target may use different choices.
The independent rules template has 388 numeric sources and 1,105 literal
occurrences. The study separately expands the literal occurrences, builds a
maximizing opponent-choice witness for each target/objective pair and counts
the selected paths forward. All six witnesses reach their structural bound.

## Lifetime projection

A four-epoch one-shot response with the seeded records and one compact
final state projects to 812 rows, 2,184 slots and 404,304 bytes. These fit the
generic 1,060-row and 2,564-slot ceilings and the 549,280-byte reservation.
The worst-case Catalog lookup charge projects to 19,891,776 against 42M.
The 372-bit regret and 55-bit average magnitudes still fit the compact
transport lanes. Five epochs exceed the generic slot ceiling at 2,730
slots. These projections assume a fresh Store and distinct state outside
each world's shared root. A checkpoint import adds its own work, geometry
and publication constraints.

The previous Fraction accounting would reserve 16,199,792,064 created
bits for four epochs against 16B. The worksheet also derives a candidate
reservation from the existing literal operations. Fifteen path edges bound
each reach numerator and denominator by 781 bits. Half-unit payoffs and
at most seven own mixtures bound value denominators, and one additional
Q52 factor covers the weighted regret center. The maximum magnitude 16
yields the conservative 425-bit operand bound for value, regret and center.
Probability operands have at most 53 bits. Applying the maintained
Budget formulas to each operation family and bounded occurrence census
gives 20,677,265 created bits per world for the direct transcript/update
portion. It includes the original staging bit allowance for each raw row.
This projects to 15,826,821,124 created bits in total with the same source
and I/O accounting. The modeled reference work projection is 498,591,808
against 500M. These are candidate reservations. A future complete proof
must account for the longer reference binding, native work and bit limits,
seed processing, checkpoint import, and full Store and Quantizer lifetimes.

The import gate must resolve each stored ordinal to a new owner-bound
History cursor and validate its complete legal action/reveal route before
catalog registration. Its numerical gate must validate the original
holding and visible cards, rebuild policies from persisted regrets, pin
the seed/profile and next absolute epoch, and reject an incomplete or
foreign image before publication. A one-shot reference and a split run
must agree on all raw transitions and the saved policy before increasing
the admitted lifetime. Solver quality and eleven-card exhaustive
admission require their own evidence.

## Reproduction

`python -m scripts.forecast_role_menu_bounds --study ../fresh-study`
captures source and exact commands before two bounded Python children.
Both children from `55c9bcab66d779033b3e32de963a804ff97daa13` pass with
20 captured source files and identical raw report SHA256
`883e268d849c8c7388e0c6ede3f0e7bfbad9a440260887d9ee89ccd31920a50e`.
The [first worksheet](../benchmarks/results/role-menu-bounds-v1/manifest.json)
preserves the original structural witnesses and a framing undercount.
The correction adds 32 bytes for each additional epoch's source receipt,
moving the four-epoch upper bound from 404,240 to 404,304.

The [corrected packet](../benchmarks/results/role-menu-bounds-v2/manifest.json)
has a 1,457-byte manifest with SHA256
`e650d6cef27ddb55c6311c548ce79108e83c54d0c6fc944206607e22816cb328`.
It stores 21 exact pooled objects and 364,243 expanded bytes.
`python -m scripts.replay_role_menu_bounds` authenticates both original
children and complete introduced sources before current mathematical
recomputation. Both modes pass at `54fdfe0` with identical report SHA256
`6f027dc99827df0a89117189443f808575cf5fe8fb4ca8820a0262c831afecad`.
The [replay receipts](../benchmarks/results/role-menu-bounds-replay-v1/replay-scope.json)
also retain the initial Windows LF/CRLF comparison failures. Only the
newly regenerated report may differ by a uniform transport newline form.
