# Native cold owner checkpoint reopening

The compact cold owner now admits batch visits and persistent descriptor capacity independently. The batch plan carries its absolute starting epoch, local transition count and cumulative visit limit. A reopened owner receives a separately trusted BLAKE2b digest over the committed backing prefix and complete sorted snapshot. It revalidates retained records, restores the descriptor directory including absent entries, and appends to the existing file. Numeric bounds use absolute epochs. Read, write and export receipts use the local batch.

The independent native probe admitted 1,600 directory entries with one visit and a 296-byte append reservation. The same process closed and reopened 29 two-transition owners through absolute epoch 58. At epoch 34 it recorded 79,184 work units before final snapshot against a 136,608-unit reservation. Two prior row hits and two terminal exports used four reads. Reopen authenticated 1,617 backing bytes and the outgoing snapshot authenticated 1,715 bytes. Each restored descriptor and each live record was accounted for.

An independent Python implementation reconstructs every compact frame, the full BLAKE2b digest, work receipts and all seven backing artifacts. Fifteen internal refusal checks cover authorization by digest, malformed descriptor or extent, batch limits and injected partial writes. The partial write preserves the committed prefix. Reopening refuses any unexplained suffix. An external generation protocol still needs exclusive ownership, atomic publication and explicit recovery.

The first 32-transition full-deck suit-orbit trainer rerun with the batch macro disabled reproduced the complete prior matrix and all 60 raw native artifacts. The native checkpoint probe uses two synthetic storage keys and average-only updates. The separate literal full-deck split-batch study supplies the independent trajectory target for trainer integration.

## Component forecast for the next full-deck batch

Using the three observed T32 prefix sizes and directory censuses, a prospective 16-transition cold batch with 400 admitted visits and 1,600 persistent entries reserves 15,518,240 to 17,659,904 modeled work units without terminal export. With terminal export the range is 19,812,256 to 23,045,504. These are cold-owner forecasts for the saved input censuses. Full trainer admission still requires composed Store, Catalog, History, chance, seed, output and failure-ledger bounds.

[Original native component and regression evidence](../benchmarks/results/role-cold-durable-batch-native-v1/manifest.json)

Both [saved-only replays](../benchmarks/results/role-cold-durable-batch-native-replay-v1/manifest.json) authenticated all 24 original native processes and reproduced the same independent report.

The cross-platform revision [1721c36](https://github.com/ajpaulson18-design/openpoker-lab/commit/1721c368298ed40ccdc87b2fd4d4fd046bcbfb50) completed 69 successful workflow runs. The [cold owner matrix](https://github.com/ajpaulson18-design/openpoker-lab/actions/runs/47759925517) and the [corrected suit-orbit trainer](https://github.com/ajpaulson18-design/openpoker-lab/actions/runs/47759926117) passed on Ubuntu and Windows.
