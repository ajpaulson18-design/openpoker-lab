# Native cold-row kernel experiment: exact codec, IO bottleneck and measured miss

This is a reproducible performance experiment on the **actual shared five-world native trainer**, not a storage-only benchmark or training admission extension. Both targets used the existing Store, role walk, exact Q52 quantizer and fixed cold row geometry. The candidate is separately compiled and opt-in.

## Exact change and independent verification

The candidate loads/stores little-endian 64-bit words through bounded copies, transforms six fixed regret words between two's complement and sign magnitude, uses the Boost fixed-chunk import/export interface instead of repeated dynamic shift/add/mask operations, and moves decoded integer arrays rather than copying them. The fused validation compares a signed two's-complement record directly to +/- epoch*2^369 and computes the nonzero flag in the same six-word scan. Existing decoded and staged Entry validation remains intact. No resource charge or cap was reduced.

Independent Python generated 421 records (296 accepted, 125 refused), including carry chains across all six words, both signed 384-bit extremes, all lifetime bound edges, invalid descriptors, partitions and padding. It decoded 1,684 integers independently and checked exact native decimal decode plus 1,523 round-trips and 161 out-of-width refusals. Both strict native builds passed. Every one of 120 baseline/candidate timing or profiling executions had the same complete training transcript and physical two-bank file as the already independently verified cold-backed T5 trajectory. There were 121 observed native exits including controls; no training quality pass is claimed.

## Predeclared paired timing (Windows, MSVC, frozen fixture)

Twelve timed pairs per seed, excluding one warm-up pair. The measured interval is inclusive native training walk and serialization, not startup or final export. The optional seven-phase observer was separately paired for six trials per seed, excluding warm-up.

| Seed | Baseline walk median (ms) | Candidate walk median (ms) | Median paired candidate/baseline | Faster pairs |
|---|---:|---:|---:|---:|
| zero | 4.695 | 4.324 | 0.8813 | 8/12 |
| ascending | 10.021 | 9.533 | 1.0001 | 6/12 |
| FF | 4.503 | 4.485 | 0.9745 | 6/12 |

Pooled paired ratio **0.9449**, 20/36 faster. The fixed speed gate required pooled <=0.95, at least two seed medians <=0.95, and all medians <=1.05. Only one seed reached <=0.95: **speed gate missed**. Do not promote the limb candidate as a proven end-to-end speedup.

Observer gate required its pooled profiled/plain median <=1.05 and each seed <=1.10. Baseline met this (pooled 1.0125, maximum 1.0467). Limb missed (pooled 1.0148, seed zero 1.5640). Consequently cross-variant phase attribution is not qualified; retain and report raw observations without claiming the apparent codec speedup as calibrated.

The *baseline* met its own observer calibration. The per-seed median write-I/O shares were 69.56%, 45.51%, 39.04% of the observed inclusive walk. Flush shares were 9.97%, 9.43%, 18.20%. Codec encode, decode and validation shares were much smaller. These are scoped per-phase medians, not additive exact partitions or estimates of larger games, and raw paired samples show I/O variability. They identify the next highest-value bottleneck: per-stage seeks/writes and flushes, not additional speculative arithmetic tweaks.

## Next scaling decision

Retain the fixed-limb variant as an exact experimental option (not a default). The next architecture experiment should defer physical writes until the complete epoch stage has been validated, hold only a bounded epoch-sized pending record batch, sort inactive-bank offsets, and amortize seeks and buffered writes without overwriting any committed current bank. New appended zero gaps may be written only beyond the prior physical extent, with explicit padding-byte work and memory accounting. Re-prove both bank images, frozen visibility, on-failure nonpublication and the complete actual trainer; measure file/seek costs again.

The prior 32-world independent reference staged 1,016 / 1,537 / 1,055 rows with directories 759 / 1,188 / 761, far below the full per-world worst-case product 6,496. That is evidence to investigate a **bounded cumulative lifetime contract** (explicit finite total visit/slot/quantization/work budgets with fail-closed refusal), not to assert a guaranteed T32 run or simply lower accounting. Existing full-lifetime caps remain unchanged. The current 32-world cold owner and codec forecast alone still totals 172,575,488 units versus the 75,000,000 component cap; realistic eleven-card exhaustive refusal is unchanged.

Evidence: [frozen manifest](../benchmarks/results/role-proof9-cold-kernel-study-v1/manifest.json). Saved-only replay: `python -B -m scripts.replay_role_proof9_cold_kernel` or `python -O -B -m scripts.replay_role_proof9_cold_kernel`. Fresh builds: `scripts.build_role_proof9_cold_kernel` with `--variant baseline` and `--variant limb`; study `scripts.run_role_proof9_cold_kernel_study`.
