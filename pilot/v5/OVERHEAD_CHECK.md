# Scheduler and tracing precheck

Executed v5overhead.FO71 on the existing WSL HDFS lab. Twelve paired rounds, 4 dose/cache combinations, both tracing modes, 96 batches of 24 requests (2,304 byte-verified reads). Same 24 taxi-derived target-aligned positions within each round and condition pair. Condition order shuffled, tracing order alternated. One warmed EC client. Each trial evicts target block pages and optionally preloads them. The off condition removes the probes and trace instance entirely. The on condition includes batch, get_pages, io_schedule, scheduler switches and mapped-device BIO events. No separate JMX agent runs. All traced requests match the target inode and unique DataXceiver thread; trace buffer counts matched and kprobe profiles showed zero missed returns. Delay reset to zero. This is diagnostic, not the V5 main study.

## Tracing effect
Numbers are medians of twelve trial medians (ms), paired delta is median of per-round on-minus-off median.

| Dose/cache | Off | On | Paired delta | Off p95 | On p95 |
|---|---:|---:|---:|---:|---:|
| 0 cold | .615 | .378 | -.141 | .948 | .708 |
| 0 hot | .412 | .424 | .014 | .674 | .594 |
| 10 cold | 4.339 | 6.914 | .066 | 19.137 | 19.261 |
| 10 hot | .405 | .394 | -.084 | .654 | .677 |

The p95 paired delta range at 10 ms cold was -3.595 to +3.770 ms. The zero-dose cold median shift exceeds the planned 0.1 ms tolerance in magnitude. Negative measured effects do not prove acceleration. Short batches and cache sensitivity create substantial variation; the tracing overhead is not yet bounded to the pre-specified tolerance. Use a separate untraced performance arm, sampled mechanism tracing and longer paired overhead tests before main collection.

## Scheduler
Direct instrumentation at folio_wait_bit_common remains unsupported on this WSL build. The substitute io_schedule entry/return probes work. Pair sched_switch events to reconstruct off-CPU intervals for the DataXceiver thread matched by requested block inode and index. Sum interval overlaps within each client request, including D-state intervals, and independently pair io_schedule calls. These measures overlap and must not be added. D-state denotes uninterruptible scheduler sleep; io_schedule elapsed includes scheduling and wake-up effects. Neither measures the exact internal folio wait function alone.

For cold 10 ms first-hit requests in the traced sample: 147 fast and 60 slow. Median off-CPU, D-state, and io_schedule durations were 0.181, 0, 0 ms for fast requests and 14.577, 14.465, 14.470 ms for slow requests. All 60 slow requests and 2 fast requests showed io_schedule activity. Together with previous readiness flags, this supports actual kernel I/O-associated blocking. These statistics are conditional/descriptive, not independently randomized hit categories. The short test cannot fully separate folio-specific waits from other storage work in the same thread.

Files: reads.csv, scheduler.csv, numbered traces/profiles, before/after placement, map, btf.txt. Run overhead_report.py to reconstruct results. The main experiment has not begun.
