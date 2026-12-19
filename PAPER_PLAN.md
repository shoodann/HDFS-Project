# When Does a Slow DataNode Affect a Read?
## A controlled study of tail latency in erasure-coded HDFS

**Status** — Research protocol for two students. No runs, reservations, results or venue commitments exist yet. All numbers below are design choices or cost scenarios. The instructor accepted the broad project scope. The correspondence makes measurement the primary goal and an intervention optional. Keep the correspondence private.

## 1. Question and proposed contribution

A DataNode can keep sending heartbeats while its storage responds slowly. A client reading a range may never need that node. Even if the range needs it, cached data may bypass the slow device. A cluster-wide p99 hides both distinctions. We will measure the time by which 99% of scheduled reads have completed successfully, including time waiting at the client.

**RQ1.** How does one delayed storage path change the p99 of 64 KiB positioned reads under three-copy replication (RF3) and Reed–Solomon RS(3,2), at the same offered request rate?

**RQ2.** Within RS(3,2), does moving the same 64 KiB range across a 1 MiB cell boundary change the slowdown penalty? Does the answer depend on whether the delayed node owns requested data, unrequested data or parity?

**RQ3.** How much of the observed penalty is consistent with increased exposure to the delayed node, and how much remains among reads with the same exposure? Does it change under higher load?

The candidate contribution is a reproducible HDFS benchmark that links logical byte ranges to placement, observed client contacts and device activity. It tests whether exposure alone explains changes in the tail. A second contribution would be a bounded recommendation about request alignment, only if it survives held-out trials. We cannot claim discovery of stragglers, a new code or a production fix.

**Competing explanations.** More contacted nodes may increase the chance of waiting for a slow one. Splitting a request may instead reduce work per node and allow parallel transfers. A shared queue can slow even unexposed reads. A warm cache can eliminate device effects. These predictions can all fail. Report direction, magnitude and uncertainty.

## 2. Evidence and prior work

Keys refer to [the BibTeX library](references/library.bib). Use [the manifest](references/manifest.tsv) to locate originals.

| Key and passage | What it supports | Boundary for our paper |
|---|---|---|
| hdfs, II.A–C, III.A–B, IV.C | The client obtains locations and reads from DataNodes. Placement affects access. DFSIO summarizes throughput and NNThroughput exercises metadata operations. | Neither benchmark yields our scheduled range-read distribution. The historical replicated design cannot specify modern EC behavior. |
| limits, file count, heartbeats, block reports and operation benchmarks | File count and internal traffic consume NameNode resources. Liveness and request speed are separate observations. | Hold file count fixed, reuse open streams and log NameNode load. Do not import historical capacity rules. |
| pan, §§2–5 and bibliography | Introductory taxonomy of coordination, consistency and storage systems. | Reading aid only. Several references, including [3] and [4], concern sentiment analysis. Exclude from technical evidence. |
| gunawi, FAST 2018 | Production evidence motivates partial performance faults. | An injected constant delay emulates one symptom. It cannot estimate real failure incidence. |
| okapi, OSDI 2025, especially Fig. 13 | Striping geometry already has measured throughput and tail effects. | Keep the code and stripe width fixed. Change range offset within the same group and pair it with a storage intervention. |
| less, FAST 2026 | Repair I/O volume and seek count matter on HDFS. | Separate background reconstruction from live foreground reads. Avoid using repair speed as evidence of normal read latency. |
| hubspot, engineering report, Nov. 2026 | HBase on EC HDFS already motivated racing slow reads against reconstruction. | Industry evidence, not peer review. Do not claim hedging is new or assume that patch exists in our build. |
| ec and delay | Policy names and Linux block delay semantics. | Record actual release, kernel, configuration and validation logs. |

**Novelty gate before spending.** Repeat searches in DBLP, ACM DL, IEEE Xplore and USENIX for “HDFS striped positional read straggler”, “erasure coded tail latency alignment”, “slow disk parity hedged read” and “fail-slow storage fault injection”. Follow citations to and from Okapi and the HubSpot implementation. Log query, date, candidate, workload, version, intervention, exposure tracing and exclusion reason. The current targeted scan does not establish priority. If another study covers this matrix, frame a version-specific replication and test a new cache or load interaction. If no meaningful extension survives, seek instructor review before expanding.

## 3. Resources and procurement

1. **Local pilot.** Use WSL2 or a Linux workstation to test configuration, file integrity, trace generation and parsing. Run five separate DataNode processes with unique endpoints and directories. Shared hardware makes this a functional test only. Check whether device mapper is available before planning injection.
2. **First choice for measurements.** Ask the department for seven Linux hosts on a private switch, five comparable workers with dedicated scratch devices, one NameNode and one independent load generator. Request administrator support for isolated device mapping, a two-hour pilot and two repeatable booking windows. Suggested minimum per host is 4 logical CPUs, 8 GiB RAM, 60 GiB free scratch per worker and 1 Gb/s networking. Measure actual limits. A second NIC or faster link helps if the pilot saturates the client.
3. **Rental fallback.** Quote seven matching VMs in one region with private networking. Verify quotas, block mapping rights, image, disk capacity and placement before booking all seven. A VM is a logical node. Physical host separation and independent disks remain unknown unless guaranteed. Record CPU steal, storage throttling and provider limits. Avoid claims about physical SSDs or CPU microarchitecture from VMs.
4. **Cost model.** The June 2026 German Hetzner adjustment table [price] listed CX33 at EUR 0.0162/h excluding IPv4, including German VAT. At that historical rate seven instances cost EUR 0.1134/h, EUR 2.72 for 24 h or EUR 5.44 for 48 h before extras. This is a scenario, not a current Turkish quote. Recheck checkout price, taxes, volumes, addresses, traffic and quota. Record a screenshot and estimate total = seven times hours times instance rate plus all extras. Suggested ceiling EUR 20 pending approval. Rent nothing until confirmed. Export data, verify hashes and delete rented resources including volumes after use.

**Fallback decision.** If only two physical hosts are available, isolate the client on one and run the services on the other. Label the study a shared-host pilot. If storage injection cannot be verified, defer storage claims. Network delay would answer a different question.

## 4. Build and verify the testbed

- Pin Apache Hadoop 3.5.0, JDK 17 and one Linux image. Save package checksums, Java flags, kernel, CPU model, memory, device model, mount options, network speed, topology, EC codec and native-library status. Use a private network with restricted access. Keep YARN, Spark and MapReduce out of the timed path.
- Start one NameNode and five DataNodes, one data volume each. Keep OS, logs and NameNode state off the injected path. Synchronize clocks and log offset. Measure durations with the client's monotonic clock.
- Create two empty directories on a disposable cluster. Enable RS-3-2-1024k and set it on the EC directory **before writing**. Set the other directory to replication and write with replication factor 3. Use 128 MiB blocks. Record effective settings, retry and timeout values, slow-node avoidance, hedging and client pool sizes. Verify each file. Do not assume defaults.
- Generate 64 deterministic, incompressible 512 MiB files per policy, with identical bytes and filenames. Each set is 32 GiB logical. Approximate combined payload is 149.3 GiB before checksums and imbalance. Verify free space and block distribution. Restrict timed offsets to full stripes in the first complete 384 MiB EC group per file. Check for incomplete blocks and placement changes.
- Save the output of the following checks before and after every block of trials. Capture internal block indices via the version-matched Java client if the CLI omits them. A group-level location list alone cannot identify the requested cell.

~~~sh
hadoop version
hadoop checknative -a
hdfs dfsadmin -report
hdfs ec -listPolicies
hdfs ec -getPolicy -path /study/ec
hdfs fsck /study -files -blocks -locations
~~~

### Storage intervention

Use Linux dm-delay on a **dedicated disposable scratch volume** on the target DataNode. Have the lab administrator confirm the device identity and mapping. Never operate on the system disk. Keep the same mapping in both conditions. Configure read delay only, initially 0 and 10 ms, with writes unchanged. Change mappings between runs while idle, outside the timer. Check the active table. A delay applies to block I/O and can overlap across operations. It is not a fixed addition to an HDFS read.

Before loading HDFS, use a separate scratch file with fio direct random reads, 64 KiB, queue depth one, 30 seconds per setting. Compare device completion distributions at zero, delay and restored zero. Verify the unaffected node too. Require a clear shift at the target, a return toward baseline and no I/O errors. During HDFS runs verify physical reads using device counters. Reject the injection setup if reads never reach the mapper. A short repeated hot-range trial is a cache control. Increase the working set or use fresh ranges if caching dominates. Never flush caches globally on shared machines.

A valid fail-slow run requires live heartbeats, no node loss, stable placement and a verified device intervention. Log retries and timeouts as outcomes. Separate runs with re-replication or a dead node into an incident appendix. Preserve all logs.

## 5. Workload and instrumentation

**Driver.** Build a small Java harness using FSDataInputStream.readFully(position, buffer). Pre-open files with a bounded pool and reuse buffers. Exclude setup, log stream acquisition separately, and use identical concurrency limits for both policies. Start with 16 workers. Validate deterministic bytes outside timed sections. Freeze code and settings after pilot.

**Trace.** Let C = 1 MiB, L = 64 KiB and B be the start of a full 3C stripe. Sample a boundary b = B+C or B+2C. Read L bytes at b−L (left), b−L/2 (crossing) or b (right). Each trace uses equal numbers of left/right cases for the within-cell comparison. Randomize file and stripe order. Avoid HDFS block boundaries in RF3. Replay identical offsets in both policies. Do not immediately repeat overlapping reads. Assign distinct stripe sets to shapes within a run and rotate assignments across repetitions. A smaller paired replay on fresh cache states checks residual placement imbalance.

**Exposure.** Save a group-to-internal-index-to-host map before each run. Mark planned exposure when a requested data cell maps to the target. Parity ownership alone does not imply a read. For RF3, membership in the replica set does not establish which copy served the read. For a validation sample, trace client block-reader creation and reuse, endpoint, byte range, request ID and retries, including asynchronous workers. Check against per-host traffic and data transfer logs. Compare tracing on/off. Verify that splitting behaves as predicted. If attribution fails, report only planned EC exposure and aggregate RF3 results. Never classify reads by their latency.

**Load.** Generate arrivals independently of completion using seeded exponential gaps. Record scheduled, dispatched and completed timestamps. Use a bounded queue and log rejected arrivals. Start at 25 reads/s, double during healthy pilots, then refine. Define sustainable rate as the highest tested rate with at least 99% delivered, no rising queue across the final three equal time windows and no failures. Use 30% and 70% of the lower healthy capacity across both layouts and policies. Freeze the same absolute rates for comparisons. A slow condition that overloads is an outcome. Do not quietly reduce its rate.

**Matrix.** Each run contains both shapes in a randomized 50/50 mix. The mixture is a diagnostic workload. It does not represent customer traffic.

| Factor | Main settings |
|---|---|
| Policy | RF3, RS-3-2-1024k |
| Added read delay | 0, 10 ms |
| Offered load | Low, high |
| Matched blocks | 10, each of five target nodes twice with independent seeds |
| Total | 8 runs per block, 80 runs |

Randomize cell order within each block with balanced healthy-first and slow-first pairs. Keep target labels even at zero delay. Warm up 60 s on separate ranges, measure at least 180 s and allow at least 30 s for drain and recovery. Start only after queues settle. Use a common duration per rate of max(180, ceil(40000 / rate)) seconds for about 20,000 scheduled reads per shape. At 100 and 300 reads/s the main matrix takes about 8.44 hours including warm-up and minimum drain. Budget additional time for calibration and resets. Recalculate after pilot. When short on time, cut optional diagnostics first, then retain a single load with all ten blocks. Label fewer than five blocks exploratory.

### Records and quality checks

| File under runs/<run_id>/ | Fields or sampling |
|---|---|
| config.json | Commit, hosts, target, policy, delay, rate, seed, placement hash, clock offset, start and stop |
| requests.csv.gz | ID, file, offset, length, shape, planned role, observed contacts if known, scheduled/start/end ns, bytes, retry count, status and error |
| nodes/ | Per-second iostat -x, pidstat, vmstat, NIC bytes and retransmits, CPU steal, JVM GC and DataNode/NameNode JMX. Save raw counter names and units. |
| checks/ | fio calibration, mapper table, fsck, heartbeat reports, driver log, GC log and verification hashes |
| summary.json | Counts, throughput, quantiles, queue delay, failures, exclusions and reason |

Write locally during the run and collect afterward over SSH. Check unique IDs, timestamps, planned = completed + failed + rejected + outstanding, byte counts and hashes. Keep raw data immutable. Separate pilot and main directories. Version scripts for provisioning, trace generation, collection and analysis. Publish synthetic traces and sanitized logs only.

## 6. Analysis and ablation

**Primary endpoint.** For each block, policy and load compute the 99th percentile from scheduled arrival to successful completion across the fixed mixture. Count unresolved reads as beyond the observation deadline. If fewer than 99% succeed by the common deadline, report p99 as unresolved with the completion fraction. Also show success-only service time, queue wait, p50, p95, achieved MiB/s and error rates. Do not replace failures with a convenient latency.

At high load the primary contrast in milliseconds is

~~~text
[p99(EC, slow) − p99(EC, healthy)]
− [p99(RF3, slow) − p99(RF3, healthy)].
~~~

Report all paired points and the median block contrast. Recompute contrasts inside 10,000 paired block bootstrap resamples for descriptive 95% intervals. Show sensitivity to leaving each target out. Ten blocks share five hosts and one cluster. Intervals describe repeatability on this system. Do not treat thousands of requests as independent machines. If a pair is unresolved, show that cell and compare fractions meeting a fixed pilot-defined deadline across all blocks.

**Mechanism checks.** Repeat the contrast within EC for crossing versus within-cell reads. Compare planned exposure fractions, then conditional distributions. Reweight empirical conditional CDFs to the same exposure mix before extracting p99. Never average percentiles. Restrict to shared support and report missing strata. Mark subgroup p99 exploratory below 10,000 successful reads per stratum per run. Post-treatment contact patterns are descriptive. Use precomputed placement for primary stratification.

| Control | What it tests | What would weaken our explanation |
|---|---|---|
| Zero delay with identical mapping | Baseline split cost | Same crossing penalty in both states |
| Target holds parity only | Shared contention or extra client reads | Similar slowdown without target data access |
| Warm repeated ranges vs fresh ranges | Cache bypass of device delay | No actual device reads in either condition |
| Low vs high load and dispatch delay | Client queue amplification | Tail shift appears only before dispatch |
| Trace disabled vs enabled | Observer overhead | Instrumentation changes the conclusion |

Call this section **Controlled Comparisons and Sensitivity Analysis**. Without a new algorithm there is no component to remove. If time remains, test an alignment-aware batching rule only for applications free to choose their read boundaries. Keep useful bytes identical, count extra bytes and calls, compare to unmodified reads and disable each added component separately on held-out seeds. Drop this extension if it changes application semantics.

## 7. IEEE manuscript map

Use the supplied IEEEtran conference template. Aim for 14–18 compiled pages including references. Treat 25 pages as the internal ceiling and 30 as an absolute outer limit. A selected conference's shorter limit takes precedence. No venue has been selected.

| Section and approximate pages | Subsections and writing instructions | Evidence |
|---|---|---|
| Abstract and Index Terms (0.4) | State problem, intervention, primary comparison, measured estimate with uncertainty and one limitation. Write last. | Main contrast only |
| I. Introduction (1.2) | A live but slow server. Why a range matters. RQs and contributions. Explain p99 in ordinary English. | One 64 KiB example |
| II. Background (1.5) | Replicated read path. EC groups and cells. Cache and device path. Explain why parity may stay idle. | Fig. 1 byte offsets to hosts |
| III. Related Work (1.5) | HDFS scalability. Fail-slow evidence. Striping and tail latency. Repair versus live reads. Hedging. | Table I prior work by workload and intervention |
| IV. Research Questions and Design (1.2) | Competing predictions. Exposure definitions. Matched contrasts and scope. | Fig. 2 placement and request shapes |
| V. Experimental Setup (2.4) | Hardware and software. Dataset. Injection validation. Load generator. Timing and quality gates. | Tables II–III configuration and matrix |
| VI. Results (3) | Validation first. RQ1 paired penalty. RQ2 geometry. RQ3 exposure and load. Include null and adverse outcomes. | Fig. 3 calibration, Fig. 4 paired differences, Fig. 5 conditional latency curves |
| VII. Controlled Comparisons and Sensitivity Analysis (1.5) | Cache, parity, dispatch and tracing controls. Add actual ablation only if a method exists. | Table IV sample sizes and control effects |
| VIII. Discussion and Takeaways (1) | Which explanations survived? State when conclusions apply and the observed cost of any recommendation. | Link each takeaway to a plot |
| IX. Threats to Validity (0.8) | VM sharing, five workers, one code, constant delay, cache state, synthetic mix, client implementation and limited repetitions. | List unresolved alternatives |
| X. Conclusion (0.4) | Answer the RQs within scope. Identify one follow-up experiment. | No new numbers |
| References and artifact note (1.5) | IEEE numeric citations, versions, hashes and reproducibility link when approved. | BibTeX and sanitized manifest |

If space is tight, merge II–III, combine VII–IX, move commands to the artifact and preserve the intervention check and uncertainty. Keep the original template as a backup. Upload the working TeX and references/library.bib to Overleaf. Compile with pdfLaTeX and BibTeX. Verify author order, anonymization, page limit and unresolved citations before submission.

## 8. Execution schedule and reviewer checks

Assume six working weeks, subject to the actual deadline. Student A owns deployment and storage validation. Student B owns the driver and analysis. Each independently reproduces one run from the other's instructions.

| Week | Deliverable and decision |
|---|---|
| 1 | Complete nearest-work matrix, venue shortlist and resource request. Build local functional cluster. |
| 2 | Validate offsets, delay, actual contacts and cache behavior. Stop if no device effect is measurable. |
| 3 | Calibrate rates, estimate runtime, freeze protocol and scripts. Draft I–V. |
| 4 | Execute randomized blocks. Verify backups and run accounting before releasing machines. |
| 5 | Analyze paired data, controls and exclusions. Write VI–IX. Repeat only documented invalid trials. |
| 6 | Independent rerun, figures, abstract, bibliography audit and IEEE build. |

**Reviewer challenges addressed in this revision**

- “The result is obvious.” Compare equal-sized requests, account for healthy split cost and test whether exposure standardization removes the penalty. If it does, report the simpler explanation.
- “RF3 has different redundancy and disk use.” Compare practical configurations at equal logical load. Do not claim equal durability or isolate coding CPU cost. The within-EC comparison is the cleaner mechanism test.
- “The delayed disk may never be read.” Require device activity and calibration. Keep planned placement distinct from actual contacts.
- “The driver hides overload.” Retain scheduled timestamps, missed arrivals and failures. Report throughput together with latency.
- “This is too large for one term.” Protect the main paired experiment. Remove optional mitigation, additional delay levels and second load in that order.
- “A benchmark alone may be insufficient.” A publication claim requires reproducible insight beyond an aggregate slowdown. If evidence supports only replication, present it honestly as such.

**Release rule.** Each numerical sentence must trace to a figure or table, analysis commit and raw run IDs. Record deviations before looking at replacement runs. Keep source keys stable. Verify titles, author lists, DOI resolution and archived versions again at submission. Keep private email, credentials and billing records outside the public artifact.
