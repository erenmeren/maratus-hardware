# Rev C · PCB yerleşim ve imalat incelemesi

21 Aralık 2026 · [Doğrulanan PCB özetleri](../reports/rev-c/boards.sha256) · [Pim ve yol ölçümleri](../reports/rev-c/checks.txt) · [Yerleşim raporu](../reports/rev-c/layout.txt)

## Kartlar ve kaynak dosyaları

| Kart | Hedef yapı | Referanslar |
|---|---|---|
| Core | JLC08121H-3313, 8 katman, 1,2 mm | F.Cu, In1 GND, In2 sinyal, In3 GND, In4 3V3 ve VDD_HP, In5 3V3, In6 GND, B.Cu |
| Dock tabanı | JLC04161H-3313, 4 katman, 1,6 mm | F.Cu, In1 GND, In2 giriş VIN ve U6 sonrası VSAFE ile Ethernet altında GND, B.Cu |
| Temas | 2 katman, 1,2 mm | Yüzlerde kısa bağlantılar ve toprak dolgusu |

Core dış yüzleri ile komşu GND arasındaki nominal dielektrik 0,0994 mm. Alt yüzde RMII dönüş akımı için In6, iç sinyal katmanında In1 ve In3 kullanılır. Tasarlanan yığın siparişte teyit edilmeli. Üretici bir katmanı, dielektriği, bakır kalınlığını veya aşındırma telafisini değiştirirse kesitleri yeniden hesaplayın. Mevcut altı katmanlı eski tedarikçi dosyaları bu kartı tarif etmiyor.

[tools/layout](../tools/layout) altında her kartın üç girdisi var. `.outline` çıplak kartı, mekanik öğeleri ve sabit bölge sınırlarını saklar. `.place` bileşenleri, yüzleri ve yönleri verir. `.routes` adlandırılmış ağların doğru parçalarını ve vialarını mm cinsinden tanımlar. [Üretici betik](../tools/revc_board.py) ayak izlerini kütüphanelerden ve pin ağlarını yeni şema listesinden alır. Dock tabanı güç bölgeleri betiktedir. Yeni bir ağ için bağlantı yolunu da tarif etmek gerekir. [Karşılaştırma betiği](../tools/verify_revc.py) konum, açı, yüz, iz ve via kayıtlarını kaydedilen PCB ile karşılaştırır. Kart dış hatlarında, bölgelerde ve yerleşik mekanik öğelerde yapılan değişiklikleri ayrıca inceleyin.

## Üretici rehberleri ve ölçülen geometri

Bağlayıcı belge ve sürümü her satırın amacıyla birlikte okuyun. [Espressif P4 PCB rehberi](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/pcb-layout-design-esp32p4.html) ile [yerel kopyası](reference/esp-hardware-design-guidelines-en-master-esp32p4.pdf), [C5 modülü](reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf), [IP101G R01 §6](reference/IP101G_preliminary_datasheet_lcsc.pdf) ve [Würth iç şeması](reference/wurth_7499010121A.pdf) temel alınır. IP101G belgesinin ön sürüm olduğu göz önünde tutulmalı. Bir mil 0,0254 mm'dir.

| Grup | Hedef ve kaynağı | Rev C bulgusu |
|---|---|---|
| MIPI DSI | Espressif 100 Ω ±%10, çift içinde 10 mil, çiftler arası 30 mil | Altı hattın bakır toplamları 39,6765–39,6774 mm. Katman geçişi ve farklı dış katman payları nedeniyle gecikme ayrıca sınanmalı |
| SDIO | Espressif 50 Ω ±%10, saate göre ±50 mil, tercihen 2000 mil içinde | CLK 1430 mil, en büyük fark +29 mil ve −22 mil. Seri pedler dahil karşılaştırılan uçlar için rapora bakın |
| USB | Espressif 90 Ω ±%10, eş uzunluk ve kesintisiz dönüş | ACC_USB farkı yaklaşık sıfır. Servis D± toplam bakırı 54,9077 / 54,9079 mm. Ayrı kesimlerde 26 mil fark var. 50 mil tarama sınırı projeye ait. İki fiş yönünde gerçek uçtan uca yollar ve anahtar ölçülmeli |
| Kristal | Espressif P4 için en az 4,5 mm, saat izinde via yok, altı GND | Y1 ile U1.99/100 arasında 4,55 mm, saat izi via sayısı sıfır. R204/R205 çevresinde iki güç yolu kaydırıldı. 0,30 mm çevre taraması proje hedefi |
| RMII | IC Plus saat yollarını eşleme, saati koruma | R506 çıkışından MAC ve PHY'ye 40,71 ve 40,75 mm. Dar çıkışlardaki empedans yüksek. U7 çıkışı ile U1 girişinde zamanlama ve çınlama ölçülmeli |
| Ethernet MDI | IC Plus yakın sonlandırma, ayrım ve az katman geçişi. Sistem hedefi 100 Ω diferansiyel | Core TX/RX yaklaşık 64,25 / 68,90 mm. Temas kartı 3,15 mm. Taban 21,74 / 15,19 mm. Kablo, yaylar ve pedler bu toplamlara dahil değil |
| P4 besleme | Espressif 3V3 ana yol 25 mil. VDD_HP ana yolları, VDD_LDO ve VDD_DCDCC 20 mil. Belirtilen LP, IO, BAT ve ANA yolları 10 mil | **Açık inceleme** sürüyor. Aşağıdaki çıkışlarda üretici önerisinin tam karşılandığı söylenemez |

### Besleme izlerinde daralma

U1.26, 54, 75, 76, 77 ve 91 çıkışında 0,254 mm bakır görülüyor. 20 mil karşılığı 0,508 mm. P4 pedleri 0,20 mm genişlikte, adım 0,35 mm. U1.76 ilk çıkışı 0,10 mm'den 0,254 mm'ye genişletildi. Daha ileride 0,17 mm'lik yerel kesit var. HP ana yolları için rehberdeki ifade ile pedden çıkışın fiziksel sınırını ayrı değerlendirin. Özellikle U1.75/77 için alternatif fanout veya Espressif incelemesi ve prototipte yük ucunda ölçüm gerekiyor. Dolgu alanı bu dar kesitleri tek başına doğrulamaz.

### Yedi açık proje sapması

[Kaynak betik](../tools/check_layout.py) 181 geçti, 7 istisna, 74 bilgi satırı raporladı. V5 uzunluk ve via hedefleri ile V8 10 mm sınırı proje seçimidir. Bir kapasitör kaybolursa, bağlantı koparsa veya kayıtlı sapmanın sınırı aşılırsa denetim hata verir. Rev C'de SDIO_D3, RMII_TXD0, RMII_TXD1 ve ETH_REFCLK_ALT dönüşleri için GND viaları eklendi. G4 yakınlık hedefi 1 mm, G5 tek referans boşluğu hedefi 0,50 mm. G5 ölçülen toplam boşlukla en uzun tek boşluğu ayırır. Alt yüz referansı In6 olarak ele alınır.

| Kural | Konum | Bakır mesafesi ve sapma | Prototipte bakılacak |
|---|---|---|---|
| V5 | U1.30 VDD_FLASHIO | C209 doğrudan. C210 2,98 mm, iki via. Hedef en çok 3,5 mm ve sıfır via | Flash okuma sırasında TP202 ve yerel ped |
| V5 | U1.51 VDD_USBPHY | C214/C215/C216 2,76 / 4,33 / 5,38 mm, ikişer via. Son ikisi 3 mm'yi geçiyor | USB aktifken yerel ripple ve veri hataları |
| V5 | U1.75 VDD_LDO | C247 doğrudan. C226 ve C248 3,00 ve 5,04 mm, ikişer via. Hedefler 2,5 ve 3 mm, sıfır via | Aynı anda LDO yükü ve C5 TX |
| V5 | U1.91 VDD_HP | C251 doğrudan. C231 3,07 mm, hedef 2,5 mm | P4 yük geçişi ve yüksek frekanslı gürültü |
| V8 | U1.71 → 30 | FLASH 17,52 mm, iki via. Doğrusal uzaklık dahi 10,65 mm | İki uçta gerilim, okuma ve yazma hataları |
| V8 | U1.72 → 59 | PSRAM 10,75 mm, iki via | Sıcak ve soğuk bellek testi |
| V8 | U1.73 → 41 | MIPI 14,88 mm, iki via. Önceki 14,39 mm'den daha uzun | Tam ekran geçişlerinde TP204 ve alıcıya yakın besleme |

## Empedans ve imalat

[Bağımsız iki boyutlu çözüm](../reports/rev-c/sections.txt) düz kesitte alanı 5 ve 2,5 µm adımlarla çözer. [İkinci hesap](../reports/rev-c/impedance.txt) farklı ağ ve maske yaklaşımı kullanır. Aşağıdaki aralıklar, dielektrik ±%10, Dk ±%5 ve iz eni ±10 µm birlikte değiştiğinde elde edilen hassasiyet örnekleridir. Tedarikçi toleransı olarak kullanılmamalı.

| Kesit | En / boşluk mm | Nominal Ω | Örnek aralık Ω |
|---|---|---|---|
| Core USB dış | 0,1356 / 0,1502 | 93,75 | 84,29–102,94 |
| Core SDIO dış | 0,1509 | 51,87 | 46,24–57,47 |
| Core SDIO In2 | 0,108 | 49,71 | 43,91–55,51 |
| DSI ve MDI In2 | 0,100 / 0,208 | 97,05 | 86,41–107,49 |
| RMII dış | 0,152 | 51,69 | 46,08–57,27 |
| RMII dar kesim | 0,100 | 61,96 | 55,21–68,65 |
| Dock MDI dış | 0,136 / 0,164 | 95,11 | 85,52–104,44 |

Bazı koşullarda hedef aşılıyor. [openEMS çözümü](../reports/rev-c/em.txt) iki küçük geçişi kapsıyor. Gerçek via, kablo, ESD bileşenleri, lehim maskesi ve soketlerle tüm kanal için kupon, TDR ve göz diyagramı isteyin.

- [GCT USB4105](reference/GCT_USB4105_drawing.pdf) konum delikleri Ø0,65 mm. A1, A12, B1 ve B12 toprak pedlerinin merkezleri ile 0,60 × 1,15 mm boyutları korunarak köşelere 0,24 mm yarıçap verildi. Önceki 0,1944 mm açıklık için [0,20 mm ek tarama](../reports/rev-c/dfm.txt) üç kartta temiz. Deliğin bitmiş çapını, maskeyi ve lehimlenebilirliği üreticiye teyit ettirin.
- Core 181, Dock tabanı 58 via merkezi SMD pedi içinde. Düzlemsel reçine dolgu ve bakır kapama, via çapı, şablon ve yüzey bitişi [üreticiyle](https://jlcpcb.com/capabilities/pcb-capabilities) kararlaştırılmalı. Açık via lehim çekebilir. Taban U6 DSG0008A için EP 0,9 × 1,6 mm, iki 0,9 × 0,7 mm pasta açıklığı. [TI çizimi](reference/tps2595.pdf) ve fiziksel pasta çıktısıyla karşılaştırın.
- Core J2 merkezini, mandalını ve açısını, her iki USB-C gövdesini, RJ45 ve JST çıkıntılarını gerçek numunelerle kontrol edin. Kabuk, anten, ters FPC teması, kol mesafesi ve toleranslar için [mekanik rapor](../reports/rev-c/mechanical.txt) başlangıç noktasıdır.
