# Rev E · PCB yerleşim ve imalat incelemesi

26 Aralık 2026 · Core E5, Dock tabanı ve temas kartı E8 · [Doğrulanan PCB özetleri](../reports/rev-e/boards.sha256) · [Pim ve yol ölçümleri](../reports/rev-e/checks.txt) · [Yerleşim raporu](../reports/rev-e/layout.txt)

## Kartlar ve kaynak dosyaları

| Kart | Hedef yapı | Referanslar |
|---|---|---|
| Core | JLC08121H-3313, 8 katman, 1,2 mm | F.Cu, In1 GND, In2 sinyal, In3 GND, In4 3V3, PHY_3V3 ve VDD_HP, In5 3V3, MIPI ve PHY_3V3 dalları, In6 GND, B.Cu |
| Dock tabanı | JLC04161H-3313, 4 katman, 1,6 mm | F.Cu parçalar, 9 V ve 5,1 V alanları, In1 GND, In2 GND, B.Cu |
| Temas | 2 katman, 1,6 mm | Yüzlerde kısa bağlantılar ve toprak dolgusu |

Core dış yüzleri ile komşu GND arasındaki nominal dielektrik 0,0994 mm. Alt yüzde RMII dönüş akımı için In6, iç sinyal katmanında In1 ve In3 kullanılır. Tasarlanan yığın siparişte teyit edilmeli. Üretici bir katmanı, dielektriği, bakır kalınlığını veya aşındırma telafisini değiştirirse kesitleri yeniden hesaplayın. Mevcut altı katmanlı eski tedarikçi dosyaları bu kartı tarif etmiyor.

[tools/layout](../tools/layout) altında her kartın üç girdisi var. `.outline` çıplak kartı, mekanik öğeleri ve sabit bölge sınırlarını saklar. `.place` bileşenleri, yüzleri ve yönleri verir. `.routes` adlandırılmış ağların doğru parçalarını ve vialarını mm cinsinden tanımlar. [Üretici betik](../tools/revd_board.py) ayak izlerini kütüphanelerden ve pin ağlarını yeni şema listesinden alır. Dock tabanı güç bölgeleri betiktedir. Yeni bir ağ için bağlantı yolunu da tarif etmek gerekir. [Karşılaştırma betiği](../tools/verify_revd.py) konum, açı, yüz, iz ve via kayıtlarını kaydedilen PCB ile karşılaştırır. Kart dış hatlarında, bölgelerde ve yerleşik mekanik öğelerde yapılan değişiklikleri ayrıca inceleyin.

## Üretici rehberleri ve ölçülen geometri

Bağlayıcı belge ve sürümü her satırın amacıyla birlikte okuyun. [Espressif P4 PCB rehberi](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/pcb-layout-design-esp32p4.html) ile [yerel kopyası](reference/esp-hardware-design-guidelines-en-master-esp32p4.pdf), [C5 modülü](reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf), [IP101G R01 §6](reference/IP101G_preliminary_datasheet_lcsc.pdf) ve [Würth iç şeması](reference/wurth_7499010121A.pdf) temel alınır. IP101G belgesinin ön sürüm olduğu göz önünde tutulmalı. Bir mil 0,0254 mm'dir.

| Grup | Hedef ve kaynağı | Rev E bulgusu |
|---|---|---|
| MIPI DSI | Espressif 100 Ω ±%10, çift içinde 10 mil, çiftler arası 30 mil | Altı hattın bakır toplamları 39,6770–39,8448 mm. Katman geçişi ve farklı dış katman payları nedeniyle gecikme ayrıca sınanmalı |
| SDIO | Espressif 50 Ω ±%10, saate göre ±50 mil, tercihen 2000 mil içinde | CLK 1430 mil, en büyük fark +29 mil ve −22 mil. Seri pedler dahil karşılaştırılan uçlar için rapora bakın |
| USB | Espressif 90 Ω ±%10, eş uzunluk ve kesintisiz dönüş | ACC_USB 57,21 / 56,09 mm, fark 44 mil. Servis D± toplam bakırı 54,43 / 54,28 mm. Ayrı kesimlerde en fazla 27 mil fark var. U5 kuralı A ve B fiş yönleri için ayrı ayrı 25,8 mil fark buluyor. 50 mil tarama sınırı projeye ait. İki fiş yönünde gerçek uçtan uca yollar ve anahtar ölçülmeli |
| Kristal | Espressif P4 için en az 4,5 mm, saat izinde via yok, altı GND | Y1 ile U1.99/100 arasında 4,55 mm, saat izi via sayısı sıfır. R205, [Yageo 0201 köprü](reference/yageo_rc0201jr-070rl.pdf) oldu. 0,30 mm çevre taraması proje hedefi |
| RMII | IC Plus saat yollarını eşleme, saati koruma | R506 çıkışından MAC ve PHY'ye 40,71 ve 40,75 mm. Yedi hattın 188,48 mm toplam bakırı F/B üzerinde 0,152 mm genişlikte. U7 çıkışı ile U1 girişinde zamanlama ve çınlama ölçülmeli |
| Ethernet MDI | IC Plus yakın sonlandırma, ayrım ve az katman geçişi. Sistem hedefi 100 Ω diferansiyel | Core TX 64,87 / 64,02 mm, RX 69,04 mm. Temas kartı TX 13,61 / 12,71 mm, RX 9,36 / 9,02 mm. Taban TX 23,94 mm, RX 25,11 mm. Çift içi en büyük fark 0,9 mm, proje sınırı kart başına 1 mm. Kablo, soket ve pedler bu toplamlara dahil değil |
| P4 besleme | Espressif 3V3 ana yol 25 mil. VDD_HP ana yolları, VDD_LDO ve VDD_DCDCC 20 mil. Belirtilen LP, IO, BAT ve ANA yolları 10 mil | **Açık inceleme** sürüyor. Aşağıdaki çıkışlarda üretici önerisinin tam karşılandığı söylenemez |

### Besleme izlerinde daralma

[Ölçüme](../reports/rev-e/checks.txt) göre U1.26, 54 ve 91 pedlerinin çıkışındaki bakır 0,254 mm'den 0,298 mm'ye genişledi. U1.75, 76 ve 77 çıkışları 0,254 mm. 20 mil = 0,508 mm. Pedler 0,20 mm, adım 0,35 mm. Merkezden çıkan 0,508 mm iz komşu pedin kenarına kadar 0,350 − 0,100 − 0,254 = −0,004 mm bırakır. Ek katman bu açıklığı değiştirmez.

U1.26, 54 ve 91 çıkışları yer açılınca 0,508 mm'ye ulaşıyor. U1.76 hem içerideki via hem dışarıdaki C249 üzerinden besleniyor. C249 dalının en dar yeri 0,170 mm'den 0,215 mm'ye çıktı. VDD_HP'nin B.Cu ve In2.Cu üzerindeki ana yatay kısımları 0,64 mm. C249 ile U1.76 via'ları arasında B.Cu üzerinde 0,46 ve 0,56 mm'lik ek bağlantı var. U1.75 çıkışı C247 yakınında 0,30 ve 0,508 mm'ye, U1.77 çıkışı dönüşten sonra 0,33 ve 0,508 mm'ye genişliyor. Bu altı çıkışın ve özellikle VDD_LDO ile VDD_DCDCC girişlerinin üretici incelemesi açık.

PHY_3V3 için U17 çıkışında 22 µF C510 bulunur. In4 üzerinden U7'ye ve In5 üzerinde 0,275 ile 0,37 mm genişliğindeki dallarla P4 U1.62 ve U1.96'ya gider. C220 ve C232 doğrudan ilgili pinlerin 100 nF yerel bypass elemanlarıdır. İki besleme bölgesinin sınırları hızlı hatlar için dönüş referansı olarak kullanılmaz. Yerel GND sürekliliğini son üretim yığınıyla tekrar inceleyin.

### Kapanan V5 ve açık kalan V8

[Kaynak betik](../tools/check_layout.py) ve [ölçümler](../reports/rev-e/layout.txt) her hedefin kaynağını belirtir. V5 ve V8 sayısal mesafeleri proje hedefidir. Eksik veya kopuk hatlar istisna sayılmaz. [Bozuk kopya testi](../reports/rev-e/negative.txt) C231, C248, VDD_MIPI ve VDD_FLASH için bunu sınar.

| Kural | Konum | Bakır mesafesi ve sapma | Prototipte bakılacak |
|---|---|---|---|
| V5 geçti | U1.75 VDD_LDO | C247 0,55 mm, C226 2,47 mm ve 10 µF C248 2,89 mm. Pedler arası hedefler sırasıyla 1,5 / 2,5 / 3 mm, doğrudan F.Cu ve sıfır katman değişimi | Eşzamanlı flash, PSRAM, SDIO ve DSI yükünde C247, C248 ve C230 ölçümü |
| V8 açık | U1.71 → 30 VDD_FLASH | 10 mm hedefi ped merkezleri arasında. Doğrusal alt sınır 10,65 mm. Yol 13,00 mm'den 11,32 mm'ye indi. İki via ortak, B.Cu ve In2.Cu kolları paralel | Flash okumasında C222, C209 ve U3.8 gerilimleri ile çınlama |

C248'in önceki bağlantısı düzlem üzerinden 5,04 mm ve iki viaydı. Yeni güç pedi 3V3 düzlemine de bağlanıyor. Pinden kondansatöre giden doğrudan hat hiçbir viadan geçmiyor. Ped merkezlerinden ölçülen 3,78 mm ile pedler arasındaki 2,89 mm farklı ölçülerdir. C226 ve C248'e giden ortak dalın iki GND pedi arasındaki kısmı 0,10 mm genişliğinde. C247 ve C248 güç pedlerinin kendi düzlem bağlantıları var. Bu dar dal ve gerçek dönüş endüktansı numunede incelenmeli.

C248 taşınınca U1.85'e en yakın ≥1 µF elemanın düz mesafesi 1,83 mm'den 3,76 mm'ye çıktı. Bu pinin kendi C230 100 nF elemanı 0,56 mm pedler arası bakırla bağlı. U1.76'nın C227'ye düz mesafesi 3,14 mm'den 3,35 mm'ye çıktı. Bakır 2,69 mm ile 3 mm hedefinin içinde. R214 kaydırıldı. RMII_TXD1 uçtan uca 17,67 mm, referans düzlemi üzerindeki kısa boşluklar toplamı 1,16 mm'den 1,46 mm'ye çıktı. Her kesinti tek başına 0,5 mm proje sınırını geçmiyor.

V8a her FLASH kolunu diğerini dışlayarak kontrol eder. Önceki 9,8 mm geniş bakır koşulu, iki via arasındaki yeni toplam 9,639 mm'yi aşardı. Yeni kontrol her kolda en az %90 oranında 1,10 mm genişlik, en çok 0,91 mm daha dar bölüm, en az 0,38 mm dal ve 0,19 mm ped çıkışı arar. Her kolda 8,739 mm geniş bölüm var. İki yol da aynı iki viayı kullanmalı ve 11,32 mm'yi aşmamalı. Bu sınırlar son çizimin gerilemesini yakalamak için kondu. V8'deki 10 mm proje hedefi ve açık sonuç korunuyor.

Rev C'deki yedi istisnadan altısı kapandı. PSRAM 72→59 ve MIPI 73→41 besleme yolları 9,65 ve 9,96 mm. [DC karşılaştırması](../reports/rev-e/README.md#flash-beslemesi) ve [numune planı](rev-e-bringup.md) test kapsamını verir.

## Empedans ve imalat

[Bağımsız iki boyutlu çözüm](../reports/rev-e/sections.txt) düz kesitte alanı 5 ve 2,5 µm adımlarla çözer. [İkinci hesap](../reports/rev-e/impedance.txt) farklı ağ ve maske yaklaşımı kullanır. Aşağıdaki aralıklar, dielektrik ±%10, Dk ±%5 ve iz eni ±10 µm birlikte değiştiğinde elde edilen hassasiyet örnekleridir. Tedarikçi toleransı olarak kullanılmamalı.

| Kesit | En / boşluk mm | Nominal Ω | Örnek aralık Ω |
|---|---|---|---|
| Core USB dış | 0,1356 / 0,1502 | 93,75 | 84,29–102,94 |
| Core SDIO dış | 0,1509 | 51,87 | 46,24–57,47 |
| Core SDIO In2 | 0,108 | 49,71 | 43,91–55,51 |
| DSI ve MDI In2 | 0,100 / 0,208 | 97,05 | 86,41–107,49 |
| RMII dış | 0,152 | 51,69 | 46,08–57,27 |
| Dock MDI dış | 0,136 / 0,164 | 95,11 | 85,52–104,44 |

Bazı koşullarda hedef aşılıyor. [openEMS çözümü](../reports/rev-e/em.txt) iki küçük geçişi kapsıyor. [Girdileri](../reports/rev-e/model-inputs.txt) son kartla aynı. Gerçek via, kablo, ESD bileşenleri, lehim maskesi ve soketlerle tüm kanal için kupon, TDR ve göz diyagramı isteyin.

- [GCT USB4105](reference/GCT_USB4105_drawing.pdf) konum delikleri Ø0,65 mm. A1, A12, B1 ve B12 toprak pedlerinin merkezleri ile 0,60 × 1,15 mm boyutları korunarak köşelere 0,24 mm yarıçap verildi. Önceki 0,1944 mm açıklık için [0,20 mm ek tarama](../reports/rev-e/dfm.txt) üç kartta temiz. Deliğin bitmiş çapını, maskeyi ve lehimlenebilirliği üreticiye teyit ettirin.
- Core 233, Dock tabanı 4 via merkezi SMD pedi içinde. Düzlemsel reçine dolgu ve bakır kapama, via çapı, şablon ve yüzey bitişi [üreticiyle](https://jlcpcb.com/capabilities/pcb-capabilities) kararlaştırılmalı. Açık via lehim çekebilir.
- Core J2 merkezini, mandalını ve açısını, her iki USB-C gövdesini, RJ45 ve JST çıkıntılarını gerçek numunelerle kontrol edin. Kabuk, anten, ters FPC teması, kol mesafesi ve toleranslar için [mekanik rapor](../reports/rev-e/mechanical.txt) başlangıç noktasıdır.
- [Fiziksel ped taraması](../reports/rev-e/factory.txt) aynı numarayı taşıyan parçalı termal pedleri ayrı sayar. JLCPCB genel 0,25 mm SMD ölçüsünün altında Core'da 202 ped var, Dock kartlarında yok. Bir kısmı P4'ün 0,35 mm adımlı paketindeki 0,20 mm terminaller. Bu şekilleri genişletmek açıklığı bozabilir. [İmalatçıdan](https://jlcpcb.com/capabilities/pcb-capabilities) dar ped, maske, 0201 yerleşimi ve [via dolgu/kapama](https://jlcpcb.com/help/article/via-in-pad-pofv-guide) onayı istenmeli.
- Core ve Dock tabanı için [Standard PCBA koşulları](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) geçerli. İki Dock kartı kenarları ve işaretleri hazır tek levhada sipariş edilir (82,6 × 71,7 mm). [İmalat talimatı](../reports/rev-e/FABRICATION.md) tekil kart boyutlarını, işlenecek katmanları ve kupon hedeflerini belirtir.

## Rev E için montaj ve bakır denetimi

- **Temas kartı.** 42 mm genişlikte, sağda yukarı doğru 11 mm genişlikte bir çıkıntı, toplam 42,0 × 34,4 mm. Ön yüzde 2 × 12 erkek başlık P1, arka yüzde kablo başlığı J1, R101 ve çıkıntıda ışık çizgisinin beslemesi ve sürücüsü: U1, U2, J2, R102–R105, C101–C104, ayrıca ısı kesicisi: U3, TH101, R106, R108. R107 ve C106 başlığın yanındadır. J2'nin ağzı çıkıntının ucuna bakar. LED akımı J1'den U2'ye ve J2'ye alanlarla gider, [bakır kaybı](../reports/rev-e/dock-paths.txt) raporda. Dört M2 vidayla gövdeye arkadan bağlanır, pinler gövdedeki 24 delikten geçer. Ters çevrilince vida delikleri en çok 7,57 mm şaşar. [Geometrik test](../reports/rev-e/keying.txt) baskı çekmesini ve zorlayarak montajı kapsamaz.
- **Dock tabanı.** L biçiminde, 46,2 × 53,7 mm. USB-C kapağın altında, RJ45 arka duvarda. CHASSIS ile diğer bakırlar için dört katmanda 0,50 mm [proje kuralı](../hardware/dock-base/maratus-dock-base.kicad_dru) geçerli. Dolu bölgeler dahil [son kartın açıklıkları](../reports/rev-e/revision.txt) dört katmanda en az 0,500 mm. Bütün SMD parçalar ön yüzde. İki eş dönüştürücü hücresi (U9 ile L1, U10 ile L2) [TI'nın yerleşim örneğini](reference/tps62933.pdf) (s.41) izler: 100 nF ve 22 µF girişin yanında, anahtarlama alanı kısa. Önizlemede U8, U9, U10, D1 ve J1 yönlerini kontrol edin. M2 delikleri (2,4 / 2,4), (13,2 / 2,4), (18,0 / 50,5) ve (43,3 / 27,6) mm'de.
- **Core.** TP501 ve TP502, (54,10 / 35,60) ve (54,10 / 37,80) mm'de Ø1 mm pedler. TP501 merkezi ile U17.5 arası 2,48 mm. TP502 merkezindeki via için dolgu ve kaplama şartı korunur. VDD_FLASH geometrisi değişmedi.
- **Core, kenarlar ve delikler.** Kart 74,0 × 73,2 mm, çıkıntısız. Köşe yarıçapı üstte 2, altta 5 mm. M2 delikleri (3,5 / 10,5), (70,5 / 10,5), (3,5 / 68,5) ve (70,5 / 68,5) mm'de. J1 (37,0 / 70,315) mm'de. Ağzı alt kenarı 0,79 mm aşar ve gövdenin dış yüzünden 0,6 mm içeridedir. SW701 (11,707 / 2,023) mm'de, C5'in üç servis hattı altından dolaşır.
- **Core, hoparlör.** LS701 (14,60 / 64,70) mm'de. Altında hava için dört yarık var, 1,6 × 2,4 mm. FUET ped ölçüsü vermez, pedler aynı gövdeli CMS-131304-SMT-TR'nin çizimindendir. U19 (9,50 / 54,60) mm. Besleme B.Cu'dan gelir, C708 10 µF ve C709 100 nF U19'un yanındadır. Hoparlör hatları 0,5 mm genişlikte ve F.Cu'dadır. Dört ses hattı P4'ün 5–8 numaralı GPIO'larından B.Cu ve kısa In2.Cu parçalarıyla iner.
- **Core, arka soket.** P1, 2 × 12 dişi soket, arka yüzde (37,0 / 61,5) mm'de, elle lehimlenir. J1'in veri çifti iki orta sütunun arasından geçer. Boş GPIO'larda 100 Ω seri direnç ve ESD dizileri D606 ile D607 var. Core Dock'a bastırılırken kart ekrana doğru eğilir. [Hesapta](../tools/board_bend.py) USB-C gövdesi 0,15 mm sonra yuvasına dayanır ve kartı tutar.
