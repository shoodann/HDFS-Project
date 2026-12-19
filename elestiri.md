# Öz eleştiri ve sonraki deney tasarımı

## Karar

Mevcut V1–V4 çalışması kontrollü bir mekanizma pilotudur. Hakemin ciddi sistem konferansları için yetersiz dış geçerlilik ve katkı eleştirisine katılıyorum. Ancak kesin masa reddi öngörüsü konferans ve hakem kararına bağlıdır. Puanlamayı yayın kararı olarak yorumlamıyorum.

Makale başlığımızı koruyacağız: **Characterizing Tail Latency in Erasure-Coded HDFS under Fail-Slow Storage**. Bilimsel hedef, yavaş cihazın etkisinin seçilen veri yolu, önbellek hazır olma durumu, erişim düzeni ve HDFS'in kaçınma mekanizmalarıyla nasıl değiştiğini ölçmektir. V4'ün bilinen sıcak/soğuk cache karşılaştırması deneysel kalibrasyon ve mekanizma kontrolü olarak kullanılmalı. Katkının merkezi, gerçek yük altında hangi gecikmenin yayıldığını, neden yayıldığını ve hangi mekanizmanın bunu ne maliyetle önlediğini açıklamak olmalı.

## Hakem yorumlarının tek tek değerlendirilmesi

| Eleştiri | Öz değerlendirmem | Düzeltme |
|---|---|---|
| Cache sıcak/soğuk sonucu zaten biliniyor | Katılıyorum. 216 koşu bu olguyu yeni bir keşif yapmıyor. | V4'ü ön kontrol olarak kısalt. Cache'te bulunan ama hazır olmayan folio ve uygulama kuyruğu arasındaki ilişkiyi test et. |
| Pinned RF3 gerçekçi değil | Kontrollü aynı veri yolu karşılaştırması için anlamlı. RF3'ün üretimdeki performansını temsil etmesi hatalı olur. Natural RF3 V4'te hep DN3'ü seçti, adaptif kaçınma gözlenmedi. | Pinned RF3 mekanizma kontrolü olarak kalsın. Birincil policy karşılaştırmaları gerçek replica seçimli RF3, hedging ve EC üzerinden yürüsün. |
| dm-delay kalibrasyonu | 10 ms ayarın medyanı 15.986 ms, 4 ms bağımsız kalibre edilmedi. Bugün WSL'de HZ=250 ve yüksek çözünürlüklü timer desteğini doğruladım. Jiffy çözünürlüğü 4 ms, fakat timer/workqueue/loop ve sanal makine etkilerinin payları ölçülmedi. | Her hedef ve dozda gerçek dağılımı ölç. Ayarı gerçek gecikmeyle eşitleme. |
| Storage asimetrisi | DN5'in ek loop ve mapper yolu mevcut. Paired sıfır doz kontrolü sabit farkı azaltıyor, düğümler arası karşılaştırmada fark devam ediyor. | Tüm düğümlere aynı tür ve büyüklükte storage mapping, sadece hedef mapper gecikmeli. Hedefleri döndür. |
| Tek makine, tek rack, küçük veri | Kritik dış geçerlilik sorunu. WSL düşük seviyeli tanılama için kullanışlı. Üretim ölçeğine ilişkin çıkarımlar bu ortamdan desteklenmiyor. | Bağımsız makinelerde tekrar. Bellekten büyük working set, sürdürülebilir yük ve gerçek ağ ölçümü. |
| ISA-L fallback | Gerçek eksik. Mevcut sağlıklı EC okumalarında decode maliyetini ölçmedik, bu yüzden Java fallback'in mevcut gecikmeyi açıklaması otomatik değil. | Native codec'i doğrula ve kontrollü degraded read ölçümünde Java ile kıyasla. |
| NYC Taxi izi gerçek query değil | Katılıyorum. 197 DN5 sayfasının seçilmesi exposure kontrolüne yaradı, gerçek uygulama erişim dağılımını bozdu. | Orijinal Parquet'i HDFS'e yaz, gerçek sorgu çalıştır ve tüm trace'i sırasıyla kaydet. |
| Cross-cell negatif sonuç şaşırtıcı değil | Katılıyorum. Sabit büyük disk gecikmesi altında sağlıklı düğüm maliyeti küçük kalabilir. V2'nin bulgusu yerleşim kontrolü olarak yararlı. | Cross-cell isteklere yük, birden çok gecikmeli fragment ve kopya/hedging etkileşimi ekle. |
| Kuyruk yok, observer effect bilinmiyor | Tek synchronous okuyucuda istemci arrival queue yok, ancak kernel/cihaz beklemesi var. V3 kapalı döngü ve kısa koşular p99/CPU ilişkisini sınırlıyor. Overhead ön testi sonradan yapıldı, yeterli sınırı doğrulamadı. | Bounded open-loop arrivals. Tracing kapalı performans koşuları, eşleştirilmiş tracing tanılama koşuları. |
| Kaynakça ve adlandırma | Hakemin gördüğü PDF'deki [?] eksik bib dosyasıyla tutarlı. Yerel tam proje daha önce 14 atıfla derlendi. Teslim edilecek PDF yeniden kontrol edilmeli. Pinned/Default/Natural ve forced/natural terimleri gerçekten standartlaştırılmalı. | Tablolarda ve figürlerde Natural RF3, Pinned RF3, Hedged RF3, EC terimlerini kullan. ZIP ve BibTeX derlemesini denetle. |
| Açık artifact yok | Haklı. Yerel hash, bağımsız tekrar için yeterli değil. | Kamuya açık, sürüm sabitlenmiş kod/veri/komut paketi, README, lisans ve DOI. Yayın öncesi izin, kişisel/özel verilerin temizliği. |

## Güncel V5 ön testleri eleştirinin neresini çözdü?

- V4 secondary EC'de nonempty ilk lookup olan 261 isteğin 76'sı 10 ms'yi aştı. Bunların 18'inde aynı lookup index'i tekrarlandı. Bu, her bir isteğin tüm sayfalarının hazır olduğunu söylemeye yetmiyor.
- V5 readiness ön testinde 192 HDFS okuması ve 2 buffered pread gerçekleştirdik. 9 yavaş first-hit isteğin tamamında locked/not-uptodate folio ve mapper BIO tamamlanması görüldü. Örnek istek 14.924 ms sürdü, inclusive get_pages süresi 14.158 ms idi. Folio önce locked ve not-uptodate, sonra uptodate olarak gözlendi. Bu doğrudan gözlemdir, ancak örneklem çok küçük.
- 96 koşu ve 2304 okuma içeren ayrı scheduler ve overhead ön testinde, 10 ms cold EC first-hit grubunun 60 yavaş isteği ile 147 hızlı isteği karşılaştırıldı. Medyan off-CPU 14.577 vs 0.181 ms, D-state 14.465 vs 0 ms, io_schedule 14.470 vs 0 ms. Bu süreler örtüşür, toplanamaz. 60 yavaş isteğin tamamında io_schedule görüldü.
- Doğrudan folio_wait_bit_common probe hâlâ desteklenmiyor. Scheduler ölçümü tam folio kilidi süresi ile eş anlamlı değildir. BTF ve kernel kaynak sürümünü sabitle, mevcut tracepoint ya da desteklenen fonksiyonla eşleştir, gerekiyorsa laboratuvar Linux çekirdeği üzerinde doğrula. BIO tamamlanmasını folio ve istekle güvenilir biçimde eşleyemediğimiz olaylar unresolved kalacak.
- Observer effect sınırı hâlâ geçilmedi. 10 ms cold p95 tracer kapalı/açık 19.137/19.261 ms olsa da eşleştirilmiş farklar -3.595 ile +3.770 ms aralığındaydı. 0 ms cold medyan farkı -0.141 ms idi. Negatif değer hızlanma kanıtı değil. Uzun eşleştirilmiş kalibrasyon gerekli.

Yerel kanıtlar: [V5 PRECHECK](pilot/v5/PRECHECK.md), [OVERHEAD_CHECK](pilot/v5/OVERHEAD_CHECK.md), [V4 README](pilot/v4/README.md), [V5_PLAN](V5_PLAN.md).

## Önerilen yeni deney protokolü

### 1. Kalibrasyon ve fiziksel altyapı (ön koşul)

- WSL pilotunda 5 aynı loop+ext4+mapper yolu, sıfır gecikmeli baseline ve aynı dosya sistemi seçenekleri. Var olan deney verisini koru.
- Her düğümde 0, 4, 10 ve 25 ms dozları. Her dozda en az 1000 random 4 KiB ve 64 KiB O_DIRECT okuma, ayrıca buffered cold/hot ve seçilen QD1/QD8 ölçümü. Başta ve sonda sıfır doz. Kaydet: p50/p95/p99, histogram, throughput, IOPS, BIO issue/complete, timer/scheduler. Yük altında da kalibre et.
- Nominal ve ölçülen doz ayrı sütun. 4 ms ve 10 ms dağılımları ayırt edilemiyorsa yeniden doz seç veya daha uygun gecikme mekanizması kullan. Ağ netem disk fault yerine geçmez, ayrı fault türüdür.
- Büyük deney için 5 bağımsız worker + 1 NameNode + 1 client, aynı Linux/Hadoop/JDK, aynı scratch disk ve gerçek ağ. Önce üniversite altyapısı. Bulut kullanılırsa VM backing ve co-location belirsizliği, NIC ve disk cap, ücretler kaydedilmeli. Güncel teklif ve bütçe onayı öncesinde kiralama yapılmaz.
- 12–16 GiB logical/policy ilk hedef. Beş worker'ın toplam efektif cache'i daha büyükse veri setini ölçülen cache kapasitesine göre büyüt. Toplam 56–75 GiB payload, metadata ve scratch için ek pay. WSL'de 2 GiB DN5 image sınırı var, yeni deney volume gerekli. RAM'den büyük dosya tek başına yeterli değil, gerçekten referans verilen working set de RAM'i aşmalı. Ölçülen residency ve PSI ile doğrula.

### 2. RF3 ve EC'nin gerçek işleyişini karşılaştır

| Arm | Amaç |
|---|---|
| Natural RF3, hedging kapalı | Varsayılan/konfigüre edilmiş replica davranışı |
| RF3, hedging açık | Aynı ilk replica yavaşken ikinci isteğin yararı ve maliyeti |
| RF3, pinned | Aynı node exposure kontrolü |
| EC normal | Sağlıklı fragmentler, tek-cell ve cross-cell |
| EC degraded | Kontrollü eksik fragment ve gerçek reconstruction |
| EC hedging/prototip (opsiyonel) | Ancak yakın literatür ve Hadoop sürümündeki uygulanabilirlik doğrulanırsa |

Hadoop hedging için threadpool ve threshold konfigürasyonlarını doğrula. Healthy koşudan p95/p99 tabanlı threshold seç ve dondur. İlk tercih, hedge başlatma/kazanma, iptal, replica endpoint, okunan ekstra bayt, CPU ve ağ yüklerini kaydet. Pinned arm'dan adaptive davranış çıkarma. Degraded read ile fail-slow durumunu ayrı deney faktörleri olarak tanımla. EC parity decoding ve ISA-L kullanımı loglarla doğrulansın. Üç hedef düğüm arasında fault'u döndür. Her müdahale sonrası placement/cluster sağlık durumunu doğrula. ([Apache HDFS hedging](https://hadoop.apache.org/docs/r3.5.0/hadoop-project-dist/hadoop-common/release/2.4.0/RELEASENOTES.2.4.0.html), [HDFS EC](https://hadoop.apache.org/docs/r3.5.0/hadoop-project-dist/hadoop-hdfs/HDFSErasureCoding.html))

### 3. Nedensellik ve gerçek iş yükü

Aynı multiset: 1024 distinct page, her biri 4 kez, 4096 istek. Aynı hedef exposure, aynı size ve offered load. Bir trace tekrarları yakın tutar, diğeri karıştırır. İki sıra, iki doz, 10 paired random round. Bu test ordering etkisini diğer adres özelliklerinden ayırır. Readiness, readahead, in-flight ve kuyruk ayrı ölçümler. Sıcak/soğuk cache ana sonuçtan çok mekanizma kontrolü.

NYC Taxi'nin orijinal Parquet dosyası her iki policy ile HDFS'te saklanır. Aynı scan engine, projection, filtre ve agregasyon, sonuçların checksum'ı eşit olacak. Full scan trace, footer, row group, column chunks, decoding, byte count ve query wall-clock toplanacak. DN5'e denk gelen aralıkları sonuçtan seçip çıkarmayacağız. Ayrı controlled subset deneyi yapılabilir ve adı açık olacak.

### 4. Sürdürülebilir yük ve ölçüm

Healthy pilot ile sustainable arrival rate bul. Düşük ve yüksek yükü ortak kapasitenin %30/%70'i olarak sabitle. 1/8 veya pilotun desteklediği worker; bağımsız arrival timestamps, bounded queue, scheduled/start/end, completion/error/timeout/rejected. En az 180 s ve 20.000 scheduled request/koşul, en az 8 paired round. Hedef başına tekrarlar. p99 ile birlikte deadline success ve throughput. Eğer %99 başarılı değilse p99 unresolved.

Tracing on/off 12 interleaved paired round, yeterince uzun aynı workload. Gözlemci etkisi için median ve p95/p99 round farkı ve interval, tracing kayıp/buffer/CPU. Ölçüm toleransı pilot öncesi 5% veya 0.1 ms (hangisi büyükse). Sağlanmazsa performans arm tracing kapalı, mechanism arm örneklemeli ve ayrı raporlanır. Concurrent tracing'de yalnızca timestamp eşleştirmek yeterli değil; request ID, endpoint, file/block offset, DataXceiver TID ile doğrulanmış attribution. Belirsiz olaylar unresolved. BTF ve folio flag offsets otomatik doğrulanmalı. Scheduler süresini, BIO süresini ve inclusive filemap süresini toplam olarak toplayıp çifte sayma.

### 5. Bilimsel katkının kabul ölçütü

Önceden şu soruları dondur:

1. **Storage fault propagation:** Natural RF3, hedged RF3 ve EC'nin tail latency ve ekstra I/O maliyeti eşit offered load altında nasıl değişiyor?
2. **Mechanism:** Hazır olmayan mevcut folio ve I/O beklemesi, ilk lookup hit olan yavaş okumaları ne ölçüde açıklıyor? Cache hazırlığı ve ordering müdahalesi etkileri nelerdir?
3. **External validation:** Bu etkiler gerçek Parquet sorgusu ve bağımsız düğümlerde korunuyor mu?

Her ana estimand için paired round farkı ve interval. P99 için yeterli örnek, hata ve kuyruk muhasebesi. Aynı makinedeki round bağımsız fiziksel cluster değildir. Negatif sonucu raporla. Performans kazancı veya hedging iyileşmesi peşinen varsayılmasın. Konferans seviyesi özgünlük, yakın prior-work taramasına ve deneysel sonuca bağlı. Algoritma ancak ölçülen bir açık ve makul baseline varsa eklenmeli. HubSpot EC hedging ve diğer çalışmaları atlamadan yakın prior-work matrisi çıkar.

## Öncelikler ve go/no-go

1. Ölçüm geçerliliği: bütün dozlar, simetrik stack, tracing overhead ve attribution. Bunlar yapılmadan büyük matriste sonuç üretme.
2. Gerçek mekanizmalar: varsayılan ve hedged RF3 ile normal/degraded EC, erişim sırası izolasyonu.
3. Dış geçerlilik: çoklu host, büyük aktif working set, gerçek Parquet sorgusu, sürdürülebilir yük. Bunlar yoksa submission kapsamı açıkça single-host pilot olarak sınırlandırılmalı.
4. Yazım/reproducibility: sonuçları önceden yazma, IEEE atıfları ve artifact hash doğrulaması, public repo/Zenodo için hazırlık. Kaynakça ve terminoloji hatalarını mevcut taslakta düzeltme.

## Sonuç

Yapılan ölçümler gerçek, fakat mevcut sonuçlar HDFS'in üretim ölçeğindeki relatif fail-slow performansını veya özgün bir iyileştirme yöntemini kanıtlamıyor. En güçlü aday mekanizma locked/not-uptodate folio ve I/O-associated wait ölçümü. Bunun gerçek uygulama ve farklı policy koşullarında etkisini kanıtlamak için yukarıdaki deneylere ihtiyaç var. Bu belge plan ve öz eleştiridir. V5 ana deneyinin sonuçları henüz yoktur.

Teknik kaynaklar: [Linux dm-delay](https://docs.kernel.org/6.2/admin-guide/device-mapper/delay.html), [Linux 6.6 filemap](https://github.com/torvalds/linux/blob/v6.6/mm/filemap.c), [Apache Hadoop 3.5.0 EC](https://hadoop.apache.org/docs/r3.5.0/hadoop-project-dist/hadoop-hdfs/HDFSErasureCoding.html). dm-delay'ın kullanılan WSL sürümündeki tam kaynak kodu ayrıca eşleştirilmeli.
