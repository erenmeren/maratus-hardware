# Maratus Rev E · Prototip önizlemesi

**Seri üretim onayı yok.** Üç kartı ayrı işler olarak inceleyin. Bu arşivin tamamını üretim portalına yüklemeyin. Her kart için yalnız kendi Gerber ZIP dosyasını kullanın. Yerleştirme konumları mm, KiCad kart koordinatlarında Y yukarı. Üreticinin rotasyon, polarite ve pin 1 önizlemesini kontrol edin.

| Kart | Yığın | Otomatik dizgi | Ayrı işlem |
|---|---|---|---|
| Core | 8 katman, 1,20 mm | Ön 227 | Arka SW701 ve D703 ile P1'de 20 ayrı hedef. R314, R315, R508 boş |
| Dock tabanı | 4 katman, 1,60 mm | Ön 32, arka 16 | J2 ve J3 elle. U7, Q3, D3, R103 arkada |
| Temas kartı | 2 katman, 1,20 mm | Yok | 14 yay, R101 ve J1 kablo uçları. Boş konumlara yay takmayın |

1. Core ve tabanda SMD pedi içindeki vialar için reçine dolgusu, düzleme ve bakır kapama isteyin. Dar ped ve maske köprülerini, 0201 sınırlarını ve konektörlerin mekanik deliklerini CAM ile karşılaştırın. Gerçek yığın ve empedans kontrolünü onaylatın. Diferansiyel hedef USB 90 Ω, MIPI ve Ethernet 100 Ω, RMII ve SDIO tek uçlu 50 Ω.
2. Core üst yüz şablonunda `stencil/maratus-core-fitted-F_Paste.gtp` dosyasını kullanın. Bu dosya R314, R315 ve R508 için altı açıklığı çıkarır. Standart Gerber arşivinin F.Paste katmanı tüm pedleri içerir. İki şablonu üst üste koymayın. Dock tabanında iki yüz dizgi seçin. Temas kartının otomatik BOM ve yerleşim dosyaları boş olduğu için pakete eklenmedi.
3. `assembly.csv` ve `manual.csv` beraber kullanılmalı. `sourcing.csv` sipariş garantisi vermez. U1 ESP32-P4NRW32X, R111/R113 ve R120 tedarikini çözmeden tam dizgiye geçmeyin. P4 v3.x ile C5 modülünün gerçek işaretini ve anteni doğrulayın.
4. `print` klasöründeki dört Rev E STL birlikte kullanılmalı. Yaylar size bakarken H1 soldadır. Yön için `contact-map.svg` dosyasına bakın. Gövde, kartuş ve PCB ters yönde oturmamalı. 1,70 mm kılavuz, 1,50 mm yay gövdesi ve M2 vida başlarını gerçek numunede ölçün. STEP montajında bazı parçalar yaklaşık hacimdir.
5. Enerji vermeden önce J3–J1 kablosunu tek tek kontrol edin. Sıra PATH_A, PATH_B, GND, TX+, TX−, GND, RX+, RX−. İki kol yalnız Core'da birleşir. 5 V hatları P201/b1 ve P202/b2 üzerinde olmalı. Aksesuar USB uçlarına besleme gelmemeli. Dock USB-C üzerinden 5 V alır. RJ45 yalnız veri taşır.
6. Önce akım sınırlı prototip denemesi yapın. U17 çıkışını TP501 ile TP502 arasında ölçün. USB servisinde bağlanma ve ayrılma, Dock girişinde VIN ve VSAFE tepesi, RF ve resetler, Ethernet ile uzun yük, VDD_FLASH ve kapalı kasa sıcaklığı henüz fiziksel olarak doğrulanmadı.

Dosyaların parmak izleri `SHA256SUMS` içinde. Kaynak projedeki tam test sırası `docs/rev-e-bringup.md`, hesaplar ve kısıtlar `reports/rev-e/README.md` dosyasındadır.
