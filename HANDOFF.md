# Devir yönergesi — Ahmet Selim → Mehmet ve Ramazan

Tarih: 12 Aralık 2026. Simülatör çekirdeği ve E1 tamamlandı. Bu dosya, sizin
kendi deneylerinize hemen başlayabilmeniz için gereken her şeyi özetliyor.
Önce bunu, sonra `CLAUDE.md`'yi okuyun. Claude Code kullanıyorsanız o
`CLAUDE.md`'yi kendisi okur, ayrıca bir şey anlatmanıza gerek yok.

## 1. Hazır olanlar

| Ne | Nerede |
|---|---|
| Simülatör (makalenin Tablo II değerleri, hedef kafesi, Ek B toplanma formülü, 6 toplanma kuralı, metrik/topolojik kaçan ve gütücü, nokta engeller) | `herding_sim/` |
| 18 birim testi | `tests/` |
| Makalenin Şekil 9 eğiliminin yeniden üretimi | `scripts/reproduce_fig9.py`, `results/` |
| E1: 950 koşu, tablolar, grafikler, gütücü mekanizması analizi | `experiments/e1_starling/` |
| Raporun E1 bölümü (LaTeX) ve raporun ana dosyası | `report/` |
| Sunum için yan yana canlı demo ve yedek video | `scripts/demo_side_by_side.py`, `presentation/` |
| ROS 2 + RViz düğümü (henüz çalıştırılmadı, aşağıya bakın) | `ros2_ws/` |
| Kararlar, varsayımlar, reddedilen seçenekler | `docs/IMPLEMENTATION_NOTES.md` |
| Rapora mutlaka girecek notlar | `docs/REPORT_NOTES.md` |

## 2. Başlarken (ikiniz için de, 10 dakika)

```bash
git clone https://github.com/asebyrm/yzv406e-starling-herding.git
cd yzv406e-starling-herding
pip install -r requirements.txt
python -m pytest -q tests          # 18 passed görmelisiniz
python scripts/run_single.py --herders 4 --rule SAC --seed 1 --out results/run.gif
```

Sonra kendi dalınızı açın: `git checkout -b e2-mehmet` ya da `git checkout -b e3-ramazan`.

## 3. Uymamız gereken kurallar (kısaca; ayrıntısı `CLAUDE.md`'de)

1. **Herkes kendi klasöründe çalışır.** Betikler ve çıktılar `experiments/e2_…` ya da `experiments/e3_…` altında olur.
2. **`herding_sim/` herkesin kodu.** Değiştirecekseniz ayrı dalda yapın, test ekleyin, `pytest` geçsin, pull request açın.
3. **Bir deneyin bütün koşuları tek bilgisayarda yapılır.** Model kaotik: aynı seed başka bir bilgisayarda farklı sonuç verebiliyor. Biz bunu yaşadık: 3 gütücülü baseline bir makinede 0.28, öbüründe 0.14 çıktı. Karşılaştırdığınız her şeyi (baseline dahil) aynı makinede, aynı oturumda koşun. Makineyi ve numpy sürümünü sonuçlarla birlikte not edin.
4. **İstatistik aynı biçimde olsun.** Başarı oranı için Wilson %95 aralığı, süre için ortalama ± 1.96·SE. Başarısız koşu 1000 s sayılır, makaledeki gibi. Hazır fonksiyonlar `experiments/e1_starling/analyze_e1.py` içinde (`wilson`, `ci95`).
5. **Parçalanma ölçütüne güvenmeyin.** R_e eşikli parçalanma bu modelde sürünün bölünmesini ölçmüyor: gütücü yokken kaçanlar tam R_e aralıkla duruyor. Bir aradalık için `spread_100s` (sürü merkezine ortalama uzaklık, ilk 100 s) kullanın. Ayrıntılı açıklama `docs/REPORT_NOTES.md`'de.
6. **Her `run()` sonucu şunları döndürür:** `success`, `completion_time`, `coverage_rate`, `spread_100s`, `spread_mean`, `max_fragments`… Koşudan sonra kaçanların ve gütücülerin son konumları `sim.Y` ve `sim.X` içinde.

## 4. Mehmet — E2 (algılama menzili) ve Gazebo

Plan `experiments/e2_sensing_range/README.md`'de. Adım adım:

1. `experiments/e1_starling/run_e1.py`'yi `experiments/e2_sensing_range/run_e2.py` olarak kopyalayın. Ayarları değiştirin:
   - Ana tarama: `Params(n_herders=4, R_e=re, R_h=1.5*re)`, re ∈ {1.5, 2, 3, 4}; metrik kaçan ve sığırcık kaçan (`evader_k=7`).
   - Küçük tarama: `R_e=2`, `R_h` ∈ {2, 2.35, 3}.
   - Her ayar için 50 seed.
2. **Kayıp kaçan ölçütü:** Koşu bittiğinde hedefin dışında olan ve hiçbir gütücünün `R_h` menzilinde olmayan kaçanların sayısı. Bunu kendi betiğinizde `sim.Y`, `sim.X`, `sim.in_goal()` ile hesaplayabilirsiniz, çekirdeği değiştirmeniz gerekmez.
3. Not: R_e değiştiğinde gütücünün yönlendirme noktası (δ·R_e) da değişiyor. Bu, makalenin tanımı.
4. **ROS 2 + RViz:** `ros2_ws/` altındaki düğüm ROS 2 Jazzy için yazıldı ama hiç çalıştırılmadı. Dersin Pixi/RoboStack kurulumuyla şöyle denenir:
   ```bash
   cd <ROS2_macOS klasörü> && pixi shell
   cd <repo>/ros2_ws && colcon build --symlink-install && source install/setup.zsh
   ros2 launch herding_ros herding.launch.py n_herders:=3 herder_k:=7 seed:=0
   ```
   RViz'de kaçanlar yeşil, gütücüler kırmızı görünmeli. `herder_k:=0` makalenin metrik gütücüsüdür.
5. **Gazebo:** 5 gütücü ve 20 kaçan, iki tekerlekli robot olarak. İstenen hız vektörünü ileri hız ve dönme hızına çevirmeniz gerekiyor, makalenin gerçek robot deneyindeki gibi. Bunun için yeni bir düğüm yazılmalı. Mevcut `sim_node.py` iyi bir başlangıç: hız hesabı `Simulation.evader_velocity()` ve `herder_velocity()` içinde.

## 5. Ramazan — E3 (U şeklinde engel)

Plan `experiments/e3_concave_obstacle/README.md`'de. Adım adım:

1. **Engel:** Simülatör nokta engelleri zaten destekliyor: `Params(obstacles=[(x, y), ...])`. Kuvvet Denklem 3'e göre, kaçan R_e içinde, gütücü R_h içinde etkileniyor. Makalenin U engelini sık aralıklı noktalarla oluşturun. Noktalar arası mesafe 0.2–0.3 m olursa kaçanlar aradan sızmaz. Engelin konumunu ve boyutlarını makalenin VI. bölümünden alın. Bir yardımcı fonksiyon yazıp (örneğin `u_obstacle(...)`) test ekleyin.
2. **Kurallar:** HA (`aggregation="HA"`), topolojik SAC (`evader_k` = 3, 7, 15), metrik SAC; m ∈ {3, 5}; 50 seed.
3. **Takılı kalma ölçütü:** Sürü merkezi sabit bir süre boyunca (örneğin 100 s) hedefe yaklaşmıyorsa koşu "takılı" sayılır. Bunun için `run()`'ın kaydettiği değerler yetmez. Kendi döngünüzü yazın: `sim.step()`'i çağırın ve merkezi her 5 s'de bir kaydedin. Örneği `experiments/e1_starling/herder_mechanism.py`'de var.
4. **Parçalanma:** Proposal "engelden geçerken parçalanma" diyor. R_e eşikli tanım yukarıda anlatılan nedenle yanıltıcı olur, bu yüzden `spread_100s` gibi bir yayılım ölçütü ya da 2R_e eşiği kullanın. Hangisini seçtiğinizi ve nedenini raporda yazın.
5. Proposal'a göre ortak betikler ve istatistik de senin sorumluluğunda. E1'deki `wilson` ve `ci95` fonksiyonlarını ortak bir modüle taşımak iyi bir ilk iş olur, örneğin `scripts/stats.py`.

## 6. Rapor ve sunum (hepimiz)

- **Rapor:** `report/main.tex` ana dosya, E1 bölümü hazır (`report/e1_section.tex`). E2 ve E3 için aynı yapıda `e2_section.tex` ve `e3_section.tex` yazıp `main.tex`'e ekleyin. Kılavuz her üyenin katkısının raporda açıkça yazılmasını istiyor. "Team Roles and Individual Contributions" bölümü bu yüzden zorunlu.
- **Rapor formatı belli değil.** Kılavuzda yalnızca proposal için kural var (4 sayfa + 1 sayfa kaynakça). Final raporun şablonunu, sayfa sınırını ve teslim tarihini Ninova'dan ya da asistanlardan teyit edin.
- **Sunum: 30.12.2026.** Canlı demo istenebilir:
  - Ana demo: `python scripts/demo_side_by_side.py --herders 3 --seed 15` açar. Solda metrik gütücü, sağda topolojik gütücü.
  - Sunum bilgisayarında seed'i önceden deneyin, sonuç makineye göre değişebilir.
  - Yedek video: `presentation/demo_side_by_side.mp4`.
  - ROS/RViz demosu çalışırsa o da gösterilebilir.

## 7. Bilinen sorunlar ve açık noktalar

- Başarı oranımız makalenin biraz altında: 3 gütücüde 0.14 (makale ~0.25), 4–5 gütücüde 0.86 ve 0.82 (makale ~1). Eğilim aynı. Fark büyük olasılıkla makalenin vermediği ayrıntılardan geliyor. Raporda yazılacak.
- Gütücü mekanizması kısmen açıklandı: topolojik gütücü sürünün karşı yanına %18 daha az geçiyor. Başarı farkının geri kalanı açık bir soru.
- **Kilitlenme:** Bazen iki gütücü tek bir kopuk kaçanın iki yanında takılıp sürüden uzakta daire çiziyor. Bu makalenin bilinen bir zayıflığı (Bölüm VI-D, Şekil 11d ve 12), bizim hatamız değil. Raporda açıklanıyor ama sunumda gösterilmiyor. Demo bu yüzden seed 15 ile çalışıyor; seed 0'da bu kilitlenme var. Sıklığı `docs/REPORT_NOTES.md`'de.
- ROS düğümü ve Gazebo hiç denenmedi.

Sorunuz olursa Ahmet Selim'e yazın.
