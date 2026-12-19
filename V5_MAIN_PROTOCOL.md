# V5 ana deney protokolü — değerlendirme taslağı

**Durum:** Tartışılacak plan. V5 ana deneyleri çalıştırılmadı. V1–V4 ve V5 altyapı/observer-effect çalışmaları geliştirme kanıtıdır. Başlığı koruyoruz: *Characterizing Tail Latency in Erasure-Coded HDFS under Fail-Slow Storage*.

## 1. Araştırma soruları ve iddialar

| RQ | Hipotez | Birincil ölçüm | Hangi iddia desteklenebilir? |
|---|---|---|---|
| RQ1 — Policy | Aynı offered load altında storage fail-slow etkisi RF3 doğal seçim, hedged RF3 ve EC'de farklı olabilir. | Slow–healthy p99 farkı ve policy interaction | Test edilen cluster, workload ve konfigurasyonda gerçek policy davranışı ve hedge maliyeti |
| RQ2 — Mekanizma | Aynı adres multiset'inin sırasını değiştirmek cache readiness ve disk gecikmesinin uygulamaya yayılmasını değiştirir. | Delay × order p99 interaction | Erişim sırasının nedensel etkisi; folio/I/O ölçümleri mekanizma desteği |
| RQ3 — Uygulama | Etki gerçek Parquet sorgusu altında da görülür; magnitude sorgu erişim örüntüsüne bağlı olabilir. | Query wall-clock ve HDFS range-read p99 | Bir gerçek veri ve sorgu örneğinde dış geçerlilik |

Fail-slow genel problem ve page cache davranışı literatürde biliniyor. Potansiyel katkı, aynı workload altında replica/fragment exposure, cache readiness, I/O beklemesi ve policy davranışını birlikte ölçmek; bunların hangi koşulda tail'i belirlediğini göstermek. Yeni algoritma veya önceden belirlenmiş performans üstünlüğü iddiası yok. V4'te pinned RF3 ve EC benzer penalty gösterdi. V5 bunu saklamalı, doğal policy davranışını ayrı sınamalı.

## 2. Mevcut altyapı kanıtları ve kararlar

- 5 simetrik loop+ext4+dm-delay DataNode. WSL'de fiziksel kaynaklar ortak.
- 107,500 kalibrasyon okuması. Nominal 0/4/10/25 ms yaklaşık 0.045/8/16/32 ms medyan; DN5'in 10 ms p95'i ~20 ms, diğerleri ~16 ms. Her hedefi yeniden kalibre et, gerçek distribution raporla.
- Minimal/full tracing uzun deneyi 124,416 doğrulanmış okuma. Slow cold EC p99 için ±5% sınırı geçildi; healthy arm geçmedi. **Birincil performans koşulları tracing kapalı.** Eşleştirilmiş mechanism arm minimal, full trace sınırlı örneklem. Her yeni platform/rate için overhead kontrolü.
- V5 cache-ready örnekleri ve scheduler izleri kilitli, not-uptodate folio ile IO-associated waits gösterdi. Kesin folio wait süresi henüz ölçülmedi. Wait, scheduler ve BIO süreleri çakışabilir; toplama yapılmaz. Concurrency durumunda eşleştirme belirsizse unresolved.
- Gerçek HDFS policy: Hadoop 3.5.0 DFSInputStream positioned read'de hedged fetch koşulu isHedgedReadsEnabled && !blk.isStriped. EC üzerinde aynı RF hedge conf'inin çalıştığı varsayılmayacak. Kaynak: [Hadoop 3.5.0 DFSInputStream](https://raw.githubusercontent.com/apache/hadoop/rel/release-3.5.0/hadoop-hdfs-project/hadoop-hdfs-client/src/main/java/org/apache/hadoop/hdfs/DFSInputStream.java).

## 3. Altyapı ve deney öncesi kontrol

### Deployment
WSL üzerinde önce reproducible mechanism experiment ve open-loop smoke test. Final core validation tercihen 5 bağımsız DataNode, 1 NameNode, 1 ayrı client. Tek rack/fiziksel host iddiası testbed ile sınırlıdır. Fiziksel hosts yoksa multi-VM ağ izolasyonu yapılabilir, underlying host sharing belgelenir. Cloud satın alımı ayrı bütçe kararına bağlı.

### Dataset
- Deterministik sentetik payload, aynı mantıksal içerik RF3 ve EC. 64 KiB istek, 1 MiB cell. 128 MiB block varsayımı config/metadata ile doğrulanır. V4 dosyası sadece smoke/test için yeterli. Core çalışma için multiple complete groups ve rastgele erişilebilen, toplam worker page cache kapasitesinden büyük aktif working set.
- Örnek 12–16 GiB logical/policy WSL için 56–75 GiB ham payload (RF3+RS(3,2)); 5 düğümde disk ve metadata payı ile ~16–24 GiB scratch/worker başlangıç önerisi. Şu an 2 GiB/disk görüntüsü yetersiz. Fiziksel cluster toplam memory ölçülünce dataset tekrar hesaplanır; 12–16 GiB orada otomatik cache pressure sağlamaz.
- Veriyi streaming generator ile yaz; read doğruluğu deterministik byte/hash. EC index ve RF replica listesi fsck ve client metadata ile HDFS write tamamlandıktan sonra kayıt altına alınır. Yeni dosyalar ayrı path; V1–V4 artefactlar korunur.
- NYC TLC orijinal Parquet (hash ve schema dondurulacak). Aynı sorgu planı, engine versiyonu ve içerik iki policy'de doğrulanır.

### Smoke test ve geçiş
Hedef actual EC data role; RF kopya mevcut. Her arm'da healthy ve fault altında 500–1000 checksum verified read; endpoint, hedge start/win, parity/decoder, queue accounting ve fault rollback kontrolü. Native ISA-L checknative ile doğrula; Java fallback varsa not et. Bütün disks aynı stack/capacity and delay 0 başlangıcı, kalibrasyon öncesi/sonrası; hedef dönerken actual measured delay kaydet. Normal read için timeout protokolü, dead-node detector ve hedging threshold freeze. Healthy kapasite pilotunda sabit seed olmayan eğitim izleri, main ayrı seed'ler. Trace attribution smoke: no trace overwrite, no missed probes, verified request correlation, unresolved ayrı sayı. Pipeline hazırsa confirmatory run.

## 4. Deney A — erişim sırası ve cache readiness (RQ2)

### A1. Müdahale
Her round 1024 farklı 64 KiB address, her address tam 4 defa, toplam 4096. Aynı multiset (hash), byte size ve exposure. İki sıra:
- Grouped: aynı sayfaya ardışık 4 okuma; distinct address sırası seeded random.
- Shuffled: aynı 4096 isteğin tümü shuffled. Sayfa frekansı, unique count ve target exposure eşit.

İki route: EC'de seçilen hedef data cell'e tüm istekler, pinned RF3'te aynı logical byte ranges'in target replica'dan okunması. Her address için target'ın ilgili RF block replica listesinde bulunduğunu doğrula. Yeterli adres yoksa daha fazla block group üret. Bu mekanizma deneyi doğal seçim/policy performansının temsilcisi değildir. Sağlıklı bir başka EC cell için küçük negatif kontrol (aynı target gecikmeli ama erişilmiyor) eklenebilir.

### A2. Matris
2 order × 2 policy route × 2 delay (0 ve 10 nominal) × 12 round = 96 koşu, 393,216 read. Her round'da 8 koşul random/counterbalanced. Hedef 3 farklı worker arasında 4 round/hedef (placement uygun olmalı). Her trial aynı cold-assigned cache başlangıcı; evict advisory, mincore check, readiness trace. Hot control daha küçük diagnostic subset (0/10, 2 routes, 3 rounds). 1 synchronous worker, queue yok. Böylece order etkisi istemci arrival queue'dan bağımsız.
- Primary p99 service time = read start → completion (failures ayrıca). Secondary median, p95, >10ms fixed threshold (nominal disk ayarıyla karıştırma), device read bytes, IOPS, amplification = device bytes/logical bytes, first-hit/ready/not-ready/absent/unresolved, inclusive filemap time ve io_schedule/off-CPU.
- Primary estimand per policy/round: (p99 shuffled slow − p99 grouped slow) − (p99 shuffled healthy − p99 grouped healthy). Pozitifse grouped avantajı fail-slow altında artıyor. Negatif ve sıfır sonuçlar da raporlanacak. Karşılaştırma paired rounds. 4096 istek/run ~41 upper-tail samples; 12 run toplam 49152/condition. 95% interval paired bootstrap ve per-round plot.
- Timing arms off. Aynı trace'in küçük, önceden seçilmiş 3 round alt kümesinde minimal ve full tracing ayrı tekrar. Her bir request için tam 16 sayfanın eş zamanlı başlangıç durumunu gözledik demeyeceğiz: mincore snapshot + first-observed readiness per index, missing/unresolved kayıt. Grouped cold initial state, sonra tekrarlar doğal hot olur; bu deneyin müdahalesi budur.

## 5. Deney B — realistic policy under sustained load (RQ1)

### B1. Ana kollar
1. Natural RF3 hedging disabled (effective config kaydet).
2. Natural RF3 hedging enabled, threshold healthy pilot ile seçilip freeze. Örn. pooled healthy p99'ın 1–2 katı, ölçümden önce kesin kural; hedge threadpool kapasitesi client concurrency ile yeterli.
3. EC RS(3,2) normal foreground (data node canlı).

Aynı byte trace, file layout logical content, arrival schedule, max client workers, trial duration, initial cache policy; RF3 ve EC'nin farklı physical footprint'i ve replica choices doğaldır. Actual endpoints ve exposure ölçülür. Pinned RF3 sadece A'da. Natural RF3 çoğu istekte hedefe erişmezse bu gözlem raporlanır. Hedging'in etkisini zorunlu ilk DN5 tercihiyle sınamak için ayrı diagnostic arm, replica listesinde diğer kopyaları koru; normal policy ile karıştırma. Hedged requests başladımı/kazandı mı/ek bayt kaç verify.

### B2. Matris
3 policy × 2 faults (healthy / one fail-slow, nominal 10ms) × 2 offered rate (low/high) × 9 round (3 target × 3 round) = 108 koşu. Target seçilmiş worker'a delay uygula; healthy pair'de aynı target label ve sıfır delay. 9 round istatistiksel bağımsız cluster değildir; 3 target tekrarı. Her round içinde 12 koşul random order, delay uygulanmadan önce clear/warm preparation matched. Bir uniform logical address workload, hedefe özel filtering yok; block groups across whole working set. Order varyasyonu A'da.

Scheduler open-loop: sabit offered arrival trace (seeded exponential arrivals veya fixed spacing seçimi smoke aşamasında freeze, öneri seeded Poisson). Aynı arrivals replay. Bounded queue, max 8 concurrent client workers (healthy pilot'ta feasibility). Healthy sürdürülebilir rate her policy'de measure; common rates %30 ve %70 of minimum healthy sustainable capacity. Slow-case backlog büyürse rate düşürme. Predefined capacity kriteri: en az %99 tamamlanma by deadline, queue trend stable, repeated healthy pilot. Gerçek throughput ve CPU/NIC/IO kaydet.

Her koşul ≥180 s ve ≥20,000 scheduled requests, max koşu sınırı ve drain deadline önceden belirlenir (örneğin 5 s request deadline ve 30 s drain; healthy pilot'a göre dondur). 108 × 180s = 5.4 saat bare measurement lower bound; 2.16M arrival minimum, düşük rate 20k isteğe ulaşmayı uzatabilir. Warmup, state reset, trace overhead calibration, failure recovery ve storage I/O ek süre. İlk 1 round smoke ve runtime estimate ayrı development record. Main'de durdurma kuralı önceden: deadline limite ulaşan run tamamlanmış veya unresolved sample olarak kaydedilir.

### B3. Ölçümler ve analiz
- Primary scheduled-to-completion p99, latency includes queue delay. Eğer 99% deadline içinde başarılı değilse p99 unresolved (complete-only p99 ayrı, primary'nin yerine kullanılmaz). Success %, rejected, timeout, error, checksum, throughput.
- Service latency, queue latency, in-flight / scheduled / completed rate. SLO deadline fraction (örneğin 10ms ve 50ms, experiment öncesi freeze).
- RF hedge counters, first endpoint, alternate endpoint, extra data read/network, winner and cancel. EC actual fragment index, reconstructed bytes, parity read, decoder, CPU. Metrics controller/worker/JVM/PSI/I/O/NIC second-level window; block-device counts aggregate, network includes overhead. On request attribution not reliable concurrency: unresolved, no pseudo-data.
- Difference-in-differences: (slow−healthy p99 RF3 hedge on) − (slow−healthy RF3 hedge off); (slow−healthy EC) − (slow−healthy Natural RF3). Report latency absolute effects, effect sizes CIs and extra I/O/CPU cost. Paired rounds target group, per-target points and leave-one-target sensitivity. If p99 unresolved use deadline success as predeclared alternative; no winner based only on success-conditioned p99.
- Minimal tracing diagnosis 3 target rounds subset (healthy/slow × low/high) with separately paired off control, full trace one-reader subset or sampling. New rate overhead test repeat. Need token/address/protocol correlation for overlapping calls; timestamp alone invalid.

## 6. Deney C — degraded EC, multi-fragment ve real query (RQ1/RQ3)

### C1. Degraded (mechanism control, separate fault type)
2 policies RF3 natural vs EC × healthy/missing-target × 6 paired rounds (2 target ×3) = 24 runs, 4096 service reads/condition. One reader first; ensure logical address requires EC target and RF target exists, without pinning natural RF3. Missing target via controlled node stop or access failure; no user system deletion. Verify fault window before re-replication closes it. Use disposable dataset, stop/restart, fsck and reconstruction verify. Keep actual EC read decoder/reconstruction counters, bytes/network, CPU, latency and correctness. Native codec verified, Java fallback separate if comparable. This clarifies fail-stop/reconstruction vs fail-slow; optional resource-intensive second stage after B. Cross-cell read controlled subset: within/cross × healthy/slow, matched target, fixed bytes, 6 rounds, compare baseline-adjusted penalty (no claim of obligatory amplification).

### C2. Actual Parquet
Store unmodified January 2025 NYC TLC file(s) on HDFS using both policies. If single file fits cache, add multiple real monthly files with verified source/hashes and identical query set. Use same engine (e.g. Spark SQL or Parquet Java reader with real HDFS filesystem), schema and query plan, fixed projection/filter/aggregate; actual values validated. Example query: SELECT passenger_count, COUNT(*), AVG(trip_distance) FROM trips WHERE fare_amount > 0 GROUP BY passenger_count. Engine startup excluded consistently or included separately.
3 policy arms as B × healthy/slow × 6 rounds (rotate targets) = 36 query runs. If engine's actual read path uses sequential reads and hedging doesn't trigger, report actual usage and don't treat hedging effect as configured-only. Full original trace including healthy offsets, response bytes, row groups/footer, selectivity, decode/query time, HDFS p99 only when attribution complete, output checksums. Measure cold-assigned cache then optional hot sensitivity. A single dataset/query is case-study, no representative claim. If engine setup fails, full trace replay remains separately labeled exploratory; do not substitute for full application claim.

## 7. Reproducibility contract

- Unique experiment/run/attempt IDs, git commit/source SHA, version config and environment, storage mapping, placement, actual target delay calibration, trace hash, seed, workload order, endpoint and checksums. Record planned and actual timestamps including prep/warmup and queue. Raw artifacts immutable, SHA manifests for results.
- Matrix file generated and reviewed before collection; fresh confirmatory seeds. Trial-level atomic completion marker, raw observations saved incrementally; restart at whole paired trial, record attempts separate. State reset and validation before retry. Interrupted or failed trials preserved. Exclusions only documented objective protocol violation: wrong placement, corrupt bytes, misconfigured mapper, instrumentation loss in traced arm, scheduler input mismatch. System overload/failures are outcomes, keep primary denominator.
- Report per-round p50/p95/p99 and ECDF/CCDF, forest plot effect sizes, queue throughput, extra I/O cost, readiness association. Pairing and 10000 bootstrap resamples at round/target block, not per-read pseudo-replication. Predeclare primary estimands and report 95% intervals with multiple comparisons labeled exploratory. No effect size claims beyond platform. Full-data publication repository after user approval, versioned code, run commands/checksums, no private mail or credentials.

## 8. Execution order and evaluation decision

A small smoke → A confirmatory mechanism → B open-loop pilot → B confirmatory policy matrix → C1/C2 → independent host replication. A + B main scientific core. C1 adds parity mechanism, C2 application relevance, external cluster provides stronger evidence. Budget/time pressure: preserve A and B, stage C transparently; don't quietly drop any predeclared condition. WSL results can support single-host mechanistic characterization; independent-host validation before broad production deployment claims.

Review decisions before run: 
1) WSL pilot first, then independent hosts if accessible. How many independent machines, storage and memory available? 
2) Core A/B sample sizes, runtime and common-rate policy acceptable? 
3) Real query engine availability and desired submission timeframe?

Actual main data collection has not begun. 

