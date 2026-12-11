# Cold Stage lease marking: exact proof11 T32 comparison

The [measured native walk study](role-proof11-t32-diagnostic.md) put Stage first on every fixed seed. This opt-in experiment removes one concrete source of work in Stage and release: the second ordered map of staged identifiers on the cold Store path. The sealed numerical Store lease already owns an observation keyed by the exact generation-qualified row ID; a successful Stage marks that observed descriptor. The existing stage-row counter carries the success census across lease release to commit. Empty numerical updates must still count. The marker is in existing descriptor padding, and the observed-entry bounded-size check remains in effect.

Only the cold candidate uses this path. Legacy Store paths retain map membership; all arithmetic, Stage ordering, direct and backing validation, duplicate rejection, fail-closed lease release, physical append format, and logical resource checks are unchanged. Existing charges for the removed map are retained conservatively so the candidate receives no extra numerical admission or quota headroom. There is no new persistent row table.

## Correctness and controlled timing

Both strict MSVC builds ran 78 timed-or-warm-up training calls and 30 controls in total. Every complete training call reproduced the prior independently reconstructed native transcript, physical append file and spool byte-for-byte. These are repetitions of the prior three trajectories, not additional unique learning epochs.

Both variants separately exercised the numeric Store duplicate guard on an empty Stage and on a retained Stage, an incomplete sealed lease released and refused at commit, and a zero-only commit followed by a fresh generation on the same row. The retained duplicate leaves exactly one independently reconstructed 296-byte private record and zero committed extent. Four reduced-quota and seven request/scratch refusals per variant reproduced the original contract.

One warm-up plus twelve measured pairs per seed, alternating order; no active observer. Final export is separate. Gate frozen before execution: pooled median marked/baseline ratio at most 0.95, at least two seed medians at most 0.95, no seed median above 1.05.

| Seed | Baseline walk median (ms) | Marked walk median (ms) | Median of paired ratios | Faster pairs | Eliminated second-map insertions per run |
|---|---:|---:|---:|---:|---:|
| zero | 46.201 | 44.137 | 0.9964 | 6/12 | 1,018 |
| ascending | 50.199 | 44.819 | 0.8925 | 7/12 | 1,009 |
| FF | 34.576 | 29.804 | 0.8912 | 8/12 | 774 |

**Speed gate passed:** pooled ratio 0.91019 (8.98% lower), 21/36 pairs faster. Zero-seed improvement was not established individually. Export medians were separately recorded (baseline/marked 11.976/13.081, 12.714/12.683 and 8.603/8.361 ms); no export speed claim. The result is scoped to the measured Windows fixture, not realistic-game throughput, and the candidate stays opt-in pending broader evidence. The exact earlier quality misses, exhaustive eleven-card refusal and larger-support certification constraints are unchanged.

Both saved-only replays passed with identical 8,761-byte reports, 108 authenticated original exits and zero native calls during replay.

[Original evidence](../benchmarks/results/role-proof11-stage-lease-mark-v1/manifest.json). Saved-only: `python -B -m scripts.replay_role_proof11_stage_mark` (also with `-O`). Fresh: build both `scripts.build_role_proof11_stage_study` variants, then use `scripts.run_role_proof11_stage_study`.
