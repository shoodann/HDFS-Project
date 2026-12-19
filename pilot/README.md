# HDFS-Pilot | First paired run

From PowerShell in the project root open a persistent shell with `wsl -d HDFS-Pilot -u root`. Use the installed JDK 17 and verified Hadoop 3.5.0. Keep the session open. If the six daemons are stopped, run `bash pilot/setup.sh` once per cold start. Check `ps -C java` first. Open http://localhost:19001 while running. Run `bash pilot/pair.sh` for a new pair. Stop with `runuser -u hdfslab -- bash pilot/lab.sh stop`. The delay is restored to zero on normal exit. Verify with `dmsetup table hdfs_pilot_dn5`. New runs stay in /home/hdfslab/hdfs-lab/run-* inside WSL. Copy each complete directory before analysis. Never initialize the existing volume again.

## Evidence and interpretation

Run 1797587108 used zero added delay. Run 1797587162 used 10 ms on DN5. See pair.log and after.log in results. Calibration used O_DIRECT on a separate file on the same mapped volume. The 0/10/0 ms settings gave medians 0.031/15.986/0.062 ms. Loop backing and timer granularity limit interpretation. Only DN5 has the loop mapping. Keep that asymmetry in every comparison.

Each policy stored the same seeded 192 MiB binary payload. The driver verifies every 64 KiB response. RF3 replays EC-relative offsets. Its shape labels refer to nominal EC boundaries. Within each policy, 2,000 reads at 100/s reused just 64 stripes. Cache eviction is advisory and repeated offsets quickly warm the cache. The first EC write warned about parity placement. Pre-read and final fsck show five live fragments with data on ports 19103, 19102 and 19105. The cluster has one rack and uses Java fallback. One pair in fixed order cannot establish a causal effect.

| Policy and shape | p99 at zero (ms) | p99 at 10 (ms) |
|---|---:|---:|
| RF3 within | 9.310 | 4.020 |
| RF3 crossing | 5.389 | 6.729 |
| EC within | 5.343 | 17.367 |
| EC crossing | 13.841 | 20.153 |

Each run has placement.log, per-request CSV, summary.csv, seconds.csv, metrics.jsonl and joined.csv. Scheduled-to-end latency includes queueing. Timings use monotonic deltas and an epoch anchor. Align JMX and /proc samples approximately. Counter columns in joined.csv are interval differences. Divide by seconds for rates. Windows can straddle requests. Use metrics.jsonl to inspect collection cost and missing samples. First inspect counts and scatter plots before calculating correlations. Shared trends, JVM startup and cache warming can drive both variables. Avoid pooling policies or treating seconds as independent replications.

The fixed-run analyze.py assumes DN5 owns data cell 3, verified for these two runs only. Of 753 planned DN5 reads, 9 exceeded 10 ms at baseline and 46 under injection. Among 1,247 other EC reads the counts were 11 and 10. Planned contact does not establish physical I/O. Across 19 windows with at least 90 scheduled requests per condition, dm-0 recorded 86 and 122 reads for EC and zero for RF3 in both runs. RF3 is an unexposed control here. Recheck placement and ensure actual target reads before comparing redundancy policies. Repeat with fresh ranges, randomized order, tracing overhead controls and multiple targets. No production generalization.

For a second workload, capture actual byte ranges from a Parquet reader scanning selected columns of a public taxi trip dataset. Replay those offsets with matched byte counts and document schema, predicates, row groups, source and checksum. At HDFS level, access geometry and reuse determine the experiment. Content matters through encoding, compression and application access patterns.
