# Final compact checkpoint for the native role walk

The explicit final-checkpoint target emits both raw signed-regret transcripts
and one compact final image after two commits. It uses the existing full52
chance, History, Catalog, role walk and numerical Store. The final image
contains every retained full-history/actor/original-holding row, its signed
regrets, nonnegative averages and exact Q52 current policy. The default
two-snapshot probe remains a separate comparison target.

The saved output across twelve matched cases decreased from 329,360 to
184,912 bytes, a 43.86% reduction. The accounting also verifies the skipped
Store and Catalog export work, and charges the final encoder. These are
complete wire sizes for specific requests and logical work units.

## Framing and ownership

`OPLRFC01` declares version 3 and the complete original compact-observer
reservation. Both raw `OPLRWO01` records retain their previous bytes,
including roots, path/action choices, raw R/A and the work ledgers. After
the second commit, `OPLRCP01` declares the final row/slot count and regret
and average powers 365 and 52. Each slot uses six signed little-endian
64-bit words for regret, one unsigned word for average and one for policy
units. This carries the existing 371/54 magnitude bounds. The final
`OPLRRC01` and `OPLRCF01` include owner receipts, total parent work and
complete length. The producer keeps the private output buffer until both
commits, final state and actual ledgers pass.

The complete framing bound is 285,600 bytes. It retains the 549,280-byte
output reservation and the prior 124,809,084 whole-request modeled work
reservation, including 3,244,492 parent units. The encoder charges
`512 + 128*rows + 64*slots`, at most 157,184 units for 408 rows and 1,632
slots. This fits the old observer/expansion reservation of 398,624 units.
The exact framing is 416 bytes below the earlier conservative hypothetical
T2 layout, which included extra per-world receipts and observation records.
[Longer-run transport forecast](role-training-frontier.md).

The reader verifies every raw-world byte against the previous compact
format, after independent full1326 literal/Fraction verification of that
format. It expands each compact final coordinate and compares it to the
independent canonical R/A and Q52 result. It derives the precise work
removed by skipping the first export from that image's rows and slots,
checks both owner receipts and the recomputed parent total, and validates
full identity and complete framing. Neither intermediate policies nor
the final policy are supplied by the final-checkpoint producer as reference
inputs.

## Reproduction

`python -m scripts.build_role_final_checkpoint --output-dir ../fresh-build`
captures committed source before compiling the explicit executable.
`python -m scripts.run_role_final_checkpoint_matrix EXE ../fresh-results`
replays all twelve historical requests through the new format and the
independent rational reference. Both normal and optimized Python runs each
passed 5,226 raw/final numeric coordinates, seven native rejections without
stdout, and seven altered output checks. All twelve output streams match
byte for byte between interpreters. The original build uses 37 sources at
`e2e92867f5d902f7b745784d2eb7b54f3a72d522`; both matrices capture 97
sources at `312d8b1293a83c1c27cdac754a0ebbd61fcdb8d2` before computation.

The [immutable packet](../benchmarks/results/role-final-checkpoint-v2/manifest.json)
retains 38 original native processes with their actual exits, streams,
invocations, requests, altered frames, raw policy and complete source/build
closures. It stores 110 pooled objects and 3,151,472 expanded bytes. Its
1,491-byte manifest SHA256 is
`7e8c232dc2f84c76aba22b88c94a733730029ea3435c2cb83639b1603ab49ba9`.
The [initial packet](../benchmarks/results/role-final-checkpoint-v1/manifest.json)
lacks two metadata fields required by the shared reader. The replacement
uses the same original native runs and records both packaging fields.
`python -m scripts.replay_role_final_checkpoint` authenticates original
source/build/invocation/exit closure, runs the maintained literal reference
and verifies the saved output without running either native or archived code.
The reader at `8390e24f43370dfba46507663633c7f798b308c6` passes both Python
modes with report SHA256
`f23867043b09e0243a1ad326b0020d4b3067fdc932789310a5fd8b93e1b1ea1a`.
The [replay receipts](../benchmarks/results/role-final-checkpoint-replay-v1/replay-scope.json)
retain the two initial metadata failures and both successful replays.
At `8390e24`, [CI run 46295880899](https://github.com/ajpaulson18-design/openpoker-lab/actions/runs/46295880899)
passes the fresh Windows, Linux and ASan/UBSan executions and saved replays.
The three jobs are 141449624780, 141449625118 and 141449625167.

This target covers deterministic, fixed-template two-epoch export.
Checkpoint import, longer training, reproducible random streams,
independent saved-policy quality and cost at equal quality remain open.
The eleven-card exhaustive refusal still applies.
