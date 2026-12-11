# Native shared physical-read reservation on expanded T56

The [prospective shared-read proof](role-proof11-t56-shared-reads-reference.md) establishes the fresh-owner terminal-export inequality. The native implementation now enforces it in the compact append owner. The named request and receipt use the OPLR9I11 and OPLR9E11 format identifiers.

Admission requires compact append ownership, a single lookup per staged row and exactly one terminal export. Before publishing, the owner checks that cumulative physical lookup hits plus projected visible rows fit its cumulative lookup calls. Before terminal export it reconciles hits with physical reads and checks the remaining read allowance against the full published row census. Each read retains its individual cap before I/O. Unsupported configurations fail before file creation.

The two strict native builds and the independently verified normal and optimized matrices completed all 34 original native process exits. Each matrix reproduces all 168 distinct T56 transitions across the three seeds. The only complete-wire changes from the verified compact version are the format identifiers and independently computed reservation fields. Each compact physical backing is byte-exact. The independent controller also reconstructs four reduced-quota refusals and nine request refusals, including both earlier wire versions.

| Seed | Physical reads | Lookup allowance used | Compact bytes read |
|---|---:|---:|---:|
| Zero | 946 | 950 | 107,122 |
| Ascending | 1,524 | 1,526 | 170,708 |
| FF | 1,168 | 1,175 | 135,560 |

The native reservation now allows 1,600 physical read operations across the full run, compared with the prior conservative 3,200. The modeled cold work falls from 29,051,648 to 20,654,848 units. The combined component forecast is 66,477,552 and the total forecast is 200,779,744. The existing model's caps admit these quantities. The modeled release is 8,396,800 work units.

The standalone control saturates four physical reads exactly over two epochs and verifies the full terminal export. It rejects four unsupported configurations before file creation, twice rejects publication beyond lookup credits, rejects an early export before I/O, and verifies actual short-read and partial-write failures with the prior published extent intact. The private physical files match the independent reference.

The study establishes exact reservation and training parity within this finite domain. Its timing evidence comes from the separate [compact backing experiment](role-proof11-t56-native-compact-append.md). Quality of these reproduced policies is covered by the earlier [exact T56 saved-policy evaluation](role-proof11-t56-native-quality.md), including the unmet target.

[Evidence packet](../benchmarks/results/role-proof11-t56-native-shared-reads-v1/manifest.json). Replay with `python -B -m scripts.replay_role_proof11_t56_native_shared_reads` and repeat with `-O`. The fresh native matrix uses the `trainer` and `controls` variants of `scripts.build_role_proof11_t56_shared_reads` and `scripts.run_role_proof11_t56_shared_reads`.

Both [saved replays](../benchmarks/results/role-proof11-t56-native-shared-reads-replay-v1/normal.stdout) passed with byte-identical reports. Each authenticates all 34 actual native exits and independently reconstructs the exact reservation, complete training output and refusal controls.
