# Maratus Rev E · Core ve Dock denetimi

**21 Aralık 2026 · Prototip adayı. Seri üretim onayı bekliyor.** Kaynak dalı `codex/core-dock-rev-e`. [Rev D](../rev-d/README.md) için kaydedilen `7500ecf` sürümüyle karşılaştırıldı. [Değişiklik kontrolünde](delta.txt) eski pedlerin tüm ağları aynı kaldı. Core'da hiçbir iz veya via kaldırılmadı. Üç kartın bakır katman sayısı 8 / 4 / 2.

[Şartname](../../docs/design-spec.md) · [Yerleşim](../../docs/layout-brief.md) · [Numune planı](../../docs/rev-e-bringup.md) · [PCB özetleri](boards.sha256) · [Mekanik dosya özetleri](mechanical.sha256)

## 1. Ters montaj

![Temas kartının yaylı yüzü ve besleme kolları](contact-map.svg)

P202 ters takıldığında 5 V kolu Core P1.a9 üzerinden ACC_USB_DN hattına ulaşabilir. Korumayı iki arayüzde kurduk.

- **PCB → kartuş.** Sol M2 deliği kaydırıldı ve arka yüze üçgen kondu. Rev E [kartuşunda](../../mechanical/dock/maratus-rev-e-contacts-print.stl) on dört yay kılavuzu var. Core'un yirmi hedefi korundu. [Katı model testinde](keying.txt) doğru yönde bütün yaylar oturdu. Ters yönde P102, P104, P105, P106, P202 ve P203 kapalı yüzeye geldi. Vida deliği eksenleri 0,934 mm şaştı.
- **Kartuş → gövde.** İki kulağın ortak ekseni ve karşılıkları 1,15 mm kaydırıldı. Doğru yönde gövde çakışması 0,000 mm³, 180° ters yönde 24,323 mm³. [Gövde](../../mechanical/dock/maratus-rev-e-shell.stl), [çekmece](../../mechanical/dock/maratus-rev-e-drawer.stl) ve [plaka](../../mechanical/dock/maratus-rev-e-plate.stl) aynı setten kullanılmalı.
- **Sınır.** [Montaj modeli](../../mechanical/dock-lens-tile/maratus-dock-lens-tile-assembly.step) bazı gövdeler için yaklaşık hacimler kullanıyor. [Dört STL dosyasında](mesh.txt) her kenar ters yönlü eşiyle kapanıyor. [Mekanik kontrolde](mechanical.txt) geniş FPC altında 0,37 mm kaldı. Yay kılavuzu radyal payı yalnız 0,10 mm. Baskı toleransı, bükülme, vida ve gerçek kablo demetiyle enerjisiz deneme şart. Mekanik önlem yanlış kablolamayı veya eğik teması algılamaz.

## 2. Servis portunun VBUS algılaması

R708 31,6 kΩ olarak kaldı. R709 için 3,01 kΩ seçildi. İkisi de [Yageo RT](../../docs/reference/yageo_rt_series.pdf) 0402, %0,1 ve 25 ppm/K. [TPS3700 s.6](../../docs/reference/tps3700.pdf#page=6) B karşılaştırıcısı yükselirken 396–404 mV, düşerken 387–400 mV sınırlarına sahip. U14 [TS3USB31E](../../docs/reference/ts3usb31e.pdf) veri yolunu OE düşükken bağlar.

Hesap `VBUS = VIT × (1 + R708/R709) + IIN × R708`. [Sonuçlar](revision.txt) iki direncin tolerans ve sıcaklık sapmalarının ters yönlü olmasına izin verir. ±15 nA değeri veri sayfasında 0,1 V girişte verildiği için eşikte bir duyarlılık varsayımıdır.

| Koşul | Veri bağlanır | Veri ayrılır |
|---|---|---|
| Başlangıç toleransı ve giriş akımı | 4,545–4,654 V | 4,441–4,608 V |
| Ek olarak 100 K sıcaklık farkı | 4,524–4,676 V | 4,421–4,629 V |

[Espressif'in kendinden beslemeli USB cihazı kılavuzundan](https://docs.espressif.com/projects/esp-usb/en/latest/esp32p4/usb_device.html) 4,35–4,75 V aralığını proje hedefi aldık. Bu kılavuz TinyUSB içindir. GPIO24/25 Serial/JTAG anahtarının çalışmasını ayrıca doğrulamak gerekiyor. 4,99 kΩ ile yaklaşık 2,93 V'a inen nominal eşik, Dock beslemesinde VBUS kaybolurken veriyi gereğinden uzun süre bağlı tutar. Düşük gerilimli kabloyla servis erişimi garanti edilmez. Numunede iki yönlü gerilim taraması ve programlama yapılmalı.

## 3. Kılıf, ölçüm ve sipariş

| Değişen | Sonuç |
|---|---|
| Dock R103 | [Yageo RV1206FR-071ML](../../docs/reference/yageo_rv_series.pdf), 1 MΩ %1, 0,25 W, en fazla 500 V. C105 1 nF 2 kV ile paralel. 2 kV dayanım veya izolasyon iddiası yok. Çekmecede 1,4 mm cep var. |
| [Würth RJ45](../../docs/reference/wurth_7499010121A.pdf) | Dört katmanda CHASSIS için 0,50 mm proje kuralı. KiCad bakır geometrisinde ön/arka asgari 0,512 / 0,523 mm. [TX yolları](checks.txt) 21,9849 ve 21,9850 mm. Kablo dahil bütün kanal için numune testi gerekiyor. |
| U17 | Ön yüzde TP501 PHY_3V3 ve TP502 GND arası 2,20 mm. U17.5 ile TP501 merkezleri 2,48 mm. U17 çıkışı ile U7 ve P4 yük uçlarını ayrı ölçün. |
| L401 | Şema ve BOM aynı [Coilcraft LPS4018-472MRC](https://www.coilcraft.com/en-us/products/power/shielded-inductors/ferrite-drum/lps/lps4018/lps4018-472/) ve C4153163 kodunu taşır. [Yerel veri sayfası](../../docs/reference/coilcraft_lps4018.pdf). |
| Dizgi | [BOM ve CPL](handoff.txt) ile [pasta Gerber dosyası kontrolü](revision.txt) tabanda 32 ön ve 16 arka yerleşimi kapsar. J2/J3 elle takılır. Core 227 otomatik ve 3 manuel referans, temas kartı 16 manuel referans. [Dizgi](assembly.csv) ve [manuel montaj](manual.csv) birlikte kullanılmalı. P1 yirmi ayrı hedeftir. |

[Stok taramasında](sourcing.csv) 85 kodun 82'si stokta göründü. R709, R103 ve L401 buna dahil. **ESP32-P4NRW32X C54540373, R111/R113 C20014212 ve R120 C4306675** stokta görünmedi. Bu durum kamuya açık katalog sayfasından alındı. Satın alınabilir adet ve teslim tarihi teyit edilmedi. İşlemci revizyonu, direnç toleransı veya sıcaklık katsayısını doğrulamadan muadil kullanmayın.

Core R314, R315 ve R508 boş kalacak. Standart ön yüz pasta Gerber'inde bu üç ayak izine açıklık var. [Ek üst yüz şablonu](revision.txt) yalnız bu altı açıklığı çıkarır. Dizilecek 227 parça için 799 açıklık standart çıktıyla karşılaştırıldı. [CAM notları](CAM.md) iki dosyanın kullanımını açıklar.

[Üretici incelemesi](factory.txt) için Core 215 ve tabanda 60 via merkezi SMD bakırı içinde. Düzlemsel dolgu ve kapama, gerçek yığın, empedans kuponları, maske ve dar pedler için CAM onayı alın. [Ek delik taraması](dfm.txt) üç kartta temiz. [KiCad çıkışıyla](https://jlcpcb.com/help/article/how-to-generate-the-bom-and-centroid-file-from-kicad) konumlar, açılar ve yüzler eşleştirildi. Üreticinin fiziksel pin 1 ve polarite önizlemesini ayrıca kontrol edin.

## 4. Sonuçlar ve açık işler

- [KiCad 10.0.9](checks.txt) üç kartta sıfır ERC/DRC bulgusu, sıfır kopuk bağlantı ve sıfır şema farkı verdi. Raporda etkin olmayan kategoriler de listeleniyor. Core, taban ve temas kartında 836 / 180 / 30 şema ucu karşılaştırıldı. [GPIO](pinmap.txt) 36 ve [bağlantı](netlist.txt) 56 kontrolü geçti. [FPC](fpc.txt) 20/20. [Sıfırdan kurulum](rebuild.txt) birebir eşleşti.
- [Yerleşim](layout.txt) 191 başarılı kontrol, 0 hata, 0 uyarı, 1 açık proje istisnası ve 76 bilgi. [Kasıtlı hatalar](negative.txt) reddedildi. P4'teki altı kısa güç çıkışı için ince ped ve üretilebilirlik değerlendirmesi devam ediyor.
- [Dock](dock-paths.txt) 120 statik senaryo ve [akım profili](profile.txt) sınandı. 1,5 A kaynakta parlaklık ve ses kısıtını gerçek yükte sınayın. [Ani takma hesabında](hotplug.txt) 96 varsayımsal durumda ham VIN en çok 7,628 V oldu. Bu değer eFuse çıkışı VSAFE'i göstermez. İki hattı eşzamanlı ölçün.
- [Bakır](copper.txt), [statik toleranslar](power.txt), [geçiş](transient.txt), [PDN](pdn.txt), [empedans](impedance.txt) ve [kesit duyarlılığı](sections.txt) yeniden hesaplandı. Ortak beslemeye rağmen RMII yüksek seviye kağıt üzerindeki en kötü durumda sıfır marjlı. [Panel akımı](panel.txt) R409 5,62 Ω ile başlangıç toleransında 33,12–39,54 mA. Soğuk/sıcak parlaklığı, 3V3 çökmesini, RF yayını ve resetleri kontrol edin.
- [Normal](thermal.txt) ve [yüksek yük](thermal-stress.txt) tahminleri ile [kasa modeli](housing.txt) yenilendi. 25 °C ortamda 2,88 W kart kaybı ve arka ısı atımının dörtte bire düştüğü varsayımında PCB ortalaması 94,2 °C. Bu bir duyarlılık senaryosu. Gerçek sıcaklık, yarı iletken birleşim sıcaklığı ve dokunma güvenliği ölçülmedi. Akım ve sıcaklık kısıtını doğrulamadan tam yükü sürdürmeyin.
- [Ölçüm dosyası](scope-selftest.txt) ve [zamanlama](timing-selftest.txt) araçları sentetik verilerle sınandı. Fiziksel ölçüm yapılmadı.

### FLASH beslemesi

**V8 açık.** U1.71–U1.30 için proje hedefi 10 mm, merkezler arası düz mesafe 10,65 mm ve iz uzunluğu 11,32 mm. İki paralel kol değiştirilmedi. [DC hesabı](flash.txt) 20 °C'de 0,0125 mm ağ ile 6,765 mΩ verdi. Bu sonuç RF ve flaş yükünde besleme gürültüsünü açıklamaz. C222, C209 ve U3.8 üzerinde ölçün.

### Model sınırı ve tekrar üretim

[İki Core alan kesitinin ve altı dönüştürücü senaryosunun girdileri](model-inputs.txt) son kartla karşılaştırıldı. [Rev D openEMS](em.txt) ve [ngspice](buck.txt) çözümleri yeniden koşturulmadı. [Kayıtlı girdiler ve ham veriler](reference-models.sha256) yerel analiz dizinini içerir. [Kaydedilmiş dalga pencereleri](waveforms.txt) Rev E bakır kayıplarıyla yeniden değerlendirildi. Bu alan kesitleri yeni Dock TX geometrisini kapsamaz. Kablo ve yaylar üzerinden 100BASE-TX doğrulaması açık.

[Yeniden üretim komutları](../../README.md) ana sayfada. Tam çalışma iki uzun çözümü de üretir. `python3 tools/reve_delta.py` için Rev D Git geçmişi gerekir. [Temas kontrolü](../../tools/reve_keying.py) STEP ve baskı seti üretilirken çalışır. [Çıkış denetimi](../../tools/reve_checks.py) hızlı çalışmaya da dahildir.
