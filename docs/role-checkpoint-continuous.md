# Uninterrupted native four-epoch baseline

The uninterrupted target keeps one Prepared Chance owner, one public History and Catalog, and one compact sparse Store through four seeded epochs. It uses the same role-sampled walk and Q52 policy grid as the [checkpoint continuation](role-checkpoint-resume.md). The target uses the fixed full52 betting template and two retained range profiles.

The request uses `OPLRTI01`, followed by four little-endian 64-bit fields for version, profile, requested epochs, and initial absolute epoch, followed by the 32-byte seed. Version 1 requires exactly four epochs and an initial absolute epoch through $2^{64}-5$. Before constructing the owners it checks the whole request and complete resource forecast. The legacy T2 target continues to use its own two-epoch contract.

The complete request forecast is 144,069,432 modeled units against the existing 500 million ceiling, with 876,390 logical entries and 52,497,572 modeled payload bits. Per-world bounds remain 203 distinct rows, 546 action slots, and 129 opponent tickets. The final `OPLRCP02` image allows 812 cumulative rows and 2,184 cumulative slots. The four raw worlds and one final image fit the 404,088-byte output reservation.

## Exact agreement

Windows source `07138a9c2150fde77e33992c1ccca14f950e7c25` passed all ten uninterrupted cases and seven private refusals in both Python modes. Each complete raw world record matched the independently verified seeded or resumed transcript byte for byte. The checker reconstructed the Store from the raw updates and matched every final signed regret, average and policy unit by full holding, public-history and menu identity. It also checked the reconstructed T2 image, cumulative owner receipts and complete bounds.

Each mode checked 16,031 numeric coordinates. The largest final image held 187 rows and 478 slots. The modes produced identical reports and all 68 binary members. A fresh continuation build from the same source also reproduced all 100 binary members and all numerical results from the original continuation matrix.

The [immutable packet](../benchmarks/results/role-checkpoint-continuous-v1/manifest.json) preserves both uninterrupted matrices, the rebuilt continuation, 59 observed native exits, and the exact source and build identities. Its 1,531-byte manifest has SHA-256 `a008a34eaa9351480369b84eb35f4a6005e1a5a43471e1b6656f98e85db17135`. The 142 pooled objects occupy 4,236,322 expanded bytes across the archives.

## Reproduction

From the repository root with a C++20 compiler, reserve fresh sibling paths and append `.exe` to executable paths on Windows.

```sh
python -B -m scripts.build_role_checkpoint_continuous --output-dir ../continuous-build
python -B -m scripts.run_role_checkpoint_continuous_matrix ../continuous-build/native-role-checkpoint-continuous ../continuous-normal
python -O -B -m scripts.run_role_checkpoint_continuous_matrix ../continuous-build/native-role-checkpoint-continuous ../continuous-optimized
python -B -m scripts.replay_role_checkpoint_continuous
```

The saved-only verifier authenticates all original source identities, invocation records and exits before comparing the retained worlds and reconstructing the strategies. Normal and optimized saved-only runs at `9e5a7ba` produced identical results with zero native executions. [Replay receipts](../benchmarks/results/role-checkpoint-continuous-replay-v1/replay-scope.json)

## Complete-call path comparison

The frozen measurement controller at `497b689e0d5d7f29b4b9bad9f4b4d85da222734c` uses eight alternating pairs for each of two predetermined fixtures. The three executables share the same native source revision. Every process must reproduce the exact response from the earlier accepted matrices. Each timed route begins before writing its request and ends after retaining and checking its output. The split route includes two process launches, the validated T2 export, the checkpoint handoff, and the continuation.

| Fixture | Uninterrupted median | Checkpoint-split median | Median paired ratio |
| --- | ---: | ---: | ---: |
| Full uniform range, ascending seed | 67.97 ms | 158.22 ms | 0.4662 |
| Full weighted range, zero seed | 76.51 ms | 154.25 ms | 0.5059 |

All 48 exact responses passed, and the uninterrupted route was faster in all 16 paired observations. These are complete workflow measurements on one Windows host with uncontrolled host load. Eliminating one Prepared Chance setup saves 43,515,904 modeled work units on these fixtures. The wall times combine preparation, traversal, export, process launch and handoff costs, with no exclusive timing attribution to individual owners.

Build the uninterrupted, seeded and continuation executables from the same committed native source as the frozen comparison, then pass their paths in that order to `python -B -m scripts.measure_role_checkpoint_paths`, followed by a fresh sibling evidence directory.

The [timing packet](../benchmarks/results/role-checkpoint-cost-v1/manifest.json) contains every raw observation, all 48 native outputs and the three exact builds. Its 1,486-byte manifest has SHA-256 `b18d7ab2aaddb5c107393001c95ac3a308a041710a0d35c31958e6509f2a49d4`. The 129 pooled objects occupy 3,431,586 expanded bytes across the archives. `python -B -m scripts.replay_role_checkpoint_cost` authenticates the original process evidence and recomputes the paired ratios and medians without new native runs. [Timing replay receipts](../benchmarks/results/role-checkpoint-cost-replay-v1/replay-scope.json)

The exact role-walk geometry bounds a fifth arbitrary world at 2,730 cumulative action slots, above the existing 2,564-slot sparse Store ceiling. Longer training needs a separately measured retained-state design and an independent policy quality gate. The [eleven-card exhaustive refusal](native-dyadic-storage-census.md#parent-work-inside-the-eleven-card-forecast) remains in force.
