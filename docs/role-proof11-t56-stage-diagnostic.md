# Expanded T56 Stage row profiling

The [expanded walk profile](role-proof11-t56-walk-diagnostic.md) measured Stage as the largest native walk phase. This study samples the exact Stage path within the same three T56 trajectories. It measures unpacking, role checks, Store setup and prior-record decode, raw-input checks, the numerical update, and backing and publication. The last interval includes record encoding, the cold owner Stage call, and final row bookkeeping.

The two strict Windows/MSVC builds use the baseline numerical path. The measured comparison uses a timed-only build, an instrumented build with the observer disabled, and the instrumented build with sampling active. Each of three seeds runs one warm-up and 12 balanced blocks. All 117 actual native calls reproduce the independently verified transcript, backing file and spool. Six malformed timing frames refuse. The diagnostic reservation fits the existing training limits.

The observer selects one row in eight at a rotating offset based on transition index. The verifier reconstructs each selected row's address, action width, prior record status and update type from the authenticated numerical frames. It checks ordered nonoverlapping intervals inside the inclusive walk. The study observes 460 selected visits and 5,520 measured observations across the repeats.

| Observer comparison | Pooled paired ratio | Pooled cap | Per-seed cap | Outcome |
|---|---:|---:|---:|---|
| Disabled / timed | 0.98966 | 1.05 | 1.10 | Pass |
| Sampled / disabled | 1.00270 | 1.05 | 1.10 | Pass |
| Sampled / timed | 0.99901 | 1.10 | 1.15 | Pass |

The exact full traces contain 2,268 average-only visits, including 1,768 without a prior numeric record, out of 3,651 Stage visits. Only 13 visits carry neither a regret update nor an average update. The table reports medians in microseconds over measured average-only visits without a prior record.

| Seed | Full average-only visits | Sampled visits without prior record | Whole row | Unpack | Role checks | Store setup and decode | Raw checks | Numerical update | Backing and publication |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Zero | 591 | 50 | 4.1 | 0.6 | 0.2 | 0.3 | 0.3 | 0.5 | 2.1 |
| Ascending | 953 | 90 | 4.2 | 0.6 | 0.2 | 0.3 | 0.3 | 0.5 | 2.2 |
| FF | 724 | 80 | 3.2 | 0.5 | 0.2 | 0.2 | 0.2 | 0.4 | 1.5 |

Backing and publication is also the largest median interval for the sampled average-only visits with a prior record, at 2.0–2.45 microseconds across seeds. The medians describe selected intervals on this host. The backing interval combines several operations, and an isolated paired change is needed to measure savings from the encoder.

The [original packet](../benchmarks/results/role-proof11-t56-stage-diagnostic-v1/manifest.json) includes source-bound builds and actual process receipts. Run `python -B -m scripts.replay_role_proof11_t56_stage_profile` and repeat with `-O`. For fresh runs, build the `timed` and `profile` variants with `scripts.build_role_proof11_t56_stage_profile` and pass both executable paths and a fresh sibling output directory to `scripts.run_role_proof11_t56_stage_profile`.

Both [saved replays](../benchmarks/results/role-proof11-t56-stage-diagnostic-replay-v1/normal.stdout) passed with byte-identical reports. Each authenticates 117 original native exits and independently reconstructs the clock observations, per-class timings and observer gates.
