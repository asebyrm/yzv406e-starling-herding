# Notlar: kararlar, sayılar, rapora girecekler

Projenin bütün kararları ve sayıları yalnızca bu dosyada tutulur. Diğer belgeler
buraya bağlantı verir. Herkes kendi deneyinin notlarını kendi başlığı altına ekler.

Ana makale: S. Zhang, X. Lei, M. Duan, X. Peng, J. Pan, "A Distributed Outmost
Push Approach for Multirobot Herding", *IEEE T-RO* 40:1706–1723, 2024,
doi:10.1109/TRO.2024.3359528. Yazarlar kod yayımlamadı; `herding_sim/` bizim
yeniden yazımımız. Kapsam proje önerisindeki gibidir (10.11.2026).

> **Ortam (12.12.2026):** Bu dosyadaki bütün sayılar (E2 hariç, bkz. Bölüm 11) tek ortamda üretildi:
> Ahmet Selim'in Mac'i (macOS arm64, Python 3.10.11, numpy 2.2.6, scipy 1.15.3),
> commit 1bf4faf'tan sonra, hedef sayacı düzeltmesiyle. Ayrıntı:
> `experiments/e1_starling/results/environment.txt`. Daha önceki sayılar
> (Claude Science sanal makinesi, Linux) bu ortamda tekrarlanmıyordu: aynı
> numpy sürümüne rağmen denenen 12 koşunun hiçbiri birebir tutmadı. Eski
> sayılar git geçmişinde duruyor.

## 1. Makaleden olduğu gibi alınanlar

| Ne | Makale | Kod |
|---|---|---|
| Kaçan dinamiği | Denk. 1: `ẏ = k_d f_dis + k_o f_obs + α (k_e f_esc + k_a f_agg)` | `Simulation.evader_velocity` |
| Dağılma, engel, kaçma kuvvetleri | Denk. 2–3: `(1/N) Σ (y_j − y_k)/‖·‖³`, R_e içindeki komşular | `_power_law_ab` |
| Tehlike göstergesi α | R_e içinde bir gütücü varsa 1 | `alpha` |
| Gütücü denetleyicisi | Denk. 4: `ẋ = k_o f_obs + k_v f_ove + k_s f_ste` | `Simulation.herder_velocity` |
| Yönlendirme kuvveti | Denk. 5: `f_ste = −(x_i − s_i)` | aynı yer |
| En dıştaki kaçan, yönlendirme noktası | Denk. 6: R_h içinde hedefe en uzak kaçan; `s = s_out + δ R_e (s_out − c)/‖s_out − c‖` | aynı yer |
| Hiç kaçan görmeyen gütücü | yerinde durur (Ek A, Lemma 1 ispatı) | `f_ste = 0` |
| Gütücüler arası itme | dağılmayla aynı kuvvet yasası | `f_ove` |
| Eşitlik durumu | rastgele seçim | `argmax` (ilk indeks; eşitlik olasılığı sıfır) |
| Parametreler | Tablo II | `Params` varsayılanları |
| Kurulum | 2 m karede 100 kaçan, hedef yarıçapı 5 m, 12 m uzakta, 10⁴ adım | `Params`, `Simulation.reset` |
| Metrikler | başarı oranı, tamamlanma süresi, kapsama | `metrics.py`, `Simulation.run` |

## 2. Bizim kararlarımız (makalede verilmeyenler)

Raporun Yöntem bölümünde hepsi yazılmalı.

| Karar | Ne yaptık | Gerekçe |
|---|---|---|
| **Hedef kafesi** | Hedefe giren kaçan çıkamıyor, gütücü hedefe giremiyor (`goal_wall=True`) | Makale Bölüm VI ("closed soft boundary"). Bu olmadan 4 ve 5 gütücüyle de 50 koşunun hiçbiri başarılı olmadı (kapsama ~0.25): sürü hedefte yeniden ~2 m aralıklı bir ızgaraya açılıyor ve 5 m'lik hedefe sığmıyor |
| **Toplanma biçimi** | Yerel kütle merkezine olan fark: `−(k_a/N_j) Σ (y_j − y_k)` (`agg_unit=False`) | Makale Ek B; makalenin açıkça yazdığı tek toplanma formülü. Seçimin dayanağı sayılar değil, formülün yazılı olması |
| SAC ağırlıkları | Ayrılma, hizalanma, toplanma eşit (1, 1, 1) | Makale vermiyor; ekip kararı |
| Toplanma kuralları | RAN: her adım rastgele birim yön. NN: R_e içindeki en yakın komşuya. HA: en yakın iki komşunun orta noktasına (tek komşu varsa NN). LCH: komşulara birim yönlerin `w = exp(−d / 1 m)` ağırlıklı toplamı. NLA: `(1/N) Σ (y_k − y_j)` (Ek B). SAC: ayrılma (birim, 1 m altında) + hizalanma (birim, komşuların önceki hızları) + toplanma (Ek B). Hepsi `k_a` ile ölçeklenir | Tablo I yalnızca adları ve kaynakları veriyor |
| Hız sınırı | Hız vektörünün boyu kırpılıyor | — |
| Gütücü başlangıcı | Kaçan karesinin arkasında 2 m yarıçaplı yay, hedefin ters yönünde | Makale yalnızca her gütücünün ≥ 1 kaçan görmesini istiyor |
| Arena sınırı | Hedef çevresinde ±30 m kare, yalnızca kaçanlara doğrusal geri çağırma (pratikte hiç ulaşılmıyor) | Makale vermiyor |
| Topolojik kaçan | Yalnızca SAC toplanmasında R_e içindeki en yakın k = 7 komşu; dağılma ve kaçma metrik kalıyor (`evader_k`) | Proje önerisi |
| Topolojik gütücü | R_h içindeki en yakın k_h = 7 kaçan arasından hedefe en uzak olan (`herder_k`) | Proje önerisi; k_h = 7 bizim seçimimiz |
| Diğer varsayılanlar | Sınır sertliği 2, SAC ayrılma menzili 1 m, LCH uzunluğu 1 m, RAN gürültüsü 1 | Makale vermiyor |
| Hedef sayacı toleransı | `in_goal()` kaçanı `d ≤ r + 1e-9 m` ise içeride sayar | Aşağıdaki Bölüm 6 |

### Elenen seçenekler (hepsi k_d = 1)

Betik: `experiments/e1_starling/rejected_options.py` (makalenin ayarı, m = 2–5, seed 0–49, her seferinde tek değişiklik).

- Hedef kafesi olmadan (`goal_wall=False`): hiçbir koşu başarılı değil, 5 gütücüyle de (kapsama 0.22 / 0.23 / 0.25 / 0.26).
- Birim vektör toplanma (`agg_unit=True`) + kafes: m = 2–5 için 0 / 0.10 / 0.84 / 0.80. Ek B biçimi (0 / 0.36 / 0.86 / 0.86) makaleye (≈ 0 / 0.25 / 1 / 1) en az bunun kadar yakın. Seçimin dayanağı yine formülün makalede yazılı olması.
- Daha önceki 8 koşuluk denemeler: toplanma ağırlığı 1.5 → 0 / 0.67 / 0.83 / 0.83 (süreler çok kısa); ağırlık 2 → 2 gütücüyle bile 0.75. Eski `k_d = 0.3` ayarı artık kullanılmıyor.

## 3. Ortak kurallar

- **Bir deneyin bütün koşuları tek ortamda yapılır** (aynı makine, aynı Python ve kitaplıklar). Model kaotik: çok küçük kayan nokta farkları büyüyor ve aynı seed başka ortamda farklı koşu veriyor. Aynı ortamda her seed birebir tekrarlanıyor. Makineyi ve numpy sürümünü sonuçlarla birlikte yazın.
- **İstatistik:** başarı oranı için Wilson %95 aralığı; süre için ortalama ± 1.96·SE, başarısız koşu 1000 s sayılır (makaledeki gibi). Fonksiyonlar: `scripts/stats.py` içinde `wilson`, `ci95`, `times_with_failures`.
- **Her `run()` şunları döndürür:** `success`, `completion_time`, `coverage_rate`, `spread_100s`, `spread_mean`, `max_fragments`, … Koşudan sonra son konumlar `sim.Y` (kaçanlar) ve `sim.X` (gütücüler) içinde.

## 4. Baseline yeniden üretimi

m = 2–5 gütücü, SAC, metrik kaçan ve gütücü, 50 koşu:

| | m = 2 | m = 3 | m = 4 | m = 5 |
|---|---|---|---|---|
| Bizim başarı | 0 | 0.36 | 0.86 | 0.86 |
| Bizim ortalama süre (başarısız = 1000 s) | 1000 s | 905 s | 473 s | 375 s |
| Bizim, başarılı koşuların süresi | — | 736 s | 387 s | 273 s |
| Makale (Şekil 9'dan okunan) | 0 | ≈ 0.25 | ≈ 1 | 1 |
| Makale, başarılı koşuların süresi | — | — | ≈ 470 s | ≈ 270 s |

Eğilim aynı (gütücü arttıkça başarı artıyor, süre kısalıyor). 3 gütücüde başarı makaleye yakın, 4–5 gütücüde makalenin altında (0.86'ya karşı ≈ 1). Fark büyük olasılıkla makalenin vermediği ayrıntılardan geliyor (ör. SAC ağırlıkları). Raporda yazılacak. Aynı koşular başka ortamlarda 3 gütücüde 0.14 ve 0.28 verdi: 50 koşuda başarı oranı ±0.13 kadar oynuyor (Wilson aralığı [0.24, 0.50]). Betik: `scripts/reproduce_fig9.py --rules SAC --trials 50` (`results/fig9.*`).

## 5. E1 (Ahmet Selim)

### Sonuçlar (başarı · ortalama süre, başarısız = 1000 s; 50 koşu)

| Varyant (kaçan / gütücü) | m = 2 | m = 3 | m = 4 | m = 5 |
|---|---|---|---|---|
| Metrik / metrik (makale) | 0 | 0.36 · 905 s | 0.86 · 473 s | 0.86 · 375 s |
| Sığırcık / metrik | 0 | 0.12 · 979 s | 0.84 · 615 s | 0.86 · 481 s |
| Metrik / topolojik | 0 | 0.72 · 678 s | 0.96 · 231 s | 0.90 · 210 s |
| Sığırcık / topolojik | 0 | 0.48 · 888 s | 0.76 · 537 s | 0.88 · 384 s |

Güven aralıkları: `experiments/e1_starling/results/e1_summary_A.csv`. Okuma (aralıklar örtüşmüyorsa "fark var"):
- **RQ1 (sığırcık kaçan):** başarı 4–5 gütücüde aynı aralıkta. Ama yavaş: m = 4'te 473 ± 71 s'ye karşı 615 ± 56 s (aralıklar örtüşmüyor, kıl payı). m = 3'te başarı 0.36'dan 0.12'ye düşüyor; aralıklar 0.24'te birbirine değiyor, yani zayıf bir kanıt.
- **RQ2 (topolojik gütücü):** en net sonuç. m = 3'te başarı 0.36 → 0.72 ([0.24, 0.50] ile [0.58, 0.83], örtüşmüyor). Süre m = 4'te 473 → 231 s, m = 5'te 375 → 210 s (örtüşmüyor).

k taraması (sığırcık kaçan, metrik gütücü, m = 4), 26.12.2026'da E1'in geri kalanıyla **aynı başlangıçlarda (seed 0–49)** yeniden koşuldu. Önceki tarama seed 1000–1049'daydı; bu yüzden aynı ayar (k = 7) tabloda 0.84, taramada 0.62 görünüyordu ve metrik kaçanla karşılaştırma aynı başlangıçlardan değildi. Eski koşular silinmedi, metrik kaçan da orada koşuldu: `results/e1_k_sweep_seeds1000.csv`.

| Kaçan | seed 0–49 (raporda) | seed 1000–1049 |
|---|---|---|
| k = 3 | 0.60 · 848 ± 46 s | 0.60 · 862 ± 42 s |
| k = 7 | 0.84 · 615 ± 56 s | 0.62 · 723 ± 69 s |
| k = 15 | 0.72 · 692 ± 62 s | 0.70 · 652 ± 71 s |
| Metrik | 0.86 · 473 ± 71 s | 0.68 · 596 ± 82 s |

İki kümede de aynı sonuç: başarıda k'lar ayırt edilemiyor (seed 0–49'da k = 3 ile 7 kıl payı örtüşüyor), süre için k = 3 belirgin biçimde yavaş, k = 7 ile 15 ayırt edilemiyor, sürü metrik kaçanda en sıkı. **Fark:** RQ1'deki yavaşlama (k = 7'ye karşı metrik) ikinci kümede aynı yönde ama aralıklar örtüşüyor; 100 koşu birlikte alınınca ayrık (669 ± 46 s'ye karşı 534 ± 55 s).

### Bir aradalık (RQ3): sürü yayılımı

Ölçüt `spread_100s`: kaçanların sürü merkezine ortalama uzaklığı, ilk 100 s boyunca 5 s'de bir ölçülüp ortalanır. İlk 100 s'de koşuların neredeyse tamamı hâlâ sürüyor, bu yüzden ölçüt koşunun uzunluğundan çok az etkilenir (100 s'den önce biten koşularda bitişe kadar ortalanır). Yayılım ortamdan ortama neredeyse hiç değişmiyor (iki ortamda fark ≤ 0.1 m).

| k taraması (metrik gütücü, m = 4) | Yayılım, ilk 100 s (m) |
|---|---|
| k = 3 | 5.45 ± 0.04 |
| k = 7 | 5.36 ± 0.07 |
| k = 15 | 5.23 ± 0.06 |
| Metrik kaçan | 4.93 ± 0.09 |

k arttıkça sürü biraz sıkılaşıyor; ama fark, metrik modelle olan farkın yanında küçük. Sığırcık kaçanlar metrik gütücüyle her m'de daha gevşek sürü oluşturuyor. Makale de sıkı sürünün daha kolay güdüldüğünü söylüyor (Bölüm VI); RQ1'deki yavaşlamanın en olası nedeni bu.

### Gütücü mekanizması (m = 3, metrik kaçan, 50 eşli koşu)

Hipotez kısmen tuttu: topolojik gütücü sürünün karşı yanına %16 daha az geçiyor, ama iki gütücü de neredeyse hep tam hızda.

| Ölçüt | Metrik gütücü | Topolojik gütücü | Eşli fark (medyan), Wilcoxon p |
|---|---|---|---|
| Başarı oranı | 0.36 | 0.72 | — |
| Ortalama hız (m/s; üst sınır 1.5) | 1.426 ± 0.021 | 1.399 ± 0.021 | −0.026; p = 2.6e-03 |
| Taraf değiştirme / 100 s | 2.97 ± 0.17 | 2.50 ± 0.21 | −0.44; p = 1.5e-03 |
| Boşta geçen süre payı | 0 | 0 | — |

Tanımlar (eşikler bizim): hız = yol / süre; taraf değiştirme = 20 s içinde sürü merkezine göre açının 120°'den fazla değişmesi; boşta = 3 m içinde hiç kaçan görmemek. Betik: `experiments/e1_starling/herder_mechanism.py`.

### Kilitlenme: iki gütücü tek bir kopuk kaçanın etrafında

Bazı koşularda iki gütücü aynı kopuk kaçanı seçip onun iki yanında, birbirinden ~0.9 m uzakta kalıyor (gütücüler arası itme ile yönlendirme dengeleniyor). Kaçan yana kayıyor; üçü sürüden uzakta süre bitene kadar daire çiziyor.

- **Uygulama hatası değil.** Makale Bölüm VI-D'de aynı durumu yerel minimum (Şekil 12) ve takip-kaçış deseni (Şekil 11d) olarak anlatıyor; kilit ancak yakında başka bir kaçan varsa çözülüyor. Karar: raporda açıklıyoruz, yöntemi değiştirmiyoruz.
- Sıklık (tanım bizim: iki gütücü ≥ 60 s boyunca birbirine 1.5 m'den yakın, her biri en fazla 2 kaçan görüyor, sürü merkezinden 10 m'den uzak; 50 koşu): m = 3'te metrik 10/50, topolojik 10/50; m = 4'te metrik 8/50, topolojik 5/50. Kilitlenen 33 koşudan yalnızca 6'sı başarılı. 3 gütücüde iki türde de aynı sıklıkta, yani topolojik gütücünün üstünlüğünü açıklamıyor.
- Betik: `experiments/e1_starling/deadlock_scan.py`.

## 6. Hedef sayacı düzeltmesi (12.12.2026)

Hedef kafesi dışarı çıkmaya çalışan kaçanı tam r = 5 m'ye geri koyuyor, ama kayan nokta yüzünden uzaklık 5 + 1e-15 çıkabiliyor. Eski `in_goal()` (`d ≤ r`) böyle bir kaçanı bir adım içeride, bir adım dışarıda sayıyordu (koşu başına binlerce kez). Düzeltme: `d ≤ r + 1e-9` (`GOAL_TOL`), test: `test_evader_pushed_back_to_goal_border_counts_as_in_goal`.

Etki ölçümü (Mac, E1 2×2, m = 3 ve 4, seed 0–49, 400 koşu, aynı yörüngede eski ve yeni kriter): **hiçbir koşunun başarısı değişmedi**. Eski kriter başarıyı medyan 0.5 s, en fazla 8.8 s geç algılıyordu; başarısız koşularda kapsamayı ortalama 1.8 puan düşük gösteriyordu. Bu dosyadaki E1 sayıları düzeltilmiş kriterle üretildi.

## 7. Parçalanma ölçütü neden kullanılmıyor

Önerideki tanım: aralarında R_e'den kısa mesafelerden oluşan bir zincir olan kaçanlar aynı parçadır; ölçüt koşu boyunca görülen en büyük parça sayısıdır.

- E1 değerleri: R_e eşiğinde 7.2 ile 63.1 arası, gütücü sayısı arttıkça düşüyor; 2R_e eşiğinde bütün varyantlarda 1.3 ile 2.0 arası.
- Neden: gütücü yokken (α = 0) yalnızca dağılma çalışıyor ve yalnızca R_e içindeki komşulara etki ediyor (Denk. 2). Kaçanlar komşuları ~R_e uzaklığa gelince duruyor, yani tam eşikte; küçük kıpırdamalar bağlantıları koparıp geri bağlıyor. Toplanma yalnızca gütücü varken açık olduğu için kendi haline bırakılan sürü gerçekte bölünmüyor.
- Makaledeki dayanak: Bölüm I'deki üç kural, Bölüm I-B, Bölüm III kısıt 2, Bölüm IV Denk. 1–2 (s. 1708).
- Karar: raporda veriyoruz ama varyantları onunla karşılaştırmıyoruz; bir aradalık için `spread_100s` kullanıyoruz. Raporda: "What did not work" (`report/main.tex`).
- **E3 için:** engelden geçerken parçalanma ölçülecekse aynı sorun çıkar; `spread_100s` gibi bir yayılım ölçütü ya da 2R_e eşiği kullanın ve nedenini raporda yazın.

## 8. E3: içbükey engel (26.12.2026)

Ortam E1 ile aynı Mac: `experiments/e3_concave_obstacle/results/environment.txt`. 1400 koşu: 7 kural × m ∈ {3, 5} × engelli/engelsiz × seed 0–49, metrik gütücü. Tasarım seed 100–109'da denendi.

**Kararlar**
- **Engel:** Makale koordinat vermiyor; Şekil 10(b)'den okundu: köşe (8, 8), uçlar (7, 11) ve (11, 7). Yani U değil, ağzı başlangıca açık geniş bir V. `herding_sim/obstacles.py` bunu −45° döndürür (bizim başlangıç +x ekseninde).
- **Başlangıç 15 m** (12 değil): şekildeki gibi; 12 m'de başlangıç karesi engelin üstüne geliyor. Bu yüzden E3 sayıları E1 ile doğrudan karşılaştırılmaz, engelsiz kontrol koşularıyla karşılaştırılır.
- **Nokta aralığı 0.1 m** (makale 0.79 m): 0.79 m'de LCH ve NLA'da bütün sürü duvardan geçiyor.
- **Katı duvar (27.12.2026):** 0.1 m'de de duvar sızdırıyordu: HA/SAC'ta koşu başına 1–2, LCH/NLA'da 35–65 kaçan geçişi, ayrıca (saymadığımız) çoban geçişleri. Kuvvet noktalar üzerinden ortalandığı için sıklaştırmak duvarı katı yapmıyor. Artık adımın duvarı kesen kısmı siliniyor, duvar boyunca kaymak serbest; kaçan ve gütücüye aynı kural (`solid_wall.py`). Değişiklik **ilk sonuçlar görüldükten sonra**, sızıntı yüzünden yapıldı; 700 engelli koşu aynı seed'lerle yinelendi, engelsizler aynı kaldı. Eski koşular: `results/e3_runs_leaky_wall.csv`.
- **LCH ve NLA** öneride yoktu; engelin sıkı sürüyü yakalayabildiğini göstermek için eklendi.
- **Takılı koşu:** sürü merkezi hedefin dışındayken 100 s boyunca en az 0.1 m yaklaşmıyorsa. Koşulardan önce sabitlendi.

**Sonuçlar, 5 gütücü** (başarı · süre; başarısız = 1000 s)

| Kural | Engelsiz | Engelli (katı duvar) | Takılı | Eski, sızdıran duvar |
|---|---|---|---|---|
| HA | 0.72 · 545 s | 0.28 · 854 s | 0/50 | 0.46 · 0/50 |
| SAC k = 3 | 0.78 · 681 s | 0.34 · 902 s | 0/50 | 0.54 · 0/50 |
| SAC k = 7 | 0.92 · 495 s | 0.48 · 767 s | 0/50 | 0.54 · 0/50 |
| SAC k = 15 | 0.76 · 554 s | 0.28 · 876 s | 0/50 | 0.62 · 0/50 |
| SAC metrik | 0.86 · 468 s | 0.36 · 816 s | 0/50 | 0.62 · 0/50 |
| LCH | 0.98 · 40 s | 0.00 · 1000 s | 50/50 | 0.36 · 6/50 |
| NLA | 0.98 · 58 s | 0.00 · 1000 s | 50/50 | 0.24 · 14/50 |

3 gütücüde HA ve SAC engelsiz de neredeyse hiç başaramıyor (en fazla 0.22). Takılı: HA/SAC 2/250, LCH 48/50, NLA 49/50. Toplam: HA/SAC 2/500, LCH/NLA 197/200. Tümü ve aralıklar: `results/e3_summary.csv`.

- **RQ5:** orta k'nın üstünlüğü görülmedi, çünkü SAC'ta ne takılma ne bölünme oluyor (en fazla grup sayısı, 2R_e eşiği: 1.2–1.5).
- **Makaleden fark:** makalede SAC da takılıyor, bizde takılmıyor. Neden: ayrılma terimi sürüyü geniş tutuyor. t = 10 s'de cepteki kaçan: tam SAC 4, ayrılmasız 27, yalnız toplanma 99 (`sac_ablation.py`, 20 ayrı seed). Makale SAC ağırlıklarını vermiyor; fark büyük olasılıkla bundan.
- **Duvar görüşü kesmiyor (27.12.2026):** ajanlar duvarın içinden geçemiyor ama birbirini duvarın arkasından algılayıp itiyor. 5 gütücülü LCH/NLA koşularının 99/100'ünde sonda en az bir gütücü duvarın hedef tarafında. Yan deneme (`occlusion_trial.py`, seed 100–109, asıl sonuçlar görüldükten sonra): duvar görüşü de kesince LCH/NLA 19/20 takılı (kesmeyince 20/20), metrik SAC 0/10 (ikisinde de); ama LCH/NLA'da sonda hedefteki kaçan ortalaması 2 yerine 75. Yani kurallar arası fark kalıyor, "bütün sürü V'de hapis" görüntüsü görüşün kesilmemesine bağlı. Asıl deney değiştirilmedi.
- Eşik duyarlılığı (HA/SAC · LCH/NLA): 100 s 2/500 · 197/200; 150 s 0 · 190; 300 s 0 · 170. 50 s eşiği yavaş ilerleyen koşuları da sayıyor (137/500 · 199/200).
- k = 7 engelde en yüksek (0.48), ama aralıklar örtüşüyor; üstünlük iddia etmiyoruz.

## 9. Teslimler, video ve demo

- **Slaytlar ve metin (26.12.2026):** `presentation/slides.pptx` (ve `.pdf`), konuşma metni `presentation/script.md` (süre: `script.md`). İkisi de `presentation/build/build_slides.js` ile üretilir; grafikler sonuç dosyalarından gelir. Maddeler tıklamayla gelir (metindeki **[click]**); demo ve Gazebo videoları slaytın içinde kendiliğinden başlar. PDF, videoların yerine tek kare koyan `--static` sürümünden alınır.
  Akış bir hikâye: sığırcık → problem → makalenin cevabı → sorumuz ("yalnızca 7'ye baksalar?") → kapsam → yöntem → sonuçlar → sınırlar → sığırcık. Sayılar az tutuldu, ayrıntı raporda. Açılış/kapanış fotoğrafları Wikimedia Commons (Tanya Hart, CC BY-SA 2.0; C. A. Rasmussen, kamu malı); atıfları slaytlarda durmalı. Slayt 2'deki koşu seed 0, 4 çoban, makalenin yöntemi (384.6 s). Klipler: `presentation/build/make_story_clips.py`.
- **Slayt 11 (28.12.2026):** animasyon yerine gerçek koşudan iki kare: seed 47, 5 gütücü, 100. saniye, aynı başlangıç; solda NLA, sağda SAC k = 7 (`presentation/build/make_wall_stills.py`). Seed ve an görüntüsüne göre seçildi; bu not 28.12.2026'da sadelik için slayttan kaldırıldı, burada ve soru kitapçığında duruyor. SAC koşusu 390 s'de bitiyor, NLA bitmiyor (209. saniyeden sonra bir gütücü duvarın arkasında duruyor). Sayılar 5 gütücülü 50'şer koşudan: takılan LCH + NLA 100/100, HA + SAC 0/250; %86 → %36 metrik SAC. Eski klip git geçmişinde (`c231452`). Rapordaki şekil seed 0.
- **Slayt 8'deki örnek (26.12.2026):** `duel.mp4`, seed 1. Kural: 3 gütücüde en sık sonucun (yalnızca bizimki bitiriyor, 23/50) ilk seed'i. Sonuca bakılarak seçildi. Slaytta dört sonucun sayısı (23/13/9/5) var, konuşma da en sık sonuç olduğunu söylüyor; alttaki açıklama satırı 28.12.2026'da kaldırıldı. Seed 0–3 demosu artık slaytta değil, dosyası duruyor.
- **Demo:** `presentation/demo_seeds0-3.mp4` (`scripts/demo_side_by_side.py`, 20 s, 50 kat hızlı). **Seçim kuralı sonuçlardan önce sabitlendi:** 3 gütücü, ilk dört seed (0–3); üstte metrik, altta topolojik. Sonuç: seed 0 ve 2'de ikisi de başarılı (topolojik daha hızlı), seed 1'de yalnızca topolojik, seed 3'te yalnızca metrik. 50 seed'in tamamı: ikisi de 13, yalnızca topolojik 23, yalnızca metrik 5, hiçbiri 9. Sonuca bakılarak seçilen eski demo (seed 15) silindi.
- Bir seed'in sonucu makineye göre değişir; demo sunum bilgisayarında önceden denenmeli.
- **Teslim kuralları (duyuru, 26.12.2026):** rapor IEEE şablonunda, 5–8 sayfa, katkılar bölümü zorunlu; en fazla 7 dk video, herkes konuşur, YouTube linki `.txt` içinde; slaytlar `.pdf`; kod tek `.zip`. Derste canlı sunum yok, yalnızca Q&A. **Hepsinin teslimi 28.12.2026.**

## 10. Hız

Kuvvetler matris çarpımlarıyla hesaplanıyor; parçalanma her 50 adımda (5 s) ölçülüyor. Başarısız bir 10⁴ adımlık koşu tek çekirdekte yaklaşık 7 s sürüyor.

## 11. E2: algılama menzili, ROS 2 ve Gazebo (26.12.2026, Mehmet)

Ortam: Mehmet'in Mac'i (M4 Pro, macOS arm64), E1 ile aynı sürümler (Python 3.10.11, numpy 2.2.6, scipy 1.15.3): `experiments/e2_sensing_range/results/environment.txt`. Bütün E2 koşuları (R_e = 2 baseline'ı dahil) burada koşuldu. R_e = 2, R_h = 3 ayarı E1'in m = 4 sayılarını aynen verdi (0.86 · 473 s ve 0.84 · 615 s).

600 koşu: 6 menzil ayarı × metrik / sığırcık (k = 7) kaçan × seed 0–49, m = 4, metrik gütücü. **Kayıp kaçan** = koşu sonunda hedefin dışında ve her gütücüye R_h'den uzak.

| R_e / R_h (m) | Metrik: başarı · süre · kayıp | Sığırcık: başarı · süre · kayıp |
|---|---|---|
| 1.5 / 2.25 | 0 · 1000 s · 68.4 | 0 · 1000 s · 66.0 |
| 2 / 3 (makale) | 0.86 · 473 ± 71 s · 2.3 | 0.84 · 615 ± 56 s · 6.3 |
| 3 / 4.5 | 1.00 · 8 s · 0 | 1.00 · 322 ± 25 s · 0 |
| 4 / 6 | 1.00 · 8 s · 0 | 1.00 · 219 ± 9 s · 0 |
| 2 / 2 | 0.42 · 687 ± 108 s · 3.0 | 0.34 · 783 ± 86 s · 5.1 |
| 2 / 2.35 | 0.86 · 272 ± 83 s · 0.4 | 0.64 · 558 ± 93 s · 5.1 |

Aralıkların tümü: `results/e2_summary.csv`.

- **RQ4, R_e:** iki versiyon da çok bağlı. Başarıda hiçbir R_e'de ayırt edilemiyorlar; sürede metrik daha çok değişiyor (2 → 3 m: 473 → 8 s, sığırcık 615 → 322 s). Önerideki beklenti tuttu.
- **8 s şüpheliydi, kontrol edildi** (`start_size.py`, ana taramadan sonra eklendi). 8 s, kaçanın hız sınırıyla mümkün olan en kısa süre. R_e = 3 m'de ilk 10 s: metrik kaçan 99 komşunun hepsini kullanıyor, yayılım 1.0 m, kaçanların %98'i gütücü görüyor, sürü tek blok hâlinde gidiyor. Sığırcıkta 7 komşu, 3.5 m, %38. Başlangıç karesinin küçüklüğünden değil: 6 m'lik kareden de metrik 25 ± 2 s (R_e = 3) ve 12 s (R_e = 4), sığırcık 288 ± 21 s ve 183 ± 11 s.
- **Önerme 3 sınırı (R_h ≥ 2.35 m) görülüyor:** R_h 2 → 2.35 m'de başarı 0.42 → 0.86 (metrik) ve 0.34 → 0.64 (sığırcık); en az bir kaçan kaybeden koşu 26 → 3 ve 31 → 7 (50'de). Ama yeterli değil: R_e = 1.5'te sınır sağlanıyor, yine hiçbir koşu başarılı değil.
- **Fazla menzil yardım etmiyor:** metrik kaçanla R_h = 2.35 m, 3 m'den hızlı (272'ye karşı 473 s, aralıklar örtüşmüyor). RQ2 ile aynı yönde: gütücü daha az ve daha yakın kaçana bakınca daha iyi.

### ROS 2 ve RViz

Düğüm dersin Pixi/RoboStack ortamında (ROS 2 Jazzy) ilk denemede derlendi ve çalıştı. Değişenler: gütücüler RViz'de koyu görünüyordu (parlak kırmızı küre yapıldı), görünüm yakınlaştırıldı. `presentation/rviz_3herders_k7_seed0.mp4`: issue'daki komut (3 gütücü, k_h = 7, seed 0), 18 kat hızlı; E1'deki koşunun aynısı (415.8 s). Görüntü RViz'in kendi çizim penceresinden alındı, yan paneller yok.

### Gazebo

5 gütücü + 20 metrik kaçan, iki tekerlekli robot (yarıçap 10 cm), ROS 2 Jazzy + gz-sim 8.10. Betik: `run_gazebo.py`; dönüşüm ve robot modeli: `herding_ros/robots.py`.

**Kararlar**
- **Hız dönüşümü:** `v = |u|·max(0, cos e)`, `ω = 5e` (en fazla 6 rad/s), `e` = robotun yönü ile istenen hız arasındaki açı. Dönme kuralı makalenin gerçek robotlarıyla aynı: `ω = δθ/Δt`, `Δt = 0.2 s`, yani `5·δθ` (makale s. 1718). Farklar: makalenin robotları sabit hızla gidiyor (bizimki yanlış yöne bakarken yavaşlıyor) ve en fazla 47.75°/s = 0.83 rad/s dönüyor (bizimki 6 rad/s, çok daha çevik). İvme sınırları 4 m/s² ve 40 rad/s².
- **Ayar seçimi** Gazebo koşularından önce commit'lendi: en iyi = en yüksek başarı, sonra en kısa süre (metrik, R_e = 4); en kötü = en düşük başarı, sonra en uzun süre, sonra en çok kayıp (metrik, R_e = 1.5). Ara nokta olarak makalenin ayarı.
- Kaçanlar başta en az 0.3 m aralıklı (robotlar üst üste binemez), başlangıç yönleri rastgele. Karşılaştırma için aynı başlangıç konumlarıyla nokta-kütle koşuları yapıldı.
- Hedef kafesi hız sınırı olarak uygulanıyor; giren kaçan sınırın 0.1 m içinde tutuluyor.

| Ayar (20 koşu) | Nokta-kütle: başarı · süre | Gazebo: başarı · süre |
|---|---|---|
| En kötü (R_e = 1.5) | 0.35 [0.18, 0.57] · 678 ± 198 s | 0.45 [0.26, 0.66] · 640 ± 186 s |
| Makale (R_e = 2) | 1.00 · 37 ± 11 s | 1.00 · 45 ± 5 s |
| En iyi (R_e = 4) | 1.00 [0.84, 1.00] · 8 s | 1.00 [0.84, 1.00] · 9 s |

- **Eğilim robotlarda da tutuyor.** Başarısız 11 koşunun 8'inde en az bir kaçan bütün gütücülerin menzili dışında. (Düzeltme, 27.12: "kimseyi görmeyen gütücü duruyor" açıklaması yanlıştı; gütücüler içerideki kaçana takılıyor, bkz. Bölüm 12.)
- 20 kaçanla en kötü ayar bile bazen başarıyor (100 kaçanla 0/50), yani sayılar ana taramayla doğrudan karşılaştırılmaz.
- **Gazebo koşuları birebir tekrarlanmıyor** (mesajlar eşzamansız, model kaotik); aynı seed bir koşuda başarılı, ötekinde başarısız olabiliyor.
- **İlk toplu koşu değiştirildi:** komutların robotlara ulaştığını denetlemiyordu. Düğüme bağlantı beklemesi ve gecikme ölçümü eklendi (ortalama 6 ms, en fazla 96 ms; kontrol adımı 100 ms) ve 60 koşu baştan yapıldı; karar yeni sonuçlar görülmeden verildi. İlk toplu koşu aynı sonucu vermişti: 0.50 / 0.95 / 1.00.
- **Video:** 27.12'de düzeltilmiş gütücüyle yeniden çekildi, bkz. Bölüm 12.

## 12. Gütücü hedef sınırında takılıyordu (27.12.2026, Mehmet)

**Sorun.** Makalenin kuralında gütücü, hedefe girmiş kaçanı da "en dıştaki" olarak seçebiliyor. Kaçan çıkamadığı, gütücü de giremediği için gütücü sınırda duruyor. Makalenin kuralı ile bizim hedef kafesimizin birleşiminden doğuyor. Gazebo videosunda fark edildi.

**Düzeltme** (`Params`, ikisi de varsayılan olarak **kapalı**; E1–E3 makalenin kuralıyla kaldı, sayılar değişmedi):
- `skip_penned`: hedefteki kaçan hedef seçilmez.
- `search`: itecek kaçan görmeyen gütücü hedefin çevresinde sarmal çizer (tur başına R_h açılır, 25 m'de geri döner). Yalnızca kendi konumunu ve hedefi kullanır.

Betik: `experiments/e2_sensing_range/pen_fix.py`, koşular `results/pen_fix_runs.csv`. Takılma payı = gütücünün sınırda, 0.05 m/s'den yavaş ve hedefi içerideyken geçirdiği süre (koşuların ortalaması).

| 5 gütücü, 20 kaçan, nokta-kütle (20 koşu) | Makale kuralı | Yalnız `skip_penned` | İkisi birlikte |
|---|---|---|---|
| R_e = 1.5 (en kötü) | 0.35 · takılma 0.35 | 0.00 · 0 | 0.55 · 0 |
| R_e = 2 | 1.00 · 0 | 0.60 · 0 | 1.00 · 0 |
| R_e = 4 | 1.00 · 0 | 1.00 · 0 | 1.00 · 0 |

- En kötü ayarda başarısız 13 koşunun 13'ü en az bir gütücü sınırda takılıyken bitiyor. Koşular süreyle ağırlıklandırılınca bütün gütücü süresinin %49'u (yukarıdaki 0.35 koşu ortalaması).
- Yalnız `skip_penned` zararlı: gütücü boşta kalıp duruyor.
- Kalan 9 başarısız koşunun hepsi bilinen kilitlenme (birkaç gütücü tek kaçanı kovalıyor, Bölüm 5). Ona dokunulmadı.

**Ana sonuçlar etkilenmiyor** (100 kaçan, 50 koşu; makale kuralı → düzeltilmiş):

| Ayar | Başarı | Süre | Takılma (makale) |
|---|---|---|---|
| R_e = 1.5, m = 4 | 0 → 0 | 1000 → 1000 s | 0.002 |
| R_e = 2, m = 4 | 0.86 → 0.92 | 473 → 429 s | 0 |
| R_e = 2, m = 3 | 0.36 → 0.26 | 905 → 922 s | 0 |
| R_e = 2, m = 3, k_h = 7 | 0.72 → 0.78 | 678 → 608 s | 0 |

Bütün aralıklar örtüşüyor. RQ2 düzeltilmiş gütücüyle de geçerli (0.26'ya karşı 0.78).

**Gazebo, düzeltilmiş gütücü** (`run_gazebo.py --herder fixed`, 60 koşu, `results/gazebo_fixed_runs.csv`): R_e = 1.5: 0.75 [0.53, 0.89] · 592 ± 155 s; R_e = 2: 1.00 · 49 ± 6 s; R_e = 4: 1.00 · 9 s. En kötü ayarda makale kuralıyla 0.45 [0.26, 0.66] idi: artış var ama 20 koşuda aralıklar örtüşüyor, "başarı arttı" diye iddia etmiyoruz. İddia ettiğimiz: takılma bitti.

**Video** `presentation/gazebo_best_paper_worst_seed0.mp4`: düzeltilmiş gütücü, her ayarın seed 0'ı, ilk çekim. En kötü ayar bu çekimde 51 s'de bitti; toplu koşudaki aynı seed 664 s sürmüştü (Gazebo birebir tekrarlanmıyor). Tipik değil, bu yüzden videoda "15 of 20 runs finish" yazıyor. Makale kuralının takıldığı eski video git geçmişinde.

**Slaytlar:** slayt 7 (koşu sayısı) ve slayt 10 (yazı, anlatım, video) güncellendi; `slides.pptx`, `slides.pdf` ve `script.md` yeniden üretildi.

## 13. Sunumun görsel kimliği (28.12.2026)

**Fikir: sunum tek bir akşam.** Metin ve sayılar aynı kaldı; anlatım (`script.md`) değişmedi. Önceki tasarım: `presentation/v1/`.

- **Gökyüzü:** her slaytta bir ton koyulaşıyor (altın saat → alacakaranlık → gece). Renkler iki sığırcık fotoğrafına göre seçildi. Bu yüzden fotoğrafların yeri değişti: altın saat açılışta, alacakaranlık kapanışta.
- **Zemin:** açılış fotoğrafındaki ağaç hattı. Başlık her slaytta bunun üstünde, aynı yerde.
- **Kuşlar:** kaçanlar, açılış fotoğrafından kesilmiş sekiz sığırcık silueti. Ağıl açık renkli daire, gütücüler kırmızı üçgen.
- **Köşedeki ağıl:** slayt 2'deki koşu (4 gütücü, seed 0) sunum boyunca ilerliyor; slayt 1'de 0, slayt 13'te 100 kaçan içeride.
- **Renk:** gri = makale, kırmızı = yediye bakan (ve gütücüler). Başka vurgu rengi yok.
- **Yazı tipi:** yalnızca Futura (macOS'ta hazır; Windows'ta yok, orada başka yazı tipine düşer).
- **Grafikler:** başarı = 50 koşu için 50 kuş, hedefin içinde veya dışında; süre = kuşun ardında bıraktığı noktalar (nokta başına 20 s).

Çizimler sonuç CSV'lerinden ve gerçek koşulardan üretiliyor. Elle çizilen: slayt 7'deki işaretler ve slayt 12'deki yol (bir koşu değil, işaret). Slayt 4, 6 ve 7'deki kuş, menzilinde en az 20 komşu olanlar arasında yedi komşusu en uzakta olan (çizgiler görünsün diye). Slayt 11'deki seed 47 eskisi gibi.

Üretim: `python presentation/build/draw_slides.py`, sonra `node build_slides.js` ve `node build_slides.js --pdf` (PDF'i Chrome yazdırıyor, Keynote gerekmiyor).
