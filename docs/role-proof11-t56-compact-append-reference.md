# Exact compact append framing for the expanded T56 cold backing

The [sampled Stage profile](role-proof11-t56-stage-diagnostic.md) put backing and publication first for average-only rows. The [sparse encoder comparison](role-proof11-t56-sparse-encode.md) preserved exact data while skipping zero regret encoding, and missed its speed gate. This reference study tests the physical representation opportunity exposed by the same append records.

The frame retains the four original 64-bit key words and stores the action count and three presence flags in one byte. Present regret, average and policy fields retain their exact 48, 8 and 8 bytes per action. An absent regret or average family expands to zero. An absent policy family expands to the same exact uniform Q52 partition, including the three-action remainder. The decoder checks canonical flags, exact policy allocation, bounds, and the next record offset. Legacy zero padding is restored during expansion.

| Seed | Archived records | Original append bytes | Compact append bytes | Bytes saved |
|---|---:|---:|---:|---:|
| Zero | 946 | 280,016 | 107,122 | 172,894 |
| Ascending | 1,524 | 451,104 | 170,708 | 280,396 |
| FF | 1,168 | 345,728 | 135,560 | 210,168 |
| Total | 3,638 | 1,076,848 | 413,390 | 663,458 |

Two isolated Python modes produced byte-identical reports from the exact committed reference and authenticated original append tape. Both restored every original byte and rejected ten malformed records. The maximum synthetic frame reaches both signed lifetime endpoints and occupies 289 bytes. At the existing 1,600-write quota the worst-case frame payload is 462,400 bytes, within the current 473,600-byte file allowance. The exact fixture tapes are 61.6% smaller in aggregate.

The reference verifies framing, physical byte count and exact expansion. Native integration still needs exact offset-and-length ownership, pending publication and partial-failure controls, source-bound fresh round trips, and paired inclusive walk timing. The reference runs leave the training, checkpoint and quality contracts in their existing form.

Run `python -B -m scripts.forecast_role_proof11_t56_compact_append` and repeat with `-O`. The [retained report](../benchmarks/results/role-proof11-t56-compact-append-reference-v1/normal.stdout) gives the per-seed extent histograms and hashes of both tapes.
