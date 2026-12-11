# Full52 I17 native sequential walk phase diagnostic

The [one-pass authenticated I17 reopen](role-full52-durable-sequential-native.md) passed its targeted cold-open and instrumented native total gates without changing numerical state. This separate observation targets the remaining native walk, with the exact same three T32 predecessors and 16 absolute transitions. It reuses the existing ten-marker role observer with a named 16-epoch scope, separate bounded reservation of 32,768 modeled work units, 256 entries, 16,384 payload bits and a bounded 4,096-byte sidecar. The ordinary I17 target retains its original wire and rejects the new optional flag.

Two strict Windows/MSVC builds share the committed native core and identical toolchain flags. The named observer build can run disabled or active. The first exploratory compile refused a shadowed profile identifier under /WX; the original diagnostics remain archived. The corrected build reproduced all three exact continuations with and without the observer, and all three actual argument/wire refusals.

## Frozen measured schedule

The source-frozen study uses one warmup and six blocks for each of the three seeds, with all six positional permutations of direct/disabled/active. All 63 successful processes (54 measured and nine warmup) reproduce the entire independently reconstructed I17 raw output, unchanged authenticated predecessor prefix, numerical state, backing bytes and candidate manifest. Three further actual refusals reject an unknown observer flag, an extra flag on the pristine build, and old wire magic under the active observer. All preserve their predecessor. Seven malformed synthetic diagnostic frames also refuse.

The active observer's 16 ordered sets of ten marks partition the inclusive outer walk interval into disjoint world preparation, walk setup, traversal, seal, Stage, raw serialization, pre-commit, commit, cleanup and residual intervals. Independent replay checks the exact mark census, canonical bounded integers, ordering, nonoverlap and complete duration reconciliation.

## Overhead qualification: **miss**

| Comparison | Pooled median | Pooled cap | Per-seed cap | Result |
|---|---:|---:|---:|---|
| Disabled / direct | 1.200062 | 1.05 | 1.10 | Miss |
| Active / disabled | 0.837710 | 1.05 | 1.10 | Pass |
| Active / direct | 1.038438 | 1.10 | 1.15 | Miss (FF per-seed 1.181159) |

The disabled/direct median ratios per seed are 1.054, 1.200 and 1.559. The measured direct walk medians are 21.162, 12.858 and 13.771 ms. Ratios are noisy; a lower active/disabled ratio is not a causal speedup. The predeclared qualification required all three gates and did not pass. Do not treat the observed internal phase durations as qualified baseline attribution.

## Provisional internal interval shares

| Seed | Traversal | Stage | Raw serialization | Commit |
|---|---:|---:|---:|---:|
| Zero | 23.17% | 30.77% | 18.97% | 21.26% |
| Ascending | 21.66% | 29.90% | 19.54% | 22.49% |
| FF | 19.44% | 26.14% | 26.01% | 22.82% |

Stage is the largest or approximately tied-largest observed interval in these active captures, consistent with the earlier [qualified expanded T56 profile](role-proof11-t56-walk-diagnostic.md) and [qualified Stage row study](role-proof11-t56-stage-diagnostic.md). Commit and raw serialization also require attention. This is provisional current-path context and a motivation for targeted, independently verified changes measured on pristine targets, not a precise production cost ranking. The exact numerical path and all existing resource limits are unchanged; no quality or speed improvement is claimed.

[Original source-frozen native evidence](../benchmarks/results/role-full52-durable-walk-profile-v1/manifest.json). Saved-only replay uses `python -B -m scripts.replay_role_full52_durable_walk_profile` and the optimized equivalent. CI reproduces the exact artifacts and timing observation on Windows and Linux; qualification is an observational result rather than a host-independent numerical assertion.

Both [saved-only replays](../benchmarks/results/role-full52-durable-walk-profile-replay-v1/manifest.json) passed with byte-identical complete reports, authenticating all 66 original native exits and reconstructing the missed qualification gates and every raw duration.
