# Expanded T56 native walk profiling

The [cold Stage marker study](role-proof11-t56-stage-lease-mark.md) missed its speed gate on the expanded 56-transition fixture. This study measures the underlying native phases on that same fixture. Both strict MSVC builds use the baseline Stage path and preserve the exact trajectory. The timed build records the inclusive walk and final export. The diagnostic build uses the same numerical path, with its observer disabled or with ten ordered timestamps per transition. Its separate work and memory reservation fits the existing numerical caps.

One warm-up and twelve measured three-call blocks ran for each of the three fixed seeds. Each mode appears four times in every measured order position per seed. All 117 original exits reproduce the independently verified T56 transcript, physical append file and spool, including the 108 measured calls. Five malformed observer frames refuse. Final policy export is measured separately from the walk.

| Observer comparison | Pooled paired median | Pooled cap | Per-seed cap | Verdict |
|---|---:|---:|---:|---|
| Disabled vs. timed | 1.00124 | 1.05 | 1.10 | Pass |
| Active vs. disabled | 1.02524 | 1.05 | 1.10 | Pass |
| Active vs. timed | 1.00290 | 1.10 | 1.15 | Pass |

The qualified timing shares sum each measured observer-marked interval and divide by measured inclusive walk time. The direct medians below come from the separate timed build on the same fixture.

| Seed | Direct walk median (ms) | Direct export median (ms) | Stage | Traversal | Commit | Raw serialization |
|---|---:|---:|---:|---:|---:|---:|
| Zero | 21.940 | 5.366 | 28.8% | 26.0% | 23.7% | 15.8% |
| Ascending | 37.384 | 11.533 | 35.4% | 26.0% | 17.3% | 17.0% |
| FF | 27.612 | 6.719 | 33.4% | 25.5% | 19.1% | 16.9% |

Stage remains the largest measured phase on each seed. The measured interval includes conversion of packed regrets, role validation and the numerical Store path. The paired Stage-marker miss and the earlier fine-observer overhead miss leave a targeted subdivision of Stage necessary before choosing a narrower implementation change. Commit and traversal also account for substantial portions of the walk. The observed times apply to this Windows host and finite fixture.

[Original evidence](../benchmarks/results/role-proof11-t56-walk-diagnostic-v1/manifest.json). Replay with `python -B -m scripts.replay_role_proof11_t56_profile` and repeat with `-O`. For fresh measurements, build the `timed` and `profile` variants with `scripts.build_role_proof11_t56_profile` and pass the executables and a fresh sibling output directory to `scripts.run_role_proof11_t56_profile`.

Both [saved replays](../benchmarks/results/role-proof11-t56-walk-diagnostic-replay-v1/normal.stdout) passed with byte-identical reports. Each authenticates 117 original native exits and independently reconstructs the observer gates and phase shares.
