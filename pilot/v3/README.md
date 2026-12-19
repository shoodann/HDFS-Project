# V3 — Access locality on HDFS

This pilot reuses V2's 192 MiB files and five DataNodes. It isolates address reuse at two closed-loop concurrency levels. Each trace requests 512 aligned pages of 64 KiB (32 MiB logical) between 129 and 192 MiB. The 1,008-page window stays inside one RF3 block. No request crosses an EC cell. DN5 holds EC data index 2. The RF3 reader explicitly prefers DN5 by sorting the cached locations. The first two EC cells use other nodes. Thus exposure differs between policies. Compare delay effects within each policy.

## Traces

- Uniform samples pages with replacement. Zipf uses exponent 1.2, with ranks randomly assigned to pages per round. The more popular pages may land on different DataNodes. Both draw from the same shuffled mapping.
- PyArrow 26.0.1 projected distance and fare from four uncompressed int64 columns in 120 row groups of 16,384 rows. The fields contain seeded random bits, with no real passenger records. The reader recorded 241 byte ranges including metadata. Intersecting 64 KiB pages are replayed in order, including repeated pages. Each round uses a different cyclic starting point. The trace is mapped onto the same binary file as the other workloads. Report service times for these pages. End-to-end query cost, compression, real selectivity and decoding remain open questions.

## Protocol

Six seeded rounds each shuffle 12 policy × pattern × concurrency combinations. The two delay settings stay adjacent and reverse order every round. One warmed client issues requests with one or eight workers sharing a positioned input stream. Eight workers can reorder dispatch. The timer covers readFully. The driver checks all bytes after each read. Logical throughput includes verification and recording between the earliest start and latest completion. Page-cache eviction is advisory before each trial. Loop backing, a shared VM, Java codec, a single rack, short runs and JIT effects limit interpretation.

In results, reads.csv contains monotonic timings. stats stores paired device snapshots per trial and time stores wall-clock brackets. Use those brackets for coarse alignment with metrics.jsonl. Many runs are shorter than one second. JMX samples cannot isolate these runs. io counts include readahead, checksums and filesystem activity. Device reads are not cache misses. The summary reports medians of six run metrics. Delta is the median of the six within-round differences, with extrema and positive counts. Each run p99 relies on about five upper-tail observations. Prefer p95. Use the round as the replication unit.

## Reproduction

Use the HDFS-Pilot shell with V2 data mounted and five workers live. Keep the shell open. Preserve old results before rerunning. The frozen input directory suffices. To regenerate traces from the Windows project root, run pilot/v3/trace.py with Python 3.12 and PyArrow 26.0.1. From the Linux project root run bash pilot/v3/run.sh then python3 pilot/v3/report.py. The script restores zero delay on exit. Verify the mapping and placement after every run. Raw records can be identified by round_policy_pattern_workers_delay. Keep injected and observed delay distinct.
