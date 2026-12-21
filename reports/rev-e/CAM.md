# Maratus Rev E · E1 prototip imalatı

**Seri üretim onayı yok.** **Beş takım için Core, Dock tabanı ve temas kartından beşer adet, toplam 15 bitmiş PCB** sipariş edilir. Üç kartı ayrı işler olarak inceleyin. Üreticiye [İngilizce imalat talimatını](FABRICATION.md) iletin. E1 kodu dizgi ve paket sürümüdür. PCB sürümü E olarak kalır. Bu arşivin tamamını üretim portalına yüklemeyin. Her kart için yalnız kendi Gerber ZIP dosyasını kullanın. Yerleştirme konumları mm, KiCad kart koordinatlarında Y yukarı. Üreticinin rotasyon, polarite ve pin 1 önizlemesini kontrol edin.

| Kart | Yığın | Otomatik dizgi | Ayrı işlem |
|---|---|---|---|
| Core | 8 katman, 1,20 mm | Ön 227 | Arka SW701 ve D703 ile P1'de 20 ayrı hedef. R314, R315, R508 boş |
| Dock tabanı | 4 katman, 1,60 mm | Ön 32, arka 16 | J2 ve J3 elle. U7, Q3, D3, R103 arkada |
| Temas kartı | 2 katman, 1,20 mm | Yok | 14 yay, R101 ve J1 kablo uçları. Boş konumlara yay takmayın |

1. Core ve tabanda **Standard PCBA**, ENIG, [ped içinde via dolgusu ve bakır kapama](https://jlcpcb.com/help/article/via-in-pad-pofv-guide), [empedans kontrolü](https://jlcpcb.com/impedance) ve ölçüm kuponu isteyin. Core için JLC08121H-3313, taban için JLC04161H-3313 yığınını teyit ettirin. USB 90 Ω, DSI ve Ethernet 100 Ω diferansiyel, RMII ve SDIO 50 Ω tek uçlu. 0,20 mm pedler, 0,35 mm adım, maske ve 0201 dizgi için üretici CAM onayı alın.
2. [Dizgi için](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) iki karta da üretici [taşıma kenarı ve hizalama işaretleri](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order) eklemeli. Taban 46,2 × 25,0 mm. [Üreticinin açıklamasına](https://jlcpcb.com/help/article/common-pcba-after-sales-issues-and-faq) göre 70 × 70 mm asgari işleme boyutu taşıma kenarlarıyla da sağlanabilir. Ölçü ve sipariş adedini panel çizimi üzerinden teyit ettirin. BOM ve CPL tek kart içindir. Core üst pasta katmanı `maratus-core-F_Paste.gtp` E1 Gerber arşivinde hazır. 799 açıklık var. R314, R315 ve R508 boş. Core arka şablonu ve temas kartı şablonu sipariş etmeyin.
3. `assembly.csv` ve `manual.csv` beraber kullanılmalı. Core R709 için Vishay TNPW04023K92BEED, C4000048, 3,92 kΩ, %0,1, 25 ppm/K seçin. `sourcing.csv` sipariş garantisi vermez. U1 ESP32-P4NRW32X, R111/R113 ve R120 tedarikini çözmeden tam dizgiye geçmeyin. P4 v3.x ile C5 modülünün gerçek işaretini ve anteni doğrulayın.
4. `print/lens` içindeki `dock-contacts.stl` ile üç `tile-*.stl` aynı setten olmalı. Yalnız 14 yay takın. P108, P109, P205, P206, P207 ve P209 boş kalır. Yaylar size bakarken H1 soldadır. Yön için `contact-map.svg` dosyasına bakın. Gövde, kartuş ve PCB ters yönde oturmamalı. 1,70 mm kılavuz, 1,50 mm yay gövdesi ve M2 vida başlarını gerçek numunede ölçün. STEP montajında bazı parçalar yaklaşık hacimdir.
5. Enerji vermeden önce J3–J1 kablosunu tek tek kontrol edin. Sıra PATH_A, PATH_B, GND, TX+, TX−, GND, RX+, RX−. İki kol yalnız Core'da birleşir. 5 V hatları P201/b1 ve P202/b2 üzerinde olmalı. Aksesuar USB uçlarına besleme gelmemeli. Dock USB-C üzerinden 5 V alır. RJ45 yalnız veri taşır.
6. Önce akım sınırlı prototip denemesi yapın. U17 çıkışını TP501 ile TP502 arasında ölçün. USB servisinde bağlanma ve ayrılma, Dock girişinde VIN ve VSAFE tepesi, RF ve resetler, Ethernet ile uzun yük, VDD_FLASH ve kapalı kasa sıcaklığı henüz fiziksel olarak doğrulanmadı.

Bağımsız Gerber kontrolünden geçen beş takımlık üretici paketinde her kart için ayrı IPC-D-356A elektriksel test dosyası yer alır. Üreticiden 15 kartın tümü için açık/kısa devre testi, 1 numaralı ped ve polarite önizlemesi isteyin. Üretici destekliyorsa ilk dizgiyi kontrol ettikten sonra diğer dördüne geçin.

Dosyaların parmak izleri `SHA256SUMS` içinde. Kaynak projedeki tam test sırası `docs/rev-e-bringup.md`, hesaplar ve kısıtlar `reports/rev-e/README.md` dosyasındadır.
