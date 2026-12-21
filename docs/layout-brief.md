# Rev D · PCB yerleşim ve imalat incelemesi

21 Aralık 2026 · [Doğrulanan PCB özetleri](../reports/rev-d/boards.sha256) · [Pim ve yol ölçümleri](../reports/rev-d/checks.txt) · [Yerleşim raporu](../reports/rev-d/layout.txt)

## Kartlar ve kaynak dosyaları

| Kart | Hedef yapı | Referanslar |
|---|---|---|
| Core | JLC08121H-3313, 8 katman, 1,2 mm | F.Cu, In1 GND, In2 sinyal, In3 GND, In4 3V3, PHY_3V3 ve VDD_HP, In5 3V3, MIPI ve PHY_3V3 dalları, In6 GND, B.Cu |
| Dock tabanı | JLC04161H-3313, 4 katman, 1,6 mm | F.Cu, In1 GND, In2 giriş VIN ve U6 sonrası VSAFE ile Ethernet altında GND, B.Cu |
| Temas | 2 katman, 1,2 mm | Yüzlerde kısa bağlantılar ve toprak dolgusu |

Core dış yüzleri ile komşu GND arasındaki nominal dielektrik 0,0994 mm. Alt yüzde RMII dönüş akımı için In6, iç sinyal katmanında In1 ve In3 kullanılır. Tasarlanan yığın siparişte teyit edilmeli. Üretici bir katmanı, dielektriği, bakır kalınlığını veya aşındırma telafisini değiştirirse kesitleri yeniden hesaplayın. Mevcut altı katmanlı eski tedarikçi dosyaları bu kartı tarif etmiyor.

[tools/layout](../tools/layout) altında her kartın üç girdisi var. `.outline` çıplak kartı, mekanik öğeleri ve sabit bölge sınırlarını saklar. `.place` bileşenleri, yüzleri ve yönleri verir. `.routes` adlandırılmış ağların doğru parçalarını ve vialarını mm cinsinden tanımlar. [Üretici betik](../tools/revd_board.py) ayak izlerini kütüphanelerden ve pin ağlarını yeni şema listesinden alır. Dock tabanı güç bölgeleri betiktedir. Yeni bir ağ için bağlantı yolunu da tarif etmek gerekir. [Karşılaştırma betiği](../tools/verify_revd.py) konum, açı, yüz, iz ve via kayıtlarını kaydedilen PCB ile karşılaştırır. Kart dış hatlarında, bölgelerde ve yerleşik mekanik öğelerde yapılan değişiklikleri ayrıca inceleyin.

## Üretici rehberleri ve ölçülen geometri

Bağlayıcı belge ve sürümü her satırın amacıyla birlikte okuyun. [Espressif P4 PCB rehberi](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/pcb-layout-design-esp32p4.html) ile [yerel kopyası](reference/esp-hardware-design-guidelines-en-master-esp32p4.pdf), [C5 modülü](reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf), [IP101G R01 §6](reference/IP101G_preliminary_datasheet_lcsc.pdf) ve [Würth iç şeması](reference/wurth_7499010121A.pdf) temel alınır. IP101G belgesinin ön sürüm olduğu göz önünde tutulmalı. Bir mil 0,0254 mm'dir.

| Grup | Hedef ve kaynağı | Rev D bulgusu |
|---|---|---|
| MIPI DSI | Espressif 100 Ω ±%10, çift içinde 10 mil, çiftler arası 30 mil | Altı hattın bakır toplamları 39,6770–39,8448 mm. Katman geçişi ve farklı dış katman payları nedeniyle gecikme ayrıca sınanmalı |
| SDIO | Espressif 50 Ω ±%10, saate göre ±50 mil, tercihen 2000 mil içinde | CLK 1430 mil, en büyük fark +29 mil ve −22 mil. Seri pedler dahil karşılaştırılan uçlar için rapora bakın |
| USB | Espressif 90 Ω ±%10, eş uzunluk ve kesintisiz dönüş | ACC_USB farkı yaklaşık sıfır. Servis D± toplam bakırı 53,7600 / 53,7594 mm. Ayrı kesimlerde en fazla 27 mil fark var. U5 kuralı A ve B fiş yönleri için ayrı ayrı 25,8 mil fark buluyor. 50 mil tarama sınırı projeye ait. İki fiş yönünde gerçek uçtan uca yollar ve anahtar ölçülmeli |
| Kristal | Espressif P4 için en az 4,5 mm, saat izinde via yok, altı GND | Y1 ile U1.99/100 arasında 4,55 mm, saat izi via sayısı sıfır. R205, [Yageo 0201 köprü](reference/yageo_rc0201jr-070rl.pdf) oldu. 0,30 mm çevre taraması proje hedefi |
| RMII | IC Plus saat yollarını eşleme, saati koruma | R506 çıkışından MAC ve PHY'ye 40,71 ve 40,75 mm. Yedi hattın 188,22 mm toplam bakırı F/B üzerinde 0,152 mm genişlikte. U7 çıkışı ile U1 girişinde zamanlama ve çınlama ölçülmeli |
| Ethernet MDI | IC Plus yakın sonlandırma, ayrım ve az katman geçişi. Sistem hedefi 100 Ω diferansiyel | Core TX/RX yaklaşık 64,25 / 68,90 mm. Temas kartı 3,15 mm. Taban 21,74 / 15,19 mm. Kablo, yaylar ve pedler bu toplamlara dahil değil |
| P4 besleme | Espressif 3V3 ana yol 25 mil. VDD_HP ana yolları, VDD_LDO ve VDD_DCDCC 20 mil. Belirtilen LP, IO, BAT ve ANA yolları 10 mil | **Açık inceleme** sürüyor. Aşağıdaki çıkışlarda üretici önerisinin tam karşılandığı söylenemez |

### Besleme izlerinde daralma

U1.26, 54, 75, 76, 77 ve 91 pedlerinin çıkışında 0,254 mm bakır var. 20 mil = 0,508 mm. Pedler 0,20 mm, adım 0,35 mm. Merkezden çıkan 0,508 mm iz komşu pedin kenarına kadar 0,350 − 0,100 − 0,254 = −0,004 mm bırakır. Bu genişliği pedin içinde uygulamak kısa devre oluşturur. U1.26, 54 ve 91 çıkışlarını açıklık sağlanınca 0,508 mm'ye genişlettik. U1.76 hem içeri bir via ile hem dışarı C249'a bağlı. C249 dalında 0,17 mm yerel daralma var. U1.75 ve 77 besleme girişleri özellikle incelenmeli. Üç boyutlu geçiş ve kısa pad çıkışları için Espressif'ten yerleşim görüşü alın. Bu altı gözlem V5/V8 proje istisnalarından ayrıdır.

PHY_3V3 için U17 çıkışında 22 µF C510 bulunur. In4 üzerinden U7'ye ve In5 üzerinde 0,275 ile 0,37 mm genişliğindeki dallarla P4 U1.62 ve U1.96'ya gider. C220 ve C232 doğrudan ilgili pinlerin 100 nF yerel bypass elemanlarıdır. İki besleme bölgesinin sınırları hızlı hatlar için dönüş referansı olarak kullanılmaz. Yerel GND sürekliliğini son üretim yığınıyla tekrar inceleyin.

### İki açık proje sapması

[Kaynak betik](../tools/check_layout.py) ve [ölçümler](../reports/rev-d/layout.txt) her hedefin kaynağını belirtir. V5 ve V8 sayısal mesafeleri proje hedefidir. Eksik veya kopuk hatlar istisna sayılmaz. [Bozuk kopya testi](../reports/rev-d/negative.txt) C231, C248, VDD_MIPI ve VDD_FLASH için bunu sınar.

| Kural | Konum | Bakır mesafesi ve sapma | Prototipte bakılacak |
|---|---|---|---|
| V5 | U1.75 VDD_LDO | C247 0,55 mm ve C226 2,47 mm doğrudan. 10 µF C248 düzlem üzerinden 5,04 mm ve iki via. Proje hedefi 3 mm ve sıfır via | Aynı anda flash, PSRAM ve DSI yükü |
| V8 | U1.71 → 30 VDD_FLASH | Doğrusal mesafe 10,65 mm, hedef 10 mm. Gerçek yol 13,00 mm, iki via. Ped çıkışları dışında en dar bölüm 0,32 mm, en az 1 mm genişlikteki toplam bölüm 9,9 mm | Flash okuma yükünde iki uçta çökme ve çınlama |

Rev C'deki diğer beş istisnayı kaldırdık. C210, USB çevresindeki C215/C216 ve C231 artık hedefte. PSRAM 72→59 ve MIPI 73→41 yolları sırasıyla 9,64 ve 9,96 mm. Ölçüm, sinyal hatlarıyla karıştırılmaması gereken LDO besleme yollarına ait.

## Empedans ve imalat

[Bağımsız iki boyutlu çözüm](../reports/rev-d/sections.txt) düz kesitte alanı 5 ve 2,5 µm adımlarla çözer. [İkinci hesap](../reports/rev-d/impedance.txt) farklı ağ ve maske yaklaşımı kullanır. Aşağıdaki aralıklar, dielektrik ±%10, Dk ±%5 ve iz eni ±10 µm birlikte değiştiğinde elde edilen hassasiyet örnekleridir. Tedarikçi toleransı olarak kullanılmamalı.

| Kesit | En / boşluk mm | Nominal Ω | Örnek aralık Ω |
|---|---|---|---|
| Core USB dış | 0,1356 / 0,1502 | 93,75 | 84,29–102,94 |
| Core SDIO dış | 0,1509 | 51,87 | 46,24–57,47 |
| Core SDIO In2 | 0,108 | 49,71 | 43,91–55,51 |
| DSI ve MDI In2 | 0,100 / 0,208 | 97,05 | 86,41–107,49 |
| RMII dış | 0,152 | 51,69 | 46,08–57,27 |
| Dock MDI dış | 0,136 / 0,164 | 95,11 | 85,52–104,44 |

Bazı koşullarda hedef aşılıyor. [openEMS çözümü](../reports/rev-d/em.txt) iki küçük geçişi kapsıyor. Gerçek via, kablo, ESD bileşenleri, lehim maskesi ve soketlerle tüm kanal için kupon, TDR ve göz diyagramı isteyin.

- [GCT USB4105](reference/GCT_USB4105_drawing.pdf) konum delikleri Ø0,65 mm. A1, A12, B1 ve B12 toprak pedlerinin merkezleri ile 0,60 × 1,15 mm boyutları korunarak köşelere 0,24 mm yarıçap verildi. Önceki 0,1944 mm açıklık için [0,20 mm ek tarama](../reports/rev-d/dfm.txt) üç kartta temiz. Deliğin bitmiş çapını, maskeyi ve lehimlenebilirliği üreticiye teyit ettirin.
- Core 215, Dock tabanı 60 via merkezi SMD pedi içinde. Düzlemsel reçine dolgu ve bakır kapama, via çapı, şablon ve yüzey bitişi [üreticiyle](https://jlcpcb.com/capabilities/pcb-capabilities) kararlaştırılmalı. Açık via lehim çekebilir. Taban U6 DSG0008A için EP 0,9 × 1,6 mm, iki 0,9 × 0,7 mm pasta açıklığı. [TI çizimi](reference/tps2595.pdf) ve fiziksel pasta çıktısıyla karşılaştırın.
- Core J2 merkezini, mandalını ve açısını, her iki USB-C gövdesini, RJ45 ve JST çıkıntılarını gerçek numunelerle kontrol edin. Kabuk, anten, ters FPC teması, kol mesafesi ve toleranslar için [mekanik rapor](../reports/rev-d/mechanical.txt) başlangıç noktasıdır.
- [Fiziksel ped taraması](../reports/rev-d/factory.txt) aynı numarayı taşıyan parçalı termal pedleri ayrı sayar. JLCPCB genel 0,25 mm SMD ölçüsünün altında Core'da 186, tabanda 16 ped var. Bir kısmı P4'ün 0,35 mm adımlı paketindeki 0,20 mm terminaller. Bu şekilleri genişletmek açıklığı bozabilir. [İmalatçıdan](https://jlcpcb.com/capabilities/pcb-capabilities) dar ped, maske, 0201 yerleşimi ve [via dolgu/kapama](https://jlcpcb.com/help/article/via-in-pad-pofv-guide) onayı istenmeli.
