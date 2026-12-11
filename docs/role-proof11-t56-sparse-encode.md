# Expanded T56 sparse regret encoding comparison

The [sampled Stage profile](role-proof11-t56-stage-diagnostic.md) identified backing and publication as the largest median interval for average-only updates on all three seeds. This experiment isolates one part of that interval. The cold record begins as zero bytes. When the validated numerical entry omits its regret family, the candidate leaves the six zero words for each action in place. Present regret families keep the original signed encoder. The numerical Store and cold owner still validate the row and record. Both variants use the same record size, append order and conservative work charges.

Both strict Windows/MSVC builds completed 78 measured or warm-up calls and 30 direct Store, partial-quota and request controls. Every complete call reproduces the independently verified transcript, backing file and spool byte for byte. The controls reproduce the signed-regret backing image, duplicate and incomplete-stage behavior, quota failures, and fresh-path guards.

The independent state replay counts omitted families after each Stage update. The rows are append operations, so a retained record can occur again in a later transition.

| Seed | Appended records | Omitted-regret records | Skipped zero regret fields | Baseline walk median (ms) | Candidate walk median (ms) | Paired median ratio | Faster pairs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Zero | 946 | 529 | 1,374 | 28.363 | 29.609 | 1.00969 | 5/12 |
| Ascending | 1,524 | 879 | 2,264 | 37.512 | 38.486 | 0.95293 | 7/12 |
| FF | 1,168 | 639 | 1,605 | 23.110 | 21.700 | 0.95799 | 8/12 |

The fixed gate requires a pooled median paired ratio at most 0.95, at least two seeds at or below 0.95, and every seed at or below 1.05. The pooled value was **0.97088**, with 20 of 36 pairs faster. The speed gate missed and the candidate remains opt-in. The skipped 5,243 regret fields represent 31,458 zero-word encoding iterations. The measured result covers the whole native walk on this host and finite fixture. Final export was timed separately.

The full traces show that 2,047 of 3,638 appends have an implicit zero regret family. That supports evaluating a sparse physical representation and its validation and append costs as a separate storage experiment. This study preserves the original fixed-width storage and admission contract.

[Original packet](../benchmarks/results/role-proof11-t56-sparse-encode-v1/manifest.json). Use `python -B -m scripts.replay_role_proof11_t56_sparse_encode` for saved verification and repeat with `-O`. For a fresh study, build the `baseline` and `sparse` variants with `scripts.build_role_proof11_t56_codec_study` and pass both executable paths and a fresh sibling output directory to `scripts.run_role_proof11_t56_codec_study`.

Both [saved replays](../benchmarks/results/role-proof11-t56-sparse-encode-replay-v1/normal.stdout) passed with byte-identical reports. Each authenticates 108 original native exits and independently reconstructs the operation census and speed gate.
