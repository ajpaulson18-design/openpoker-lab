# Prospective full52 durable batch continuation

The fixed-menu uniform full52 [native suit-orbit path](role-full52-suit-orbit-native.md) is independently verified for 32 sampled transitions. Its cold owner is fresh per training request, so repeatedly launching it would reset numerical state and the physical ticket address. Increasing a single-request lifetime does not solve persistent learning.

This independent reference isolates the necessary semantics. A committed model generation binds a versioned full52 domain and policy representation, fixed seed, predecessor digest, absolute transition address, raw world digests, exact compact backing extent/digest, complete sorted descriptor index, retained state digest, usage and occupancy quotas. Each batch creates a fresh reference walk that restores the retained numerical policy; physical domain 6 uses absolute ticket indices. The index retains source and action count with each canonical (actor, own holding, visible-history ordinal) key, including rows observed but never retained. No owner-specific Catalog handle is persisted.

The model retains existing per-batch visit limits (1,600 rows, 4,200 slots, 1,800 encounters, 640 quantizations) and separate non-replenishing persistent limits (1,600 indexed/live rows, 4,200 live slots and an 8 MiB backing file). The absolute conservative 375-bit regret and 58-bit average envelope covers 63 accumulated transitions; the prospective study stops at 48. This is neither a native resource admission nor a reset of accumulated arithmetic.

## Split equivalence and native parent

For all three seeds, batches 16+16 and 8+8+16 reproduce uninterrupted T32; 32+16 reproduces uninterrupted T48. The first 32 physical raw-world transcripts, canonical final numerical rows, compact append bytes and saved policy also independently match the pinned earlier prospective and native archives. Every split compares the complete append log and latest offsets, exact integer Stage, row counts, policy, distinct complete keys, per-batch operation census and physical ticket digest sequence.

| Seed | T48 indexed keys | T48 retained rows | T48 retained slots | Compact append bytes | Largest observed regret bits | Largest average bits | Max nonzero update visits per key |
|---|---:|---:|---:|---:|---:|---:|---:|
| Zero | 1,106 | 1,099 | 2,821 | 121,475 | 368 | 53 | 3 |
| Ascending | 1,102 | 1,095 | 2,867 | 122,900 | 369 | 53 | 2 |
| FF | 1,274 | 1,265 | 3,277 | 138,822 | 369 | 53 | 3 |

Second-batch usage at transitions 33–48 is:

| Seed | Row visits | Slot visits | Encounters | Quantizations |
|---|---:|---:|---:|---:|
| Zero | 330 | 859 | 373 | 137 |
| Ascending | 317 | 830 | 356 | 130 |
| FF | 293 | 755 | 324 | 117 |

All tested batches and final persistent occupancies fit the unchanged limits. The nonzero update count compares actual consecutive regret/average coordinates for each key, rather than counting all staged or appended visits. These early low recurrence and numerical-width observations cannot establish later numerical bounds. They suggest examining exact row-local update counts and variable numerical representation for wider lifetimes; global accumulated arithmetic must still be independently admitted.

## Refusal, recovery and resource implications

Each seed executes 15 adverse controls, including stale/wrong parent, out-of-order start, overlapping writer, incorrect schema/parent/ticket, truncated/corrupt frame, duplicate descriptor, wrong frame digest, reduced per-batch quota, prior and newly exceeded persistent occupancy, and pre-publication failure. The failed generation leaves the preceding generation unchanged and subsequently admitted work reaches the identical uninterrupted state. Per-batch lookups and hits satisfy the revised shared-read bound: hits plus live rows at the end are at most prior live rows plus batch visits. A terminal export must account for its own reads.

The pure reference scans the entire committed backing and index on reopen, publication and final verification. It reports those scans explicitly and is not a scalable native index implementation. It models atomic pointer assignment in memory rather than filesystem or power-loss safety. A trusted-generation native cold owner, external exclusive writer and atomic durable publication protocol still need separate evidence. Native continuation, eventual disk-page index and compaction, broader range classes, and whole-game quality remain open. No solver quality or convergence follows from the 48 sampled transitions.

[Original source-frozen prospective study](../benchmarks/results/role-full52-durable-batch-study-v1/manifest.json). Replay with `python -B -m scripts.replay_role_full52_durable_batch_study` and `python -B -O -m scripts.replay_role_full52_durable_batch_study`.

The measured coverage pressure is severe even after exact suit tying. Across the uninterrupted-equivalent 32+16 trajectories there are only 24, 29 and 29 retained-row lookup hits out of 1,130, 1,131 and 1,303 row visits, respectively. The second batch has only 20, 9 and 20 such hits. A T48 exact continuation mechanism therefore establishes persistence semantics, not useful broad policy coverage. Further work should separate persistent I/O scalability from sample efficiency and examine justified structured representations and variance reduction under independently measurable quality/response bounds. Reopen and publication scans are another distinct pressure: at T48 the reference scans 121,475–138,822 compact backing bytes and 112,596–130,315 index bytes per verification, plus the manifest. These are exact observed bytes for the finite traces, not a real native disk timing.

Both [saved-only replays](../benchmarks/results/role-full52-durable-batch-study-replay-v1/manifest.json) passed with byte-identical reports independently reconstructing the split states and all adverse controls. No native calls occurred during those replays.

The subsequent [native full-deck split-batch witness](role-full52-durable-training-native.md) implements the exact 32+16 trajectory and independently verifies all three pinned T48 states, persistent index and physical append bytes across native process boundaries.
