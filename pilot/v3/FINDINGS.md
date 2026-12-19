# V3 pilot findings

All 73,728 timed reads passed verification across 144 trials. All trials recorded mapped-device read activity. The initial and final placement port lists matched. The injected delay was reset to zero. See README.md for the protocol.

| Workload | EC readers | Baseline p95 ms | Delayed p95 ms | Paired increase ms | Delayed MiB/s | DN5 device reads, delayed |
|---|---:|---:|---:|---:|---:|---:|
| Uniform | 1 | 0.627 | 19.150 | 18.535 | 14.062 | 123.5 |
| Zipf | 1 | 0.531 | 15.930 | 15.390 | 32.001 | 51 |
| Parquet replay | 1 | 0.644 | 19.979 | 19.320 | 12.025 | 167.5 |
| Uniform | 8 | 1.415 | 17.877 | 16.354 | 114.927 | 123.5 |
| Zipf | 8 | 1.696 | 14.945 | 13.154 | 251.607 | 51 |
| Parquet replay | 8 | 1.744 | 18.657 | 16.620 | 95.939 | 161.5 |

Values summarize six rounds per cell. All 72 matched comparisons across both policies showed higher p95 with delay. For one EC reader, planned target counts were similar under uniform and Zipf access (160.5 and 157.5 per 512). The median device counts differed substantially (123.5 and 51). Zipf reuse is consistent with fewer device accesses. Actual hits were not instrumented. Under forced RF3, one-reader Zipf increased delayed throughput from the uniform workload's 4.698 to 12.030 MiB/s while delayed p95 stayed near 20 ms. A p95 alone hides large differences in the fraction of slow requests. Compare over10_10 in results/summary.csv.

For the next test, match unique page counts and planned DN5 exposure, then permute access order while preserving frequencies. This would separate concentration from ordering. Repeat with client endpoint tracing, default replication selection, multiple targets and longer open-loop arrivals. Avoid extrapolating the measured throughput to independent physical disks.
