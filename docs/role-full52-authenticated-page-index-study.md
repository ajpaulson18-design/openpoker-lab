# Exact immutable authenticated page-index reference

The accepted [I17 sequential reopen](role-full52-durable-sequential-native.md) reduces redundant live-record I/O but still scans the entire prior backing and materializes its descriptor index on every resumed process. The [chance coverage ceiling](role-full52-coverage-ceiling-study.md) makes that lifecycle unsuitable for large exact state support even if all per-row numerical kernels improve. This independent page-index reference isolates a scalable storage contract without changing any game, policy, sampled transition or existing native resource cap.

## Authenticated representation and scope

The visible row key is an order-preserving 56-bit packing of the global seat, canonical own holding index and complete visible-history ordinal. Leaf entries retain the full original descriptor, presence bit and immutable compact-frame offset/size, a record digest, and exact logical payload and typed family census. Branch references bind each child's digest, inclusive key range and aggregate. Pages have a 104-byte header, at most 30 fixed 128-byte leaf entries or 32 fixed 112-byte branch references, and total encoded size at most 4,096 bytes. BLAKE2b-512 truncated to the first 32 bytes is domain-separated for pages, row records, generation frames and membership positions.

An externally trusted generation frame binds the absolute epoch, immutable logical backing extent, root reference and optional fixed 1,024-byte monotone all-descriptor membership filter. The root authenticates the index and its aggregate. On-demand access verifies every page along its search path, strict key range/order, the canonical visible scalar identity and leaf metadata. An accessed live record is independently hashed, decoded and checked for exact descriptor, policy and family/payload census. Absence is a search result under the trusted root; the negative filter can prove an unseen key only because its original construction and every monotone descriptor insertion are independently audited. A positive filter result never authorizes presence.

Root-only opening is deliberately **not a full backing audit**. A corrupted off-path child may remain undetected until it is accessed; the explicit negative control proves this scope. Offline full audits traverse every page and live record and verify exact complete logical state. The externally trusted root must come from a previously authenticated/audited publisher. No OS writer lock, atomic root promotion, segment durability, power-loss recovery or native admission is established here.

## Actual three-seed T32+16 witness

Both original source-frozen Python modes reconstruct the complete prior manifest and compact state, every actual raw Stage lookup and newly appended compact record, all sixteen exact batched index updates, and the complete final T48 manifest and numeric policy. The candidate uses immutable copy-on-write pages; the original predecessor root and every old page and backing prefix survive unchanged. Both pre- and post-generation full audits pass. Each seed retains five exact adverse lookup/page/record controls, known-absent and unseen-legal key witnesses, an explicit off-path corruption scope control, and a corrupted generation-bound filter refusal.

| Seed | Old full backing + manifest read bytes | New root-only page bytes | Lazy page bytes across reopen + normal lookups/updates | Record read bytes in that path |
|---|---:|---:|---:|---:|
| Zero | 135,825 | 3,128 | 189,248 | 2,324 |
| Ascending | 139,218 | 3,128 | 179,056 | 1,545 |
| FF | 171,305 | 328 | 213,736 | 2,996 |

The root-only comparison excludes the separately authenticated 1,160-byte generation frame and the original caller's trusted digest; including that frame the new root-open reads are 4,288/4,288/1,488 bytes. Root-only startup is much smaller, but **total normal page read bytes are greater than the old full backing+manifest scan on these small fixtures**. This reference's bytes are deterministic logical object reads and writes, not operating-system I/O timings. The cache holds at most eight raw pages (32,768 bytes, excluding metadata and proof harness); the Python verifier separately retains immutable page objects and full historical backing bytes to establish exactness. It is not a production memory benchmark.

The batched per-epoch copy-on-write update groups the sorted changed descriptors at each affected page and preserves untouched child references. The independently audited comparison applies the same changes one row at a time. Its final root may have a different legal page layout, but complete descriptors and numerical state are identical.

| Seed | Batched new index-page bytes | Per-row COW new index-page bytes | Authenticated negative lookup skips | Filter false positives |
|---|---:|---:|---:|---:|
| Zero | 234,760 | 1,994,592 | 304 | 6 |
| Ascending | 223,448 | 1,883,808 | 303 | 5 |
| FF | 253,432 | 1,795,832 | 269 | 4 |

Grouping reduces new index-page bytes by about 86–88% relative to per-row COW in these fixed traces. The fixed generation-bound filter skips most unseen descriptor lookups but does **not** reduce any measured page-read bytes: the subsequent updates still access those same pages. Its extra frame, hashing and eventual saturation are not justified as an I/O improvement. No large-index filter scalability is claimed.

## Structural bounds and native handoff

With the stated balanced split rule and nonroot minimum occupancies of 15 entries or 16 children, a tree with n indexed keys has a bounded logarithmic path length. This forecasts at most three pages at 1,600 keys, five at one million, eight at one billion and ten at the exact 686,363,758,366 full52 suit-orbit row support. At most 40,960 raw page bytes per completely uncached lookup at that last hypothetical size, plus one compact record of at most 289 bytes, is a structural maximum; no huge index is built, no realistic training is admitted, and this does not resolve total chance coverage or quality.

The source-frozen study preserves both complete original exact reports and each raw native-handoff artifact: 17 authenticated generation frames per seed, immutable page objects, exact T32/T48 backing images and all 940 actual stage-query keys and expected descriptor bytes. The archived SHA-256 inventories authenticate the exact handoff bytes independently of the domain-separated page hash contract. The next gate is a separately bounded native reader that consumes the committed authenticated generation frames, maintains a fixed page cache and verifies accessed exact record bytes and adverse controls. Native batched immutable updates and exclusive atomic durable publication/recovery remain distinct engineering gates.

[Original exact studies and native handoff](../benchmarks/results/role-full52-authenticated-page-index-study-v1/manifest.json). Replay with `python -B -m scripts.replay_role_full52_authenticated_page_index_study` and the optimized equivalent.

Both saved reconstruction commands exited successfully with identical 146,501-byte output (SHA-256 `ec063f406bce5c6d3bd0a595ebab0bddce80c42b609b00a0a11c3cd5265c1fa`) and empty stderr. [Saved replay receipts](../benchmarks/results/role-full52-authenticated-page-index-study-replay-v1/manifest.json).

The [subsequent native read-only probe](role-full52-authenticated-page-reader-native.md) reproduces the exact historical query results under both lookup modes and distinguishes isolated read-only I/O savings from the lack of an update-inclusive reduction.
