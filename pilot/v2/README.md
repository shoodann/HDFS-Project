# V2 | Placement-controlled HDFS reads

This single-host diagnostic uses Hadoop 3.5.0 on HDFS-Pilot WSL2 with the existing seeded 192 MiB files. The experimental unit is a paired round. In each of 12 rounds we run both policies at both delay settings. Policy order reverses every round and delay order reverses every two rounds. All four order combinations occur three times. One client JVM warms each stream with 150 reads. Each trial advises Linux to evict only the pilot block files, then reads 21 distinct stripes sequentially in seeded random order and repeats them. The first pass may include cache hits. Each request verifies all 65,536 bytes. Timing uses System.nanoTime around readFully, with one outstanding request. There is no external arrival schedule. V1 end-to-end latency and V2 service times measure different quantities.

## Geometry and attribution

Stripes 43–63 fit entirely within the second RF3 block. Select one range per stripe, rotating assignment across rounds. Relative to the boundary 2 MiB into the stripe, left starts at −64 KiB, crossing at −32 KiB and right at zero. EC left uses DN2, right uses DN5 and crossing spans both according to the saved placement. The RF client uses reflection to prioritize port 19105 in its cached replica list. This is an experimental intervention specific to the client version. The same three offsets all fit within one replicated block. No comparison of default replica selection follows from these trials.

The mapper recorded reads during every trial. Counters span both passes together and cannot identify individual reads. The JSONL stream contains 19 periodic samples over the experiment. Several trials can overlap one sampling interval. Use trial-level disk deltas for attribution and treat JMX as context. Do not infer a per-request CPU correlation from these samples.

## Findings

All 2,016 timed byte comparisons passed. See results/summary.csv for milliseconds, pass 0 (first) and 1 (repeat). Each row contains 84 observations per setting. The paired effect is the median of 12 differences between seven-request trial medians. In every round the EC right and crossing medians increased with delay. The right-hand penalty was 15.413 ms and the crossing penalty 14.755 ms. Higher absolute crossing latency alone cannot establish an additional slowdown penalty. The left control shifted 0.296 ms. RF3 prioritizing DN5 showed roughly 15.7 ms increases across offsets. No repeated read exceeded 10 ms. This is consistent with cache reuse. The fixed pass order also changes JVM and device state. Quantiles pool observations for description only.

## Reproduction

From the project root in a persistent HDFS-Pilot root shell start the stopped cluster with bash pilot/setup.sh. Check five live workers, the pilot mount and saved file placement. Run bash pilot/v2/test.sh then python3 pilot/v2/report.py. Archive results first because the runner replaces its output on success. The shell trap restores zero delay. Inspect results/map, before, after, stats, io.csv, reads.csv and metrics.jsonl. The code assumes this file layout and a trusted local lab. Revalidate the target and cell indices after any placement change.

## Limits and next experiment

All rounds share one machine, one rack, one block group, a Java codec and one loop-backed target. Sequential reads expose device service time, not queue buildup. Eviction is advisory. Pair order balances simple drift but there is no independent cluster replication. The setup compares target-dependent requests. It cannot rank policies for a production workload. Keep natural RF selection as a separate arm, record actual endpoints, take counters at each pass boundary and rotate target hosts. Use a much larger trace with externally scheduled arrivals and multiple independent deployments before drawing p99 conclusions.
