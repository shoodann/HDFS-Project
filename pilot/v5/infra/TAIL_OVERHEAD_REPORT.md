# V5 tail-latency tracing overhead validation

## Protocol

Executed run v5tail.irTf (12 paired rounds, nominal delay 0 and 10 ms, cold-assigned EC, one synchronous reader, same target DN5). 3 modes: off, minimal (first folio lookup count/flags, io_schedule, sched_switch) and full (all returned batch fields, get_pages, wait hooks, io_schedule, sched_switch, mapped-device BIO). The minimal trace does not measure all 16 page readiness; the full trace remains necessary for whole-range diagnostic evidence. These are tracefs kprobes with kernel event filters, not an eBPF implementation. CPU affinity applied to the client (0–3), DN5 threads (4–7) and existing other daemons (8–19). Newly created threads inherit affinity from their parent; interrupt/worker CPUs and physical cores are not isolated. Guest still shares host backing resources.

Each round has 9 batches × 192 requests per dose/mode, 1,728 per round and 20,736 per dose/mode. 124,416 checksum-verified reads; 648 batches. Same address order within pairs, advisory eviction before each batch, trial order uses each of the six permutations twice across rounds. Dose order shuffled. All six groups had mean pre-residency below 0.1/16 pages per read, equal to displayed precision within dose. Individual batch requests can become ready through readahead; this is a cold assignment, not a guarantee of every lookup missing. Trial setup, tracing initialization and eviction excluded from request latency. No JMX monitor in this experiment. Primary tolerance was ±5% on paired p99 relative difference; intervals from 10,000 paired-round bootstrap samples of median percent changes. A descriptive empirical acceptance criterion, not a powered population equivalence study.

All 82,944 traced requests matched a unique DataXceiver thread on the target inode and index, no trace buffer overwrites (entries count checked) and zero missed kretprobes on collected profiles. /pilot fsck HEALTHY before and after; delay returned to zero. No production workload claims.

## p99 results

Values in ms show medians of 12 round p99 estimates; relative effect is median of paired round percentage changes, not the ratio of aggregated medians.

| Nominal delay | Tracing mode | Off p99 | Traced p99 | Paired effect | 95% CI | ±5% criterion |
|---|---|---:|---:|---:|---|---|
| 0 | minimal | .573 | .485 | -12.239% | [-15.357,-3.851]% | fail |
| 0 | full | .573 | .573 | +2.305% | [-2.905,+6.589]% | fail |
| 10 | minimal | 20.027 | 20.023 | -.020% | [-.128,+.045]% | pass |
| 10 | full | 20.027 | 20.032 | +.025% | [-.029,+.086]% | pass |

Negative healthy p99 shift indicates observer effect and/or scheduling state changes, not reliable acceleration. No post-hoc tolerance expansion. The delayed tail is dominated by calibrated injected I/O latency, reducing *relative* measurement effects. Full tracing still increases median latency ~9.7–9.9% and minimal tracing median impact remains near 2–3% with intervals within ±5% for this workload. See effects.csv for complete p50/p95/p99 and logical throughput statistics.

## Decision
The tail overhead problem is bounded in the cold-assigned slow EC workload for the measured p99 and mode configurations; the healthy arm fails the same equivalence test. Use untraced performance data as authoritative across every primary condition. Use minimal tracing for targeted mechanism runs and full tracing for page-level diagnostic subsets. Provide paired untraced controls at each new offered rate and platform. No claim of tracing neutrality at scale; relative p99 acceptance in slow case does not imply no absolute overhead. Larger data, independent hosts, real query, natural/hedged RF3 and degraded EC remain unresolved.

Data and reproducibility: v5tail.irTf/reads.csv, round_summary.csv, effects.csv, 432 numbered raw traces and profiles, map, affinity metadata, before/after fsck. Scripts tail_overhead.sh, tail_overhead.py, tail_probe.py, tail_report.py. To rerun, provision all five volumes with symmetric.sh before setup.sh, run tail_overhead.sh, execute tail_report.py on its printed fresh run directory. CPU affinity uses the currently available 20 logical CPUs, adapt and document for other hosts. Analysis excludes no complete matched reads. Trace flags and kernel BTF match existing WSL build; exact folio wait routine not probed. Main V5 experiment still pending.
