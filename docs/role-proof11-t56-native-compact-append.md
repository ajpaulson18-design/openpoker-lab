# Exact native compact append backing on expanded T56

The [compact append reference](role-proof11-t56-compact-append-reference.md) established exact variable-length framing for the expanded eleven-card game. The native trainer now has a named compact append target alongside the fixed-width comparison target. Its distinct request and receipt version keeps corresponding calls explicit.

Each directory entry holds the published offset and length and a separate pending span. The compact owner packs and expands within a fixed record buffer. Before commit, it checks the pending records form a contiguous tail beyond the last published extent. Promotion follows a successful flush and extent check. Lookup retains the previous row view throughout the pending epoch. The frame preserves exact signed regret, averaging and Q52 values and reconstructs the original fixed-width row for Store validation. The existing file and metadata ceilings remain the admission bounds. The native study charges the conservative fixed record work envelope. Each presence scan examines at most 256 field bytes. Pack and expansion move at most 256 present field bytes and restore omitted fields and padding in the same fixed buffer. The modeled reservation allocates twelve fixed-record byte passes for validation and framing, four maximum-frame passes for physical transfer, and the existing 512-unit fixed term. The total fits the existing per-record charge.

Three strict Windows/MSVC builds completed the corrected matrix. The first compact trainer and standalone control builds stopped on a strict byte-fill conversion warning. The packet preserves those failures and the corrected build provenance.

All 78 measured or warm-up training calls reproduced the independent exact numerical and physical expectations. The compact transcript matches every fixed numerical field after accounting for the new format tags and independently reconstructed physical byte counters. Eight reduced-quota calls reproduce the expected private tails and first refusals. Sixteen request refusals include both directions of the format boundary. One standalone native control process checks malformed framing, frozen visibility before commit, exact publication and export, a real short read after truncation, and an injected short pending write. That last control writes 17 bytes of a frame and confirms that the published extent still points to the prior row.

| Seed | Fixed append bytes | Compact append bytes | Fixed live bytes | Compact live bytes | Median paired walk ratio |
|---|---:|---:|---:|---:|---:|
| Zero | 280,016 | 107,122 | 203,056 | 69,078 | 1.06139 |
| Ascending | 451,104 | 170,708 | 372,368 | 129,450 | 0.94113 |
| FF | 345,728 | 135,560 | 261,368 | 89,563 | 0.96989 |
| Total | 1,076,848 | 413,390 | 836,792 | 288,091 | |

The measured native files are 61.6% smaller in aggregate. Bytes transferred by the owner’s read calls match the append byte totals on these traces, with 3,638 reads across the distinct trajectories in each variant. These counters measure bytes at the file interface. The current rows occupy 65.6% fewer encoded bytes across the final snapshots.

The predeclared speed gate requires a pooled paired ratio at most 0.95, at least two seeds at or below 0.95 and every seed at or below 1.05. The pooled paired ratio was 0.96818, with 21 of 36 pairs faster. The candidate misses the speed gate and stays opt-in. Final export was timed separately. The measured outcome covers these traces on the Windows host. The experiment verifies physical storage and leaves the archived saved-policy quality result as the evidence for this fixture.

The independent physical ledger counts lookup hits and final export reads separately. The [subsequent prospective proof](role-proof11-t56-shared-reads-reference.md) establishes the shared bound and required native publication guard. This run uses the existing conservative read reservation.

The [evidence packet](../benchmarks/results/role-proof11-t56-native-compact-append-v1/manifest.json) retains all 103 original native exits, the independently checked physical files and the original strict build failures. Verify it with `python -B -m scripts.replay_role_proof11_t56_native_compact_append` and repeat with `-O`. Fresh reproduction builds the `fixed`, `compact` and `controls` variants in `scripts.build_role_proof11_t56_compact_append`, then passes the three executables and a fresh sibling output directory to `scripts.run_role_proof11_t56_compact_append`.

Both [saved replays](../benchmarks/results/role-proof11-t56-native-compact-append-replay-v1/normal.stdout) passed with byte-identical reports. Each authenticates 103 original process exits and the two first strict build failures, reconstructing the physical output, refusal tails and timing gate from saved evidence.

A fresh [legacy two-bank regression](../benchmarks/results/role-proof11-t56-native-compact-append-replay-v1/legacy-regression/result.json) passes all eight native calls and reproduces 96 independently verified legacy storage transitions.
