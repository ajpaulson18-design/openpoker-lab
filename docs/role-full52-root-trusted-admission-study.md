# Root-trusted whole-game admission study

Restoring a durable batch runs a complete scan of the previous checkpoint and replays the full History for every indexed descriptor. The [native addressed-page log](role-full52-addressed-page-log-native.md) exposed a way to authenticate only touched paths. This study tests whether that change can preserve the complete solver state and the authority to use it.

The candidate starts with an independent full audit of the exact legacy T32 game state. Its 352-byte certificate binds the 360-byte addressed generation, the game/profile/seed, the precise extent and aggregate, the whole-game semantic authority, the predecessor certificate and the exact authorized Stage transition. The authority covers the 388 betting nodes and all 1,105 occurrences and routes, global seat identity, the physical ordering of 1,326 hands, blocker-conditioned public cards and the exact D365/Q52 arithmetic. The caller supplies independently authenticated certificate and generation digests. Issuing a separate hash of arbitrary checkpoint bytes grants no authority.

On reopen the model reads one authenticated root page and retains the exact aggregate and original resource ceilings. It verifies each accessed or changed key against the same visible History, seat, canonical common-suit holding, legal source and action menu. The audit verifies the exact numeric records and Q52 allocation, including integral total average mass. The copy-on-write successor preserves unchanged physical bytes. A separate complete independent audit of each successor checks all keys and records and reconciles its aggregate. Altered off-path bytes are deliberately invisible to root-only admission and fail the complete independent audit.

| Seed | Prior descriptors and live records scanned by legacy reopen | Legacy prior row bytes | Legacy initial modeled work | Candidate root-page bytes across 17 admissions | Matched Stage lookups and upserts each |
|---|---:|---:|---:|---:|---:|
| Zero | 796 / 789 | 84,649 | 13,513,232 | 344 to 3,824 | 330 |
| Ascending | 794 / 790 | 88,170 | 13,561,184 | 344 to 3,824 | 317 |
| FF | 1,001 / 992 | 107,009 | 16,998,384 | 344 | 293 |

Each candidate admission also reads 712 bytes of generation and certificate metadata. The old row byte counts, complete predecessor scans and live record counts are from the original native sequential reopen receipts. The legacy work column reconstructs the old deterministic reservations and charges from those receipts and the original cold, History and role formulas. It does not convert those work units into elapsed time. The independent model borrows the prior page buffer and copies the selected page during root admission. The proof also independently validates 49 accessed live records and 937 newly appended live records across all three seeds, and retains 16 adverse refusals per seed. Profiling a real training run with the new path must include Stage lookups, cache, publication and terminal export.

The paired source-frozen runs captured 193 source files at commit `d257995a75eb09945f923903bed0ab6bb4dbd8a5` and emitted identical reports with SHA-256 `7b90ad5788cdfb5d4057ad3eaeae01991bc3b016c0839807705b64e22861ed00`. The packet preserves the full authority, all 51 certificates, complete query shapes, the initial exploratory schema refusal and the original outputs. [Source-frozen study and raw artifacts](../benchmarks/results/role-full52-root-trusted-admission-study-v1/manifest.json).

    python -B -m scripts.replay_role_full52_root_trusted_admission_study
    python -B -O -m scripts.replay_role_full52_root_trusted_admission_study

Both saved independent reconstructions ran to exit zero with empty stderr. The 390,514-byte replay reports match exactly (SHA-256 `d17ac8e55376c05ad57e3efd06e16eff5cbfb0189cfb76a8978bccb847f37579`). [Original saved replay receipts](../benchmarks/results/role-full52-root-trusted-admission-study-replay-v1/manifest.json).
