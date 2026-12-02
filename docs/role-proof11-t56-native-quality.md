# Expanded eleven-card T56 native training and exact quality

The opt-in T56 target advances the same four-street, three-holding-per-seat sampled trainer from 32 to 56 transitions. It uses the same weighted private and ordered public chance domain, fixed regret and average widths, cumulative numerical quotas, and exact cold-record representation as the earlier [expanded T32 experiment](role-proof11-expanded-native-quality.md). Both run matrices reproduce the first 32 transitions and all 24 additional transitions per seed against an independent exact walk and Stage model. The full finite game contains 2,940 joint worlds. The experiment executes 168 distinct sampled training transitions across three seeds.

## Resource admission and evidence

Every streamed opponent choice consumes an encounter counted by the cumulative quota. The forecast now bounds the ticket term by the smaller of the per-transition worst case and the encounter quota. This reduces the T56 transcript reservation from 1,203,232 to 856,096 bytes, below the existing 993,184-byte ceiling. The forecast reserves 209,176,544 total modeled work units and 74,874,352 combined component units under its 75,000,000-unit cap. These are conservative work charges. The native run also retains its original 473,600-byte append reservation.

| Seed | Row visits | Action-slot visits | Encounters | Quantizations | Transcript bytes |
|---|---:|---:|---:|---:|---:|
| Zero | 950 | 2,480 | 1,027 | 355 | 436,912 |
| Ascending | 1,526 | 4,009 | 1,650 | 571 | 720,408 |
| FF | 1,175 | 3,029 | 1,291 | 444 | 537,296 |
| Shared quota | 1,600 | 4,200 | 1,800 | 640 | 856,096 |

Both original native executions for the zero seed returned success and emitted complete output. The independent controller refused both because the first forecast omitted a 256-unit role-finalization term per added transition. The two header reservations were low by 6,144 units. The corrected controller reproduces the original child's bytes and accepts all three trajectories. It also reproduces four partial quota refusals and seven request or scratch refusals per mode. The packet retains both first controller failures, their child outputs, and the corrected runs.

The prospective exact reference follows the same seeds through transition 64. The ascending seed first exceeds the existing row and slot quotas at transition 60 with 1,604 rows and 4,227 slots. The same seed exceeds the encounter quota at 61 and the quantization quota at 62. The closed T64 width bounds require 376 regret bits and 59 average bits. The current fields support 375 and 58. These results leave T64 inadmissible under the existing contract.

## Exact saved-policy quality

Each of two independent controller modes completed 54 exact profile and best-response contributions. The verifier recombines each policy across the full finite game and independently recomputes all nine contributions for the zero-seed average policy using literal ordered worlds and visible history. Exploitability is in big blinds.

| Seed | T32 average | T56 average | T56 current |
|---|---:|---:|---:|
| Zero | 1.004775 | 0.906551 | 0.787905 |
| Ascending | 1.134720 | 1.137261 | 1.020878 |
| FF | 1.349207 | 1.386415 | 1.307828 |

Only the zero-seed average improved. All averages miss the 0.1 BB quality target. The evidence supports a longer exact training lifetime within the same ceilings. The three seeds leave convergence, exhaustive eleven-card training, and realistic heads-up NLHE performance unproved.

The [original evidence](../benchmarks/results/role-proof11-t56-native-quality-v1/manifest.json) contains the original strict build sources and logs, the paired training and quality processes, both initial header refusals, and the independent prospective traces. Replay with `python -B -m scripts.replay_role_proof11_t56_native_quality` and `python -B -O -m scripts.replay_role_proof11_t56_native_quality`. The [CI workflow](../.github/workflows/proof11-t56-native-quality.yml) also rebuilds and reproduces the paired native and quality runs on Linux and Windows.

Both [saved replays](../benchmarks/results/role-proof11-t56-native-quality-replay-v1/normal.stdout) exited successfully with byte-identical reports. Each authenticated 30 original native exits and 108 quality processes. The replay executes zero native calls.
