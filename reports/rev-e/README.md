# Maratus Rev E · Core ve Dock denetimi

**24 Aralık 2026 · Core E5, Dock E5 · Prototip adayı. Seri üretim onayı bekliyor.** Hiçbir şey üretilmedi, basılmadı veya ölçülmedi. Buradaki sonuçlar hesap ve çizim kontrolüdür. Üç kartın bakır katman sayısı 8 / 4 / 2.

[Şartname](../../docs/design-spec.md) · [Yerleşim](../../docs/layout-brief.md) · [Arka soket](../../docs/rear-socket.md) · [Numune planı](../../docs/rev-e-bringup.md) · [E4 ile fark](delta.txt) · [PCB özetleri](boards.sha256) · [Mekanik dosya özetleri](mechanical.sha256)

**Sipariş dosyaları.** [Arşiv doğrulama kaydı](release.txt) paketteki dosyaları bu üç kartın yeni dışa aktarımıyla karşılaştırır. [İngilizce üretici talimatı](FABRICATION.md) ve [Türkçe sipariş notları](CAM.md) aynı setle kullanılmalı. Panel tasarımını ve üretici onayını bekleyin. [Baskı kontrolü](print.txt) 18 STL dosyasını kapsar. Yedi tuş deneme kopyasının her birinden çakışan iki köşesi olan sıfır alanlı tek üçgen çıkarıldı. CAD katıları değişmedi.

[Beş takımın kabul tablosu](pilot-5.md) ve [Gerber bağlantı doğrulaması](cam-5.txt) sipariş öncesi son kontroldür. Gerber bakırından yeniden kurulan bağlantılar şema ve IPC-D-356 listesiyle eşleşti: Core 877, Dock tabanı 125, temas kartı 23 SMD test noktası; açık devre veya kısa devre yok.

## 1. Dock bağlantısı ve beslemesi

- **Soket.** Core P1, Dock'un temas kartındaki 24 pinle birebir eşleşir. [Katı model testinde](keying.txt) doğru yönde çakışma 0,000 mm³, 180° çevrilince 19,0 mm³. Core ters oturmaz. Temas kartı ters çevrilirse vida delikleri en çok 7,57 mm şaşar. Taban kartı L biçimindedir ve tek yönde oturur. Kablo iki ucunda kutuplu gövde taşır. Uçtan uca 1–1 olduğu yine de ölçülmeli.
- **Kaynak.** Dock yalnız 3 A ilan eden USB-C kaynağıyla açılır. Core kaynağın sınıfını okuyamaz, bu yüzden karar donanımdadır. [Doğruluk tablosu](power.txt) 1,5 A, varsayılan akım ve bağlı olmayan durumda kolların kapalı kaldığını gösterir.
- **Akım.** [96 statik senaryoda](dock-paths.txt) tam ekran ışığı, tam ses ve ışık çizgisi birlikte sınırların altında. En küçük paylar: tek kol 141 mA, Core girişi 152 mA, eFuse 581 mA. En düşük 5V_SYS 4,082 V. Bir pinin direnci 0,45 Ω fazla olan arıza satırlarında kol sınırı aşılır. eFuse sınırı veri sayfasındaki denklemden tahmindir.
- **Mekanik.** [Bütün Dock parçaları](mechanical.txt) arasında çakışma yok. Ölçüler 86,6 × 129,8 × 63,2 mm, kablo payı dahil. [Altı baskı dosyasında](mesh.txt) her kenar ters yönlü eşiyle kapanıyor. Taban plakası çıkınca tuşa 16 mm'lik delikten ulaşılır, kilit vidası açılmaz.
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
| [Würth RJ45](../../docs/reference/wurth_7499010121A.pdf) | Dört katmanda CHASSIS için 0,50 mm proje kuralı. KiCad bakır geometrisinde ön/arka asgari 0,940 / 0,550 mm. [Taban](checks.txt) TX 23,94 mm, RX 25,11 mm. Kablo dahil bütün kanal için numune testi gerekiyor. |
| Çift uzunlukları | Core ve temas kartında soket pinleri çiftin iki yanına farklı uzaklıkta. Ethernet için sınır kart başına 1 mm, USB için 1,27 mm. En büyük farklar 0,90 mm (temas kartı TX) ve 1,12 mm (Core aksesuar USB). Sınırlar projeye aittir. |
| U17 | Ön yüzde TP501 PHY_3V3 ve TP502 GND arası 2,20 mm. U17.5 ile TP501 merkezleri 2,48 mm. U17 çıkışı ile U7 ve P4 yük uçlarını ayrı ölçün. |
| L401 | Şema ve BOM aynı [Coilcraft LPS4018-472MRC](https://www.coilcraft.com/en-us/products/power/shielded-inductors/ferrite-drum/lps/lps4018/lps4018-472/) ve C4153163 kodunu taşır. [Yerel veri sayfası](../../docs/reference/coilcraft_lps4018.pdf). |
| Dizgi | [BOM ve CPL](handoff.txt) ile [pasta Gerber dosyası kontrolü](revision.txt) tabanda 24 ön ve 14 arka yerleşimi kapsar. Tabanda J2/J3 elle takılır. Core 232 otomatik ve 3 manuel parça, temas kartı arkada 8 otomatik ve 2 manuel parça. [Dizgi](assembly.csv) ve [manuel montaj](manual.csv) birlikte kullanılmalı. |

[Katalog kaydı](sourcing.csv) stok garantisi vermez. **ESP32-P4NRW32X C54540373, R111/R113 C20014212 ve R120 C4306675** 21 Aralık'ta stokta görünmedi. İşlemci revizyonu, direnç toleransı veya sıcaklık katsayısını doğrulamadan muadil kullanmayın.

Core R314, R315 ve R508 boş kalacak. Standart ön yüz pasta Gerber'inde bu üç ayak izine açıklık var. [Ek üst yüz şablonu](revision.txt) yalnız bu altı açıklığı çıkarır. Dizilecek 232 parça için 842 açıklık standart çıktıyla karşılaştırıldı. Sipariş arşivinde [doğrulanan şablon](CAM.md) doğrudan standart katmanın yerini alır.

[Üretici incelemesi](factory.txt) için Core 233 ve tabanda 55 via merkezi SMD bakırı içinde. Düzlemsel dolgu ve kapama, gerçek yığın, empedans kuponları, maske ve dar pedler için CAM onayı alın. [Ek delik taraması](dfm.txt) üç kartta temiz. [KiCad çıkışıyla](https://jlcpcb.com/help/article/how-to-generate-the-bom-and-centroid-file-from-kicad) konumlar, açılar ve yüzler eşleştirildi. Üreticinin fiziksel pin 1 ve polarite önizlemesini ayrıca kontrol edin.

### Işık çizgisi

| Konu | Sonuç |
|---|---|
| Devre | Temas kartında J2 [JST SM03B-SRSS-TB](../../docs/reference/jst_sr_sz.pdf), 1 GND, 2 veri, 3 5 V. 5 V kaynağı Core'daki V_ACC, GPIO13 ile açılır, U9 en çok 0,638 A verir, uçlar 0,7 A. Veri GPIO22'den P1.b11 ile gelir, [U1](../../docs/reference/sn74lvc1t45.pdf) 5 V'a yükseltir ve R102 470 Ω üzerinden çıkar. |
| Bakır | Temas kartında P1.b12 ile J2 arası 0,638 A'de 13,1 mV. [Rapor](dock-paths.txt) |
| Dock akımı | LED'ler toplam 100 mA ortalama. Ekran ışığı ve ses kısılmaz. [Rapor](dock-paths.txt). LED darbeleri bu ortalamanın üzerindedir. [Örnek yazılım](../../hardware/firmware-reference/revd_dock.h) bu sınırı uygular. |
| Isı | 100 mA sürekli yanarsa 0,5 W, Core'da değil Dock'ta açığa çıkar. Kasa modeli Dock'un ısısını içermez. |
| Mekanik | Kanal, halka ve şerit hiçbir parçayla çakışmıyor. Halkanın dudağı ile Core arasında 0,15 mm boşluk var. [Rapor](mechanical.txt). Şeridin 1,30 mm kalınlığı varsayımdır. |
| Ölçülecek | LED'lerin darbe akımı, eşit aydınlanma, kısa devrede U9 ve kaynak, şeritle Wi-Fi menzili, ısı ve ESD. [Plan](../../docs/rev-e-bringup.md#ışık-çizgisi) |

Şerit takılmazsa ışık çizgisi dışında her şey çalışır.

### Hoparlör

| Konu | Sonuç |
|---|---|
| Parçalar | [FUET FS-1340](../../docs/reference/fuet_fs-1340.pdf), C482342, 8 Ω, 1,0 W, yüzeye lehimli. [MAX98357AETE+T](../../docs/reference/max98357a.pdf), C910544. Şemadaki 6 dB kazançla tam seviyede yaklaşık 0,8 W. |
| Akım | Tam seviye 0,5 A tepe ister. Dock'ta serbesttir. Core kendi USB-C'sinden 3 A'den zayıf kaynakla beslenirken veya arka sokete takılan aygıt P1.b12'den akım çekerken en çok −6 dB. En yüksek kazanç, 6,8 Ω, 4,2 V ve varsayılan %88 verimle −6 dB'de tepe 149 mA. |
| Mekanik | Hoparlör, gövde, panel, kuyruk ve kontaklar arasında çakışma yok. Hoparlörle ekran kuyruğu arasında nominal 0,37 mm kalır. Hava odası ve kartın gövdeye giriş yolu [denendi](insertion.txt). |
| Ölçülecek | Fırın lehimi, ses kalitesi ve düzeyi, köpüğün sızdırmazlığı, mıknatısların etkisi, akım tepesi. Hiçbiri denenmedi. [Plan](../../docs/rev-e-bringup.md#hoparlör) |

## 4. Sonuçlar ve açık işler

- [KiCad 10.0.9](checks.txt) üç kartta sıfır ERC/DRC bulgusu, sıfır kopuk bağlantı ve sıfır şema farkı verdi. Raporda etkin olmayan kategoriler de listeleniyor. Core, taban ve temas kartında 882 / 147 / 54 şema ucu karşılaştırıldı. [GPIO](pinmap.txt), [bağlantı](netlist.txt) ve [FPC](fpc.txt) kontrolleri geçti. [Sıfırdan kurulum](rebuild.txt) birebir eşleşti.
- [Yerleşim](layout.txt) 191 başarılı kontrol, 0 hata, 0 uyarı, 1 açık proje istisnası ve 76 bilgi. [Kasıtlı hatalar](negative.txt) reddedildi. P4'teki altı kısa güç çıkışı için ince ped ve üretilebilirlik değerlendirmesi devam ediyor.
- [Ani takma hesabında](hotplug.txt) 96 varsayımsal durumda ham VIN en çok 7,628 V oldu. Bu değer eFuse çıkışı VSAFE'i göstermez. İki hattı eşzamanlı ölçün. [Örnek yazılım](profile.txt) sınandı.
- [Bakır](copper.txt), [statik toleranslar](power.txt), [geçiş](transient.txt), [PDN](pdn.txt), [empedans](impedance.txt) ve [kesit duyarlılığı](sections.txt) yeniden hesaplandı. Ortak beslemeye rağmen RMII yüksek seviye kağıt üzerindeki en kötü durumda sıfır marjlı. [Panel akımı](panel.txt) R409 5,62 Ω ile başlangıç toleransında 33,12–39,54 mA. Soğuk/sıcak parlaklığı, 3V3 çökmesini, RF yayını ve resetleri kontrol edin.
- [Normal](thermal.txt) ve [yüksek yük](thermal-stress.txt) tahminleri ile [kasa modeli](housing.txt) yenilendi. 25 °C ortamda 2,88 W kart kaybı ve arka ısı atımının dörtte bire düştüğü varsayımında PCB ortalaması 94,6 °C. Bu bir duyarlılık senaryosu. Gerçek sıcaklık, yarı iletken birleşim sıcaklığı ve dokunma güvenliği ölçülmedi. Dock akım yüzünden kısmaz, ısı politikası ise 65 ve 75 °C'de ışığı ve sesi kısar. Isı sınırını doğrulamadan tam yükü sürdürmeyin.
- [Ölçüm dosyası](scope-selftest.txt) ve [zamanlama](timing-selftest.txt) araçları sentetik verilerle sınandı. Fiziksel ölçüm yapılmadı.

### FLASH beslemesi

**V8 açık.** U1.71–U1.30 için proje hedefi 10 mm, merkezler arası düz mesafe 10,65 mm ve iz uzunluğu 11,32 mm. İki paralel kol değiştirilmedi. [DC hesabı](flash.txt) 20 °C'de 0,0125 mm ağ ile 6,765 mΩ verdi. Bu sonuç RF ve flaş yükünde besleme gürültüsünü açıklamaz. C222, C209 ve U3.8 üzerinde ölçün.

### Model sınırı ve tekrar üretim

[openEMS](em.txt) ile iki Core alan kesiti ve [ngspice](buck.txt) ile altı dönüştürücü senaryosu E5 kartıyla çözüldü. [Girdileri](model-inputs.txt) son kartla karşılaştırıldı. [Dalga pencereleri](waveforms.txt) bakır kayıplarıyla değerlendirildi. Bu alan kesitleri Dock kartlarını kapsamaz. Kablo ve soket üzerinden 100BASE-TX doğrulaması açık.

[Yeniden üretim komutları](../../README.md) ana sayfada. Tam çalışma iki uzun çözümü de üretir. `python3 tools/reve_delta.py` için E4'ün (`507098d`) Git geçmişi gerekir. [Yön kontrolü](../../tools/reve_keying.py) STEP ve baskı seti üretilirken çalışır. [Çıkış denetimi](../../tools/reve_checks.py) hızlı çalışmaya da dahildir.
