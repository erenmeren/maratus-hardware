# Maratus Rev E · Core ve Dock denetimi

**26 Aralık 2026 · Core E5, Dock tabanı ve temas kartı E8 · Prototip adayı. Seri üretim onayı bekliyor.** Hiçbir şey üretilmedi, basılmadı veya ölçülmedi. Buradaki sonuçlar hesap ve çizim kontrolüdür. Üç kartın bakır katman sayısı 8 / 4 / 2.

[Şartname](../../docs/design-spec.md) · [Yerleşim](../../docs/layout-brief.md) · [Arka soket](../../docs/rear-socket.md) · [Numune planı](../../docs/rev-e-bringup.md) · [E5 ile fark](delta.txt) · [PCB özetleri](boards.sha256) · [Mekanik dosya özetleri](mechanical.sha256)

**Sipariş dosyaları.** [Arşiv doğrulama kaydı](release.txt) paketteki dosyaları bu üç kartın yeni dışa aktarımıyla karşılaştırır. [İngilizce üretici talimatı](FABRICATION.md) ve [Türkçe sipariş notları](CAM.md) aynı setle kullanılmalı. Panel tasarımını ve üretici onayını bekleyin. [Baskı kontrolü](print.txt) 24 STL dosyasını kapsar. Yedi tuş deneme kopyasının her birinden çakışan iki köşesi olan sıfır alanlı tek üçgen çıkarıldı. CAD katıları değişmedi.

[Beş takımın kabul tablosu](pilot-5.md) ve [Gerber bağlantı doğrulaması](cam-5.txt) sipariş öncesi son kontroldür. Gerber bakırından yeniden kurulan bağlantılar şema ve IPC-D-356 listesiyle eşleşti: Core 877, Dock tabanı 108, temas kartı 51, iki kartın [levhası](../../tools/dock_panel.py) 162 SMD test noktası; açık devre veya kısa devre yok.

## 1. Dock bağlantısı ve beslemesi

- **Soket.** Core P1, Dock'un temas kartındaki 24 pinle birebir eşleşir. [Katı model testinde](keying.txt) doğru yönde çakışma 0,000 mm³, 180° çevrilince 19,0 mm³. Core ters oturmaz. Temas kartı ters çevrilirse vida delikleri en çok 7,57 mm şaşar. Taban kartı L biçimindedir ve tek yönde oturur. Kablo iki ucunda kutuplu gövde taşır. Uçtan uca 1–1 olduğu yine de ölçülmeli.
- **Kaynak.** Dock 9 V'ta en az 2 A veren bir USB-C PD adaptörüyle açılır. U8 [HUSB238](../../docs/reference/husb238.pdf) bunu ister, iki [TPS62933](../../docs/reference/tps62933.pdf) 5,1 V üretir: U9 Core için, U10 yalnız LED'ler için. [Açılma eşiği](power.txt) nominal 7,31 V, en çok 7,94 V, kapanma eşiği nominal 6,93 V, en az 6,18 V: 5 V'ta kalan kaynak Dock'u hiç açmaz. R120 açık kalırsa U8 20 V ister, ilk enerjiden önce ölçülmeli.
- **Akım.** [90 statik senaryoda](dock-paths.txt) tam ekran ışığı, tam ses ve 1 A'lik ışık çizgisi birlikte sınırların altında, tellerden biri kopuk olsa da. En küçük paylar: tek tel ve Core girişi 325 mA, Core dönüştürücüsü 1,3 A, 2 A'lik adaptör 128 mA. LED anahtarı arızada en üst sınırına (1,21 A) dayanırsa adaptör akımı 2 A'i 33 mA aşar. En düşük 5V_SYS 4,36 V. Dönüştürücü verimi %90, adaptör 8,55 V ve kablo 0,25 Ω varsayıldı. Döngü, açılış ve yük adımları benzetilmedi. [Isı tahmini](power.txt) U9 için 1,7 A'de 0,96 W ve 58 °C artış.
- **Mekanik.** [Bütün Dock parçaları](mechanical.txt) arasında çakışma yok. Ölçüler 86,6 × 129,8 × 63,2 mm, kablo payı dahil. [Baskı dosyalarında](mesh.txt) her kenar ters yönlü eşiyle kapanıyor. Taban kartı dört M2 vidayla gövdeye asılır, tepsi yok. Taban plakası vidasızdır: önde iki kanca, yanlarda iki yaylı kol. Kollarda hesaplanan gerinim yaklaşık %0,5, malzeme PETG. USB-C fişini bir kilit parçası arka duvara yaslar, sekiz boyu var. Plaka çıkınca tuşa 16 mm'lik delikten ulaşılır, kilit vidası açılmaz.
- **Takma kuvveti.** Kart, Core Dock'a bastırılırken her 10 N için soketin yanında 0,17 mm eğilir. Yaklaşık 9 N'da USB-C gövdesi kasadaki yuvasına dayanır ve kartı tutar. 50 N'da hoparlörün köşesi 0,08 mm oynar, 0,37 mm boşluk var. Kuvvetin kalanını J1'in lehimleri taşır. Soketin veri sayfası takma kuvveti vermiyor. `python3 tools/board_bend.py`

## 2. Servis portunun VBUS algılaması

R708 [Yageo RT](../../docs/reference/yageo_rt_series.pdf) 31,6 kΩ, R709 [Vishay TNPW04023K92BEED](../../docs/reference/vishay_tnpw_e3.pdf) 3,92 kΩ (C4000048). İkisi de 0402, %0,1 ve 25 ppm/K. [TPS3700 s.6](../../docs/reference/tps3700.pdf#page=6) B karşılaştırıcısı yükselirken 396–404 mV, düşerken 387–400 mV sınırlarına sahip. [TS3USB31E](../../docs/reference/ts3usb31e.pdf) U14 veri yolunu OE düşükken bağlar.

Hesap `VBUS = VIT × (1 + R708/R709) + IIN × R708`. [Testler](revision.txt) iki direncin başlangıç toleransı ve sıcaklık sapmalarını bağımsız ele alır. ±15 nA giriş akımı 0,1 V'ta belirtildiği için eşikte duyarlılık varsayımıdır. 100 K sapma bir sınır hesabıdır.

| Koşul | Veri bağlanır | Veri ayrılır |
|---|---|---|
| Başlangıç toleransı ve giriş akımı | 3,581–3,668 V | 3,500–3,631 V |
| Ek olarak 100 K sıcaklık farkı | 3,566–3,684 V | 3,484–3,648 V |

1. [USB 2.0 Connect Timing ECN](https://www.usb.org/document-library/usb-20-specification) Tablo 7-7 oturum eşiği 0,8–4,0 V. Yükselişte üst sınıra 316 mV kalır. 3,01 kΩ ve 3,40 kΩ bu hedefi kaçırır.
2. [USB Type-C 2.5](https://www.usb.org/document-library/usb-type-cr-cable-and-connector-specification-release-25) Tablo 4-3 ve §4.5.2.2.5.2 uyarınca 5 V alıcısının 0,8–3,67 V ayrılma aralığı veri anahtarı için de proje hedefi seçildi. En dar pay **22 mV**. U15'in tek görevi veri anahtarını sürmek. Type-C durum geçişleri ve zamanlama ayrıca ölçülmeli.
3. Dock beslemesinde [P4 GPIO25](../../docs/reference/esp32-p4_datasheet_en.pdf) D+ üzerinden [D701.5](../../docs/reference/usblc6-2.pdf) VBUS'a akım verebilir. Diyot düşümü sıfır varsayıldığında bile ayrılma alt sınırı U17'nin 3,3495 V statik üst sınırını 135 mV geçer. 4,99 kΩ bu payı sağlamaz. Bu hesap başka kaçakları, çınlamayı veya [TPS2121](../../docs/reference/tps2121.pdf) geçişlerini sınırlamaz. USB 2.0 §7.2.1 için geri akım ayrıca ölçülmeli.

Yalnız J1 ile tam ışık örneği, 4,75 V kaynak, 0,25 Ω kablo, 85 mΩ seçici ve %85 verim varsayımıyla:

| Kaynak ilanı | Ses | Akım | J1 | 5V_SYS |
|---|---|---|---|---|
| 1,5 A | en çok −6 dB | 1,338 A | 4,415 V | 4,302 V |
| 3 A | tam | 1,722 A | 4,319 V | 4,173 V |

Core kaynağın ilanını CC uçlarından okur ve sesi buna göre sınırlar. [Numune planı](../../docs/rev-e-bringup.md) bağlantı ve kablo çıkarma testlerini kapsar.

## 3. Kılıf, ölçüm ve sipariş

| Konu | Sonuç |
|---|---|
| Dock R103 | [Yageo RV1206FR-071ML](../../docs/reference/yageo_rv_series.pdf), 1 MΩ %1, 0,25 W, en fazla 500 V. C105 1 nF 2 kV ile paralel. 2 kV dayanım veya izolasyon iddiası yok. |
| [Würth RJ45](../../docs/reference/wurth_7499010121A.pdf) | Dört katmanda CHASSIS için 0,50 mm proje kuralı. KiCad bakır geometrisinde dört katmanda en az 0,500 mm. [Taban](checks.txt) TX 23,94 mm, RX 25,11 mm. Kablo dahil bütün kanal için numune testi gerekiyor. |
| Çift uzunlukları | Core ve temas kartında soket pinleri çiftin iki yanına farklı uzaklıkta. Ethernet için sınır kart başına 1 mm, USB için 1,27 mm. En büyük farklar 0,90 mm (temas kartı TX) ve 1,12 mm (Core aksesuar USB). Sınırlar projeye aittir. |
| U17 | Ön yüzde TP501 PHY_3V3 ve TP502 GND arası 2,20 mm. U17.5 ile TP501 merkezleri 2,48 mm. U17 çıkışı ile U7 ve P4 yük uçlarını ayrı ölçün. |
| L401 | Şema ve BOM aynı [Coilcraft LPS4018-472MRC](https://www.coilcraft.com/en-us/products/power/shielded-inductors/ferrite-drum/lps/lps4018/lps4018-472/) ve C4153163 kodunu taşır. [Yerel veri sayfası](../../docs/reference/coilcraft_lps4018.pdf). |
| Dizgi | [BOM ve CPL](handoff.txt) ile [pasta Gerber dosyası kontrolü](revision.txt) tabanda 35 ön yerleşimi kapsar. Tabanda J2/J3 elle takılır. Core 232 otomatik ve 3 manuel parça, temas kartı arkada 18 otomatik ve 2 manuel parça. [Dizgi](assembly.csv) ve [manuel montaj](manual.csv) birlikte kullanılmalı. |

[Katalog kaydı](sourcing.csv) stok garantisi vermez. **ESP32-P4NRW32X C54540373, R111/R113 C20014212 ve R120 C4306675** 21 Aralık'ta, **Dock'un ısı kesicisi TPS3700DSER C2876175** 26 Aralık'ta stokta görünmedi. İşlemci revizyonu, direnç toleransı veya sıcaklık katsayısını doğrulamadan muadil kullanmayın.

Core R314, R315 ve R508 boş kalacak. Standart ön yüz pasta Gerber'inde bu üç ayak izine açıklık var. [Ek üst yüz şablonu](revision.txt) yalnız bu altı açıklığı çıkarır. Dizilecek 232 parça için 842 açıklık standart çıktıyla karşılaştırıldı. Sipariş arşivinde [doğrulanan şablon](CAM.md) doğrudan standart katmanın yerini alır.

[Üretici incelemesi](factory.txt) için Core 233 ve tabanda 4 via merkezi SMD bakırı içinde. Düzlemsel dolgu ve kapama, gerçek yığın, empedans kuponları, maske ve dar pedler için CAM onayı alın. [Ek delik taraması](dfm.txt) üç kartta temiz. [KiCad çıkışıyla](https://jlcpcb.com/help/article/how-to-generate-the-bom-and-centroid-file-from-kicad) konumlar, açılar ve yüzler eşleştirildi. Üreticinin fiziksel pin 1 ve polarite önizlemesini ayrıca kontrol edin.

### Işık çizgisi

| Konu | Sonuç |
|---|---|
| Devre | Tabandaki U10 kendi teliyle 5 V verir. Temas kartında [U2](../../docs/reference/tps2553.pdf) onu V_ACC ile (GPIO13, R107 üzerinden) açar ve 1,02–1,21 A'de sınırlar, C104 470 µF darbeleri karşılar. J2 JST S3B-PH-SM4-TB: 1 5 V, 2 veri, 3 GND, uç başına 2 A. Veri GPIO22'den P1.b11 ile gelir, [U1](../../docs/reference/sn74lvc1t45.pdf) 5 V'a yükseltir ve R102 470 Ω üzerinden çıkar. |
| Bakır | LED akımının yolu J1'den J2'ye 1,21 A'de [hesaplandı](dock-paths.txt). |
| Dock akımı | LED'ler toplam 1 A ortalama, her durumda. Tek renk 0,6 A ve gökkuşağı 0,9 A ile tam parlak. Beyaz ısı yüzünden sabit %56. Bütün LED'ler aynı anda yanıp sönerse C104 4 kHz'te 0,3 V, 2 kHz'te 0,6 V, 400 Hz'te 2,9 V düşer: şeridin darbe frekansı ölçülmeli. [Rapor](light.txt), [örnek yazılım](../../hardware/firmware-reference/revd_dock.h) |
| Isı | 1 A'de 5,1 W, metrede 15 W, Core'da değil Dock'ta. [Tahmin](light.txt): şerit alüminyum bantla odanın 38–50 °C, bantsız 67–84 °C üstünde. Kabuk ASA, halka şeffaf PC olmalı, PETG sınırdadır. Kasa modeli Dock'un ısısını içermez. |
| Isı kesicisi | Termistör TH101 ve [U3](../../docs/reference/tps3700.pdf), temas kartı 80,9 °C'a ulaşınca U2'yi yazılımsız kapatır, bütün toleranslarla [77,7–84,2 °C](dock-heat.txt). Aynı sıcaklığı Core P1.b9'dan okur ve [ısı kuralını](../../docs/design-spec.md#sıcaklık-ve-güç-yönetimi) uygular. |
| Mekanik | Kanal, halka ve şerit hiçbir parçayla çakışmıyor. Halkanın dudağı ile Core arasında 0,15 mm boşluk var. [Rapor](mechanical.txt). Şeridin 1,30 mm kalınlığı varsayımdır. |
| Ölçülecek | LED'lerin akımı ve darbe frekansı, şeridin ve kabuğun sıcaklığı, eşit aydınlanma, kısa devrede U2, şeritle Wi-Fi menzili ve ESD. [Plan](../../docs/rev-e-bringup.md#ışık-çizgisi) |

Şerit takılmazsa ışık çizgisi dışında her şey çalışır.

### Hoparlör

| Konu | Sonuç |
|---|---|
| Parçalar | [FUET FS-1340](../../docs/reference/fuet_fs-1340.pdf), C482342, 8 Ω, 1,0 W, yüzeye lehimli. [MAX98357AETE+T](../../docs/reference/max98357a.pdf), C910544. Şemadaki 6 dB kazançla tam seviyede yaklaşık 0,8 W. |
| Akım | Tam seviye 0,5 A tepe ister. Dock'ta serbesttir. Core kendi USB-C'sinden 3 A'den zayıf kaynakla beslenirken veya arka sokete takılan aygıt P1.b12'den akım çekerken en çok −6 dB. En yüksek kazanç, 6,8 Ω, 4,2 V ve varsayılan %88 verimle −6 dB'de tepe 149 mA. |
| Mekanik | Hoparlör, gövde, panel, kuyruk ve kontaklar arasında çakışma yok. Hoparlörle ekran kuyruğu arasında nominal 0,37 mm kalır. Hava odası ve kartın gövdeye giriş yolu [denendi](insertion.txt). |
| Ölçülecek | Fırın lehimi, ses kalitesi ve düzeyi, köpüğün sızdırmazlığı, mıknatısların etkisi, akım tepesi. Hiçbiri denenmedi. [Plan](../../docs/rev-e-bringup.md#hoparlör) |

## 4. Sonuçlar ve açık işler

- [KiCad 10.0.9](checks.txt) üç kartta sıfır ERC/DRC bulgusu, sıfır kopuk bağlantı ve sıfır şema farkı verdi. Raporda etkin olmayan kategoriler de listeleniyor. Core, taban ve temas kartında 882 / 132 / 84 şema ucu karşılaştırıldı. [GPIO](pinmap.txt), [bağlantı](netlist.txt) ve [FPC](fpc.txt) kontrolleri geçti. [Sıfırdan kurulum](rebuild.txt) birebir eşleşti.
- [Yerleşim](layout.txt) 191 başarılı kontrol, 0 hata, 0 uyarı, 1 açık proje istisnası ve 76 bilgi. [Kasıtlı hatalar](negative.txt) reddedildi. P4'teki altı kısa güç çıkışı için ince ped ve üretilebilirlik değerlendirmesi devam ediyor.
- [Ani takma hesabında](hotplug.txt) 108 varsayımsal durumda J1 hattı 5 V'luk takmada en çok 9,71 V, 9 V altında kontak sekmesinde 14,33 V oldu. Giriş kondansatörlerinin sınırı 25 V, dönüştürücülerin 30 V. Takma anında J1'de yaklaşık 23 µF vardır, USB Type-C sözleşmeden önce 10 µF'a izin verir. [Örnek yazılım](profile.txt) sınandı.
- [Bakır](copper.txt), [statik toleranslar](power.txt), [geçiş](transient.txt), [PDN](pdn.txt), [empedans](impedance.txt) ve [kesit duyarlılığı](sections.txt) yeniden hesaplandı. Ortak beslemeye rağmen RMII yüksek seviye kağıt üzerindeki en kötü durumda sıfır marjlı. [Panel akımı](panel.txt) R409 5,62 Ω ile başlangıç toleransında 33,12–39,54 mA. Soğuk/sıcak parlaklığı, 3V3 çökmesini, RF yayını ve resetleri kontrol edin.
- [Normal](thermal.txt) ve [yüksek yük](thermal-stress.txt) tahminleri ile [kasa modeli](housing.txt) yenilendi. 25 °C ortamda 2,88 W kart kaybı ve arka ısı atımının dörtte bire düştüğü varsayımında PCB ortalaması 94,6 °C. Bu bir duyarlılık senaryosu. Gerçek sıcaklık, yarı iletken birleşim sıcaklığı ve dokunma güvenliği ölçülmedi. Akım ekranı, sesi veya ışığı kısmaz. [Örnek yazılım](profile.txt) çok sıcak odada ışığı kapatır ve ekranı %40'a indirir, soğuyunca ikisini geri getirir. 95 °C'de koruma için her şeyi kapatır. Isı sınırını ölçmeden tam yükü uzun süre sürdürmeyin.
- [Ölçüm dosyası](scope-selftest.txt) ve [zamanlama](timing-selftest.txt) araçları sentetik verilerle sınandı. Fiziksel ölçüm yapılmadı.

### FLASH beslemesi

**V8 açık.** U1.71–U1.30 için proje hedefi 10 mm, merkezler arası düz mesafe 10,65 mm ve iz uzunluğu 11,32 mm. İki paralel kol değiştirilmedi. [DC hesabı](flash.txt) 20 °C'de 0,0125 mm ağ ile 6,765 mΩ verdi. Bu sonuç RF ve flaş yükünde besleme gürültüsünü açıklamaz. C222, C209 ve U3.8 üzerinde ölçün.

### Model sınırı ve tekrar üretim

[openEMS](em.txt) ile iki Core alan kesiti ve [ngspice](buck.txt) ile altı dönüştürücü senaryosu Core E5 kartıyla çözüldü. [Girdileri](model-inputs.txt) son kartla karşılaştırıldı. [Dalga pencereleri](waveforms.txt) bakır kayıplarıyla değerlendirildi. Bu alan kesitleri Dock kartlarını kapsamaz. Kablo ve soket üzerinden 100BASE-TX doğrulaması açık.

[Yeniden üretim komutları](../../README.md) ana sayfada. Tam çalışma iki uzun çözümü de üretir. `python3 tools/reve_delta.py` için E5'in (`07f80b0`) Git geçmişi gerekir. [Yön kontrolü](../../tools/reve_keying.py) STEP ve baskı seti üretilirken çalışır. [Çıkış denetimi](../../tools/reve_checks.py) hızlı çalışmaya da dahildir.
