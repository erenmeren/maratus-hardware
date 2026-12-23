<!-- boardrepo-badge:v1 -->
[![View on BoardRepo](https://boardrepo.com/badge/github.svg?v=2)](https://boardrepo.com/b/7a2e2b86-81b3-472d-b95d-0ad83665ae97?ref=github-readme)
<!-- /boardrepo-badge:v1 -->

# Maratus hardware · Rev E

**Prototip adayı. Seri baskı beklesin.** [Rev E denetimi](reports/rev-e/README.md) • [Tasarım şartnamesi](docs/design-spec.md) • [Yerleşim kuralları](docs/layout-brief.md) • [Dizgi listesi](reports/rev-e/assembly.csv)

ESP32-P4NRW32X, iki şeritli 480 × 480 Startek ekranı sürer. ESP32-C5-WROOM-1U-N8R8 dört bit SDIO ile bağlıdır ve harici anten ister. IP101GRI, Core üzerindedir. 10/100 Ethernet, arka yaylı kontaklar ve sekiz telli bir kabloyla Dock tabanındaki manyetikli RJ45'e ulaşır.

| KiCad 10 | Kart | İşlev |
|---|---|---|
| [Core](hardware/core/maratus-core.kicad_pro) | 8 katman · 1,2 mm | İşlemci, Wi-Fi, ekran, PHY, USB-C servis ve besleme, iki kaynak seçimi, ışık çizgisi konektörü, hoparlör |
| [Dock tabanı](hardware/dock-base/maratus-dock-base.kicad_pro) | 4 katman · 1,6 mm | USB-C ve şarj portu algılama, eFuse, iki akım sınırlı kol, RJ45 ve J3 |
| [Temas kartı](hardware/dock-contact/maratus-dock-contact.kicad_pro) | 2 katman · 1,2 mm | 14 yay, 6 boş konum, kimlik direnci, 8 lehim ucu |

**Dock bağlantısı** için Ethernet veri, USB-C 5 V güç taşır. Kartta PoE güç alma devresi yok. Tek uzun PoE hattı için uyumlu, izole aktif ayırıcı ve iki kısa çıkış gerekir. Pasif PoE bağlamayın. Dock, 1,5 A veya 3 A ilan eden Type-C kaynağı ve test edilmiş en az 1,5 A BC1.2 DCP/CDP adaptörünü hedefler. USB-A bilgisayar portundan veya her A–C kablosundan çalışma beklemeyin. Dock USB-C veri portu sağlamaz.

## Rev E montajı

[Temas kartını](hardware/dock-contact/maratus-dock-contact.kicad_pcb), [14 delikli kartuşu](mechanical/dock/maratus-rev-e-contacts-print.stl), [gövdeyi](mechanical/dock/maratus-rev-e-shell.stl), [çekmeceyi](mechanical/dock/maratus-rev-e-drawer.stl) ve [taban plakasını](mechanical/dock/maratus-rev-e-plate.stl) birlikte kullanın. Eski simetrik parçalar, güç ucunu USB hattına getirebilecek ters montaja izin verebilir. Önce [yön ve süreklilik denetimini](docs/rev-e-bringup.md) enerjisiz yapın.

- Dock tabanı iki yüz otomatik dizgi ister. Ön yüzde 32, arka yüzde 16 yerleşim var. J2 ve J3 elle takılır.
- **Core kartı E4 sürümüdür.** Dock tabanı ve temas kartı E kaldı. Kartın kenarları düz, dört vida deliği orta çizgiye göre simetrik. Kasadaki programlanabilir LED şeridi J4'e takılır. Konuşma ve melodi için 1 W hoparlör ve I2S yükselteci var. [Işık çizgisi](docs/design-spec.md#işık-çizgisi) · [Hoparlör](docs/design-spec.md#hoparlör) · [E2 ile fark](reports/rev-e/delta.txt)
- Core'da TP501, U17'nin PHY_3V3 çıkışıdır. 2,20 mm yanındaki TP502 topraktır. R708 31,6 kΩ, R709 3,92 kΩ, her ikisi %0,1 ve 25 ppm/K. R709 için Vishay TNPW04023K92BEED / C4000048 kullanın. Eski `5ddf2f8` malzeme listesini kullanmayın.
- [Prototip imalat paketi](reports/rev-e/CAM.md) için doğrulama ve mekanik çıktılarından sonra `python3 tools/reve_package.py` çalıştırın. `out/fab/maratus-rev-e4.zip` içinde üç ayrı Gerber, dizgi, şema PDF, STEP ve baskı seti var. Core Gerber'i boş bırakılacak üç parçanın açıklıkları çıkarılmış üst şablonu içerir. Sipariş için yalnız `out/fab/rev-e4/` altındaki kart arşivlerini kullanın.
- [Değişiklikler ve testler](reports/rev-e/README.md) · [Üretim çıktısı kontrolü](reports/rev-e/revision.txt) · [Ters takma deneyi](reports/rev-e/keying.txt)

## Beş takımlık ilk sipariş

[Üretim ve kabul kontrolü](reports/rev-e/pilot-5.md) • [Gerber bağlantı doğrulaması](reports/rev-e/cam-5.txt) • [Üretici talimatı](reports/rev-e/FABRICATION.md)

E4 paketi üzerinden `tools/reve_cam.py` yeni IPC-D-356A dosyaları üretir. Kontroller geçerse `out/fab/maratus-rev-e4-5sets.zip` oluşturulur. Üç ayrı iş için yalnız üreticiye gereken dosyalar, elektrik testi listeleri ve pin yönleri bulunur. Gerber arşivlerini ayrı ayrı yükleyin. Her karttan beş bitmiş adet isteyin.

## Baskı öncesi karar

[Denetim ve ham sonuçlar](reports/rev-e/README.md) • [İlk enerji ve kabul planı](docs/rev-e-bringup.md) • [Tedarik kaydı](reports/rev-e/sourcing.csv)

| Konu | Rev E'de kalan iş |
|---|---|
| Besleme ve reset | U17, Ethernet PHY'sini ve P4 IO4/6'yı besler. Ana 3V3 ve PHY_3V3'ü ayrı ayrı yük ucunda izleyin. 2,93 V gözetmen 3,0 V ESP alt sınırını korumayı garanti etmez. |
| Dock akımı | 1,5 A profili tam ışık ve ses birlikteyken sınıra girebilir. [Güç](hardware/firmware-reference/revd_dock.h) ve [ısı](hardware/firmware-reference/revd_thermal.h) örnekleri uygulamaya alınmalı. U5 EN açık kalır. |
| Işık çizgisi | LED'lerin akımı yazılımla sınırlanmalı. Darbeli akım, ısı ve antenin yakınından geçen şeridin Wi-Fi'a etkisi ölçülecek. |
| Hoparlör | Yazılım, Dock'ta veya ışık çizgisi açıkken sesi −6 dB ile sınırlamalı. Fırın lehimi, hava odasının sızdırmazlığı, ses kalitesi ve mıknatısların etkisi denenecek. |
| Sinyal ve yerleşim | Altı P4 güç çıkışındaki kısa dar kesimler, RMII yüksek seviyesi, HP yüksek frekans empedansı ve üretim yığını incelenecek. |
| Panel ve kasa | J2.1 → panel 20 eşleşmesi çizimlerde tutarlı. Geniş FPC altında nominal 0,37 mm var. [Rev E çekmecesi](mechanical/dock/maratus-rev-e-drawer.stl) ve gerçek panelle kontrol edin. |
| İmalat | Core 220 ve taban 60 via merkezi SMD pedi içinde. Dolgu, kapama, 0,20 mm pedler, 0201, maske ve arka yüz dizgisi için üretici onayı gerekiyor. |
| Tedarik | P4NRW32X, R111/R113 ve R120 için üç kodun [katalog kaydında](reports/rev-e/sourcing.csv) stok görülmedi. Uyumlu revizyon ve miktarı teyit edin. |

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

`place` bakırsız yerleşim önizlemesini `out/pcb` altına yazar. `route` ve `finish` kayıtlı yolları yeniden kurar, kartı değiştirmeden önce DRC ve şema karşılaştırması yapar. `fab` ayrıca üç kartın kontrolünü ve önizleme dışa aktarımını çağırır. Dizgi listesi oluşturulduktan sonra `tools/revd_step.sh` STEP dosyalarını, dört baskı parçasını, ters takma testini ve mekanik raporu yeniler. Tasarım değişince [beklenen pin işlevlerini](hardware/inputs/rev-d-pin-functions.csv) üretici belgeleriyle tekrar karşılaştırın.

`reports/rev-b`, `reports/rev-c` ve `reports/rev-d` geçmiş sürümlere aittir. İlgili uygulama depoları erenmeren/maratus-firmware ve erenmeren/maratus-admin. Bu depo güç ve sıcaklık yönetimi için bağımsız C örnekleri içerir. Uygulama yazılımı ayrı depodadır.

## Licence

Apache License 2.0, see [LICENSE](LICENSE). Copyright 2026 the Maratus authors.

Manufacturer documents in docs/reference belong to their respective publishers. The [Espressif KiCad library](hardware/lib/espressif/LICENSE.md) has its own licence. The local ESP32-P4X symbol adapts Espressif's symbol by declaring VDD_ANA and VDD_BAT as power inputs. The local 7499010121A footprint adapts the KiCad project's Connector_RJ footprint with edge silkscreen changes. The USB4105_GF_A_R024 footprint adapts KiCad Connector_USB USB4105-GF-A with rounded ground pads adjacent to the locating holes. The adapted library material retains [CC BY-SA 4.0 with the KiCad exception](https://www.kicad.org/libraries/license/).
