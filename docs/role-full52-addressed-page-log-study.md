# Address-bound packed immutable page-log study

The [native V1 staged COW primitive](role-full52-authenticated-page-cow-native.md) proved exact immutable successor pages and compact row segments, but one content-addressed file per page is not a viable large-index filesystem representation. This prospective study changes the **physical page representation**, not any poker information set, row value, probability, update, chance sample, or admission limit. It is an exact independent reference model using actual historical T32-to-T48 Stage queries and upserts; it is not native training, OS I/O timing, atomic publication, or crash recovery.

## Wire, identity and extent contract

The V2 page has named magic `OPLMPI02` and the same 104-byte header and exact 128-byte leaf descriptor. Each branch reference adds an eight-byte physical address to the digest, key range, and eight-word aggregate: a 52-bit byte offset and a 12-bit size-minus-one field. The 4,096-byte page cap, 30-entry leaf cap and 32-reference branch cap are preserved. Every immutable page is appended to a contiguous page log. Child addresses must lie strictly before their parent page and disjoint direct child extents must not alias. A cached page is authorized by its complete address/digest/reference identity, not only by its pathname or digest.

The 360-byte `OPLMAG02` generation frame binds the exact original game/profile/seed identity, absolute epoch, trusted cumulative row and page extents, predecessor generation digest, previous extents, new row and page delta digests, and root reference. Domain-separated BLAKE2b-512 truncated to 32 bytes is used for V2 page, generation and each delta type. Leaf records retain the prior independently validated row digest and compact numeric format. Root-only open verifies the explicitly supplied trusted frame and root, not the full prefix. An independent offline audit walks the entire tree and every live row; a separate complete chain audit checks each predecessor transition and both exact appended ranges. Accessed leaves enforce all descriptor record extents within the trusted generation row extent. A later physical suffix never extends an older trusted snapshot.

The update groups actual sorted descriptor upserts at each affected page, reuses untouched child references and reuses an exactly unchanged predecessor page's physical address without a global digest-to-location map. The negative membership filter is omitted: its isolated V1 read benefit did not reduce page bytes in the update-inclusive path. The two admitted page and row log extents are separately capped at 8 MiB in this reference and the original 1,600-descriptor limit remains; the wide offset encoding is structural representational capacity, not a larger admitted allocation. The independent Python reference retains full raw logs only to make complete offline checks. Its exact logical object counts and bounded eight-page cache are not native memory, OS seek, or timing measurements.

## Matched historical combined trace

For each seed the input plan is independently reconstructed from the actual original native T32+16 walk and complete staged row state. The same original-order Stage lookup keys and exact sorted upserts run through a shared V1 page-owner cache and a V2 addressed owner cache. Every looked-up descriptor/record, every actual compact append, every successor's complete descriptor and numeric state, prior root, and generation/delta-chain bytes are checked independently. The resulting page layouts use different hashes/physical addresses, as required by their named formats; the numerical values, logical key ranges/censuses, and record bytes are identical.

| Seed | V1 combined page bytes read | V2 combined page bytes read | V1 new page bytes | V2 new page bytes | Page reads / new pages (both) |
|---|---:|---:|---:|---:|---:|
| Zero | 189,248 | 194,304 | 234,760 | 240,032 | 72 / 99 |
| Ascending | 179,056 | 183,896 | 223,448 | 228,472 | 72 / 95 |
| FF | 213,736 | 219,896 | 253,432 | 259,768 | 85 / 107 |

The actual initial packed page logs occupy 108,040 / 107,784 / 136,296 bytes; the final append-only logs occupy 348,072 / 336,256 / 396,064 bytes. Root-only opening at the original epoch reads 3,344 / 3,344 / 344 page bytes plus the 360-byte generation frame, with no full-prefix scan.

The addressed branch references add roughly 2.7–2.9% page-read bytes and 2.2–2.5% new page bytes on these traces; the physical representation **does not reduce logical page read/write counts**. It removes the structural requirement for a distinct pathname/file per new page and a pathname lookup per cache miss. The new generation frame is 360 rather than 1,160 bytes, not because of a less precise state but because the fixed filter was removed and the identity and delta chain were explicitly bound. No elapsed-time improvement is established by this independent model.

Each seed retains fourteen exact adverse cases (wrong trust/identity/prefix, corrupted root/child/record, invalid address, reauthenticated forward and aliased children, conflicting cached reference, missing predecessor, future root/row extent and corrupted delta chain), an explicit root-only off-path corruption scope control, old-root access against a longer immutable physical suffix, and an exact no-new-page identity upsert/dedup control. No reauthenticated invalid structure or cached address conflict is silently admitted.

## Structural snapshot scale, not admission

For a single fully indexed balanced snapshot with n descriptors, the leaf payload alone uses 128n bytes. With at least 15 entries per nonroot leaf and at least 16 children per nonroot branch (root branch at least two), leaf count L is at most floor(n/15) for n>30, branch count B at most floor((L+13)/15), and there are exactly L+B-1 child references. The upper wire bound is 128n + 104(L+B) + 120(L+B-1) bytes, excluding numeric backing, historical COW pages, OS overhead, and any proof harness.

| Exact support / cap | Descriptors | Leaf bytes lower bound | Packed page bytes one-snapshot upper bound | Max balanced lookup pages |
|---|---:|---:|---:|---:|
| Current admitted cap | 1,600 | 204,800 | 229,992 | 3 |
| Proposed eleven-card 3x3 exact support | 850,866 | 108,910,848 | 122,464,072 | 5 |
| Full52 exact common-suit orbit support | 686,363,758,366 | 87,854,561,070,848 | 98,787,573,115,144 | 10 |
| Full52 exact physical support | 15,875,591,230,356 | 2,032,075,677,485,568 | 2,284,956,206,239,112 | 11 |

These are structural forecasts based on existing exact geometry, not built trees or a resource-cap increase. Even the one-snapshot full52 orbit index requires roughly 88–99 TB before numeric backing if materialized completely. A packed sparse disk index addresses file fan-out and reopen cost, not this fundamental chance/observation support size; the [exact chance-coverage ceilings](role-full52-coverage-ceiling-study.md) and historical quality misses preclude treating fuller enumeration as the end goal.

## Native and integration gates

The paired source-frozen runs at `4bfe393a4dff832b9f1870077e2876b296479445` both exited zero with empty stderr and identical original reports (SHA-256 `77d6d43d60bbd65fc0a5800ac2903dbe7f785fa43fd83e6d58317104fdcf194b`). The packet binds 190 source files and the complete paired exact handoff.

[Original source-frozen exact packed-log model evidence](../benchmarks/results/role-full52-addressed-page-log-study-v1/manifest.json).

Replay the saved study using:

    python -B -m scripts.replay_role_full52_addressed_page_log_study
    python -B -O -m scripts.replay_role_full52_addressed_page_log_study

Native combined lookup/upsert staging must consume the exact committed independent handoff: page and row prefixes and final raw logs, seventeen generation frames, the original lookup plan and exact update request. It must reproduce every result and receipt with one shared bounded cache and actual reused backing streams. An independent old-generation audit and named refusal matrix remain required, and any timing claim needs a matched workload rather than comparing separate V1 reader and writer processes.

The real native trainer still constructs its old cold owner with an exact full predecessor hash/read/census receipt and calls the whole-directory restored-shape validation in `native/virtual_sparse_strategy_epoch.hpp` and `native/virtual_opponent_role_epoch.hpp`. The latter replays every prior History key and validates actor/source/actions, physical blockers and common-suit canonicality. It is an additional linear admission cost, **not** something to silently skip because a root hash exists. A new named root-trusted contract must authenticate the previously fully audited publisher and the exact game/arithmetic identity, use authenticated aggregates for the same admissions, enforce current Catalog/History legality on every newly inserted or accessed row, and retain the original full-audit path and independent adverse controls.

The eventual publisher must separately establish exclusive writer identity, immutable append-prefix semantics, durable bounded append and frame commit, atomic current-generation pointer promotion, and deterministic process-crash recovery while retaining old roots. A root digest alone neither discovers the current generation nor proves correct publication/rollback resistance. No power-loss, OS durability, real-game training admission, or speed claim is made here.

Both saved independent reconstructions exited zero with identical 54591-byte output (SHA-256 `f7ae01283e37eddae24d7d2afc1646480bacd963e2859649ee1bc0fbd8459d69`) and empty stderr. [Original saved replay receipts](../benchmarks/results/role-full52-addressed-page-log-study-replay-v1/manifest.json). The [subsequent native combined page-log trial](role-full52-addressed-page-log-native.md) reproduces this exact model using shared cache and separate immutable-prefix/candidate-suffix streams.
