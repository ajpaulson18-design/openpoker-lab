# Sampled-role finite-game policy quality

This independent reference study uses the same nine-card game and two weighted holdings per seat as the [32-sweep CFR+ quality study](native-dyadic-quality32.md). Its fixed game has 60 physical worlds and 24,420 legal visible-information rows. It preserves the same betting template, whole-hand payoffs, ordered public reveals and exact Q52 action grid.

The seeded role algorithm uses the literal reference for both target traversals. Each epoch samples one physical joint world, expands every action of the target, and samples the opposite player's actions using its frozen policy. Regrets remain signed, and average increments follow the separately validated role cancellation. Both current and average policies use the exact largest-remainder Q52 allocator. The chance ticket stream has a separate domain for this finite game, with exact compatible-pair masses 3, 8 and 18 and 20 ordered board outcomes per pair.

Three predetermined 32-byte seeds (all zero, ascending bytes 0 through 31, and all 255) run to checkpoints 0, 5 and 32. The predeclared averaged-policy exploitability target is 0.1 BB, the same threshold used by the earlier full-sweep study. A seeded transition samples a single world and opponent paths, while a full CFR+ sweep evaluates the entire finite game. The two iteration counts measure different amounts and kinds of work.

## Exact quality evaluator

The independent evaluator computes the profile value and both best responses using integer numerators with denominator `2 * 580 * Q^15`. For a best response it partitions the physical worlds by visible public reveals and the responding player's original holding. It sums the unnormalized remaining world contributions for each action before maximizing at the information set. Opponent probabilities multiply the integer world weights. The responding player's own saved strategy does not constrain legal best-response branches.

The evaluator records a maximum of 198,900 world-occurrence visits per policy and checks all integer intermediates against an 832-bit bound. Exact results for the uniform starting strategy and the first seed's five-epoch average agree with the existing independent Fraction evaluator, including both best responses and the profile value.

The revised reference pre-admits the complete per-seed experiment at 264,209,824 modeled work units, 12,615,762,976 created-bit units, and 7,384,000 logical entries. It preserves the existing 500 million work, 16 billion created-bit and 8 million entry ceilings. It explicitly reserves seed blocks, compact saved-policy transport, and the quality evaluations for both policies at all three checkpoints. The initial reference version omitted those explicit separate seed and output charges and is retained. All mathematical results and sparse policy rows match the revised version.

## All predetermined results

Exploitability is half the sum of the two legal best-response gains, expressed in big blinds.

| Seed | Current T5 | Average T5 | Current T32 | Average T32 |
| --- | ---: | ---: | ---: | ---: |
| Zero | 2.58965 | 3.08297 | 2.22359 | 2.52131 |
| Ascending | 3.40390 | 3.17889 | 2.63709 | 2.82634 |
| All 255 | 2.34806 | 2.87193 | 2.32025 | 2.45029 |

All three averaged-policy results miss the 0.1-BB target at T32. The shared uniform starting strategy has 3.055348768758 BB exploitability. The earlier full CFR+ 32-sweep study reached 0.3969423992 BB and also missed its 0.1-BB target. Equal-quality computational efficiency remains unmeasured.

The retained storage census at T32 also identifies a longer-run constraint.

| Seed | Rows retained | Semantic action slots | Regret cells | Average cells |
| --- | ---: | ---: | ---: | ---: |
| Zero | 757 | 1,945 | 838 | 1,335 |
| Ascending | 1,184 | 3,049 | 1,272 | 2,048 |
| All 255 | 758 | 1,923 | 813 | 1,293 |

The ascending seed exceeds the historical 1,060-row Store ceiling even though both typed numerical families fit within the old 2,564-cell per-family envelope. The [five-world native path](role-five-worlds.md) established exact typed storage and bounded staging on the full52 fixture. These reduced-game reference trajectories establish neither native training at T32 nor admission beyond that path. A longer-lived native Store needs a separately verified row directory and residency design, increased training horizon with measured cost, and independent saved-policy quality acceptance.

## Reproduction and retained evidence

From the repository root, use fresh sibling paths for each seed index 0, 1 and 2:

```sh
python -B -m scripts.run_role_proof9_quality ../proof9-seed0 --seed-index 0
python -B -m scripts.check_role_proof9_quality_arithmetic
python -B -m scripts.replay_role_proof9_quality
```

The initial study is bound to source `9f5a6a4a6c8032f23beb1ede933287753783e22c`, and the stricter accounting study to `06778cdd5832d7ce2dc863f3a128f4871e489780`. Each revision executed all three seeds in both Python modes with identical per-seed reports and policy bytes across the two modes. The [immutable packet](../benchmarks/results/role-proof9-quality-v1/manifest.json) retains the 12 successful original study exits, both exact arithmetic cross-check exits, all policy images and target misses, original source identities, and both accounting versions. Its 1,565-byte manifest has SHA-256 `8ec323943ce471d218fe1979b43ee37d04d76a47093b634569f4d59d4a1ccd49`, with 83 pooled objects and 6,482,872 expanded bytes.

Both saved-only replay modes pass. They authenticate the committed source and original receipts, reconstruct every saved policy from its full key and exact numerics, and rerun the independent legal best responses. [Replay receipts](../benchmarks/results/role-proof9-quality-replay-v1/replay-scope.json)

## Native five-epoch quality connection

The separate native target `role-proof9-five-worlds` uses the existing native four-street walk, role cancellation, compact typed Store, prepared chance owner, history identities and checkpoint serializer. A fixed named nine-card ticket domain samples a compatible private ticket in [0,29) and an ordered board rank in [0,20). It does not relax or reuse the existing two full-deck ticket profiles. This target admits exactly five epochs from the zero start with the three predetermined study seeds.

| Seed | Exported numerical coordinates | Final native rows | Semantic slots | Committed regret / average / policy cells | Current exploitability (BB) | Average exploitability (BB) |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| Zero | 745 | 41 | 106 | 48 / 70 / 48 | 2.589645 | 3.082965 |
| Ascending | 3,196 | 192 | 504 | 201 / 341 / 201 | 3.403895 | 3.178885 |
| All 255 | 1,141 | 64 | 163 | 71 / 118 / 71 | 2.348061 | 2.871929 |

The independent verifier reconstructs the complete five sampled physical worlds, raw role trajectories, final exact integers and Q52 policy rows. It computes legal best responses against the native final current and average policies, rather than treating a training success as a quality pass. All results match the retained independent T5 policies and rational quality values exactly. The average-policy gate remains false for every seed. Exact maximum world-occurrence visits remain 198,900 per policy.

The native admission forecast is 113,639,606 modeled work units, 986,305 entries, 54,358,444 modeled payload bits, and 505,064 maximum wire bytes under the existing limits. The realized largest requested typed cell peaks on these three seeds are 210 regret, 356 average, and 210 policy cells. These are typed cell counts, not total allocator bytes or process RSS. No claim about performance improvement, T32 native admission, or unrestricted NLHE quality follows from this connection.

Reproduce from the repository root with a fresh sibling evidence path and the native build toolchain (append `.exe` on Windows):

```sh
python -B -m scripts.build_role_proof9_five_worlds --output-dir ../native-proof9-build
python -B -m scripts.run_role_proof9_five_worlds_matrix ../native-proof9-build/native-role-proof9-five-worlds ../native-proof9-run
python -B -m scripts.replay_role_proof9_five_worlds
```

The [immutable native packet](../benchmarks/results/role-proof9-five-worlds-v1/manifest.json) binds the original source to `c77a4959d7fb0e6b00afe19ec5ff16a4b2fdc8e2`. It retains both run modes, all five private refusal controls per mode, four successful build receipts, and both rebuilt full52 regression matrices. Its 1,520-byte manifest has SHA-256 `24482ea8aeb62920d3308b047ad5acaed7b4b2030bc596d4f8b02695106d7789`, with 173 pooled objects and 5,307,803 expanded bytes. The saved-only verifier validates all 65 observed native exits, 5,082 coordinates per mode, and exact equality of 87 full52 five-world and 135 seeded/supplied historical binary members. Both replay modes emit identical output, SHA-256 `69088caa9e3fbc27e28c68f3a563067609532ee047c4fbab7d9a2acd96f9b60a`. [Replay receipts](../benchmarks/results/role-proof9-five-worlds-replay-v1/replay-scope.json).

The longer-lived row ownership barrier remains. In particular, the T32 ascending reference already retains more rows than the old 1,060-row ceiling. Catalog identity, cumulative observation counts, numerical residency, and output/export work must be separately bounded before any larger lifetime is admitted. The next optimization should be tested against these observed trajectories and worst-case geometry instead of simply increasing their existing limits.

## Independent 32-epoch residency and admission census

The next study replays all 96 seeded transitions (32 per seed) using the independent reference, checks every original step receipt and reproduces every complete saved policy at epochs 0, 5 and 32 byte-for-byte. No training limit is changed and no native 32-epoch request is admitted.

| Seed | Cumulative observed row visits | Unique observed rows | Final retained rows | Maximum cold retained rows in an epoch | Actual nonzero-regret row updates |
| --- | ---: | ---: | ---: | ---: | ---: |
| Zero | 1,016 | 759 | 757 | 740 | 407 |
| Ascending | 1,537 | 1,188 | 1,184 | 1,168 | 605 |
| All 255 | 1,055 | 761 | 758 | 717 | 419 |

A zero-delta copy shortcut is not supported by these observations. The seeds encounter only 2, 4 and 3 zero-delta rows respectively, and none is a previously retained row. The more consequential issue is maintaining a mostly cold persistent directory without copying entire images between transitions. A page-backed cold-row owner with full-key identity and a bounded hot/staging layer deserves evaluation; the older dense numerical paging implementation cannot simply be substituted for a sparse history-keyed owner.

The exact literal occurrence tree gives a tighter bound on regret-producing rows. For a terminal it returns zero; for an ordered reveal it propagates the child's bound; at a target decision it adds one and sums all children; at an opponent decision it takes the maximum child. Both the shared-source recurrence and explicit 1,105-occurrence maximizing witness give 29 and 47 rows for the respective targets, hence at most 76 quantizations per sampled world. The existing 198 regret-action-slot bound remains unchanged.

The native Store currently reserves 12,000 work units for each of up to 203 observed rows per world, and reserves a possible full export after every epoch. Extrapolating those formulas to 32 epochs (an **unadmitted** counterfactual) gives 77,952,000 quantizer work units, already above the entire 75-million Store work ceiling, plus 46,307,584 export units. The structural 76-row bound gives 29,184,000 quantizer units. Explicitly restricting exports to epochs 5 and 32 gives 3,245,008 export units, using the unchanged worst per-row accounting. These are reductions in unadmitted forecast reservations, not measured runtime savings. They require an enforced new native admission/export contract before use; they do not resolve other owners' worst-case costs or authorize T32.

The [immutable residency report](../benchmarks/results/role-proof9-row-residency-v1/manifest.json) preserves the raw paired run outputs, actual exit and error streams, and a post-run authenticated capture of all 87 committed sources. The normal and optimized outputs are byte-identical, SHA-256 `4163d9742c09baf2600bf4012d302a129166bb9b40f4b5c0d80a57ea26ace374`. The 1,549-byte manifest SHA-256 is `66e5b994a12b742777f22b155d331769764aaf8917517562f3bd19c7e107da47`. The post-run packaging initially refused the newly created census script's mixed final line ending; the actual two runs passed and the exact raw source was subsequently retained with verified normalization to its Git blob. No mathematical result was changed.

```sh
python -B -m scripts.forecast_role_proof9_row_residency
python -B -m scripts.replay_role_proof9_row_residency
```

Both saved-only census replay modes pass with byte-identical results, SHA-256 6e5f1345842f94d847a8857f7f3fcf8bcc069ec778d6942cf02c05d9b112ecf5. The first two replay attempts refused a locally modified reader after newline normalization; the Git index refresh showed no staged content change. All four actual replay receipts are [retained](../benchmarks/results/role-proof9-row-residency-replay-v1/replay-scope.json).

## Native scheduled admission

The new opt-in `role-proof9-scheduled-five-worlds` target enforces the independently proven 76 regret-producing rows per epoch before any surplus candidate-row allocation or quantizer call. It permits one committed-image export only after the fifth epoch. The old five-world protocols retain their original reservation and behavior. The scheduled target has a distinct request/output/footer version; it does not admit T32 or alter the resource ceilings.

| Component | Prior five-world reservation | Enforced scheduled reservation |
| --- | ---: | ---: |
| Quantizer rows | 1,015 | 380 |
| Component work | 26,787,400 | 18,289,928 |
| Complete modeled work | 113,639,606 | 105,142,134 |
| Maximum output (bytes) | 505,064 | 505,064 |

The 8,497,472-unit reduction is a 7.48% reduction in the complete modeled reservation and 31.72% in the combined Store/role component. It does not represent a runtime speedup. Actual Store work, parent work, all sampled raw rows, policies, and both best responses remain identical for all three seeds. The new synthetic control uses a reduced one-row quantizer limit to reject a second valid regret row before copying/allocating or quantizing it. A separate control rejects an early export after one commit with no export callback or export receipt. Both controls fail the owner closed. Five invalid requests still emit no public output.

```sh
python -B -m scripts.build_role_proof9_scheduled --output-dir ../proof9-scheduled-build
python -B -m scripts.run_role_proof9_scheduled_matrix ../proof9-scheduled-build/native-role-proof9-scheduled-five-worlds ../proof9-scheduled-run
python -B -m scripts.replay_role_proof9_scheduled
```

The [scheduled native packet](../benchmarks/results/role-proof9-scheduled-five-worlds-v1/manifest.json) preserves source `be325737bee2e9cd5b45c3022314bd3e04b97bd3`, three successful native builds, both exact run modes and the rebuilt unscheduled proof9 and full52 regressions. Its 1,542-byte manifest SHA-256 is `3f7cd4403dd60434cfa9ff2dd6d41a95a16bb603478d885ee36d2cd0573fb6d8`, with 165 shared objects and 4,816,358 expanded bytes. Both saved-only replay modes independently verify 43 observed native exits, all 5,082 numerical coordinates per proof mode, and 35 unscheduled proof9 plus 87 full52 historical binary members. Replay results are byte-identical, SHA-256 `223ee5b7f0bb5cbbba637112c28ba98aac7d2efab027d7554e2b4aead66ed975`. [Replay receipts](../benchmarks/results/role-proof9-scheduled-five-worlds-replay-v1/replay-scope.json). All quality gates remain false.

The remaining owner barriers must be treated separately. For example, the old Catalog formula at 32 epochs would reserve 157,415,200 work units, above its unchanged 42-million role ceiling. The full-history lease already holds owner-qualified identities and records validated action widths. A candidate with one validated resolve-and-view operation and no redundant stage view, an explicitly enforced four-action Catalog limit, and one final view per retained row would forecast 25,520,416 Catalog units at the same **unadmitted** T32 geometry. This is a design hypothesis, not accepted admission or timing evidence. Each operation reduction must be independently tested, including foreign/stale identity and changed-menu controls, and measured on the original walk before claiming runtime improvement.

## Leased Catalog identity and observed native walk cost

The separately versioned `role-proof9-leased-catalog-five-worlds` target uses one Catalog resolution which returns both the owner-qualified row ID and the validated immutable view. The Store's current-epoch observed directory already proves the exact ID, action width and read count. The new mode does not repeat the Catalog view during staging. Full history identity, actors and original holdings are unchanged. A four-action Catalog limit is checked before processing a wider menu; the work bound explicitly adds 64 units per operation for constructing the combined view. The generic and scheduled defaults remain unchanged.

The private controls verify repeated resolution, distinct holdings and the returned view's exact identity and menu. They also fail closed on a changed menu, five-action input, a row ID from another Catalog owner, and duplicate staging after one valid stage. Five invalid request controls still emit no public output.

| Case | Previous Catalog operations | Leased Catalog operations | Previous Catalog modeled work | Leased Catalog modeled work |
| --- | ---: | ---: | ---: | ---: |
| Zero | 200 | 94 | 1,204,248 | 193,480 |
| Ascending | 834 | 406 | 4,982,888 | 795,016 |
| All 255 | 316 | 148 | 1,895,608 | 297,592 |

The complete five-world admission is now 84,858,374 modeled work units, with 3,926,088 reserved for Catalog work instead of 24,209,848. Entries, payload, output and all ceilings remain unchanged. No mathematical result differs. Every sampled row, exact policy, numerical owner receipt apart from the intended Catalog charges, and independent best response matches the scheduled baseline.

### Predeclared timing outcome (miss)

The matched scheduled and leased targets were compiled from the same source with identical MSVC optimization flags. The measured native steady-clock interval is `write_seeded_worlds`, including the seeded training walk, staging and in-memory raw serialization, but excluding owner setup, process launch and final export. Export is separately measured. There are 12 measured pairs and one warm-up pair per seed, with alternating order. Each of the 78 children reproduced its already independently verified full raw wire. The prespecified rule required a pooled median paired ratio at most 0.95, at least two of three seed ratios at most 0.95, and no seed median above 1.05.

| Seed | Median paired leased / scheduled walk interval |
| --- | ---: |
| Zero | 1.004882 |
| Ascending | 0.993500 |
| All 255 | 0.998008 |
| Pooled | 0.995581 |

**The runtime gate fails.** The actual operation-count and bounded-admission improvements justify retaining this opt-in scalability candidate; they do not establish a training-time speedup. No timing sample was removed or replaced. All three average-policy quality gates also remain false. Host timing from the small finite game is not a realistic NLHE throughput estimate.

```sh
python -B -m scripts.build_role_proof9_leased_catalog --output-dir ../proof9-leased-build
python -B -m scripts.run_role_proof9_leased_catalog_matrix ../proof9-leased-build/native-role-proof9-leased-catalog-five-worlds ../proof9-leased-run
python -B -m scripts.replay_role_proof9_leased_catalog
```

The [immutable leased Catalog packet](../benchmarks/results/role-proof9-leased-catalog-five-worlds-v1/manifest.json) binds the builds and original runs to `b4b09ce10462beb13b90c126031877899ac510ae`. Its 1,546-byte manifest SHA-256 is `3d3f823c1c5d921f0f29f384e2e3eebd5821520f91c6c4bba8acdc3b27f0b065`, retaining 171 shared objects and 5,313,668 expanded bytes. Both saved-only modes reproduce 122 actual native exits, 5,082 coordinates per verifier mode, 38 historical scheduled and 87 full52 binary records, and the complete 78-call timing result including the failed gate. Their output SHA-256 is `e1ea2da44acfbf5abf6bb44a9cc0ab818eeca8db748d04538eef26f4e84f33ad`. [Replay receipts](../benchmarks/results/role-proof9-leased-catalog-five-worlds-replay-v1/replay-scope.json).

The [separate shared-owner compatibility packet](../benchmarks/results/role-proof9-leased-catalog-regression-v1/manifest.json) preserves the generic Catalog suite (4/4 tests in each mode) and the lazy Catalog suite (1/1 in each mode), both independently run with no skips on the same owner implementation, as well as the exact paired raw binary records. Manifest SHA-256 `7680a0f06f5ad2d5bc3d2ddddbc74d77b33512cd5e6a1856df2509ab3b49089e`.

### Remaining scale barriers

At the unadmitted 32-epoch geometry, the new operation contract including the explicit view surcharge extrapolates to 26,351,904 Catalog work units under the existing 42-million role Catalog ceiling. This is a counterfactual, not an admission certificate. The analogous scheduled Store/role component still extrapolates to 120,597,712 units above the unchanged 75-million ceiling, before separately accounting for borrowed owners or reconsidering the row/storage and output-buffer contracts. The earlier eleven-card exhaustive forecast remains a refusal. The next justified work is to measure the inclusive native walk, staging and exact arithmetic components independently on the current sampled-role path, then tackle the highest demonstrated costs and separately bounded cold-row residency/streamed evidence. No longer lifetime should be admitted merely by raising a cap.

## Current sampled-role native phase observation (unqualified)

The separate `role-proof9-phase-five-worlds` target compiles the same leased Catalog and Store path with a fixed-size recorder. Ordinary builds preprocess the marker hooks away. The enabled recorder has 50 internal clock reads and at most 2 KiB of owner storage, checked under a separate 8,192-work-unit, 256-entry, 16,384-payload-bit and 4,096-byte diagnostic output reservation. The original solver wire and resource ledgers are byte-identical.

The phase partition uses ten monotonically ordered boundaries per epoch: world entry, callback entry, walk entry, traversal end, seal end, stage end, raw serialization end, commit entry, commit end and world return. It measures non-overlapping wall-clock intervals and an explicit outer residual. Traversal includes both literal role passes and their validations; Stage includes unpacking and consolidation; finalization includes callback destruction and Prepared chance/lease completion; the commit interval brackets native Store publication. The final policy export is timed separately. These intervals are not exclusive CPU owner attribution.

The predeclared cohort used 12 measured triplets and one warm-up triplet per seed, rotating among all six orders of the direct, disabled-diagnostic and enabled-diagnostic builds. All 117 timed calls reproduced the already independently verified entire solver wire. Both refusal controls produced no public output. The pooled overhead controls passed their cutoffs, but the zero-seed disabled/direct median was 1.141262, above its fixed 1.10 limit. Therefore the overall diagnostic overhead gate is **false**, and the following phase shares are observed only, not qualified speed or profiling claims.

| Interval | Pooled observed share |
| --- | ---: |
| Traversal | 31.29% |
| Stage | 48.27% |
| Raw serialization | 8.53% |
| Lease/chance finalization | 4.04% |
| Commit | 4.18% |
| Construction, chance/lease setup, seal, return and residual | 3.70% |

Stage was the largest observed interval on all three seeds (44.78%, 50.76%, 45.39%). The observation is a hypothesis generator only. The source independently exposes duplicate regret centering at the role facade and numerical Store, plus redundant fixed-denominator average arithmetic and copying. A separate direct-stage candidate must preserve the role authorization, exact raw and cumulative bounds, numerical results and historical contracts, then pass a predeclared uninstrumented runtime comparison before a speedup claim.

The [immutable phase packet](../benchmarks/results/role-proof9-phase-study-v1/manifest.json) authenticates source `5acda979aac94b321ddf77734767ce9d0264c1a6`, both native builds, every raw output, all nanosecond markers and original receipts. Its 1,509-byte manifest SHA-256 is `949da4d2c8d4e3bd3af3fca9754bead75c8ad68f1f4c8a6a4dc2cb19d6906a22`; 160 shared objects and 3,524,650 expanded bytes. Both final saved-only replay modes verify all 119 original native exits, the complete phase partition and overhead miss with identical output SHA-256 `9eb841e61928dc1609703e77afbaa9e03af0abefdaa53b0a1b880256ab4bae2f`. The first two pairs of replay attempts refused an over-strict absolute include-directory comparison and then a mistaken flag count. The corrected reader confirms both exact build-specific include paths and all nine other compiler flags, compiler and dependency identities. All actual failed and successful replays plus 4/4 parser tests per mode are [retained](../benchmarks/results/role-proof9-phase-study-replay-v1/replay-scope.json).

```sh
python -B -m scripts.build_role_proof9_leased_catalog --output-dir ../phase-direct-build
python -B -m scripts.build_role_proof9_phase --output-dir ../phase-diagnostic-build
python -B -m scripts.run_role_proof9_phase_study ../phase-direct-build/native-role-proof9-leased-catalog-five-worlds ../phase-diagnostic-build/native-role-proof9-phase-five-worlds ../phase-study
python -B -m scripts.replay_role_proof9_phase
python -B -m unittest tests.test_role_proof9_phase_reference -v
```

Timing is host-specific; the missed gate is not retried or replaced. Native T32 admission and all quality claims remain unchanged.

## Exact direct Stage contract and verified bounded runtime improvement

The separate `role-proof9-direct-stage-five-worlds` mode distinguishes role authorization from numeric ownership without changing sampled mathematics. The facade still verifies the current owner-qualified token, generation, action width, actual target/opponent visits and exact authorized frozen average units. The numerical Store alone checks raw integer extent, the exact signed payoff bound, regret centering against its own frozen Q52 partition, and the unchanged cumulative numeric, quantizer, typed-cell and transaction checks.

In the direct mode the equal Q52 average denominators have already been required, so their exact conversion factor is one. The Store permits only zero average mass or the entire leased Q52 partition and checks each increment directly. It no longer performs the redundant division, cross-products, multiplication by one, repeated input-width check or the facade's additional wide regret dot product and regret-family copy. Zero products in the Store's sole exact center are skipped. All previous modes retain their arithmetic behavior. The conservative existing work charges deliberately remain unchanged.

Nine native synthetic controls separately verify invalid average mass, altered partition shape, noncentered regret, wrong denominator, raw regret beyond the exact payoff bound, and the facade's preserved center, average-token, payoff and unvisited-role refusals. Each rejects before allocation, quantization or publication. The three complete native sampled trajectories and independent best responses match the leased path byte-for-byte after changing only the explicit protocol magic. All original T5 quality gates remain false.

### Predeclared paired timing (pass)

The new and matched leased baseline were built with the same compiler and dependency identities and the same optimization flags from identical native source. The study compares the uninstrumented inclusive `write_seeded_worlds` interval, excluding setup, process launch and final export. It uses 12 measured pairs and one warm-up pair per seed with alternating order. The same predeclared gate as the earlier Catalog timing study applies (pooled median at most 0.95, at least two seed medians at most 0.95 and none greater than 1.05). Every one of the 78 timing children reproduced its independently accepted entire numerical wire.

| Seed | Median paired direct / leased training interval |
| --- | ---: |
| Zero | 0.879968 |
| Ascending | 0.775833 |
| All 255 | 0.848040 |
| Pooled | **0.843844** |

The speed gate passes, with all three seed medians below 0.95 and 29 of 36 measured pairs faster. The pooled median ratio corresponds to about 15.6% lower inclusive training-interval time on this exact bounded Windows fixture against the matched current leased baseline. It is not an unrestricted NLHE throughput claim, nor qualified exclusive attribution to Stage. The previous Catalog timing miss and phase-observer overhead miss remain preserved unchanged.

The complete modeled reservation remains 84,858,374 work units. No resource cap is increased; there is no native T32 admission, larger-game quality claim or default promotion. The next scalability step is to separate stable row identity/directory metadata from cold exact numerical rows and prove bounded resident ownership over the already independently verified 32-epoch trajectories. Longer lifetime, streaming evidence and precise direct arithmetic admission remain separate gates.

```sh
python -B -m scripts.build_role_proof9_direct_stage --output-dir ../proof9-direct-build
python -B -m scripts.run_role_proof9_direct_stage_matrix ../proof9-direct-build/native-role-proof9-direct-stage-five-worlds ../proof9-direct-run
python -B -m scripts.replay_role_proof9_direct_stage
```

The [immutable direct Stage packet](../benchmarks/results/role-proof9-direct-stage-five-worlds-v1/manifest.json) retains 178 shared objects and 5,833,013 expanded bytes. Its 1,598-byte manifest SHA-256 is `a88e9c5845759c9f5670a88b22988252a7697254bb4bc37f413452a7228773ce`. The three native binaries were built successfully at `c9f25ebb2e2e791a7ab69e692bead90225079daa`. The first two matrix controllers refused before any native calls because of a committed-source dictionary error. Only that controller line changed at `3d74d153d39d946647926fade6720e177a788436`; the exact native closure, original failed controller receipts and earlier successful regressions are retained. The corrected paired matrices and timing study used the same authenticated binaries. Both saved-only modes verify all 131 original native exits, two pre-native errors, 5,082 coordinates in each verifier mode, two 38-member exact leased regressions and the 87-member full52 regression, plus the complete 78-call timing result. Their output SHA-256 is `ff58ab694e5cd3d9fc567ff237492c197e714998b357f1247e448da57cba9998`. [Replay receipts](../benchmarks/results/role-proof9-direct-stage-five-worlds-replay-v1/replay-scope.json).

## Native cold row storage over the independent 32-epoch trajectories

The new `virtual_role_cold_rows::Owner` separates persistent identity/directory metadata from exact numerical storage. It is a native **storage-only component**, exercised on the same independent role trajectories and full-history descriptors already used by the solver. It is not a second trainer. The row key is the full actor, original holding and public history ordinal, with immutable source menu reference and width. Each retained record has five 64-bit descriptor fields and four 64-byte numerical slots (signed 48-byte regret, unsigned 8-byte average and unsigned 8-byte Q52 policy). Unused menu padding must be zero. The fixed record width is 296 bytes.

Each allocated identity owns two record offsets in a private file. During an epoch, reads consult the committed selector; staging writes a validated exact row to the other bank or stages a tombstone. Publication follows complete pending-selector validation and a successful flush and exact file extent check. Only then are the selectors changed, without further I/O or allocations. An epoch cannot observe its own pending values. An unpublished or tombstoned identity is absent, and its stable slot can be reinserted. Export traverses the sorted full-key directory and streams individual records at the explicit T5 and T32 checkpoints. The in-memory directory contains metadata, not all numerical families.

The signed regret bound is checked on the raw six-limb two's-complement magnitude, including the exact positive and negative boundaries at `16 * epoch * 2^365`. Average mass, Q52 partition, exact immutable descriptor, unused padding, stage counts, read/write counts and file offsets are checked. The separate independent oracle also rematches every saved policy to exact regret allocation and the historical literal state.

### Bounded storage geometry

| Component | Reserved maximum |
| --- | ---: |
| Epochs | 32 |
| Distinct allocated directory slots | 6,496 |
| Pending row identities per epoch | 203 |
| Modeled directory metadata bytes | 1,046,704 |
| Modeled explicit numerical and file buffers (including probe input/output) | 15,168 |
| Two-bank backing-file extent (bytes) | 3,845,632 |
| Lookup calls / record reads / writes | 12,992 / 20,503 / 6,496 |
| Complete storage-only modeled work | 162,441,984 |

The reservation includes two frozen lookups per supplied row in this independent test harness, every admitted output view, and three explicit 4,096-byte C file buffers. Directory metadata is bounded separately by a logical allowance per map node and pending identity. The numbers are not measured process RSS or physical disk allocation; the backing extent includes both banks and unwritten holes. Private output is streamed, with a bounded 2,229,040-byte file extent distinct from the existing solver's resident buffer/transport caps. The native owner does not persist its in-memory bank directory for crash recovery; no restart/durability guarantee is claimed.

### All exact observed trajectories

| Seed | 32-epoch allocated identities | Published rows | Largest pending rows | Backing-file extent bytes | Logical record read bytes | Logical record write bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Zero | 759 | 757 | 87 | 449,328 | 388,352 | 300,144 |
| Ascending | 1,188 | 1,184 | 85 | 703,296 | 613,904 | 453,768 |
| All 255 | 761 | 758 | 73 | 450,512 | 417,360 | 311,392 |

The native probe consumes all 96 independently reconstructed supplied epoch transitions. It tests committed reads before each Stage and after writing each pending update, then commits, and streams the complete exact native T5/T32 checkpoint images. The independent model checks every full committed image against the literal trajectory, reconstructs each bank write and receipt, and matches the entire final physical file byte-for-byte (including inactive records and unwritten bytes). Both native revisions and both verification modes reproduce these results exactly. The ascending seed exceeds the old 1,060-row resident-directory envelope without retaining a materialized numerical image in the native storage owner.

The strengthened native controls cover transactional replacement, deletion/reinsertion, duplicate stage, changed descriptor, directory exhaustion, invalid partition, signed positive/negative bound, unused padding and export schedule. A test-only hook compiled into the closed probe truncates its own synthetic scratch file after one accepted commit; the subsequent native committed-bank read genuinely returns short, poisons the owner and does not publish another commit. The damaged 296-byte file is retained. Request refusals cover foreign format, wrong lifetime, incomplete input with privately retained partial evidence, and an existing scratch directory whose sentinel must remain unchanged.

The [immutable native storage packet](../benchmarks/results/role-proof9-cold-rows-v1/manifest.json) retains both exact native source revisions (`e4395ab9e4a24def79438c04466b2f284061b44f` and `ce124338aefc2450441492c4d770d3c28528a59d`), full captured source, original process outcomes, exact independent supplied inputs, both expected and observed checkpoint/physical images and all controls. The 1,574-byte manifest SHA-256 is `36945e15660cb823166b8b553d650c08c2d3eb4778f77fdc5920a78e2db3c158`; 125 shared objects and 28,977,556 expanded bytes. Both saved-only modes authenticate all 32 original native exits and reconstruct the full storage proof with identical output SHA-256 `162197048c2fb8f4fbad8808397a42a3cab159661187b56bf90c1cd4253b5eeb`. [Replay receipts](../benchmarks/results/role-proof9-cold-rows-replay-v1/replay-scope.json).

```sh
python -B -m scripts.build_role_proof9_cold_rows --output-dir ../proof9-cold-build
python -B -m scripts.run_role_proof9_cold_rows_matrix ../proof9-cold-build/native-role-proof9-cold-rows ../proof9-cold-run
python -B -m scripts.replay_role_proof9_cold_rows
```

**No native T32 training request is admitted by this proof.** Next integration must connect the existing Store's verified Catalog row identity and leased frozen-row cache to the cold owner, so its existing exact arithmetic generates the updates rather than accepting supplied rows. Keep only bounded active-epoch numerical records, validate the composed resource forecast, and stream solver evidence without a full image buffer. The standalone probe's two-lookups-per-row reservation is not a composed training-cost estimate. Independent saved-policy quality validation remains mandatory.
