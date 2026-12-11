# Native root-trusted snapshot admission and Stage reads

The native reader verifies the audited immutable predecessor on the same 51 T32-to-T48 snapshots as the [independent admission study](role-full52-root-trusted-admission-study.md). It reads the exact generation and certificate together from a 712-byte envelope. It binds the externally authorized generation, certificate, full game/profile/seed, prior certificate, transition and root aggregate. One authenticated page completes the storage admission with zero prior row reads and zero History key replays. The bounded original History construction has its own charge and still runs in each isolated process.

Every Stage query checks its named source occurrence, global seat, legal visible street, joint suit representative and action count using the exact board/holding checks and a real compiled whole-game History. It navigates the authenticated addressed pages through an eight-page cache. For a present record it verifies the exact compact bytes and bounded numeric census. The independently audited issuer already certified the exact Q52 policy. The test loads the final immutable log extents while reading earlier snapshots, so the trusted current extent controls which bytes can be reached.

| Seed | Stage queries | Authenticated live record reads | Page reads across 17 isolated opens and queries | Page bytes across those calls | Stage History work excluding setup |
|---|---:|---:|---:|---:|---:|
| Zero | 330 | 20 | 71 | 188,328 | 248,480 |
| Ascending | 317 | 9 | 71 | 178,032 | 235,216 |
| FF | 293 | 20 | 86 | 220,240 | 213,288 |

Both strict Windows runs at `9f6dce9cdc475a5c8ce5e1c4b94af212890d3586` observed 57 real process exits and produced identical reports (SHA-256 `d36ed972bb578ec4b02aa70cabcf3015700d118eaaf2acac996099f0daa731bb`). Each ran 51 actual admission and lookup processes and six refusal controls, including a valid-range wrong History source, wrong semantic authority, wrong trusted generation or certificate, wrong transition binding, and physically altered root bytes. The original compile refusal and the subsequent History setup budget refusal are preserved. The latter accounted for per-key work before reserving the existing bounded setup charge, which was added explicitly to the probe ledger. No solver resource ceiling was raised.

These page totals include repeated isolated process opens. A matched native training comparison must charge the actual shared cache, all Stage reads and writes, certificate issuance, publication, and final policy export. This reader verifies an isolated read-only envelope. Epoch publication of the combined envelope and native Role/State integration are separate requirements.

[Original strict matrices and failure evidence](../benchmarks/results/role-full52-root-trusted-snapshot-native-v1/manifest.json).

    python -B -m scripts.replay_role_full52_root_trusted_snapshot_native
    python -B -O -m scripts.replay_role_full52_root_trusted_snapshot_native

The two saved reconstructions both exited zero with empty stderr and identical 12,745-byte reports (SHA-256 `ad2ca502761a059b79c4ab31b931dece33a9c9b4d907a71a308b33061b3ea2d2`). They authenticated 114 original strict native exits and executed no native programs during replay. [Saved replay receipts](../benchmarks/results/role-full52-root-trusted-snapshot-native-replay-v1/manifest.json).
