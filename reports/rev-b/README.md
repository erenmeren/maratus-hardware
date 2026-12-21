# Maratus Rev B • Bağımsız donanım incelemesi

**21 Aralık 2026 · Başlangıç sürümü 5c089de · Prototip adayı**

Seri üretim onayı vermiyorum. Üç kartın şemaları, bakırı ve montaj verileri birbiriyle tutarlı. İlk siparişten önce USB-C kılavuz deliği açıklığı, via dolgu işlemi, yığın ve şablon üreticiyle doğrulanmalı. İlk numunelerde besleme geçişi, gerçek panel şeridi, temas sırası ve Ethernet kablosu en yüksek öncelikte.

**Kullanım kararı** — Dock'ta Ethernet veri taşır. Besleme 5 V'ta 3 A ilan eden USB-C kaynaktan gelir. Core ayrıca kendi USB-C portundan beslenebilir. İki güç kaynağı takılıyken U6 seçim yapar. Kabloyu söküp takarken kesintisiz çalışma henüz kanıtlanmadı.

## Tasarım ve doğrulama

| Kart | Katman ve kalınlık | Şema ve PCB'de karşılaştırılan pin | Bağımsız işlev tablosu | Otomatik dizgi | Elle montaj satırı | Takılmayacak |
|---|---|---:|---:|---:|---:|---:|
| [Core](../../hardware/core/maratus-core.kicad_pro) | 8 katman, 1,2 mm | 815 | 404 | 219 | 3 | 3 |
| [Dock tabanı](../../hardware/dock-base/maratus-dock-base.kicad_pro) | 4 katman, 1,6 mm | 121 | 85 | 21 | 6 | 0 |
| [Temas kartı](../../hardware/dock-contact/maratus-dock-contact.kicad_pro) | 2 katman, 1,2 mm | 30 | 28 | 0 | 16 | 6 |

Kalınlık bitmiş kartın toplamıdır. Core P1 tek satırda 20 ayrı hedefi, temas kartı J1 kablo takımını gösterir. [Montaj listesi](assembly.csv) test pedlerini ve bağlantı deliklerini dışarıda bırakır. Perakende stok, sahte parça riski, muadil uyumu ve yerleştirme makinesinin sıfır açıları ayrıca kontrol edilmeli.

KiCad 10.0.9 ile üç kartta da etkin denetimlerde **0 ERC bulgusu, 0 DRC bulgusu, 0 açık bağlantı, 0 şema/PCB uyumsuzluğu**. DRC istisna listeleri boş. KiCad'in çalıştırmadığı kategoriler, sayılar ve hat uzunlukları [kontrol çıktısında](checks.txt). Örneğin eksik courtyard denetimi kapalı. Şema XML’indeki 966 pinin ağları numaralı kart pedleriyle karşılaştırıldı. BZ701’in elektriksel işlevsiz iki sabitleme pedi ayrıca boş kontrol edildi. Birden fazla fiziksel pedi olan pinler bir kez sayıldı.

[517 pinin işlevi ve beklenen bağlantısı](../../hardware/inputs/rev-b-pin-functions.csv) üretici tablolarından ve ürünün bağlantı amacından ayrı ayrı tanımlandı. Kartlar arasında fiziksel temas haritası, NC ayrılığı, kritik pasifler ve DNP durumları da kontrol edildi. Bu kapsam her elektriksel limitin veya her pasifin bağımsız onaylandığı anlamına gelmez. Eski hesaplar, Excel eşikleri ve 6 katmanlı sürümün test sonuçları kabul ölçütü olarak kullanılmadı.

## Dock ve güç yolu

[Würth 7499010121A bağlantı şeması](https://www.we-online.com/components/products/datasheet/7499010121A.pdf#page=2) ve mevcut 46,2 × 25 mm tabanda PoE güç alma devresi yok. Doğrudan PoE için kablo tarafındaki gerekli uçlara erişim, uyumlu manyetikler, PD algılama ve sınıflandırma, izolasyon, dönüştürücü, ısıl ve mekanik tasarım gerekir. Mevcut muhafazayı korumak için ayrı USB-C beslemeyi seçtim. Tek uzun Ethernet kablosu gerekiyorsa uygun aktif PoE+ ayırıcı Dock'un dışında kullanılabilir. RJ45 veri çıkışıyla birlikte **regüle 5 V ve CC üzerinden 3 A ilanı** yük altında doğrulanmalı. Yalnızca üzerinde 5 V/3 A yazması yetmez. Pasif PoE gerilimini karta uygulamayın.

[STUSB4500L DS13102, Tablo 4 ve Şekil 9](https://www.st.com/resource/en/datasheet/stusb4500l.pdf) uyarınca U1'in CC1DB ve CC2DB uçları ilgili CC'ye bağlı. VSYS toprakta. Fabrika ayarında VBUS_EN_SNK, Q1'i açar. RP_3A aktif olduğunda iki [TPS2552](https://www.ti.com/lit/ds/symlink/tps2552.pdf) etkinleşir. Varsayılan USB akımı ya da 1,5 A ilanında Dock'un güç çıkışları kapalı kalmalıdır. USB-A dönüştürücü veya bilgisayar portunu 3 A kaynak saymayın. Dock USB-C'de veri yok.

R107/R108 20 kΩ. TI'ın 20 kΩ tablosunda kanal başına 1,20–1,375 A sürekli akım sınırlama eşiği var. [BAT Wireless pim](../../docs/reference/batwireless_BWCD-L5.0W2.0H2.5.pdf) 1,5 A anma akımına sahip. Direnç toleransı, ilk temas darbesi, kirlenme, eşitsiz akım paylaşımı ve akım sınırlama sırasında ısınma ayrıca ölçülmeli. Tek temasın tam yükü taşıyacağı varsayılmadı. İki kanal ortak yükte çalıştığı için üreticiyle paralel kullanım ve ters akım davranışını teyit edin. İki adet GND teli kullanın. [JST PH kataloğundaki](../../docs/reference/jst_ePH.pdf) 2 A değeri AWG24 içindir.

### Sekiz telli kablo

J3 üstten bakıldığında 1 numara kart koordinatında (24,2, 21,0) mm, 8 numara (24,2, 7,0) mm. Temas kartında aşağıdaki konumlar **yay tarafı üstten görünüşe** göredir. Lehim yüzünden bakınca sağ ve sol yer değiştirir. Alt yüzde basılı numaraları izleyin. PHR-8 gövde ve tel kesitine uygun sekiz krimp terminali gerekir. Nihai uzunluğu ve bükülme payını kasada belirleyin.

| Taban J3 → temas J1 | İşlev | Temas kartı X / Y (mm) | Yay → Core P1 | Uç |
|---|---|---|---|---|
| 1 → 1 | PATH_A | 32,5 / 6,45 | P201 → b1 | U2.6 → VIN |
| 2 → 2 | PATH_B | 29,5 / 6,45 | P202 → b2 | U3.6 → VIN |
| 3 → 3 | GND | 26,5 / 6,45 | P203 → b3 ve GND düzlemi | dönüş |
| 4 → 4 | TX+ | 29,5 / 2,55 | P102 → a2 | RJ45.1 ↔ PHY.30 |
| 5 → 5 | TX− | 26,5 / 2,55 | P103 → a3 | RJ45.3 ↔ PHY.29 |
| 6 → 6 | GND | 23,5 / 2,55 | P104 → a4 ve GND düzlemi | dönüş |
| 7 → 7 | RX+ | 20,5 / 2,55 | P105 → a5 | RJ45.4 ↔ PHY.27 |
| 8 → 8 | RX− | 17,5 / 2,55 | P106 → a6 | RJ45.6 ↔ PHY.26 |

- 1 ve 2 yalnızca Core'un VIN bakırında birleşir. Core ayrıyken iki hattı köprülemeyin. 4–5 ve 7–8 ayrı 100 Ω bükümlü çiftler olmalı. Açık tel boyunu kısa tutun ve kabloya çekme emniyeti ekleyin.
- a1, a4, a7, a10, b3, b8, b10 GND. P204 → b4 üzerinde R101 1 kΩ ve Core R601 10 kΩ ile yaklaşık 0,30 V kimlik oluşur. GPIO16 ADC kalibrasyonunu gerçek örneklerle yapın.
- a8, a9, b5, b6, b7, b9 boş. Özellikle b9 bir aksesuar çıkışıdır. USB veya aksesuar beslemesini Dock'a taşımayın. Merkez kayarsa gerilim sinyal pinine gelebilir. Kılavuzun temas öncesinde hizalandığını, yana kaymayı ve çıkarırken tek besleme veya tek GND kalma durumunu akım sınırlı düzenekte kontrol edin.

## Core'daki kritik düzeltmeler

- [ESP32-P4 v3.x pin tablosu](https://documentation.espressif.com/esp32-p4_datasheet_en.pdf) ve [şema rehberi](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/schematic-checklist-esp32p4.html) esas alındı. U1.101 ve U1.102 besleme girişi olarak tanımlandı. TPS62130 U13.4 PG boşta. CSI ve DSI REXT dirençleri R217 ve R216 4,02 kΩ takılı. P4 ve C5 besleme girişlerindeki ayırma kondansatörleri ve hatlar düzenlendi. C5 için C301 ve C302 modül besleme pinine yaklaştırıldı.
- Core J1'de iki 5,1 kΩ Rd, CC koruması ve VBUS üzerinde 1 µF giriş var. Büyük kapasiteler U6 çıkışında. VIN yolunda C102 ve C118 bulunuyor. 5 V TVS'lerin 5,5 V'taki kaçak akımı ve sıcaklığı ölçülmeli. [TPS3700](https://www.ti.com/lit/ds/symlink/tps3700.pdf) ve [TS3USB31E](https://www.ti.com/lit/ds/symlink/ts3usb31e.pdf) Dock'tan besleme varken servis portunun D± hatlarını VBUS'a göre ayırır. [CC koruması](https://www.ti.com/lit/ds/symlink/tpd2e2u06.pdf) iki kartta da var. Core'un kendi USB-C girişi Dock gibi donanımsal 3 A kilidi içermez. CC1/2 bölücülerini GPIO18/19 ile okuyun, bilgisayardan açılışta izin verilen akımı aşmayın. USB uygunluk testi yapılmadı.
- [TPS2121](https://www.ti.com/lit/ds/symlink/tps2121.pdf) U6 IN1 Dock, IN2 Core USB-C. Aktif 3V3 ile nominal devralma 4,604 V, geri bırakma 3,995 V. R115 44,2 kΩ için TI eşiği 2/2,5/3 A. **3 A kaynak etiketi cihazın sürekli 3 A çekebileceği anlamına gelmez.** Yeni OV bölücüleriyle yükselen eşik 5,573–6,094 V, düşen 5,463–6,039 V. Aşırı gerilim sonrasında 5,5 V'a dönen kaynak her tolerans köşesinde toparlanmayabilir. ST yüksek seviyesi tek başına Dock kanıtı sayılmaz.
- [TPS62130](https://www.ti.com/lit/ds/symlink/tps62130.pdf) U13 geribeslemesi 31,6 kΩ ve 10,1 kΩ, her ikisi %0,1. Veri sayfası koşullarında PWM 3,235–3,371 V, PSM 3,219–3,404 V. Hat kaybı, geçiş, DC bias ve gerçek çıkış kapasiteleri ölçülmeli. [TLV803E](https://www.ti.com/lit/ds/symlink/tlv803e.pdf) U10/U16 ayrı açık drenajlı reset sağlar. Düşen eşik 3,018–3,142 V. PHY'nin 3,135 V alt sınırını tüm koşullarda korumaz. GPIO51 üzerinden PHY resetini besleme kararlı olana kadar tutun.

## Sinyal ve üretim sınırları

Core için nominal JLC08121H-3313, Dock için JLC04161H-3313 seçildi. Core sırasıyla F, GND, hızlı sinyal, GND, 3V3/VDD_HP, 3V3, GND, B düzeninde. Katmanlarda kısa yerel bağlantılar ve boşaltmalar da var. Sekiz katman seçimindeki ana kazanç, alt yüz RMII için yakın GND referansı ve iç sinyal katmanının iki GND düzlemi arasında kalması. Enerji seçimi, pin dizilimi ve FPC yönü ayrı tasarım konuları.

[Sonlu fark hesabı](../../tools/revb_impedance.py) 5 ve 2,5 µm ağlarla doğru hat kesitlerini çözer. Dielektrik kalınlığı ±%10, Dk ±%5 ve en ±10 µm eşzamanlı stres örnekleridir. Bunlar bir üretici tolerans taahhüdü değildir. [Tüm sonuçlar](impedance.txt) düz kesit içindir. Ped, via, konektör, kablo, komşu bakır, cam örgü ve dönüş akımının kesintileri modele dahil değil.

| Kesit | En / aralık mm | Nominal Ω | Stres örnekleri Ω |
|---|---|---:|---:|
| USB dış | 0,1356 / 0,1502 | 93,75 | 84,29–102,94 |
| SDIO dış | 0,1509 | 51,87 | 46,24–57,47 |
| SDIO In2 | 0,108 | 49,71 | 43,91–55,51 |
| DSI ve Ethernet In2 | 0,100 / 0,208 | 97,05 | 86,41–107,49 |
| RMII dış | 0,152 | 51,69 | 46,08–57,27 |
| RMII dar çıkış | 0,100 | 61,96 | 55,21–68,65 |
| Dock Ethernet dış | 0,136 / 0,164 | 95,11 | 85,52–104,44 |

[Espressif yerleşim kılavuzuna](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/pcb-layout-design-esp32p4.html) göre USB 90 Ω, MIPI 100 Ω ve SDIO 50 Ω için ±%10 hedefleyin. Bazı stres örnekleri dışarı çıkıyor. Gerçek yığını, kontrollü empedans kesitlerini ve kupon/TDR sonuçlarını üreticiyle kapatın. Genel KiCad sınıfı her katmana aynı uygulanamaz. Özellikle SDIO iç ve dış genişlikleri farklı.

- DSI altı bakır yol 39,6765–39,6774 mm. D1 çifti diğerlerinden daha uzun süre üst yüzde kalıyor. Farklı katman hızları ve geçişler nedeniyle geometrik eşleme tek başına zamanlama kanıtı sağlamaz. SDIO toplamları 36,414–37,696 mm, CLK 36,962 mm. CLK'a en büyük fark 0,734 mm. 50 mil karşılığı 1,27 mm. Sayılar dalları da içerir.
- USB-C bakır toplamı 54,9077 ve 54,9079 mm. Tekrarlanan üç D+ çizgisi kaldırıldı. İki fiş yönünde de gerçek sinyal yolunu test edin. Ethernet TX ve RX çift içi farkları her kartta 0,001 mm altında. Yaylı temas, tel ve konektördeki empedans süreksizlikleri dahil değil.
- **Açık yerleşim sapması** — P4 pin 75 VDD_LDO ve 77 VDD_DCDCC için önerilen 20 mil 0,508 mm. 0,35 mm adımlı paketten ilk çıkışlar 0,254 mm. Bakır ileride genişliyor. HP ana dağıtımı iç düzlemde. 54 çıkışı genişletildi ve 76'ya ek via kondu. Kısa boyunları tam 20 mil uygunluğu olarak değerlendirmeyin. P4 yakınında gerilim çökmesi, dalgalanma ve ısınma ölçümleri gerekiyor.
- [JLCPCB üretim sınırları](https://jlcpcb.com/capabilities/pcb-capabilities) için proje kurallarından ayrı [ikinci tarama](dfm.txt) yapıldı. Via deliği–bakır 0,20 mm, iç katmanda PTH delik–bakır 0,30 mm, PTH delik–iz 0,28 mm. 27 sıkışık via 0,38/0,20 mm, kalan bakır halka 0,09 mm. Core ve Dock'ta J1 GND pedlerinin sabitleme deliklerine en yakın mesafesi 0,1944 mm. Tüm deliklere 0,20 mm uygulayan ek tarama kart başına dört uyarı veriyor. Bunlar NPTH ile ped arasındadır. [GCT çizimi](../../docs/reference/GCT_USB4105_drawing.pdf) korunarak CAM onayı istenmeli.
- Core'da 181, Dock tabanında 54 via merkezi SMD alanında. **Reçine dolgulu, bakır kaplı via-in-pad (POFV)** ve şablon incelemesi isteyin. [JLCPCB süreç bilgisi](https://jlcpcb.com/news/free-via-in-pad-6-20-layer-pcbs-pofv) kapsamında 4 katmanlı taban için seçeneği ayrıca teyit edin. Temas kartı 38 × 9 mm olduğundan panelleme, ayırma payı ve lehim fikstürünü kararlaştırın.

## Güç geçişi ve ısı

[Hesaplar ve 27 ngspice koşusu](power.txt) uygulama sınırlarını araştırmak içindir. C104, C105, C108 toplamı nominal 66 µF. Gerilim, sıcaklık ve yaşlanmayla etkin değeri ölçün. Senaryoda başlangıç 4,60 V, ESR 20 mΩ, kaynak direnci 100 mΩ ve sabit akım yükü kullanıldı. TI'ın hızlı geçiş için verdiği **5 µs tipik** süreyi 10 ve 20 µs kesinti örnekleriyle karşılaştırdım. Kaynağın tamamen kesildiği basit model kullanıldı. Gerçek U6 denetim döngüsü, kontak sekmesi, kablo endüktansı, diğer kaynağın hazır oluşu ve dönüştürücülerin sabit güç davranışı dahil değil.

![33 µF etkin kapasite ve 1,8 A için besleme geçişi](transfer.svg)

33 µF ve 1,8 A'da en düşük 5V_SYS sırasıyla 4,291 / 4,019 / 3,473 V. 22 µF ve 20 µs'de 2,928 V. U13'ün 3,3 V regülasyonunu kaybetmesi ve sistemin yeniden başlaması mümkün. Aktif kaynağı takıp çıkarırken test edin. Hiçbir ikinci kaynak yokken kesintisiz çalışma sağlayan batarya bulunmuyor.

5 V kaynak, ortak 150 mΩ, kanal başına 50 mΩ ek kablo/temas direnci, eşit paylaşım, kanal başına 135 mΩ anahtar ve 100 mΩ mux varsayımında 1,8 A yükle 5V_SYS yaklaşık 4,38 V. Yüksek akımda gerçek dirençler ölçülmeli. Akım sınırlaması sırasında geçiş elemanları için I²R tahmini geçerli olmaz.

| Örnek | Kayıp | Ortam üstü artış |
|---|---:|---:|
| TPS2121, 1,8 A, 100 mΩ | 0,324 W | 23,5 °C |
| Bir TPS2552, 1,375 A, 135 mΩ | 0,255 W | 46,6 °C |
| 3V3 buck, 2 A ve varsayılan %90 verim | 0,733 W | 33,0 °C |
| Arka ışık, 18,6 V × 40 mA ve varsayılan %85 verim | 0,131 W | 34,6 °C |

Bunlar TI veri sayfalarındaki RθJA ile ayrı referans kartlar üzerinden birinci mertebe tahminlerdir. Buck ve boost için tüm dönüşüm kaybını entegreye yükleyen ihtiyatlı örneklerdir. Kapalı gövde, P4, C5, PHY, panel ve komşu elemanların birbirine etkisi hesaba katılmadı. Gerçek birleşim sıcaklığı veya bütün kartın sıcaklık haritası bu sayılardan çıkarılamaz.

## Dizgi, yazılım ve ilk çalıştırma sırası

1. **Güç vermeden önce** J1 ve J2 yönleri, pin 1, ESD dizileri, U6, U13, U14, Q1, bobinler ve alt yüz dizgisini büyütme altında kontrol edin. [Hirose FH34](../../docs/reference/hirose_fh34.pdf) için J2'nin 20 pasta açıklığı 0,25 × 0,65 mm. Parça gövdesi merkezi CPL'de X 37,31 ve Y −48,915 mm. Pick-and-place ekranında 180° dönüşü doğrulayın. [Startek V1.2](../../docs/reference/KD040WXFID017_spec_v1.2.pdf) ve [iki şeritli bağlantı](../../docs/reference/KD040WXFID017_2lane_mipi.pdf) için panel pini = 21 − J2 pini varsayıldı. Adaptörle J2.17 → panel 4 LEDA, J2.19 → panel 2 LEDK ve J2.14 → panel 7 IOVCC sürekliliğini ölçün. LEDA'nın DSI'ye gitmesi paneli bozabilir.
2. **Panel takılı olmadan Core** için akım sınırlı 5 V kaynak kullanın. TP104 GND'ye göre TP101 5V_SYS, TP102 3V3, TP201 VDD_HP, TP202 VDD_FLASH ve TP203 VDD_PSRAM izlerini kaydedin. TP206 P4_EN ve TP301 C5_EN ile reset sıralamasını inceleyin. [P4 veri sayfası](https://documentation.espressif.com/esp32-p4_datasheet_en.pdf) ve [C5 modül §4](https://documentation.espressif.com/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf#page=18) uyarınca besleme kararlı olduktan sonra en az 50 µs bekleyin. Reset düşük süresi P4 için en az 1 ms, C5 için en az 50 µs. Yükleme için TP207 düşük ve TP208 yüksekken TP206'yı resetleyin. Normal çalışmada TP207 PHY TXD1 olduğundan aparat serbest bırakmalı.
3. **P4–C5** için [SDMMC slot 1 ve GPIO matrisi](https://docs.espressif.com/projects/esp-idf/en/stable/esp32p4/api-reference/peripherals/sdmmc_host.html) kullanın. CLK/CMD/D0/D1/D2/D3 sırasıyla GPIO42/41/43/44/39/40. 3,3 V, dört bit. R302–307 0 Ω, [C5 SDIO rehberine](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c5/schematic-checklist.html#sdio) göre altı hatta 51 kΩ. R313 ve R316 takılı, R314 ve R315 boş. C5 GPIO25 yüksek, MTDI düşük, yükselen kenarda örnekleme ve düşen kenarda sürme. GPIO45 C5_EN yalnız açık drenajla sürülmeli. Normal açılışta GPIO46 C5_BOOT yüksek kalmalı. Harici anteni ANT1'e takın. Wi-Fi trafiği altında SDIO hata sayaçlarını iki yönde kaydedin.
4. **Panel** için LDO3'ü 2,5 V'a ayarlayıp TP204'ten doğrulayın. IOVCC 1,8 V ve 3,3 V kararlı olunca GPIO3 ile RESET darbesi verin. DSI başladıktan sonra GPIO2 ile arka ışığı açın. [TPS61169](https://www.ti.com/lit/ds/symlink/tps61169.pdf#page=5) ve R409 5,1 Ω ±%1 ile 25 °C ve üzerinde tam görevde 36,50–43,57 mA hesaplandı. Panel belgesinde 40 mA tipik, azami değer açık bırakılmış. İlk doğrulamada düşük parlaklıktan başlayın. %90 geçici yazılım sınırını ölçümle doğrulayın. PWM yüzdesi tek başına akım garantisi vermez. Buzzer için 4 kHz ve %50 görevle kısa darbeler kullanın.
5. **Dock tek başına** iken 3 A ilanı, 1,5 A ilanı, varsayılan akım, iki fiş yönü ve enerjisiz hallerde J3.1 ve J3.2'yi ölçün. Her kanalı ayrı elektronik yükle sınayın. U1.16, U1.20 ve Q1 çıkışını birlikte izleyin. Ardından Core bağlıyken iki kanaldan geçen akımları ayrı kaydedin. Tek temas, yavaş oturma ve ayrılmada ters akımı, ısınmayı ve reseti kontrol edin.
6. **Ethernet** için [IC Plus IP101G R01 Tablo 14](https://docs.wiznet.io/img/products/w7500/overview/IP101G_DS_R01_20121224.pdf#page=58) ön sürümü esas alındı. Güncel IP101GRI revizyonunu tedarikçiden teyit edin. GPIO51 ile reset düşük kalsın. Beslemeler hazır en az 11 ms, 25 MHz X1 geçerli en az 10 ms ve reset düşük en az 10 ms koşullarını birlikte sağlayın. GPIO28 reset süresince girişte kalsın. Strap kurulum 10 µs, tutma 2,63 ms. Reset sonrasında ilk MDIO işlemine kadar 10 ms bekleme payı bırakın. PHY adresi 1. MDC GPIO31, MDIO GPIO52. Başlangıçta MDC en çok 2,5 MHz. R506 takılı ve R508 boş. GPIO50'de PHY'den gelen 50 MHz saati giriş olarak kullanın. U7.13 ve U7.31'de 3,135–3,465 V, 10/100 bağlantı, paket hataları, yeniden anlaşma ve iki yönlü trafik kontrol edilmeli.
7. **Eşzamanlı yük** altında Core USB-C, Dock USB-C ve ikisi birlikte denenmeli. VBUS, VIN, TP101, TP102 ve EN'i izleyin. İki kaynağı sırayla çıkarın. USB veri hattı yalnız geçerli VBUS varken bağlanmalı. Host portuna geri akımı ve brownout kayıtlarını kontrol edin. Kasa kapalıyken en yüksek hedef ortamda panel, Wi-Fi, Ethernet ve buzzer ile sıcaklık kararlı hale gelene dek kayıt alın. Akım sınırı, reset, iletim hatası veya bir bileşenin çalışma sınırı aşılırsa testi kesin. Sonrasında EMC, ESD, RF ve kablo takma/çıkarma ömrünü sınayın.

[Mekanik sonuçlarda](mechanical.txt) model çakışması yok. Panelle en yüksek bileşen arasında nominal 0,50 mm, geniş şerit altında 0,37 mm var. Eksik modeller için Core'da 12 yaklaşık kutu kullanıldı. Dock'ta RJ45 ve eşleşen PH kablosu kutuyla temsil edildi. STUSB4500L'nin modeli, tel güzergâhı, kontak esnemesi, yapıştırıcı, eğilme ve üretim toleransları tam temsil edilmiyor. 14 yay için 0,9 mm sıkışma tasarım varsayımıdır. Kılavuz, tutma kuvveti ve temas direnci gerçek parçalarla görülmeden seri kalıp kararı verilmemeli.

## Tekrarlama

Depo kökünde `tools/check_all.sh` bağlantı, ikinci üretim taraması, güç ve empedans sonuçlarını yeniden üretir. `tools/revb_step.sh` STEP çıktılarını günceller ve mekanik kontrolleri çalıştırır. [Kurulum ve dosya yolları](../../README.md) kök belgede. Üretim önizlemeleri `out/fab/rev-b/` altında, ngspice devreleri ve örnek dalgalar `out/revb/power/` altında. Temas kartında otomatik dizgi yok. Boş CPL dosyası beklenir. Bu pakette sipariş, üretici onayı, firmware yüklemesi veya tezgâh ölçümü yapılmadı.
