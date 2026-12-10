# Native staged immutable full52 page construction

The native reader established selective authentication of historical full52 sparse rows without loading the entire descriptor index. This experiment adds native ordered batched copy-on-write construction of successor pages, exact appended record segments, and authenticated generation frames. It acts on independently reconstructed actual T32-to-T48 Stage changes. It is **not a different trainer, a writer lock, atomic publication, or a quality/capacity promotion**.

## Contract and architecture

The input is a named bounded request, one immutable prior generation directory, and a fresh isolated sibling staging directory. The prior supplies the externally trusted T32 generation identity, the original compact backing prefix and only the reachable authenticated predecessor page objects. Each of at most sixteen next epochs supplies sorted unique canonical descriptor changes and the exact contiguous compact append bytes in their original append-offset order. The capacity remains at 1,600 descriptors, 8 MiB row backing, 64 changes per epoch, and 400 changes per process. The fixture caps are unchanged; the request and proof buffers are separate capped harness storage.

The constructor authenticates the prior generation frame and root and checks the prior backing extent, not the complete original backing or every off-path leaf. Every new/staged live row must have a contiguous exact append offset and size, the correct domain-separated digest, exact descriptor/numeric width, canonical compact re-encoding, and matching typed family/payload census. Changing the shape of an already indexed key is refused. The writer recursively groups changes by original child key ranges, merges ordered leaf entries, and writes balanced immutable pages. Untouched child references are preserved; exact existing page content is reused without overwriting it. Each successor frame binds the exact new root, epoch, cumulative row extent and monotone descriptor filter. The independently audited prior supplies the full original Catalog/History authorization, not the scalar writer itself.

The fixed owner including its eight raw 4 KiB cache slots is compile-time bounded to 48 KiB. Recursive scratch is separately bounded: at most four active page levels, 94 merged leaf entries and 96 merged references per branch (the actual maxima are much smaller). These are structural/logical bounds, not complete process memory or allocation measurements. The old and new owners never keep the complete descriptor table resident in the native page-index primitive.

## Historical numerical and object evidence

For each of the three actual full52 seeds, the independent reference reconstructs all sixteen Stage transitions from the saved native predecessor and original exact sampled walk; it audits the full original and each successor's descriptors, row numerics, aggregate, tree shape and all membership-filter bits. The native probe then reproduces the exact raw successor page objects, 16 immutable row append segments and 16 generation frames, plus every page/update receipt, without altering any original predecessor artifact.

| Seed | Changed descriptors across 16 epochs | Live appended records | Append bytes | New page objects | New page bytes | Update-only page reads / bytes | Peak merged leaf / branch |
|---|---:|---:|---:|---:|---:|---:|---:|
| Zero | 330 | 330 | 36,826 | 99 | 234,760 | 72 / 189,248 | 51 / 33 |
| Ascending | 317 | 314 | 34,730 | 95 | 223,448 | 72 / 179,056 | 57 / 33 |
| FF | 293 | 293 | 31,813 | 107 | 253,432 | 85 / 213,736 | 47 / 29 |

The observed maximum update depth was three. The native data exactly equal the [previous independent batched page-index model](role-full52-authenticated-page-index-study.md), which measured approximately 86–88% fewer new page bytes than applying each row as a separate COW update. This staged native probe does not repeat the per-row writer as a timing baseline. Its counts are exact logical page/object/record activity, not OS throughput. The same pages are needed by the preceding Stage lookups, so the integrated future owner should share the cache and must be measured rather than simply adding or promoting the isolated reader's filter gains.

The named controls include old request version, duplicate update, trailing bytes, wrong trust/extent, corrupted predecessor root, first/later corrupt segment, noncontiguous append offset, independently reauthenticated wrong row census, changed existing descriptor shape and a preexisting staging directory. A later segment refusal preserves the earlier completed isolated generation exactly and does not create a new generation frame. A deduplicated known-absent identity update writes no new page objects and produces the exact unchanged root with an empty row segment. A corrupted unread *live* predecessor row deliberately does not prevent this isolated construction; an independent full predecessor audit refuses it. This distinguishes selective construction from complete prior authentication.

## Evidence and limits

Both frozen matrices at commit `92f1e3551117d16918109c60ee8c885675bd62ce` exited zero with empty outer stderr and byte-identical reports (SHA-256 `4442faca9aac2422875d05207e377583c6714abe70c5d87c9eeb4a21cf98aea5`). Each has 17 actual native exits, five success cases and twelve refusals. The run inventory binds 199 source/dependency files, including the eleven-file native build closure.

[Original native staged COW matrices](../benchmarks/results/role-full52-authenticated-page-cow-native-v1/manifest.json).

Reconstruct the saved process evidence without running any historical executable:

    python -B -m scripts.replay_role_full52_authenticated_page_cow_native
    python -B -O -m scripts.replay_role_full52_authenticated_page_cow_native

No writer lock or atomic publication was attempted. The staging directory is isolated, not authoritative, and can contain previous complete staged generations or unreferenced new page objects after failure; no official pointer is changed. Its content-addressed one-file-per-page representation makes correctness and deduplication easy to inspect but would produce impractical file fan-out at large row counts. Consequently, the next architecture gate should model and independently validate a packed immutable-prefix page log with address-and-hash-bound references and an authenticated pair of page/record extents, before adding exclusive writer and atomic publication/recovery. This avoids turning the V1 experimental object layout into a production filesystem design. Actual integrated native training, broader chance coverage and exploitability quality remain distinct requirements.

Both saved-only reconstructions exited zero with identical 11296-byte proof reports (SHA-256 `84eb46a3e51a8d4c732f74d24fa1686c0a66307e6e0cb1d250bc1da0437e8c5c`) and empty stderr. [Original saved replay receipts](../benchmarks/results/role-full52-authenticated-page-cow-native-replay-v1/manifest.json).
