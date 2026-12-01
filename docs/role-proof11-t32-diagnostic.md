# Native proof11 T32 walk profiling: measured stage bottleneck

This source-frozen diagnostic study follows the earlier [actual proof11 T32 training and quality evidence](role-proof11-budget32-native-quality.md) and the prior cold append speed experiment. It addresses the role walk's actual computational phases rather than inferring elapsed-time shares from accounting units or total read counts.

## Exact bounded measurement contract

Two opt-in builds use the same native training entry, exact Q52 policy and four-street sampled trace. The timed-only target has no active observer or observer hooks. The diagnostic target has separately enabled role-mark and cold-kernel observers; disabled timing uses the same diagnostic build with both observers inactive. The ordinary solver target has neither macro. No numerical model, wire format, training quota, or global cap changed. The explicit additional diagnostic allowance is 1,000,000 work units, 1,024 entries, 65,536 payload bits and bounded 8,192-byte diagnostic stderr (timed-only allowance: 1,024/32/2,048). It fits the existing composed resource limits. The 32-role-mark observer records exactly 320 ordered timestamps; per-phase cold clocks are mutually exclusive with these marks. Final export is timed separately.

The study froze one warm-up block and twelve balanced measured blocks per fixed seed, each with direct, disabled, walk and cold modes. All four modes occupy every measured order position three times per seed. The 144 measured plus 12 warm-up invocations (156 actual native exits) all reproduce **every exact original raw transcript, rows.bin and wire.bin** from independent proof11 evidence. This repeats three unique 32-world trajectories for timing; it is not 4,992 new learning updates. Six synthetic malformed timing inputs refuse. The two first build invocations stopped before compiler execution because the compiler was not on the shell path, then the already installed Visual Studio C++20 environment was initialized and both strict builds succeeded. All receipts are retained.

## Actual native timings

Non-instrumented timed-only build, per-seed median of 12 measured calls (milliseconds):

| Seed | Inclusive native walk | Final export |
|---|---:|---:|
| zero | 45.577 | 12.680 |
| ascending | 52.566 | 12.458 |
| FF | 40.927 | 11.366 |

These are same-machine Windows/MSVC study measurements for exactly the fixed 11-card T32 contract, not a throughput forecast for realistic games. The walk includes joint-ticket generation, both role traversals, staging, commit, and private transcript serialization. Export is the final independent checkpoint work, not part of the walk.

Predeclared paired observer controls:

| Ratio | Pooled median | Pooled maximum | Each-seed maximum | Result |
|---|---:|---:|---:|---|
| Disabled / direct | 1.0083 | 1.05 | 1.10 | Pass |
| Role marks / disabled | 0.9731 | 1.05 | 1.10 | Pass |
| Role marks / direct | 0.9387 | 1.10 | 1.15 | Pass |
| Fine cold / disabled | 1.1453 | 1.05 | 1.10 | **Miss** |
| Fine cold / direct | 1.0333 | 1.10 | 1.15 | Pass |

A ratio below one here is not a solver optimization; the numerical paths are identical and timing noise remains. The role-mark observer qualifies under all its declared controls. The fine cold observer does **not** qualify (the cold/disabled median also misses the each-seed 1.10 bound on all three seeds); its raw phase totals remain evidence but are not accepted as production timing attribution.

### Qualified coarse role-walk decomposition

Shares of the summed measured role-mark intervals, by seed:

| Seed | Traversal | Stage | Raw serialization | Commit | Remaining bounded phase intervals |
|---|---:|---:|---:|---:|---:|
| zero | 24.9% | 35.7% | 17.8% | 17.4% | about 4.2% |
| ascending | 27.3% | 37.0% | 16.5% | 15.1% | about 4.1% |
| FF | 25.9% | 33.2% | 16.7% | 18.9% | about 5.3% |

These are measured disjoint intervals with exact epoch-order/census and sum-to-inclusive-time checks. Stage is the largest qualified observed phase on all three seeds; traversal, serialization and commit also remain substantial. The prior raw receipt showed only 186/183/154 committed-row reads during training versus 829/824/620 final export reads and 32 append seeks per seed. Do not pursue generic read-seek optimizations based on the total cold ledger. The unqualified fine cold observations (read, validation, write, flush, exact policy, decode and encode) cannot identify an accepted subphase speed target yet.

Both saved-only timing replays passed with identical 9,673-byte reports (SHA-256 8b25afc996f49704a32055a48f345e0b70695124399478757668a97d757734c2), empty stderr, 156 authenticated original native exits and zero native calls during replay. The earlier five-world phase parser's four regression tests also passed.

## Next justified foundation experiment

Target the actual Stage path: inspect repeated cold-row byte conversion, immutable descriptor/record validation, exact quantization and staged-cache ownership, then test a narrowly scoped alternative against the unchanged direct T32 baseline. Preserve full raw and physical parity, explicit preflight bounds, independent integer validation, and predeclare a paired speed gate before comparing. Do not remove checks to manufacture speed. The fine cold attribution miss justifies a less intrusive subphase measurement or a controlled exact implementation comparison, not a claim about a particular cold subphase's production time. Keep the separate larger-private-support and legally factored quality-certificate work in view; exact training and quality on this fixed experimental game are not the final objective.

Evidence: [frozen diagnostic study](../benchmarks/results/role-proof11-T32-diagnostic-study-v1/manifest.json). Saved-only replay `python -B -m scripts.replay_role_proof11_t32_diagnostic` and its `-O` variant. Fresh builds `scripts.build_role_proof11_budget32_profile --variant timed/profile`; paired study `scripts.run_role_proof11_budget32_profile`.
