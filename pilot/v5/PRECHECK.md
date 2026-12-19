# V5 instrumentation precheck (not main experiment)

## V4 forensic re-analysis
The saved V4 secondary trace (v4.B7Mj) was re-read without running Hadoop. For cold-assigned 10 ms reads with nonempty first lookup, no later empty lookup was observed at an index within the requested 64 KiB range. This does not prove every page was present or ready. The V4 probe records the number of returned folios, not the flags or sizes. For EC, 18/76 slow first-hit requests repeated a lookup at the same index; 0/185 fast first-hit requests did. The median maximum gap between successive observed lookups was 14.7745 ms and 0.002 ms respectively. Pinned RF3 had 23/73 and 0/164 repeated lookups, with median gaps 15.156 and 0.002 ms. See v4_recheck.csv. These are descriptive associations.

## Kernel precheck
The exact WSL kernel is 6.6.87.2-microsoft-standard-WSL2. BTF identifies PG_locked=0, PG_uptodate=3, PG_head=6 and the offsets of flags, index, mapping and batch members. The new batch probe captures each returned folio's index and flags. The parser reads only slots below nr; other slots contain undefined data. The parser rejects large folios. For each aligned requested page, we classify its first observed cache evidence: explicit empty starting-index lookup, nonempty ready, locked not uptodate, unlocked not uptodate, or unobserved. This is not a simultaneous snapshot of all 16 pages at request arrival. Later pages may first be observed after completion of readahead. A non-uptodate locked folio is strong evidence of readiness blocking but not proof of who holds the lock.

The common wait routine folio_wait_bit_common rejected a kprobe registration. The exported folio_wait_bit_killable probe registered but recorded zero calls in this precheck. Therefore we have not measured direct folio wait time. Instead pair filemap_get_pages entry/return on the DataXceiver thread, which measures inclusive elapsed time in the kernel read path. It includes lookup, readahead, scheduling and synchronization. Block BIO queue/complete events on DN5 are corroborating evidence. BIO events are not yet linked to a unique request or exact folio. Probe overhead is still unmeasured.

## Executed check
Directory v5check.zIrR. Two local buffered 64 KiB preads at 10 ms, one evicted and one repeated. Cold latency 15.794 ms, zero resident pages before the read; initial lookup empty; maximum get_pages elapsed 15.721 ms. Repeated read 0.028 ms, all sixteen resident; sixteen ready first-observed pages and maximum get_pages elapsed 0.003 ms.

Then eight small HDFS batches, 24 consecutive selected TLC-derived addresses per batch, two routes (EC and pinned RF3), two doses (0 and 10 ms), cold and hot. One reader. All 192 data reads were byte-verified and linked to a single matching DataXceiver thread and known DN5 data inode, with no recorded buffer overwrites or missed kprobes. All 16 requested pages had some first-observed evidence in every request, and no large folio was detected. Delay restored to zero at exit. Fixed order, one batch per condition; no inference or publication estimate.

| Route, 10 ms cold | First lookup | Requests | Locked/not-ready observed | Later explicit absent | BIO completion within request | Median inclusive get_pages sum (ms) |
|---|---|---:|---:|---:|---:|---:|
| EC | hit, <=10 ms | 11 | 0 | 0 | 0 | 0.005 |
| EC | hit, >10 ms | 5 | 5 | 0 | 5 | 13.122 |
| Pinned RF3 | hit, <=10 ms | 9 | 0 | 0 | 0 | 0.004 |
| Pinned RF3 | hit, >10 ms | 4 | 4 | 0 | 4 | 14.259 |

Example trial 5, logical offset 137625600, request elapsed 14.924 ms. At +0.474 ms the DataXceiver entered get_pages; at +0.485 ms it observed the first requested folio at index 11072 with flags 0x10000000060001 (locked and not uptodate). At +14.559 and +14.580 ms two target mapped-device BIOs completed. At +14.598 ms the same requested folio was now uptodate with flags 0x10000000020028. At +14.632 ms get_pages returned. Its inclusive elapsed time was 14.158 ms. The remaining requested pages were subsequently seen ready. This supports the specific readiness-wait explanation for the example and the nine slow first-hit sample requests. It is not an exact direct wait measurement or an allocation of every nanosecond to disk. BIOs may include overlapping read-ahead.

## Before the main test
Approve the readiness taxonomy (first-observed, not entry-time whole-range snapshot); find a reliable direct wait measurement if possible, e.g. validated off-CPU scheduler tracing inside get_pages with appropriate task IDs, plus exact BIO correlation if feasible. Run tracing on/off paired overhead calibration. Filter return events to relevant threads or use BPF with bounds checks, avoiding unused batch slots, and verify capture completeness at scale. Once validated, repeat the matched-address order experiment with sufficient rounds. This precheck does not replace that study. No changes to the manuscript's empirical claims yet.
