# Maratus Rev E · Core ve Dock denetimi

**23 Aralık 2026 · Core E4, Dock tabanı ve temas kartı E · Prototip adayı. Seri üretim onayı bekliyor.** E4, `71c69bb` sürümündeki E2'nin kart kenarındaki iki çıkıntıyı kaldırır, vida deliklerini simetrik yapar ve sayısını dörde indirir. Buzzer yerine konuşma ve melodi çalan bir hoparlör ile yükselteci gelir. [Karşılaştırmada](delta.txt) öteki parçalar ve ped ağları aynı kaldı. SW701, D703, D101, J1 ve H2 yer değiştirdi, H5 ve buzzer devresinin yedi parçası kalktı, U19, C708, C709 ve LS701 eklendi. İki Dock kartı E2 ile bayt bayt aynı. Üç kartın bakır katman sayısı 8 / 4 / 2.

[Şartname](../../docs/design-spec.md) · [Yerleşim](../../docs/layout-brief.md) · [Numune planı](../../docs/rev-e-bringup.md) · [PCB özetleri](boards.sha256) · [Mekanik dosya özetleri](mechanical.sha256)

**E4 sipariş dosyaları.** [Arşiv doğrulama kaydı](release.txt) paketteki dosyaları bu üç kartın yeni dışa aktarımıyla karşılaştırır. [İngilizce üretici talimatı](FABRICATION.md) ve [Türkçe sipariş notları](CAM.md) aynı setle kullanılmalı. Panel tasarımını ve üretici onayını bekleyin. [Baskı kontrolü](print.txt) 14 STL dosyasını kapsar. Yedi tuş deneme kopyasının her birinden çakışan iki köşesi olan sıfır alanlı tek üçgen çıkarıldı. CAD katıları değişmedi.

[Beş takımın kabul tablosu](pilot-5.md) ve [Gerber bağlantı doğrulaması](cam-5.txt) sipariş öncesi son kontroldür. 1.076 şema ucu eşleştirildi. Üç kartın toplam 767 delik ve 1.054 SMD noktası incelendi. Kart başına tekil dosyalar kullanıldı.

## 1. Ters montaj

![Temas kartının yaylı yüzü ve besleme kolları](contact-map.svg)

P202 ters takıldığında 5 V kolu Core P1.a9 üzerinden ACC_USB_DN hattına ulaşabilir. Korumayı iki arayüzde kurduk.

- **PCB → kartuş.** Sol M2 deliği kaydırıldı ve arka yüze üçgen kondu. Rev E [kartuşunda](../../mechanical/dock/maratus-rev-e-contacts-print.stl) on dört yay kılavuzu var. Core'un yirmi hedefi korundu. [Katı model testinde](keying.txt) doğru yönde bütün yaylar oturdu. Ters yönde P102, P104, P105, P106, P202 ve P203 kapalı yüzeye geldi. Vida deliği eksenleri 0,934 mm şaştı.
- **Kartuş → gövde.** İki kulağın ortak ekseni ve karşılıkları 1,15 mm kaydırıldı. Doğru yönde gövde çakışması 0,000 mm³, 180° ters yönde 24,323 mm³. [Gövde](../../mechanical/dock/maratus-rev-e-shell.stl), [çekmece](../../mechanical/dock/maratus-rev-e-drawer.stl) ve [plaka](../../mechanical/dock/maratus-rev-e-plate.stl) aynı setten kullanılmalı.
- **Sınır.** [Montaj modeli](../../mechanical/dock-lens-tile/maratus-dock-lens-tile-assembly.step) bazı gövdeler için yaklaşık hacimler kullanıyor. [Dört STL dosyasında](mesh.txt) her kenar ters yönlü eşiyle kapanıyor. [Mekanik kontrolde](mechanical.txt) geniş FPC altında 0,37 mm kaldı. Yay kılavuzu radyal payı yalnız 0,10 mm. Baskı toleransı, bükülme, vida ve gerçek kablo demetiyle enerjisiz deneme şart. Mekanik önlem yanlış kablolamayı veya eğik teması algılamaz.

## 2. Servis portunun VBUS algılaması

R708 [Yageo RT](../../docs/reference/yageo_rt_series.pdf) 31,6 kΩ, R709 [Vishay TNPW04023K92BEED](../../docs/reference/vishay_tnpw_e3.pdf) 3,92 kΩ (C4000048). İkisi de 0402, %0,1 ve 25 ppm/K. [TPS3700 s.6](../../docs/reference/tps3700.pdf#page=6) B karşılaştırıcısı yükselirken 396–404 mV, düşerken 387–400 mV sınırlarına sahip. [TS3USB31E](../../docs/reference/ts3usb31e.pdf) U14 veri yolunu OE düşükken bağlar.

Hesap `VBUS = VIT × (1 + R708/R709) + IIN × R708`. [Testler](revision.txt) iki direncin başlangıç toleransı ve sıcaklık sapmalarını bağımsız ele alır. ±15 nA giriş akımı 0,1 V'ta belirtildiği için eşikte duyarlılık varsayımıdır. 100 K sapma bir sınır hesabıdır.

| Koşul | Veri bağlanır | Veri ayrılır |
|---|---|---|
| Başlangıç toleransı ve giriş akımı | 3,581–3,668 V | 3,500–3,631 V |
| Ek olarak 100 K sıcaklık farkı | 3,566–3,684 V | 3,484–3,648 V |

1. [USB 2.0 Connect Timing ECN](https://www.usb.org/document-library/usb-20-specification) Tablo 7-7 oturum eşiği 0,8–4,0 V. Yükselişte üst sınıra 316 mV kalır. Önceki 3,01 kΩ ve 3,40 kΩ bu hedefi kaçırır. [Espressif'in TinyUSB açıklamasındaki](https://docs.espressif.com/projects/esp-usb/en/latest/esp32p4/usb_device.html) 4,35–4,75 V aralığını Serial/JTAG anahtarına zorunlu tutan eski kabul testi kaldırıldı.
2. [USB Type-C 2.5](https://www.usb.org/document-library/usb-type-cr-cable-and-connector-specification-release-25) Tablo 4-3 ve §4.5.2.2.5.2 uyarınca 5 V alıcısının 0,8–3,67 V ayrılma aralığı veri anahtarı için de proje hedefi seçildi. En dar pay **22 mV**. U15'in tek görevi veri anahtarını sürmek. Type-C durum geçişleri ve zamanlama ayrıca ölçülmeli.
3. Dock beslemesinde [P4 GPIO25](../../docs/reference/esp32-p4_datasheet_en.pdf) D+ üzerinden [D701.5](../../docs/reference/usblc6-2.pdf) VBUS'a akım verebilir. Diyot düşümü sıfır varsayıldığında bile ayrılma alt sınırı U17'nin 3,3495 V statik üst sınırını 135 mV geçer. 4,99 kΩ bu payı sağlamaz. Bu hesap başka kaçakları, çınlamayı veya [TPS2121](../../docs/reference/tps2121.pdf) geçişlerini sınırlamaz. USB 2.0 §7.2.1 için geri akım ayrıca ölçülmeli.

Yalnız J1 ile tam ışık ve ses örneği, 4,75 V kaynak, 0,25 Ω kablo, 85 mΩ seçici ve %85 verim varsayımıyla 1,338 A, J1'de 4,415 V, 5V_SYS üzerinde 4,302 V verir. Bu akım ancak kaynak izin veriyorsa kullanılabilir. [Numune planı](../../docs/rev-e-bringup.md) bağlantı ve kablo çıkarma testlerini kapsar.

## 3. Kılıf, ölçüm ve sipariş

| Değişen | Sonuç |
|---|---|
| Dock R103 | [Yageo RV1206FR-071ML](../../docs/reference/yageo_rv_series.pdf), 1 MΩ %1, 0,25 W, en fazla 500 V. C105 1 nF 2 kV ile paralel. 2 kV dayanım veya izolasyon iddiası yok. Çekmecede 1,4 mm cep var. |
| [Würth RJ45](../../docs/reference/wurth_7499010121A.pdf) | Dört katmanda CHASSIS için 0,50 mm proje kuralı. KiCad bakır geometrisinde ön/arka asgari 0,512 / 0,523 mm. [TX yolları](checks.txt) 21,9849 ve 21,9850 mm. Kablo dahil bütün kanal için numune testi gerekiyor. |
| U17 | Ön yüzde TP501 PHY_3V3 ve TP502 GND arası 2,20 mm. U17.5 ile TP501 merkezleri 2,48 mm. U17 çıkışı ile U7 ve P4 yük uçlarını ayrı ölçün. |
| L401 | Şema ve BOM aynı [Coilcraft LPS4018-472MRC](https://www.coilcraft.com/en-us/products/power/shielded-inductors/ferrite-drum/lps/lps4018/lps4018-472/) ve C4153163 kodunu taşır. [Yerel veri sayfası](../../docs/reference/coilcraft_lps4018.pdf). |
| Dizgi | [BOM ve CPL](handoff.txt) ile [pasta Gerber dosyası kontrolü](revision.txt) tabanda 32 ön ve 16 arka yerleşimi kapsar. J2/J3 elle takılır. Core 231 otomatik ve 3 manuel referans, temas kartı 16 manuel referans. [Dizgi](assembly.csv) ve [manuel montaj](manual.csv) birlikte kullanılmalı. P1 yirmi ayrı hedeftir. |

[Stok taramasında](sourcing.csv) 87 kodun 84'ü stokta göründü. R709, R103, L401, J4, U19 ve LS701 buna dahil. J4, U19 ve LS701'in kaydı 23 Aralık, ötekiler 21 Aralık tarihli. **ESP32-P4NRW32X C54540373, R111/R113 C20014212 ve R120 C4306675** stokta görünmedi. Bu durum kamuya açık katalog sayfasından alındı. Satın alınabilir adet ve teslim tarihi teyit edilmedi. İşlemci revizyonu, direnç toleransı veya sıcaklık katsayısını doğrulamadan muadil kullanmayın.

Core R314, R315 ve R508 boş kalacak. Standart ön yüz pasta Gerber'inde bu üç ayak izine açıklık var. [Ek üst yüz şablonu](revision.txt) yalnız bu altı açıklığı çıkarır. Dizilecek 231 parça için 831 açıklık standart çıktıyla karşılaştırıldı. E4 sipariş arşivinde [doğrulanan şablon](CAM.md) doğrudan standart katmanın yerini alır.

[Üretici incelemesi](factory.txt) için Core 220 ve tabanda 60 via merkezi SMD bakırı içinde. Düzlemsel dolgu ve kapama, gerçek yığın, empedans kuponları, maske ve dar pedler için CAM onayı alın. [Ek delik taraması](dfm.txt) üç kartta temiz. [KiCad çıkışıyla](https://jlcpcb.com/help/article/how-to-generate-the-bom-and-centroid-file-from-kicad) konumlar, açılar ve yüzler eşleştirildi. Üreticinin fiziksel pin 1 ve polarite önizlemesini ayrıca kontrol edin.

### Işık çizgisi konektörü

| Konu | Sonuç |
|---|---|
| Devre | J4 [JST SM03B-SRSS-TB](../../docs/reference/jst_sr_sz.pdf), 1 GND, 2 veri, 3 5 V. 5 V kaynağı V_ACC, GPIO13 ile açılır, U9 en çok 0,638 A verir, uçlar 0,7 A. Veri GPIO33'ten [U18](../../docs/reference/sn74lvc1t45.pdf) ile 5 V'a yükselir ve R710 470 Ω üzerinden çıkar. U18, karttaki U12 ile aynı parça. |
| Bakır | U9 ile J4 arası 0,638 A'de 8,5 mV, dönüş yolu 0,3 mV. [Rapor](copper.txt) |
| Dock akımı | Seste değilken LED'ler toplam 100 mA, ekran ışığı en çok %50. Ses sırasında LED'ler 80 mA, ekran ışığı %10. 1,5 A kaynakta Dock'taki U6'nın tahmini en düşük akım sınırına en az 55 mA kalır. [Rapor](dock-paths.txt). LED darbeleri bu ortalamanın üzerindedir. [Örnek yazılım](../../hardware/firmware-reference/revd_dock.h) bu sırayı ve sınırları uygular. |
| Isı | 100 mA sürekli yanarsa 0,5 W ekler. [Kasa modelinde](housing.txt) nominal yükte, ekran ışığı yarıya inmişken kart ortalaması 54 °C'den 59 °C'ye çıkar. |
| Mekanik | J4 modeli gövde, panel ve ekran kuyruğuyla çakışmıyor. [Rapor](mechanical.txt). Fiş kart gövdeye girmeden takılır. USB-C ağzı gövdenin dış yüzüyle aynı seviyede. Kart gövdeye yaklaşık 8° eğik girer, [giriş yolunda](insertion.txt) çakışma yok. |
| Ölçülecek | LED'lerin darbe akımı, kısa devrede U9 ve kaynak, şeritle Wi-Fi menzili, ısı ve ESD. [Plan](../../docs/rev-e-bringup.md#core-e4-ışık-çizgisi) |

J4 boş kalırsa ışık çizgisi dışında her şey çalışır.

### Hoparlör

| Konu | Sonuç |
|---|---|
| Parçalar | [FUET FS-1340](../../docs/reference/fuet_fs-1340.pdf), C482342, 8 Ω, 1,0 W, yüzeye lehimli. [MAX98357AETE+T](../../docs/reference/max98357a.pdf), C910544. Şemadaki 6 dB kazançla tam seviyede yaklaşık 0,8 W. |
| Akım | Dock'ta veya V_ACC açıkken sayısal seviye en çok −6 dB. Tam seviye 0,5 A tepe ister ve V_ACC'nin en yüksek sınırıyla birlikte U6'nın 2,00 A alt sınırını aşar. En yüksek kazanç, 6,8 Ω, 4,2 V ve varsayılan %88 verimle tepe 149 mA. Akım bütçesinde ses için 150 mA ayrıldı. |
| Mekanik | Hoparlör, gövde, panel, kuyruk ve kontaklar arasında çakışma yok. Hoparlörle ekran kuyruğu arasında nominal 0,37 mm kalır. Hava odası ve kartın gövdeye giriş yolu [denendi](insertion.txt). |
| Ölçülecek | Fırın lehimi, ses kalitesi ve düzeyi, köpüğün sızdırmazlığı, mıknatısların etkisi, akım tepesi. Hiçbiri denenmedi. [Plan](../../docs/rev-e-bringup.md#core-e4-hoparlör) |

## 4. Sonuçlar ve açık işler

- [KiCad 10.0.9](checks.txt) üç kartta sıfır ERC/DRC bulgusu, sıfır kopuk bağlantı ve sıfır şema farkı verdi. Raporda etkin olmayan kategoriler de listeleniyor. Core, taban ve temas kartında 866 / 180 / 30 şema ucu karşılaştırıldı. [GPIO](pinmap.txt) 36 ve [bağlantı](netlist.txt) 57 kontrolü geçti. [FPC](fpc.txt) 20/20. [Sıfırdan kurulum](rebuild.txt) birebir eşleşti.
- [Yerleşim](layout.txt) 191 başarılı kontrol, 0 hata, 0 uyarı, 1 açık proje istisnası ve 76 bilgi. [Kasıtlı hatalar](negative.txt) reddedildi. P4'teki altı kısa güç çıkışı için ince ped ve üretilebilirlik değerlendirmesi devam ediyor.
- [Dock](dock-paths.txt) 168 statik senaryo ve [akım profili](profile.txt) sınandı. 1,5 A kaynakta parlaklık ve ses kısıtını gerçek yükte sınayın. [Ani takma hesabında](hotplug.txt) 96 varsayımsal durumda ham VIN en çok 7,628 V oldu. Bu değer eFuse çıkışı VSAFE'i göstermez. İki hattı eşzamanlı ölçün.
- [Bakır](copper.txt), [statik toleranslar](power.txt), [geçiş](transient.txt), [PDN](pdn.txt), [empedans](impedance.txt) ve [kesit duyarlılığı](sections.txt) yeniden hesaplandı. Ortak beslemeye rağmen RMII yüksek seviye kağıt üzerindeki en kötü durumda sıfır marjlı. [Panel akımı](panel.txt) R409 5,62 Ω ile başlangıç toleransında 33,12–39,54 mA. Soğuk/sıcak parlaklığı, 3V3 çökmesini, RF yayını ve resetleri kontrol edin.
- [Normal](thermal.txt) ve [yüksek yük](thermal-stress.txt) tahminleri ile [kasa modeli](housing.txt) yenilendi. 25 °C ortamda 2,88 W kart kaybı ve arka ısı atımının dörtte bire düştüğü varsayımında PCB ortalaması 94,2 °C. Bu bir duyarlılık senaryosu. Gerçek sıcaklık, yarı iletken birleşim sıcaklığı ve dokunma güvenliği ölçülmedi. Akım ve sıcaklık kısıtını doğrulamadan tam yükü sürdürmeyin.
- [Ölçüm dosyası](scope-selftest.txt) ve [zamanlama](timing-selftest.txt) araçları sentetik verilerle sınandı. Fiziksel ölçüm yapılmadı.

### FLASH beslemesi

**V8 açık.** U1.71–U1.30 için proje hedefi 10 mm, merkezler arası düz mesafe 10,65 mm ve iz uzunluğu 11,32 mm. İki paralel kol değiştirilmedi. [DC hesabı](flash.txt) 20 °C'de 0,0125 mm ağ ile 6,765 mΩ verdi. Bu sonuç RF ve flaş yükünde besleme gürültüsünü açıklamaz. C222, C209 ve U3.8 üzerinde ölçün.

### Model sınırı ve tekrar üretim

[openEMS](em.txt) ile iki Core alan kesiti ve [ngspice](buck.txt) ile altı dönüştürücü senaryosu E4 kartıyla yeniden çözüldü. [Girdileri](model-inputs.txt) son kartla karşılaştırıldı. [Dalga pencereleri](waveforms.txt) bakır kayıplarıyla değerlendirildi. Bu alan kesitleri yeni Dock TX geometrisini kapsamaz. Kablo ve yaylar üzerinden 100BASE-TX doğrulaması açık.

[Yeniden üretim komutları](../../README.md) ana sayfada. Tam çalışma iki uzun çözümü de üretir. `python3 tools/reve_delta.py` için E2'nin (`71c69bb`) Git geçmişi gerekir. [Temas kontrolü](../../tools/reve_keying.py) STEP ve baskı seti üretilirken çalışır. [Çıkış denetimi](../../tools/reve_checks.py) hızlı çalışmaya da dahildir.
