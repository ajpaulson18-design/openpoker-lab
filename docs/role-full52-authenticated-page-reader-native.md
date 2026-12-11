# Native read-only authenticated full52 page index

This is the first native reader for the independently audited immutably paged full52 sparse row state, not a new trainer or a quality result. The named probe and strict build operate only on the selected T32 through T48 fixture contract: at most 1,600 descriptors, 8 MiB backing extent, 400 lookups and 17 generation frames per process. Admission to any larger or different game/lifetime remains separate. No resource limit is increased.

## Exact contract

The reader accepts only the named versioned binary request, an artifact directory and externally trusted generation digests. It validates the named epoch, monotonically nondecreasing trusted backing extent, exact generation frame, and the root's page digest and census. An eight-slot LRU caches bounded authenticated 4,096-byte pages; its fixed C++ owner including metadata is compile-time bounded to 48 KiB (not a measurement of complete process RSS, path allocations, stream buffering, or the separately capped 512 KiB proof output). On a cache miss it authenticates the exact page bytes, complete strict local ordering/disjoint ranges, aggregate and descriptor shape, including physical blockers, ordered reveals and common suit canonicality. Binary search visits only the relevant children. Failed cache fills invalidate the evicted slot rather than leaving old trusted metadata attached to replacement bytes.

An accessed live record is restricted to the trusted generation extent, hashed, decoded, checked against the original cold-record shape/numeric-width and probability-partition contract, checked against exact typed cell family and signed-magnitude payload census and re-encoded to the identical canonical compact bytes. Known absent and unseen legal descriptors are separate query results. The generation-bound monotone negative filter may skip unseen keys only under a previously audited publisher's trusted digest; a positive filter lookup still performs the authenticated tree search. The reader verifies scalar observation legality, **not** full solver Catalog/History source authorization nor independent rederivation of the stored policy from regrets. The parent [page-index study](role-full52-authenticated-page-index-study.md) independently audits the complete tree, row state, generation updates and filter construction.

## Actual historical trace

The original T32â€“T47 generation frames, immutable pages, exact historical compact backing and query plans are authenticated against the committed parent packet. Each source-frozen validation mode executes six main native processes (three seeds Ã— plain/filter), two scope/absence success controls, and ten exact refusal cases. The independent Python implementation reconstructs the native output bytes and all deterministic read/census receipts for each call; output includes the exact known descriptor bytes and accessed compact records, not merely a digest. All actual request and stdout/stderr bytes, observed process exits and exact before/after artifact path and byte inventories are retained.

| Seed | Stage queries per mode | Plain page reads / bytes | Filter page reads / bytes | Filter skipped / false positive | Live records / bytes (both) |
|---|---:|---:|---:|---:|---:|
| Zero | 330 | 72 / 189,248 | 38 / 85,632 | 304 / 6 | 20 / 2,324 |
| Ascending | 317 | 72 / 179,056 | 35 / 69,352 | 303 / 5 | 9 / 1,545 |
| FF | 293 | 85 / 213,736 | 42 / 81,536 | 269 / 4 | 20 / 2,996 |

Every main case opens sixteen 1,160-byte generation frames (18,560 bytes). The maximum observed lookup depth is three, with at most eight cached pages. On these read-only traces the filter reduces logical page-read bytes by approximately 55%, 61% and 62%, respectively, with byte-identical query results and no record-read reduction. These are deterministic requested object bytes, **not elapsed I/O, CPU, or throughput measurements**. The parent reference's actual combined lookup/update path did not reduce page bytes with this filter because ensuing upserts still touched the pages; neither experiment justifies an integrated-training speed claim. Filter occupancy/saturation at realistic row counts remains unknown.

The controls refuse corrupted accessed child/root/generation/filter/live row, wrong trusted digest, missing accessed child, reauthenticated truncated extent, reauthenticated duplicate leaf, noncanonical packed-key extent and old request version. A root-only open with a corrupted off-path child succeeds by design: selective authentication is not a full backing proof. A separate valid known-absent/unseen case demonstrates the distinction. Every refusal exits 2, with empty proof stdout, exact named stderr and unchanged artifacts. The initial exploratory compiler error (argument-dependent lookup ambiguity) and exploratory wrapper limitations are preserved; only the authenticated strict build is admitted.

## Reproducibility and scope

Both source-frozen matrices at `fdedb5b889e067a0e385a9f98ce01f756856d620` completed with exact matching reports (SHA-256 `44ffeec41335de51bdf14ca77d06e879c5b0de903cb79a1f15e0619ed826d703`), empty outer stderr and 36 actual observed native exits. The preserved report authenticates 197 source/dependency files, including the ten-file strict native build closure.

[Original strict native build and paired exact matrix](../benchmarks/results/role-full52-authenticated-page-reader-native-v1/manifest.json).

Replay the saved process evidence without invoking a native trainer or an archived executable:

    python -B -m scripts.replay_role_full52_authenticated_page_reader_native
    python -B -O -m scripts.replay_role_full52_authenticated_page_reader_native

The native reader does not scan the complete backing on open. Its externally supplied trusted identity is not an automatic current-generation discovery mechanism. The parent page-index model's balanced tree bounds rely on its audited publisher and complete offline audits. The reader does not provide an exclusive writer, native batched COW updates, atomic root promotion, append segment publication, crash or power-loss recovery, or native training admission. A next gate must construct the immutable successor pages natively, verify the exact generation bytes and policies independently against historical updates, and separately exercise the process-level publication and recovery contract. These are necessary to replace the monolithic descriptor owner, not sufficient to resolve realistic whole-game chance coverage, learning quality or arithmetic lifetime.

Both saved replays exited successfully with identical 9,469-byte output (SHA-256 `3ba5475b8e84594357761b2dc0ceae8a93b25a2f0bdebbb802a7087af60f6b13`) and empty stderr. [Original saved replay receipts](../benchmarks/results/role-full52-authenticated-page-reader-native-replay-v1/manifest.json).

The [subsequent native staged COW writer](role-full52-authenticated-page-cow-native.md) constructs the exact historical successor pages and append bytes without modifying the predecessor; official publication and shared-reader/owner integration are still separate.
