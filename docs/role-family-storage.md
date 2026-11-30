# Native optional regret and average storage

The optional layout in the shared four-epoch Store leaves an all-zero regret or average vector empty. Committed rows retain their original Catalog identity, menu, and exact Q52 policy. Reads and exports supply the missing vector from a fixed, read-only set of four zero integers. An exact nonzero update allocates the family on demand. The Store still validates the full raw update and checks cumulative integer bounds before committing the row.

The four-epoch continuous target explicitly selects the new layout. The dense layout and two-epoch contracts preserve the existing input and output formats. The optional representation still publishes the complete `OPLRCP02` checkpoint. This allows existing saved-policy comparisons and checkpoint readers to see the complete field values.

## Measured vector storage

The same executable ran both layouts on ten fixed full52 trajectories at `4f95c181f3728c9d1ca92f084f2618835daeb92b`. It recorded each final numeric vector's size and capacity. The verifier reconstructed the expected allocations from the independently verified final strategy and checked the complete native raw trace. Removing the explicitly charged observation record and accounting extension reproduced every byte of the [uninterrupted native baseline](role-checkpoint-continuous.md).

| Final retained capacity, summed across ten separate runs | Dense | Optional families |
| --- | ---: | ---: |
| Regret object slots | 2,653 | 1,110 |
| Average object slots | 2,653 | 1,872 |
| Vector buffer bytes at 32 bytes per integer object | 169,792 | 95,424 |

The optional layout used **43.8% less** capacity for these two numeric vectors and used less in every case. The measurement uses vector capacity times the size of the C++ integer object. It covers the committed vector buffers at final export. Allocator overhead, separate big-integer limb allocations, transient staging, peak process memory and wall time require other measurements. The earlier [54.1% payload forecast](role-checkpoint-continuous.md#retained-state-geometry) counts fixed-width encoding bytes for the same fields.

The independent verifier additionally checks 168 numeric values in 14 synthetic published rows. The same keys recur within each four-epoch control. The controls cover an omitted average family receiving its first update, an omitted regret family receiving its first update, preservation of the other family, and an all-zero update that leaves a row implicit. Both modes check two absolute-epoch overflow refusals and an unknown layout refusal with empty standard output.

The conservative observed work reservations are 144,174,904 for dense and 144,382,776 for optional families. Both fit the existing 500 million complete-request ceiling. The optional branch reserves a bounded per-row and per-action charge for deciding and checking family presence. The strategy Store still enforces the four-epoch semantic row and slot budget.

## Reproduction and archive

From the repository root with C++20, use fresh sibling paths. Add `.exe` to the executable path on Windows.

```sh
python -B -m scripts.build_role_family_storage --output-dir ../family-build
python -B -m scripts.run_role_family_storage_matrix ../family-build/native-role-family-storage ../family-normal
python -O -B -m scripts.run_role_family_storage_matrix ../family-build/native-role-family-storage ../family-optimized
python -B -m scripts.replay_role_family_storage
```

Both matrix modes passed with identical reports and all 84 binary members matching. The [immutable packet](../benchmarks/results/role-family-storage-v1/manifest.json) retains all 48 native process exits, both observation modes, both original build source inventories, and the initial Windows compiler rejection. The first build treated an unused dense-export parameter as an error. The successful build marks the parameter as intentionally optional. The 1,558-byte manifest has SHA-256 `6ed15f10757a8d68eb9d6fbb3cf00b306b7c6df8cbed62777200aa98bf9e9b96`, with 149 pooled objects and 3,850,204 expanded bytes across the archives.

Both saved-only replay modes passed with zero new native calls. The rebuilt legacy compact Store controls also passed all 24 numeric coordinates and ten refusals. [Replay and legacy control receipts](../benchmarks/results/role-family-storage-replay-v1/replay-scope.json)

## Derived uniform policies

The second optional layout derives an exact uniform Q52 policy from the menu width, using the Store's read-only default table. After a regret update the existing quantizer computes the new policy. The Store releases the policy vector when those units exactly equal the table and stores the full vector for a nonuniform policy. A committed row derives its menu width from any stored family, and exports still carry the full regret, average and unit vectors.

The same executable compared optional numeric families with and without the uniform-policy omission on the ten retained full52 trajectories. The regret and average vector capacity was 95,424 bytes in both layouts. Cached policy capacity fell from 2,653 slots to 1,110 slots, or from 21,224 bytes to 8,880 bytes. That is a **58.2% reduction in the policy buffers** and a reduction in combined numeric and policy vector capacity from 116,648 to 104,304 bytes. Each case retained the exact weights, roots, sampled actions and final strategy from the independently verified continuous run.

The repeated-row control checks 168 numeric coordinates across 14 published rows. It covers releasing a nonuniform vector after all cumulative regrets become equal, reading the implicit policy in the next epoch, applying its exact averages, and allocating a new vector when the row returns to a nonuniform strategy. Both modes reject absolute-epoch overflow and require the declared observation format for the experimental policy layout.

Build source `c469c1f84cf3db920b8135a9a7fdce215d6f05be` and matrix source `e7d6d22a3e8fbc60630f7531b669280348eec914` passed both modes. Every report and all 84 binary members matched across modes. The same new executable reproduced all 84 binary members from the earlier numeric-family matrix. Observed work reservations are 144,409,144 with explicit uniform vectors and 144,565,048 with derived uniform policies. The modeled reservation includes the declared policy comparison and reporting charges.

Run `python -B -m scripts.run_role_policy_storage_matrix` with the executable from the family builder and a fresh sibling path. The [immutable policy packet](../benchmarks/results/role-policy-storage-v1/manifest.json) retains 72 native processes, including the rebuilt earlier-layout runs. Its 1,489-byte manifest has SHA-256 `80e1b0099f8b94a66a06071c32910041b536abd87dec37a2002e31f59a4f6371`. It contains 171 pooled objects and 5,087,643 expanded bytes. `python -B -m scripts.replay_role_policy_storage` checks those outputs and all original exits with zero native executions. [Both replay receipts](../benchmarks/results/role-policy-storage-replay-v1/replay-scope.json)

## Capacity implications

A nonuniform cached policy requires a regret family. The independent [menu proof](role-checkpoint-continuous.md#retained-state-geometry) therefore also caps newly retained policy cells at 198 per world. For a hypothetical five-world run on this fixed template, the per-world family bounds give these conservative cell counts.

| Typed cells | After five commits | Current plus pending during fifth stage |
| --- | ---: | ---: |
| Regrets | 990 | 1,782 |
| Averages | 1,760 | 3,168 |
| Nonuniform policy units | 990 | 1,782 |

The staged bound charges the entire possible five-world state to pending, plus the previous four-world state to current. This deliberately covers copies of existing row families and measures typed cells before allocator overhead and scratch. The same geometry permits up to 1,015 row visits and 2,730 semantic action-slot visits over five worlds. The native Store currently enforces its cumulative 2,564-slot ceiling on those visits. A fifth world needs separate semantic and retained-capacity checks on the walk, a complete admission proof, and an independent exact continuation comparison. The eleven-card exhaustive forecast and independent saved-policy quality remain open.
