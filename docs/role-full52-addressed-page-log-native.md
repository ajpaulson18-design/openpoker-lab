# Native shared-cache address-bound packed page log

This native opt-in staging probe consumes the exact independently audited [V2 packed-log handoff](role-full52-addressed-page-log-study.md) and executes the original historical Stage lookup and update schedule with **one** bounded native page cache. It reproduces the complete prior query results, compact records, successor generations and raw page/row append files. It does not execute the original poker training walk or modify the solver's arithmetic, prior policy, chance law, resource admissions or quality gates.

## Native representation

The source uses exact 4 KiB maximum addressed pages, 128-byte leaf entries, 120-byte child references, immutable physical child extents, a 360-byte generation frame, eight raw page cache slots and the original compact numeric record contract. The initial page and row prefixes are opened read-only; the two isolated candidate suffix streams are opened once. A referenced page or live compact record is read by its exact authenticated logical offset and bounded extent, not by a separate content-digest pathname. New page bytes are appended and hashed incrementally; new row segments are exact original compact appends. Existing prefix bytes and previous generation frames are not overwritten. Deduplication reuses an exactly unchanged prior physical page without a global content-location map.

On cache misses the native owner authenticates page identity and canonical local structure, enforces disjoint child key ranges and physical references strictly preceding the parent, and enforces all leaf row extents within the trusted generation. Cache hits rebind the full reference and trusted row extent. Accessed live records and new append records use the original exact compact shape/numeric/payload/roundtrip checks. Newly staged updates are ordered and their existing descriptor shapes are immutable. A trusted root is supplied from the independently audited predecessor; the probe does not convert arbitrary self-authenticated bytes into a trusted solver state or perform a complete predecessor prefix audit.

The fixed owner including cache is compile-time bounded to 48 KiB; recursive COW scratch is bounded separately by four page levels, 94 merged leaf entries and 96 merged branch references. Request/proof buffering, stream allocations, filesystem buffering and actual process RSS are not this bound. The original 1,600 indexed descriptors, separate 8 MiB page and row extents, 64 changes per epoch and 400 changes per process remain the named bounded fixture contract.

## Historical combined native workload

Each seed reproduces sixteen actual T32-to-T48 Stage lookup/update groups. The independent Python witness rederives the exact original changes from the historical V1 successor pages and compact backing, matches the committed full V2 model's paired update plan, roots and append bytes, and audits exact complete state for each epoch.

| Seed | Stage queries | Page reads (prefix / suffix) | Page bytes read | New page writes / bytes | Record reads (prefix / suffix) | Row append bytes |
|---|---:|---:|---:|---:|---:|---:|
| Zero | 330 | 72 (20 / 52) | 194,304 | 99 / 240,032 | 20 (16 / 4) | 36,826 |
| Ascending | 317 | 72 (16 / 56) | 183,896 | 95 / 228,472 | 9 (5 / 4) | 34,730 |
| FF | 293 | 85 (22 / 63) | 219,896 | 107 / 259,768 | 20 (14 / 6) | 31,813 |

Native stream-operation receipts record exactly two page-stream opens, two row-stream opens, one initial-generation frame read and sixteen frame writes per main process; the suffix-read counters establish that later reads actually use the newly staged page/row data. There are sixteen nonempty row-segment writes per main process. These are successful native stream-level operations, **not kernel system-call counts, OS buffering telemetry or elapsed timings**. The earlier V1 representation requires a separate page object path for each miss and newly written page; V2 retains the same logical page counts and incurs the measured small branch-reference byte overhead. No native speed improvement is claimed without a matched timing experiment.

All main cases report max lookup/update depth three, eight cache pages, exact old prefix and new suffix bytes, and identical original row values. An identity upsert of a known-absent descriptor reuses the exact physical root and appends neither page nor row bytes, while writing the next exact generation identity. A separate intended scope success leaves an unread corrupted off-path predecessor child untouched and reproduces the same identity update; the independent full predecessor audit refuses that corruption. This is not a complete prior audit.

The nineteen adverse controls cover old/duplicate/trailing request, wrong trust and game/profile/seed, short physical prefix, corrupt accessed root/child/row, reauthenticated wrong and aliased physical addresses, first and later corrupt row delta, noncontiguous delta, wrong reauthenticated numeric census, changed existing descriptor shape, preexisting staging path and reauthenticated trimmed row extent. Refusals exit 2 with empty proof stdout, exact named stderr and exact expected isolated candidate artifacts. A later delta refusal preserves the earlier exact staged generation rather than publishing it or mutating the prior.

## Evidence and limits

Both source-frozen strict native matrices at `108f6b46fc0615cedc083eb222a874a3b210e840` completed with empty outer stderr and byte-identical reports (SHA-256 `e8ae5841b4c0774efc014bb53a256e24b7fd3abcea7418fb1a017f663ff1499a`). Each mode observed 24 actual native process exits: five success cases and nineteen refusals. The run inventory binds 203 source/dependency files, including the twelve-file native build closure.

[Original strict native combined matrices](../benchmarks/results/role-full52-addressed-page-log-native-v1/manifest.json).

Reconstruct from the saved process evidence without invoking any original executable:

    python -B -m scripts.replay_role_full52_addressed_page_log_native
    python -B -O -m scripts.replay_role_full52_addressed_page_log_native

This probe uses a fresh isolated staging directory; stream flush is not an exclusive writer, an atomic current-generation pointer, an OS durability or power-loss guarantee. The next production gate must bind the current trusted game/arithmetic/History contract and exact prior generation, validate new shapes and aggregate admissions, publish under an actual exclusive writer lock, and exercise real process crash boundaries. The [exclusive publication matrix](role-full52-addressed-page-publication-native.md) now verifies process-level publication and recovery against an externally trusted current generation. The legacy trainer's full restored-shape and full-census admission remains intact. No native trained-policy quality, lifetime extension, broader game admission or timing claim is established by this staged COW/lookup witness.

Both saved independent reconstructions exited zero with identical 14980-byte reports (SHA-256 `c7d2446eba9ab22f95a18228592d5ea6234cd7ffd24d9be6d30c62e0b6fa8609`) and empty stderr. [Original saved replay receipts](../benchmarks/results/role-full52-addressed-page-log-native-replay-v1/manifest.json).
