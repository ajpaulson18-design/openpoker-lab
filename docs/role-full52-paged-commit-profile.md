# Native certified paged training phase profile

This study measures the bounded T32–T48 continuation on the three independently verified seeds. It starts from the same whole-game History, exact Q52 policies, and certified storage as the [native paged trainer](role-full52-paged-training.md). Two strict builds use the same committed source and compiler. One records only inclusive walk duration. The other can run with its recorder disabled or active. The study creates both builds outside the checkout.

Twelve measured blocks per seed balance the six execution orders of the three modes. One extra block per seed is used as a warmup. All 117 native processes reproduced the exact independent transcript, page and row suffixes, generation frames, and certificates. The active recorder partitions each of the 16 worlds into 20 disjoint intervals. The checker verifies all marks and reconciles their durations with inclusive walk time.

| Observer comparison | Pooled median paired ratio | Per-seed median paired ratios | Result |
|---|---:|---|---|
| Disabled / inclusive timer | 0.954 | 0.942, 0.983, 0.940 | Pass |
| Active / disabled | 1.026 | 1.115, 1.048, 0.949 | Miss |
| Active / inclusive timer | 0.997 | 1.062, 1.037, 0.919 | Pass |

The maximum per-seed active/disabled ratio was 1.10. The zero seed's 1.115 ratio makes the internal phase attribution provisional. On the active captures, these were the median shares of inclusive walk time by seed.

| Phase | Zero | Ascending | FF |
|---|---:|---:|---:|
| Copy-on-write page reconstruction | 40.7% | 41.6% | 44.2% |
| Sampled traversal | 24.0% | 23.0% | 24.1% |
| Stage | 12.6% | 12.2% | 10.8% |
| Validate changed rows at commit | 4.5% | 4.5% | 3.9% |
| Build certificate | 4.0% | 4.0% | 3.6% |
| Write certificate | 1.1% | 1.2% | 1.1% |

The copy-on-write interval includes loading and validating old pages, merging sorted descriptors, checking constructed pages, hashing, and appending their serialized bytes. The profile identifies the largest inclusive interval on this fixture. It leaves the individual costs inside that interval unresolved. The [earlier Stage profile](role-proof11-t56-stage-diagnostic.md) measured a different trainer and remains relevant to numerical update work on that path.

## Matched page-change comparison

The comparison used the inclusive timer alone and the same twelve balanced blocks per seed. One candidate reuses the digest computed over a newly constructed page's bytes. Structural validation still checks the page extent, ordered keys, child or record bounds, and complete aggregate. Reads from storage still recompute the digest and check it against the trusted reference. The second candidate keeps the file position at the end of the suffix between consecutive appends and seeks again after a suffix read.

| Candidate | Median paired walk ratio | Walk pairs faster | Median paired whole-process ratio | Outcome |
|---|---:|---:|---:|---|
| Compute one digest per new page | 0.919 | 25/36 | 1.007 | Pass |
| Retain append position | 0.969 | 21/36 | 0.976 | Miss |

The predeclared gates required a pooled walk ratio at most 0.95, every seed's walk ratio at most 1.05, at least 24 faster pairs, and a whole-process ratio at most 1.02. The three per-seed walk ratios for one digest were 0.915, 0.988 and 0.896. The append-position candidate exceeded the per-seed gate for the zero seed with a ratio of 1.071. Both candidates reproduced the full saved training trace and authenticated suffixes on every run. The append-position build used 16 additional owner bytes within the existing bound. Each build refused the same corrupted prior root.

The integrated paged owner uses one digest per constructed page. The independent training and publication checks produced the original byte-identical report in both Python modes, with 120 native process exits per run. The 8.1% median reduction applies to the timed native walk on this host and fixture. The whole-process measurement was essentially flat. This work covers local continuation costs under the existing caps. The [eleven-card forecast](native-dyadic-storage-census.md#compiled-eleven-card-forecast) covers a different exhaustive workload and retains its compute admission limits.

[Measured phase shares and acceptance gates](../benchmarks/results/role-full52-paged-training-v1/certified-paged-cow-measurements.json) and [raw source, build, and process evidence](../benchmarks/results/role-full52-paged-training-v1/certified-paged-cow-process-evidence.zip).

Run the saved-only reader with the normal and optimized Python modes.

    python -B -m scripts.replay_role_full52_paged_cow_measurements
    python -B -O -m scripts.replay_role_full52_paged_cow_measurements

Fresh native timing uses the overlay scripts at the two source revisions recorded in the archive. The phase profile starts at revision a3b033e and the candidate comparison at revision 424801e. Both runners take the unpacked normal directory from the [certified training evidence](../benchmarks/results/role-full52-paged-training-v1/certified-publication-process-evidence.zip) and a fresh sibling output directory.
