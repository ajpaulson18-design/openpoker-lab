# Native role checkpoint continuation

This research target loads a verified two-epoch strategy for the fixed full52 betting template and runs two more native epochs. The four epochs share the same action rules, range profile, absolute seed schedule, and full-history row identity. Two predecessors are independently retained in the [checkpoint image study](role-checkpoint-image.md) and the [split reference](role-checkpoint-split-reference.md).

## Request and state

The executable takes a request file and a separately supplied, lowercase BLAKE2b-256 digest. A caller establishes that expected digest after authenticating the saved T2 checkpoint and its seed, profile, and absolute epoch. The digest binds all request bytes, including the checkpoint image. A caller that supplies its own unverified image and digest has established only that the request arrived intact.

The request is `OPLRRI01` followed by four little-endian 64-bit fields for version, profile, initial absolute epoch, and image byte length, followed by the 32-byte seed and the `OPLRCP01` image. Version 1 supports profiles 0 and 1, with initial epochs from zero through $2^{64}-5$. The continuation draws from initial epoch plus two and plus three. It accepts at most 86,256 request bytes.

The sparse strategy store stages imported rows in its own pending storage. The decoder rederives visible history, holding legality, the authorized action menu, and the exact regret-matching policy under the new Catalog. Once the full image passes validation, the Store swaps in the complete state. A failure closes the Store and discards the pending strategy. The calling executable keeps the reconstructing Catalog and History private for the lifetime of the operation.

Each new epoch reads the same frozen pre-epoch policy for both targets. It retains full signed regrets in units of $2^{-365}$ and averages in units of $2^{-52}$. The four-epoch cumulative state allows 372 regret magnitude bits and 55 average bits. The two local commits use the existing native walk and sparse update owner. The final `OPLRCP02` record carries the four-epoch image, with the same original holding, public-history, and menu identity fields as the input. The retained row order can differ because the continuation rebuilds its own Catalog.

## Resource model

The [menu census](role-menu-bounds.md) bounds each joint world by 203 distinct rows, 546 slots, and 129 action tickets. The continuation reserves 406 rows and 1,092 slots for import and a cumulative 812 rows and 2,184 slots for both local commits. The output may contain the two new raw walks and the final image, up to 288,504 bytes.

The forecast includes the request digest, image decoding, Catalog lookups, full-history replay, exact quantization, Store staging, and complete export. The existing whole-request and component ceilings apply. The numeric forecasts use modeled work and logical entries. They require runtime evidence for any claim about elapsed time or physical memory.

| Reservation | Modeled amount | Existing ceiling |
| --- | ---: | ---: |
| Complete work | 137,973,404 | 500,000,000 |
| Complete logical entries | 843,990 | 2,000,000 |
| Complete modeled payload bits | 56,896,676 | 1,073,741,824 |
| Catalog work | 17,403,664 | 42,000,000 |
| History work | 5,441,792 | 42,000,000 |
| Prepared Chance work | 43,715,840 | 110,000,000 |
| Store, quantizer and role facade work | 17,068,704 | 75,000,000 |
| Parent work | 5,347,244 | 115,000,000 |

## Reproduction

From a committed checkout, build the dedicated executable with a C++20 compiler. Use the same source for the normal and optimized reference runs. Supply fresh output paths as siblings of the repository, and append `.exe` to the executable path on Windows.

```sh
python -B -m scripts.build_role_checkpoint_resume --output-dir ../resume-build
python -B -m scripts.run_role_checkpoint_resume_matrix ../resume-build/native-role-checkpoint-resume ../resume-normal
python -O -B -m scripts.run_role_checkpoint_resume_matrix ../resume-build/native-role-checkpoint-resume ../resume-optimized
```

The Windows build at `c5896ff46d11748cfe1b2d2884908e43463355f1` passed all ten exact continuation cases and fifteen refusals per Python mode. Both modes produced the same report and all 100 binary members byte for byte. The independent verifier checked 12,061 numeric coordinates per mode, covering both continued roots, every visited row's frozen units and raw updates, and the final cumulative regrets, averages and policy. It also verified the physical draws, ticket choices and owner receipts. The largest final image held 187 rows and 478 slots. Refusals cover digest binding, request geometry, absolute-epoch overflow and malformed rows detected after earlier valid rows were staged.

The [immutable packet](../benchmarks/results/role-checkpoint-resume-v1/manifest.json) retains the build, both modes, all 50 native exits and the complete successful and refused requests and responses. Its 1,537-byte manifest has SHA-256 `c797c9f537cb9dfbf7aa77e14b81e5c862a6c5d2b21bd0b8e69b7ed80d239e2f`. The 127 pooled objects occupy 3,854,047 expanded bytes across the archives. The original report SHA-256 is `7c2dd03e656dcbb355ee1afac1774bd2ac2282fad12b25dafe7aec6b575f71f8`.

`python -B -m scripts.replay_role_checkpoint_resume` authenticates the pinned source and original exits, reconstructs the exact requests, and compares the archived native responses to the independent literal math. Normal and optimized saved-only runs at `ad67a9a23e856fb5ee3875fb0afc62d75198db6e` produced the same result with zero native executions. [Replay receipts](../benchmarks/results/role-checkpoint-resume-replay-v1/replay-scope.json)

This establishes continuation correctness for the fixed menu and the retained range profiles. The [uninterrupted native baseline](role-checkpoint-continuous.md) reproduces the same four worlds, updates and cumulative strategy. Convergence and broader NLHE capacity require separate evidence. The [eleven-card exhaustive forecast](native-dyadic-storage-census.md#parent-work-inside-the-eleven-card-forecast) still exceeds admission.
