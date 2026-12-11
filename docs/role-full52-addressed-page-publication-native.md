# Native addressed-page exclusive publication and process-crash recovery

The [native V2 shared-cache addressed page log](role-full52-addressed-page-log-native.md) reproduces exact historical page and row append suffixes and generation frames, but its staging directory has no authoritative current pointer. This opt-in local process-level experiment supplies that distinct gate. It consumes the exact committed native and independent V2 historical T32-to-T34 artifacts; it does not perform a new poker training iteration, admit a larger game or change any original learning policy.

## Publication contract

A named isolated directory contains immutable-prefix `pages.bin` and `rows.bin`, the exact 360-byte `current.bin` generation frame, a persistent `writer.lock` file and an optional uncommitted `current.next` candidate. A cooperating writer must acquire the **actual OS-exclusive lock** before authenticating, recovering or publishing. Windows uses a native file handle with zero sharing; POSIX uses nonblocking exclusive `flock`. The lock filename's existence is not lock ownership.

A caller supplies the expected current game/profile/seed, epoch and trusted generation digest. The writer refuses wrong current or candidate identities, short committed extents and a corrupted accessed root. It authenticates the exact current root, not the complete old backing. The exact successor must bind the current digest, both prior extents, both next extents and domain-separated delta digests. Every new page is parsed and authenticated with its physical address; each new nonroot page must be singly referenced by a later appended parent, the last new page must be the exact successor root, and every new compact row must be referenced exactly once in a contiguous append inventory and pass the original exact numeric/shape/census/roundtrip checks. Before publication, the native verifier also invokes the original durable-training census contract (integer total average mass, positive-regret policy support and neutral fallback) and independently recomputes the exact Q52 regret quantizer for every new row using the existing bounded legacy kernel. Referenced old child pages are checked locally. A no-new-page candidate may only retain the exact old root. All of this still relies on an audited trusted publisher for the old global solver identity; self-rehashing a candidate is not general permission to change prior policy.

Only after authenticating the current generation and candidate does recovery discard uncommitted physical tails beyond the trusted extents and the bounded named stale pointer file. Missing committed bytes or an invalid stale artifact refuse before truncation. The writer appends rows and pages with native file writes and flushes, writes and flushes the exact new pointer candidate, then replaces the current pointer within the same directory under the lock. Windows uses `MoveFileExW` with replace/write-through flags; POSIX uses rename followed by a directory fsync. These explicit platform operations are tested at process boundaries, not a claim about sudden physical power-loss behavior, hardware caches, network filesystems, noncooperating writers or hostile rollback.

## Actual observed process boundaries

Each of the three seeds uses its independently audited native T32 predecessor and exact T33 successor, with the actual subsequent T34 transition available for continuation. On each normal publication the complete new state and unchanged old generation are independently audited.

| Seed | Initial epoch transition | Row bytes appended / new records | Page bytes appended / new pages | Locally validated old child reads | Exact quantizer work |
|---|---|---:|---:|---:|---:|
| Zero | 32→33 | 4,069 / 37 | 16,288 / 5 | 25 | 20,796 |
| Ascending | 32→33 | 3,147 / 27 | 14,880 / 5 | 25 | 15,032 |
| FF | 32→33 | 589 / 5 | 13,480 / 7 | 32 | 2,632 |

The exact quantizer uses a separate fixed reduce-only 64-row × 12,000 work bound with the unchanged arithmetic, not a training resource-cap adjustment. These deterministic work charges and the additional old-child reads are part of this exact publication validation, not a free computational gain. Publication is a one-epoch bounded staging contract (at most 128 new 4 KiB pages and 64 new compact records), independent of the existing 1,600-descriptor and separate 8 MiB row/page extents. No larger solver admission or elapsed-throughput claim follows.

For every seed the native executable deliberately terminates the real process without destructor cleanup at each of eight fixed points. The original raw state is preserved at the exit, then a separate fresh native recovery process and another actual continuation process operate on that **same directory**:

| Failpoint | Observed boundary | Trusted current after process exit |
|---|---|---|
| 1 | After current/candidate validation and recovery | Old |
| 2 | Partial row append | Old |
| 3 | Complete flushed row append | Old |
| 4 | Partial page append | Old |
| 5 | Complete flushed row and page append | Old |
| 6 | Fully written/flushed temporary next pointer | Old |
| 7 | Immediately after native pointer replacement | New |
| 8 | After the platform pointer-publication barrier | New |

Crash exits are 91–98, with no partial proof stdout. Before pointer replacement, recovery truncates exactly the uncommitted row/page suffix and removes only the named stale candidate under the lock; publication can then repeat the exact T32→T33 transition. After replacement, recovery preserves the complete T33 generation and it continues the exact T33→T34 transition. The stored final page/row bytes, current frame and old prefix match the independent expected state; prior complete roots and numerics remain independently auditable.

The actual two-process lock control observes the holder live before and after the contender runs; the contender refuses with the exact busy message, no authoritative data changes, and the holder exits normally only after an explicit release byte. A subsequent separate process publishes successfully although the lock file persists. The sixteen refusal cases include stale current trust, incorrect game/profile/seed, missing committed data, current-pointer/root corruption, bad/rehashed candidate deltas, unreferenced appended page/row bytes, and an invalid stale temporary file. Two additional fully reauthenticated new-record adversaries preserve the original descriptor and physical extent, reconstruct every affected page hash and the root/delta/frame chain, but inject either a nonintegral total average mass or a one-unit incorrect Q52 distribution among the same positive-regret support. Both must be refused even though the basic compact partition and metadata checks pass. A bad candidate must not cause even preexisting uncommitted tails to be truncated.

Additional success controls recover a deliberately retained partial row/page suffix and bounded stale candidate, publish a zero-delta unchanged-root identity generation, and explicitly demonstrate selective prior authentication: a zero-delta update can carry an unread corrupted old child forward because the current root alone does not prove its entire subtree; the independent full predecessor audit refuses it. This scope limit is preserved rather than hidden.

## Evidence and remaining admission

Both Windows matrices used strict native sources at `96ea89de43c7feeb6e59dbc9ae4afa6173c7b4b2` and exited zero with empty stderr. Each mode preserved 98 actual native exits and produced the identical report (SHA-256 `1980ce6a406b9936e8e8e560d48c79ca5a0f49f8115eac15e3c1561e96ab20aa`).

[Original source-frozen local process publication matrices](../benchmarks/results/role-full52-addressed-page-publication-native-v1/manifest.json).

Replay all original process evidence without executing any historical binary:

    python -B -m scripts.replay_role_full52_addressed_page_publication_native
    python -B -O -m scripts.replay_role_full52_addressed_page_publication_native

This is **process-crash recovery against an externally trusted current frame**, not automatic recovery of an unknown or maliciously rewritten trust anchor. Actual concurrent immutable-root readers, crashes inside the recovery operation itself, persistent-generation discovery, larger/live solver admission, storage retention/compaction and physical power-loss tests remain separate gates. The next native integration must replace the old whole-directory restored-shape/census admission with a distinct verified root-trusted path that preserves the exact Catalog/History authority for previously trusted state, validates every newly inserted or accessed row against that same whole-game contract, and retains the independent complete audit. The original solver's full prior admission, exact arithmetic lifetime, chance coverage and saved-policy quality gates are unchanged.

The two saved independent reconstructions each exited zero with empty stderr. Their 40,278-byte reports match exactly (SHA-256 `c06103d52a33ff12a049925a36b5201e5bebec4f9b7d90f4d98391f24accbef2`) and verify all 196 original native exits. [Saved replay receipts](../benchmarks/results/role-full52-addressed-page-publication-native-replay-v1/manifest.json).
