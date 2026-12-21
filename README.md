<!-- boardrepo-badge:v1 -->
[![View on BoardRepo](https://boardrepo.com/badge/github.svg?v=2)](https://boardrepo.com/b/7a2e2b86-81b3-472d-b95d-0ad83665ae97?ref=github-readme)
<!-- /boardrepo-badge:v1 -->

# Maratus hardware · Rev C

**Prototip adayı. Seri baskı beklesin.** [Bağımsız inceleme ve ilk açılış sırası](reports/rev-c/README.md) • [Tasarım şartnamesi](docs/design-spec.md) • [Yerleşim kuralları](docs/layout-brief.md) • [Dizgi listesi](reports/rev-c/assembly.csv)

ESP32-P4NRW32X, iki şeritli 480 × 480 Startek ekranı sürer. ESP32-C5-WROOM-1U-N8R8 dört bit SDIO ile bağlıdır ve harici anten ister. IP101GRI, Core üzerindedir. 10/100 Ethernet, arka yaylı kontaklar ve sekiz telli bir kabloyla Dock tabanındaki manyetikli RJ45'e ulaşır.

| KiCad 10 | Kart | İşlev |
|---|---|---|
| [Core](hardware/core/maratus-core.kicad_pro) | 8 katman · 1,2 mm | İşlemci, Wi-Fi, ekran, PHY, USB-C servis ve besleme, iki kaynak seçimi |
| [Dock tabanı](hardware/dock-base/maratus-dock-base.kicad_pro) | 4 katman · 1,6 mm | USB-C ve şarj portu algılama, eFuse, iki akım sınırlı kol, RJ45 ve J3 |
| [Temas kartı](hardware/dock-contact/maratus-dock-contact.kicad_pro) | 2 katman · 1,2 mm | 14 yay, 6 boş konum, kimlik direnci, 8 lehim ucu |

**Dock bağlantısı** için Ethernet veri, USB-C 5 V güç taşır. Kartta PoE güç alma devresi yok. Tek uzun PoE hattı için uyumlu, izole aktif ayırıcı ve iki kısa çıkış gerekir. Pasif PoE bağlamayın. Dock, 1,5 A veya 3 A ilan eden Type-C kaynağı ve test edilmiş en az 1,5 A BC1.2 DCP/CDP adaptörünü hedefler. USB-A bilgisayar portundan veya her A–C kablosundan çalışma beklemeyin. Dock USB-C veri portu sağlamaz.

## Açık riskler

| Konu | Rev C durumu | Kapatma kanıtı |
|---|---|---|
| Wi-Fi, reset, Ethernet | 2,93 V gözetmen. PHY besleme alt sınırı 3,135 V. Reset oluşmadan PHY sınırı aşılabilir | U2 ve U7 uçlarında yük adımı, paket ve reset kaydı |
| Dock güç paylaşımı | Düşük girişte tam eşzamanlı yük hesabı iki kolun en düşük toplam sınırını ~38 mA aşar | [Örnek profili](hardware/firmware-reference/revc_dock.h) uygulamaya alıp iki akımı, açılışı ve tek temas arızasını ölçün |
| PCB besleme ve sinyal | Altı P4 güç pininde dar çıkış, RMII dar kesimi, yüksek frekansta VDD_HP empedansı | Espressif yerleşim incelemesi, üretici yığını, kupon ve yük altında ölçüm |
| FPC ve kasa | J2'de ters pin sırası varsayımı, geniş şerit altında nominal 0,37 mm | Enerji vermeden gerçek paneli ölçün. C101 için [yeni çekmeceyi](mechanical/dock/maratus-rev-c-drawer.stl) kullanın |
| Üretim ve tedarik | Core 181, taban 58 via merkezi SMD pedi içinde. [Yedi parça için stok gözlemi](reports/rev-c/sourcing.csv) | Dolgu, bakır kapama, şablon, iki yüz dizgi, açı ve adet teyidi |

### Yerleşim istisnaları

[Ölçümde](reports/rev-c/layout.txt) 181 geçen denetim, 7 açık proje sapması var. Bu yedi kalem KiCad DRC muafiyeti veya üretici onayı taşımaz. Ayrıntılar ve kaynakları [yerleşim belgesinde](docs/layout-brief.md).

| Kural | Pin veya yol | Açık sapma |
|---|---|---|
| V5 | U1.30 FLASH | C210 iki via |
| V5 | U1.51 USB PHY | C215 ve C216 için 4,33 ve 5,38 mm |
| V5 | U1.75 LDO | C226 ve C248 düzlemden iki via |
| V5 | U1.91 HP | C231 için 3,07 mm |
| V8 | U1.71 → 30 FLASH | 17,52 mm |
| V8 | U1.72 → 59 PSRAM | 10,75 mm |
| V8 | U1.73 → 41 MIPI | 14,88 mm |

## Yeniden üretme

KiCad 10, standart kütüphaneler, sistem Python'unda pcbnew ve NumPy gerekir. Analiz için C11 derleyicisi, ngspice, SciPy, build123d ve openEMS/CSXCAD kullanılır. [Alan çözümleyicisinin](tools/check_em.py) ortamını ayrıca hazırlayın. `SCIENCE_PYTHON` verilmezse araçlar SciPy ve CAD için önce `out/tools/cadenv/bin/python`, sonra `python3` arar. Alan çözümü için `out/tools/openems/venv/bin/python`, dönüştürücü grafikleri için Matplotlib içeren `PLOT_PYTHON` veya `out/tools/emenv/bin/python` kullanılır. Bakır ve ısı betikleri `out/tools/cadenv/bin/python` içinde SciPy ile Pillow gerektirir. Model ve malzeme dosyaları ilk çalıştırmada internet gerektirebilir.

```sh
git submodule update --init --recursive
tools/check_all.sh digital
tools/check_all.sh all
```

İlk kontrol ERC, DRC, şema–PCB, pin, kablo, dizgi, imalat geometrisi ve yerleşim içindir. Tam çalışma ayrıca bakır, ısı, PDN, geçiş, dönüştürücü, empedans, alan, örnek yazılım ve mekanik kontrollerini yürütür. Bir saatten uzun sürebilir. Raporlar `reports/rev-c`, üretim önizlemeleri `out/fab/rev-c` altındadır. Bir komutun sıfırla bitmesi açık riskleri kapatmaz.

### Kaynak dosyaları değiştirme

Şemayı `tools/sheets`, pin haritaları ve `tools/maratus_lib.py` üzerinden değiştirin. [Yerleşim kaynakları](tools/layout) kart sınırlarını, bölgeleri, konumları ve açıkça tarif edilmiş yolları içerir. `.kicad_pcb` üzerindeki tek başına elle değişiklikler yeniden üretimde kaybolur. Yeni bağlantıya yol çizmek gerekir. Aşağıdaki sıra şemaları, sonra üç PCB'yi yeniden yazar.

```sh
python3 tools/dock_sch.py
python3 tools/sch.py gen
python3 tools/pcb.py finish
python3 tools/dock_pcb.py finish
tools/check_all.sh digital
```

`place` bakırsız yerleşim önizlemesini `out/pcb` altına yazar. `route` ve `finish` kayıtlı yolları yeniden kurar, kartı değiştirmeden önce DRC ve şema karşılaştırması yapar. `fab` ayrıca üç kartın kontrolünü ve önizleme dışa aktarımını çağırır. Dizgi listesi oluşturulduktan sonra `tools/revc_step.sh` STEP dosyalarını, çekmeceyi ve mekanik raporu yeniler. Tasarım değişince [beklenen pin işlevlerini](hardware/inputs/rev-c-pin-functions.csv) üretici belgeleriyle tekrar karşılaştırın.

`reports/rev-b` önceki revizyona aittir. İlgili uygulama depoları erenmeren/maratus-firmware ve erenmeren/maratus-admin. Bu depoda yalnız bağımsız denenebilen bir Dock güç profili örneği bulunur.

## Licence

Apache License 2.0, see [LICENSE](LICENSE). Copyright 2026 the Maratus authors.

Manufacturer documents in docs/reference belong to their respective publishers. The [Espressif KiCad library](hardware/lib/espressif/LICENSE.md) has its own licence. The local ESP32-P4X symbol adapts Espressif's symbol by declaring VDD_ANA and VDD_BAT as power inputs. The local 7499010121A footprint adapts the KiCad project's Connector_RJ footprint with edge silkscreen changes. The USB4105_GF_A_R024 footprint adapts KiCad Connector_USB USB4105-GF-A with rounded ground pads adjacent to the locating holes. The adapted library material retains [CC BY-SA 4.0 with the KiCad exception](https://www.kicad.org/libraries/license/).
