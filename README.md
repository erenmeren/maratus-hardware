<!-- boardrepo-badge:v1 -->
[![View on BoardRepo](https://boardrepo.com/badge/github.svg?v=2)](https://boardrepo.com/b/7a2e2b86-81b3-472d-b95d-0ad83665ae97?ref=github-readme)
<!-- /boardrepo-badge:v1 -->

# Maratus hardware · Rev E

**Prototip adayı. Seri baskı beklesin.** [Rev E denetimi](reports/rev-e/README.md) • [Tasarım şartnamesi](docs/design-spec.md) • [Yerleşim kuralları](docs/layout-brief.md) • [Dizgi listesi](reports/rev-e/assembly.csv)

ESP32-P4NRW32X, iki şeritli 480 × 480 Startek ekranı sürer. ESP32-C5-WROOM-1U-N8R8 dört bit SDIO ile bağlıdır ve harici anten ister. IP101GRI, Core üzerindedir. 10/100 Ethernet, arka soket ve on telli bir kabloyla Dock tabanındaki manyetikli RJ45'e ulaşır. Dock yokken aynı soket geliştiricilere açıktır: [uç listesi](docs/rear-socket.md).

[Simülatör](simulator/README.md) cihazı, iki yollu Wi-Fi kurulumunu, kaynak ve arıza durumlarını ve ısıyı tek sayfada gösterir. `simulator/site/index.html` dosyasını tarayıcıda açın. Bütün değerler hesaptır, ölçüm yoktur.

| KiCad 10 | Kart | İşlev |
|---|---|---|
| [Core](hardware/core/maratus-core.kicad_pro) | 8 katman · 1,2 mm | İşlemci, Wi-Fi, ekran, PHY, USB-C servis ve besleme, iki kaynak seçimi, hoparlör |
| [Dock tabanı](hardware/dock-base/maratus-dock-base.kicad_pro) | 4 katman · 1,6 mm | USB-C 9 V girişi, Core ve LED'ler için iki ayrı 5,1 V dönüştürücü, RJ45 ve J3 |
| [Temas kartı](hardware/dock-contact/maratus-dock-contact.kicad_pro) | 2 katman · 1,6 mm | 24 pinli başlık, kimlik direnci, kablo başlığı, ışık çizgisinin sürücüsü, sıcaklık sensörü ve ısı kesicisi |

**Dock bağlantısı** için Ethernet veri, USB-C güç taşır. Kartta PoE güç alma devresi yok. Tek uzun PoE hattı için uyumlu, izole aktif ayırıcı ve iki kısa çıkış gerekir. Pasif PoE bağlamayın. Dock, 9 V veren bir USB-C PD adaptörü ister, 9 V'ta en az 2 A (18 W ve üzeri). 9 V vermeyen 5 V adaptörde, bilgisayar portunda ve A–C kabloda kapalı kalır. Kablodaki kayıp Core'a yansımaz, çünkü 5,1 V Dock'un içinde üretilir. Core'un ve ışık çizgisinin ayrı dönüştürücüsü var, bu yüzden ekran, ses ve ışık birbirini kısmaz. USB-C kapağın altındadır, fişi bir kilit parçası tutar, kablo dışarıdan çekilip çıkarılamaz. Ethernet isteğe bağlıdır, ağzı arka duvardadır ve tıpası var. Dock USB-C veri portu sağlamaz.

## Montaj

Core'un arkasındaki 24 uçlu sokete Dock'un pinleri girer, içeriden bir M4 vida kilitler. [Gövde](mechanical/dock/maratus-rev-e-shell.stl), [taban plakası](mechanical/dock/maratus-rev-e-plate.stl), [USB-C kilidi](mechanical/dock/maratus-rev-e-usb-lock.stl), [LAN dolgusu](mechanical/dock/maratus-rev-e-filler-lan.stl) ve [LAN tıpası](mechanical/dock/maratus-rev-e-lan-plug.stl) aynı setten olmalı. Taban plakası vidasızdır: önde iki kanca, yanlarda iki yaylı kol tutar. Plaka çıkınca kablo ve Core'un tuşu erişilir olur, kilit açılmaz. Önce [yön ve süreklilik denetimini](docs/rev-e-bringup.md) enerjisiz yapın.

- Dock tabanı yalnız ön yüzden otomatik dizilir, 35 yerleşim var. J2 ve J3 elle takılır. Temas kartında P1 ve J1 elle lehimlenir. Siparişte iki Dock kartı tek levhadadır: `python3 tools/dock_panel.py` köprülü levhayı `out/fab/dock-panel` altına yazar ve iki kartla karşılaştırır.
- Programlanabilir ışık çizgisi Dock'un üst kenarındadır ve Core ile Dock arasındaki boşluğu kapatır. Core tek başınayken ışık yoktur. Konuşma ve melodi için 1 W hoparlör ve I2S yükselteci var. [Işık çizgisi](docs/design-spec.md#işık-çizgisi) · [Hoparlör](docs/design-spec.md#hoparlör)
- Core'da TP501, U17'nin PHY_3V3 çıkışıdır. 2,20 mm yanındaki TP502 topraktır. R708 31,6 kΩ, R709 3,92 kΩ, her ikisi %0,1 ve 25 ppm/K. R709 için Vishay TNPW04023K92BEED / C4000048 kullanın.
- [Prototip imalat paketi](reports/rev-e/CAM.md) için doğrulama ve mekanik çıktılarından sonra `python3 tools/reve_package.py` çalıştırın. `out/fab/maratus-rev-e8.zip` içinde üç ayrı Gerber, dizgi, şema PDF, STEP ve baskı seti var. Core Gerber'i boş bırakılacak üç parçanın açıklıkları çıkarılmış üst şablonu içerir. Sipariş için yalnız `out/fab/rev-e5/` altındaki kart arşivlerini kullanın.
- [Testler](reports/rev-e/README.md) · [Üretim çıktısı kontrolü](reports/rev-e/revision.txt) · [Ters takma deneyi](reports/rev-e/keying.txt) · [E4 ile fark](reports/rev-e/delta.txt)

## Beş takımlık ilk sipariş

[Üretim ve kabul kontrolü](reports/rev-e/pilot-5.md) • [Gerber bağlantı doğrulaması](reports/rev-e/cam-5.txt) • [Üretici talimatı](reports/rev-e/FABRICATION.md)

Sipariş paketi üzerinden `tools/reve_cam.py` yeni IPC-D-356A dosyaları üretir. Kontroller geçerse `out/fab/maratus-rev-e8-5sets.zip` oluşturulur. Core ve Dock levhası için yalnız üreticiye gereken dosyalar, elektrik testi listeleri ve pin yönleri bulunur. Gerber arşivlerini ayrı ayrı yükleyin. Her karttan beş bitmiş adet isteyin.

## Baskı öncesi karar

[Denetim ve ham sonuçlar](reports/rev-e/README.md) • [İlk enerji ve kabul planı](docs/rev-e-bringup.md) • [Tedarik kaydı](reports/rev-e/sourcing.csv)

| Konu | Kalan iş |
|---|---|
| Besleme ve reset | U17, Ethernet PHY'sini ve P4 IO4/6'yı besler. Ana 3V3 ve PHY_3V3'ü ayrı ayrı yük ucunda izleyin. 2,93 V gözetmen 3,0 V ESP alt sınırını korumayı garanti etmez. |
| Dock beslemesi | Hesapta tam ışık, tam ses ve ışık çizgisi birlikte sınırların altında kalıyor, 5V_SYS en az 4,36 V. İki dönüştürücünün açılışı, ısısı ve yük adımları ile farklı PD adaptörleri ölçülecek. [Güç](hardware/firmware-reference/revd_dock.h) ve [ısı](hardware/firmware-reference/revd_thermal.h) örnekleri uygulamaya alınmalı. |
| Işık çizgisi | Toplam ortalama akım 1 A: tek renk ve gökkuşağı tam parlak, beyaz ısı yüzünden sabit olarak yaklaşık yarım. 5 W ısı üretir, kabuk ASA basılmalı, PLA yumuşar. Çok sıcak odada ışık kapanır ve ekran kısılır, [ikisi de kendiliğinden geri gelir](docs/design-spec.md#sıcaklık-ve-güç-yönetimi). Temas kartındaki sensör 78–84 °C'ta ışığı yazılımsız keser. Bunlar hesaptır. Darbeli akım, sıcaklık, halkanın eşit aydınlanması ve şeridin Wi-Fi'a etkisi ölçülecek. |
| Hoparlör | Core kendi USB-C'sinden zayıf kaynakla beslenirken yazılım sesi −6 dB ile sınırlamalı. Fırın lehimi, hava odasının sızdırmazlığı, ses kalitesi ve mıknatısların etkisi denenecek. |
| Dock mekaniği | 24 pinin takma kuvveti, LAN tıpasının sıkılığı, USB-C fişinin boyu ve plakanın yaylı kolları ölçülmedi. Hiçbir parça basılmadı. |
| Sinyal ve yerleşim | Altı P4 güç çıkışındaki kısa dar kesimler, RMII yüksek seviyesi, HP yüksek frekans empedansı ve üretim yığını incelenecek. |
| Panel ve kasa | J2.1 → panel 20 eşleşmesi çizimlerde tutarlı. Geniş FPC altında nominal 0,37 mm var. Gerçek panelle kontrol edin. |
| İmalat | Core 233 ve taban 55 via merkezi SMD pedi içinde. Dolgu, kapama, 0,20 mm pedler, 0201, maske ve arka yüz dizgisi için üretici onayı gerekiyor. |
| Tedarik | P4NRW32X, R111/R113, R120 ve temas kartındaki U3 için dört kodun [katalog kaydında](reports/rev-e/sourcing.csv) stok görülmedi. Uyumlu revizyon ve miktarı teyit edin. |

### Yerleşim ve kalan istisna

[Yerleşim denetiminde](reports/rev-e/layout.txt) 191 kontrol geçti. Bir proje istisnası açık kaldı. Hata ve uyarı yok, 76 bilgi satırı var. KiCad DRC için bu bağlantıya muafiyet tanımlanmadı. [Altı kısa besleme çıkışı](docs/layout-brief.md) için üretici incelemesi gerekiyor.

| Kural | Konum | Sonuç |
|---|---|---|
| V5 | U1.75 VDD_LDO | **Kapandı.** C247, C226 ve C248 için pedler arası bakır sırasıyla 0,55 / 2,47 / 2,89 mm. Üçü de doğrudan F.Cu üzerinden bağlı |
| V8 | U1.71 → 30 VDD_FLASH | **Açık.** Merkezler arası düz mesafe 10,65 mm. 10 mm proje hedefi korunuyor. Yeni yol 11,32 mm. Ortak iki via arasında B.Cu ve In2.Cu paralel. [DC modeli](reports/rev-e/flash.txt) ve [numune planı](docs/rev-e-bringup.md) |

## Yeniden üretme

KiCad 10, standart kütüphaneler, sistem Python'unda pcbnew ve NumPy gerekir. Analiz için C11 derleyicisi, ngspice, SciPy, build123d ve openEMS/CSXCAD kullanılır. [Alan çözümleyicisinin](tools/check_em.py) ortamını ayrıca hazırlayın. `SCIENCE_PYTHON` verilmezse araçlar SciPy ve CAD için önce `out/tools/cadenv/bin/python`, sonra `python3` arar. Alan çözümü için `out/tools/openems/venv/bin/python`, dönüştürücü grafikleri için Matplotlib içeren `PLOT_PYTHON` veya `out/tools/emenv/bin/python` kullanılır. Bakır ve ısı betikleri `out/tools/cadenv/bin/python` içinde SciPy ile Pillow gerektirir. Model ve malzeme dosyaları ilk çalıştırmada internet gerektirebilir.

```sh
git submodule update --init --recursive
tools/check_all.sh digital
tools/test_revd_rebuild.sh
tools/check_all.sh all
```

İlk kontrol ERC, DRC, şema–PCB, pin, kablo, dizgi, imalat geometrisi ve yerleşim içindir. [Temiz üretim testi](reports/rev-e/rebuild.txt) Git kapsamındaki kaynaklardan yeni bir klasörde şemaları, kartları ve yerel kütüphaneyi kurup dosyaları karşılaştırır. Tam çalışma ayrıca bakır, ısı, PDN, geçiş, dönüştürücü, empedans, alan, örnek yazılım ve mekanik kontrollerini yürütür. Makineye göre birkaç saat sürebilir. Raporlar `reports/rev-e`, üretim önizlemeleri `out/fab/rev-e` altındadır. Bir komutun sıfırla bitmesi açık riskleri kapatmaz. [Manuel montaj dosyasını](reports/rev-e/manual.csv) da izleyin. Gerilim, açılış sırası ve zamanlama için [ölçüm komutları](docs/rev-e-bringup.md) ayrı çalışır.

### Kaynak dosyaları değiştirme

Şemayı `tools/sheets`, pin haritaları ve `tools/maratus_lib.py` üzerinden değiştirin. [Yerleşim kaynakları](tools/layout) kart sınırlarını, bölgeleri, konumları ve açıkça tarif edilmiş yolları içerir. `.kicad_pcb` üzerindeki tek başına elle değişiklikler yeniden üretimde kaybolur. Yeni bağlantıya yol çizmek gerekir. Aşağıdaki sıra şemaları, sonra üç PCB'yi yeniden yazar.

```sh
python3 tools/dock_sch.py
python3 tools/sch.py gen
python3 tools/pcb.py finish
python3 tools/dock_pcb.py finish
tools/check_all.sh digital
```

`place` bakırsız yerleşim önizlemesini `out/pcb` altına yazar. `route` ve `finish` kayıtlı yolları yeniden kurar, kartı değiştirmeden önce DRC ve şema karşılaştırması yapar. `fab` ayrıca üç kartın kontrolünü ve önizleme dışa aktarımını çağırır. Dizgi listesi oluşturulduktan sonra `tools/revd_step.sh` STEP dosyalarını, altı baskı parçasını, ters takma testini ve mekanik raporu yeniler. Tasarım değişince [beklenen pin işlevlerini](hardware/inputs/rev-d-pin-functions.csv) üretici belgeleriyle tekrar karşılaştırın.

`reports/rev-b`, `reports/rev-c` ve `reports/rev-d` geçmiş sürümlere aittir. İlgili uygulama depoları erenmeren/maratus-firmware ve erenmeren/maratus-admin. Bu depo güç ve sıcaklık yönetimi için bağımsız C örnekleri içerir. Uygulama yazılımı ayrı depodadır.

## Licence

Apache License 2.0, see [LICENSE](LICENSE). Copyright 2026 the Maratus authors.

Manufacturer documents in docs/reference belong to their respective publishers. The [Espressif KiCad library](hardware/lib/espressif/LICENSE.md) has its own licence, and so have the simulator's [libraries and fonts](simulator/lib/LICENSES.md). The local ESP32-P4X symbol adapts Espressif's symbol by declaring VDD_ANA and VDD_BAT as power inputs. The local 7499010121A footprint adapts the KiCad project's Connector_RJ footprint with edge silkscreen changes. The USB4105_GF_A_R024 footprint adapts KiCad Connector_USB USB4105-GF-A with rounded ground pads adjacent to the locating holes. The adapted library material retains [CC BY-SA 4.0 with the KiCad exception](https://www.kicad.org/libraries/license/).
