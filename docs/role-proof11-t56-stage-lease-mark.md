# Expanded T56 cold Stage comparison

The [original T32 walk profile](role-proof11-t32-diagnostic.md) measured Stage as 33–37% of the sampled native walk. The [T32 paired study](role-proof11-stage-lease-mark.md) then passed its speed gate by eliminating an ordered Stage-ID map insertion on the cold Store path. This experiment checks the same isolated change on the larger [expanded eleven-card T56 fixture](role-proof11-t56-native-quality.md). Both C++20 build variants preserve every native calculation, Store charge, quota, physical row record and policy.

Both strict MSVC builds ran 78 measured or warm-up calls and 30 direct Store, quota and request controls. Every complete timed call exactly matches the previously reconstructed transcript, private append file and spool. The controls cover duplicate stages, an incomplete lease, a fresh generation, four reduced cumulative quotas and seven request or scratch refusals per variant.

The fixed sequence uses one warm-up pair and twelve measured pairs per seed. The measured pairs balance the order of baseline and marked calls. Timing covers the inclusive native walk, with final policy export measured separately. The original gate requires a pooled median paired ratio at most 0.95, at least two seed medians at most 0.95 and no seed median above 1.05.

| Seed | Baseline walk median (ms) | Marked walk median (ms) | Median paired ratio | Faster pairs | Removed map insertions per run |
|---|---:|---:|---:|---:|---:|
| Zero | 40.323 | 40.291 | 1.0014 | 6/12 | 950 |
| Ascending | 43.131 | 39.088 | 1.0110 | 6/12 | 1,526 |
| FF | 25.632 | 28.056 | 1.0104 | 6/12 | 1,175 |

The pooled paired ratio was **1.01045** and the marked path was faster in 18 of 36 pairs. The larger-fixture speed gate missed. Keep the marker opt-in. The earlier T32 speed finding remains specific to that fixture. A qualified T56 phase decomposition is needed to identify whether Stage, traversal, serialization or commit now offers the greatest measured opportunity.

[Original packet](../benchmarks/results/role-proof11-t56-stage-lease-mark-v1/manifest.json). Run the saved-only check with `python -B -m scripts.replay_role_proof11_t56_stage_mark` and repeat with `-O`. For a fresh benchmark, build the `baseline` and `marked` variants with `scripts.build_role_proof11_t56_stage_study` and pass both executable paths and a new sibling output directory to `scripts.run_role_proof11_t56_stage_study`.

Both [saved replays](../benchmarks/results/role-proof11-t56-stage-lease-mark-replay-v1/normal.stdout) passed with byte-identical reports. Each authenticates 108 original native exits and reconstructs the missed gate from the raw clocks without running native code.
