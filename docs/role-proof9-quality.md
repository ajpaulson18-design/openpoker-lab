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
