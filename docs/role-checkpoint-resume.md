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

## Reproduction

From a committed checkout, build the dedicated executable with a C++20 compiler. Use the same source for the normal and optimized reference runs. Supply fresh output paths as siblings of the repository, and append `.exe` to the executable path on Windows.

```sh
python -B -m scripts.build_role_checkpoint_resume --output-dir ../resume-build
python -B -m scripts.run_role_checkpoint_resume_matrix ../resume-build/native-role-checkpoint-resume ../resume-normal
python -O -B -m scripts.run_role_checkpoint_resume_matrix ../resume-build/native-role-checkpoint-resume ../resume-optimized
```

The matrix checks both continued roots, the physical draws, all raw row operations and ticket choices, the complete cumulative policy, and the counted work. It compares against the retained independent uninterrupted trajectory. The refusal cases cover digest binding, request geometry, absolute-epoch overflow, and malformed checkpoint data detected after earlier rows have been staged. The experiment measures continuation correctness on the fixed template. Convergence, exploitability, and broader NLHE capacity require separate evidence.
