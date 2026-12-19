# V5 altyapı doğrulaması

## Kapsam
elestiri.md içindeki simetrik storage, kalibrasyon ve tracing overhead eleştirilerine yönelik gerçekleştirilen ön deney. Ana workload ve policy karşılaştırma deneyleri başlatılmadı.

## Simetrik storage
Beş DataNode için 2 GiB loop-backed ext4 imajı ve dm-delay mapper oluşturuldu veya mevcut DN5 imajı yeniden bağlandı. DN1–DN4 eski data dizinleri data.v4 olarak korundu, yeni dosya sistemine kopyalandı ve current içeriği diff -qr ile doğrulandı. Her DataNode aynı katmanlardan geçiyor. Kullanılan DN5 imajı daha önce yaratıldığı için allocation geçmişi eşit değildir. Fiziksel cihazlar ve WSL kaynakları ortaktır. fsck öncesi ve sonrası /pilot HEALTHY, eksik veya bozuk block group sıfır, beş DataNode canlı. Rack ve ISA-L sınırlamaları devam ediyor.

## Kalibrasyon
Linux WSL2 6.6.87.2, CONFIG_HZ=250. Her düğümde 0/4/10/25/0 ms sıralı doz, 4 KiB ve 64 KiB O_DIRECT, tek veya 8 eşzamanlı thread, her koşul 1000 okuma. Her dozda ayrıca 150 buffered cold ve immediate hot 64 KiB okuma. Toplam 107500 kayıt ve 150 grup. Eşzamanlı thread sayısı gerçek block queue depth garantisi değildir. Tek düğüm sırayla kalibre edildi; HDFS kapalıydı. O_DIRECT guest page cache'i bypass eder, loop backing ve hypervisor cache etkisini tamamen ortadan kaldırmaz.

64 KiB, tek thread, O_DIRECT p50/p95/p99 (ms):

| DN | nominal 0 (p50) | nominal 4 | nominal 10 | nominal 25 | restored 0 (p50) |
|---|---:|---|---|---|---:|
| 1 | .0458 | 7.949 / 8.057 / 8.113 | 15.936 / 16.036 / 16.108 | 31.930 / 32.038 / 32.125 | .0441 |
| 2 | .0441 | 7.954 / 8.043 / 8.144 | 15.938 / 16.029 / 16.116 | 31.939 / 32.078 / 32.151 | .0456 |
| 3 | .0457 | 7.954 / 8.031 / 8.097 | 15.951 / 16.030 / 16.122 | 31.945 / 32.058 / 32.159 | .0453 |
| 4 | .0463 | 7.954 / 8.020 / 8.074 | 15.947 / 16.025 / 16.125 | 31.932 / 32.020 / 32.066 | .0463 |
| 5 | .0462 | 7.960 / 8.312 / 11.988 | 15.957 / 19.972 / 20.036 | 31.942 / 32.080 / 32.202 | .0435 |

Nominal değerler uygulanmış delay parametreleridir. Gerçek dağılım sırasıyla yaklaşık 8, 16 ve 32 ms medyan elde etti. Jiffy çözünürlüğü ile uyumlu, fakat timer ve loop katkılarının ayrıştırılması yapılmadı. DN5 10 ms doz p95'i diğer düğümlerden yaklaşık 4 ms daha yüksek; target rotation ve koşu öncesi tekrar kalibrasyon gerekli. Sıfır doza dönüş tamamlandı. DN5 buffered cold 10 ms medyanı 15.957 ms, hot medyanı .053 ms. Tüm diğer boyut ve eşzamanlılık sonuçları calibration-summary.csv dosyasında.

## Tracing overhead

12 paired round; 4 koşul (0/10 nominal × cold/hot), her koşulda tracing on/off; toplam 96 batch × 192 istek = 18432 byte-verified HDFS okuması. Her pair aynı taxi-derived adres dizisi, evict veya preload ön hazırlığı, warmed single EC reader. Sıra balanced/randomized, probe kapalı koşulunda instance ve prob yok. Tracing açık arm filemap, scheduler, io_schedule, BIO topluyor; JMX monitoring çalıştırılmadı. Mapper BIO filter hardcoded device yerine actual device key kullanacak şekilde düzeltildi. 48 trace buffer kayıt sayısı eşit, 48 profil sıfır missed probe, 9216 traced istek unique thread ve hedef data inode üzerinden eşleşti. HDFS öncesi/sonrası healthy. Nominal delay sıfırlandı.

| Dose/cache | Off median | On median | Paired median delta | Bootstrap 95% CI | Off p95 | On p95 |
|---|---:|---:|---:|---|---:|---:|
| 0 cold | .1972 | .2240 | .0405 | [.0198,.0498] | .4533 | .3743 |
| 0 hot | .1739 | .1916 | .0162 | [.0038,.0435] | .3386 | .2647 |
| 10 cold | .4276 | .4713 | .0480 | [.0368,.0540] | 19.6146 | 19.5851 |
| 10 hot | .1830 | .1927 | .0112 | [-.0069,.0398] | .3992 | .3649 |

All ms. Aggregation = median of trial medians/p95, delta = median of matched on-minus-off differences. Bootstrap resamples rounds 10000 times (conditional within host, no independent cluster). The median criterion max(5% baseline, .1 ms) passed in all four conditions including intervals. This establishes low median observer effect for THIS sequential batch and instrument set. p95 at 10 cold paired difference -.0621 ms CI [-.4827,.3913]; uncertainty remains. At zero hot p95 CI [-.1010,.0447], 10 hot [-.1274,.0381]. We cannot claim p95 equivalence across conditions or generalize to concurrent load. Primary performance arm tracing off, mechanism arm paired tracing on; repeat measurement under future sustained arrivals.

The traced 10 ms cold first-hit sample: 1314 fast requests and 530 slow (>10 ms); median off-CPU 0.094 vs 15.104 ms, D-state 0 vs 15.028 ms, io_schedule 0 vs 15.032 ms. All 530 slow first-hit requests had io_schedule activity, zero of 1314 fast. These intervals overlap and must not be summed. Direct folio_wait_bit_common instrumentation still unavailable. Conditional association, not causal attribution of a specific folio lock. 

## Decision
Storage stack symmetry and delay calibration completed for local WSL testbed. Observer effect characterized and median gate passed, tail equivalence remains unresolved. Use trace-off primary timings and matched tracing for mechanism; overhead must be recalibrated when concurrency grows. No claim of independent physical machines or exact configured duration. No main V5 runs yet.

## Files/reproduce
symmetric.sh (backup-preserving provisioning), calibrate.py, summarize.py, overhead.py, probe.py, overhead.sh, overhead_report.py. Run WSL root from project root while preserving the existing lab. After a cold WSL restart run symmetric.sh before setup.sh. Run calibration while Hadoop stopped. Use a unique output folder for repeats; summarize script references current calibration-run. Start Hadoop with setup.sh only after all mappings mounted. Run overhead.sh and then overhead_report.py <new directory>. Prior results remain archived. V5 raw data calibration-run/calibration.csv, calibration-summary.csv, v5overhead.HdYE/reads.csv, scheduler.csv, trace/profile, map and fsck snapshots.
