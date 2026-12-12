# Rapora eklenecekler

Final raporda mutlaka geçmesi gereken notlar. Sayılar
`experiments/e1_starling/results/` altındaki 12 Aralık 2026 koşularından.
Herkes kendi deneyinin notlarını buraya ekleyebilir.

## Parçalanma ölçütü

Karar: Ölçütü raporda tutuyoruz ama varyantları onunla karşılaştırmıyoruz. Nedenini makaleden alıntıyla açıklıyoruz.

- **Proposal'daki tanım:** Aralarında R_e'den (2 m) kısa mesafelerden oluşan bir zincir olan kaçanlar aynı parçadır. Ölçüt, koşu boyunca görülen en büyük parça sayısıdır.
- **E1'de çıkan değerler (koşu başına en büyük parça sayısının ortalaması):** R_e eşiğinde 9.7 ile 66.1 arası; gütücü sayısı arttıkça düşüyor. 2R_e eşiğinde bütün varyantlarda 1.2 ile 2.0 arası.
- **Neden:** Gütücü yokken (Denklem 1'de α = 0) yalnızca dağılma kuvveti çalışıyor ve bu kuvvet sadece R_e içindeki komşulara etki ediyor (Denklem 2). Kuşlar komşuları yaklaşık R_e uzaklığa gelince duruyor, yani tam eşiğin üstünde. Küçük kıpırdamalar bağlantıları koparıp geri bağlıyor. Toplanma da yalnızca gütücü varken açık olduğu için kendi haline bırakılan sürü gerçekte hiç bölünmüyor.
- **Makaledeki dayanak:** Bölüm I'deki üç kural, Bölüm I-B (bencil sürü; toplanan sürünün korunmasının gerekmemesi), Bölüm III kısıt 2, Bölüm IV Denklem 1–2 (s. 1708).
- **E3 için not:** E3'te engelden geçerken de parçalanma ölçülecek; aynı sorun orada da çıkar.

Rapora yapıştırılacak paragraf (`report/e1_section.tex` içinde zaten var; kaynakça anahtarı `primary`):

```latex
\paragraph{Fragmentation.}
Following the proposal, we counted fragments as groups of evaders linked
by a chain of pairwise distances shorter than $R_e$. This metric turned
out to be uninformative in our setting. With the $R_e$ threshold, the
mean maximum number of fragments ranged from 9.7 to 66.1 across the
E1 variants and fell steadily as herders were added. With a $2R_e$
threshold it stayed between 1.2 and 2.0 for every variant.
The cause lies in the evader model of \cite{primary}. When no herder
is within range ($\alpha_j=0$ in Eq.~(1)), only the dispersion term is
active, and it acts only on neighbours closer than $R_e$ (Eq.~(2)).
In the authors' words, ``the dispersion stops when the evaders can no
longer see each other'' \cite[Sec.~IV]{primary}, which leaves the
evaders in a lattice-like arrangement with spacing close to $R_e$.
Neighbouring evaders therefore sit right at the threshold distance, and
small movements are enough to break or restore links. The $R_e$ count
mostly reflects how long evaders were left without a nearby herder, not
a real split of the herd. Because aggregation is switched on only when
a herder is present, an undisturbed herd never actually breaks apart,
so a larger threshold always finds one or two groups. We report the
values for completeness but compare variants by success rate,
completion time and coverage.
```

## Yöntem kararları

Makalede açıkça verilmeyen ya da bizim seçtiğimiz her ayrıntı raporun Yöntem bölümünde yazılmalı.

| Karar | Ne yaptık | Gerekçe ve kaynak |
|---|---|---|
| Hedef kafesi | Hedefe giren kaçan çıkamıyor, gütücü hedefin içine giremiyor | Makale Bölüm VI. Bu olmadan 4 ve 5 gütücüyle de 50 koşunun hiçbiri başarılı olmadı (kapsama ~0.25) |
| Toplanma kuvvetinin biçimi | Yerel kütle merkezine olan fark: −(k_a/N_j) Σ (y_j − y_k) | Makale Ek B; makalenin açıkça yazdığı tek toplanma formülü. m = 2–5 başarı: Ek B biçimiyle 0 / 0.14 / 0.86 / 0.82; birim vektör biçimiyle 0 / 0.28 / 0.58 / 0.82 (50 koşu); makalede 0 / ~0.25 / ~1 / 1. Seçimin dayanağı sayılar değil, formülün makalede yazılı olması |
| SAC ağırlıkları | Ayrılma, hizalanma, toplanma eşit: (1, 1, 1) | Makale ağırlık vermiyor, kodu da yayımlanmamış; ekip kararı |
| Topolojik kaçan | Toplanma için R_e içindeki en yakın k = 7 komşu; dağılma ve kaçma metrik kalıyor | Proposal: topolojik = algılama menzili içindeki en yakın k |
| Topolojik gütücü | R_h = 3 m içindeki en yakın k_h = 7 kaçan arasından hedefe en uzak olanı seçiyor | Proposal ile aynı tanım; k_h = 7 bizim seçimimiz |
| Varsayılan diğer değerler | Arena yarı genişliği 30 m, sınır sertliği 2, gütücü başlangıç yarıçapı 2 m, SAC ayrılma menzili 1 m, LCH uzunluğu 1 m, RAN gürültüsü 1 | Makalede verilmiyor; bizim varsayımımız |

Yeniden üretim: eğilim aynı (gütücü sayısı arttıkça başarı artıyor, süre kısalıyor), ama başarı makaledekinin altında kalıyor: m = 3'te 0.14 (makale ~0.25), m = 4–5'te 0.86 ve 0.82 (makale ~1).

## E1 sonuçları (başarı · ortalama süre, başarısız = 1000 s)

| Varyant | m = 2 | m = 3 | m = 4 | m = 5 |
|---|---|---|---|---|
| Metrik kaçan + metrik gütücü (makale) | 0 | 0.14 | 0.86 · 492 s | 0.82 · 393 s |
| Sığırcık kaçan + metrik gütücü | 0 | 0.04 | 0.72 · 721 s | 0.90 · 445 s |
| Metrik kaçan + topolojik gütücü | 0 | 0.76 | 0.92 · 247 s | 0.96 · 157 s |
| Sığırcık kaçan + topolojik gütücü | 0 | 0.50 | 0.76 · 515 s | 0.76 · 451 s |

k taraması (sığırcık kaçan, metrik gütücü, m = 4): k = 3: 0.44 · 887 s; k = 7: 0.74 · 658 s; k = 15: 0.64 · 683 s; metrik kaçan: 0.86 · 492 s. k = 3 açıkça kötü; k = 7 ile 15 ayırt edilemiyor.

## Bir aradalık (RQ3): sürü yayılımı

Parçalanmanın yerine kullanılan ölçüt: kaçanların sürü merkezine ortalama uzaklığı, koşunun ilk 100 s'si boyunca 5 s'de bir ölçülüp ortalanır (`spread_100s`). İlk 100 s'de bütün koşular hâlâ sürdüğü için ölçüt koşunun ne kadar uzun sürdüğünden etkilenmez. Sürü dinamiği değişmedi: ölçüt eklendikten sonraki 950 koşu, öncekilerle başarı, süre ve kapsama açısından birebir aynı.

| k taraması (metrik gütücü, m = 4) | Yayılım, ilk 100 s (m) |
|---|---|
| k = 3 | 5.42 ± 0.04 |
| k = 7 | 5.37 ± 0.08 |
| k = 15 | 5.28 ± 0.05 |
| Metrik kaçan (R_e içindeki herkes) | 4.95 ± 0.08 |

- k arttıkça sürü biraz sıkılaşıyor, ama k değerleri arasındaki fark metrik modelle olan farkın yanında küçük.
- Sığırcık kaçanlar metrik gütücüyle her m'de daha gevşek bir sürü oluşturuyor (m = 4: 5.37'ye karşı 4.95 m). Makale de sıkı bir sürünün gevşek olandan çok daha kolay güdüldüğünü söylüyor (Bölüm VI). RQ1'deki yavaşlamanın en olası nedeni bu.

## Gütücü mekanizması (m = 3, metrik kaçan, 50 eşli koşu)

Hipotez yalnızca kısmen tuttu: topolojik gütücü sürünün karşı yanına %18 daha az geçiyor, ama iki gütücü de neredeyse hep tam hızda.

| Ölçüt | Metrik gütücü | Topolojik gütücü | Eşli fark (medyan), Wilcoxon p |
|---|---|---|---|
| Başarı oranı | 0.14 | 0.76 | — |
| Ortalama hız (m/s; üst sınır 1.5) | 1.442 ± 0.018 | 1.405 ± 0.018 | −0.031; p = 4.8e-06 |
| Taraf değiştirme / 100 s | 3.10 ± 0.15 | 2.53 ± 0.18 | −0.54; p = 1.9e-05 |
| Boşta geçen süre payı | 0 | 0 | — |

- Ölçütlerin gerekçesi: hız = yol / süre (toplam yol başarısız koşuların 1000 s sürmesinden etkilenir); taraf değiştirme = 20 s içinde sürü merkezine göre açının > 120° değişmesi (eşikler bizim seçimimiz); boşta süre = 3 m içinde hiç kaçan görmeme.
- Betik: `experiments/e1_starling/herder_mechanism.py`.

## Kilitlenme: iki gütücü tek bir kopuk kaçanın etrafında

Bazı koşularda iki gütücü aynı kopuk kaçanı "en uzaktaki" seçiyor ve onun iki yanında, birbirinden yaklaşık 0.9 m uzakta kalıyor (gütücüler arası itme ile yönlendirme kuvveti burada dengeleniyor). Kaçan ikisinden de kaçıp yana kayıyor; üçü sürüden uzakta süre bitene kadar daire çiziyor, kalan gütücüler sürüyü tek başına sürmeye çalışıyor.

- **Bu bir uygulama hatası değil.** Makale aynı durumu Bölüm VI-D'de yerel minimum (Şekil 12) ve takip-kaçış deseni (Şekil 11d) olarak anlatıyor ve yöntemin bunu engelleyemediğini söylüyor; kilit ancak yakında başka bir kaçan varsa çözülüyor. Karar: raporda açıklıyoruz, yöntemi değiştirmiyoruz, sunumda göstermiyoruz.
- **Sıklık** (tanım bizim: iki gütücü ≥ 60 s boyunca birbirine 1.5 m'den yakın, her biri en fazla 2 kaçan görüyor, sürü merkezinden 10 m'den uzak; 50 koşu):

| | Metrik gütücü | Topolojik gütücü |
|---|---|---|
| m = 3 | 5/50 | 8/50 |
| m = 4 | 12/50 | 3/50 |

- Kilitlenen 28 koşudan yalnızca 5'i yine de başarılı. Kilitlenme iki gütücü türünde de başarıyı düşürüyor, ama 3 gütücüde topolojik gütücünün üstünlüğünü açıklamıyor.
- Betik: `experiments/e1_starling/deadlock_scan.py`; sonuçlar `results/deadlock_scan_m3_m4.csv`.

## Tekrarlanabilirlik

E1 ve gütücü analizi aynı makinede koşuldu (Claude Science VM, macOS arm64, numpy 2.2.6); m = 3 metrik kaçan koşuları E1 ile seed seed aynı. Rapora: "Results are reproducible for a given seed on the same machine and library versions; across machines, floating-point differences change individual runs but not the aggregate trends."
