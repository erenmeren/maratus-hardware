# Maratus Rev E · Tasarım şartnamesi

23 Aralık 2026 · KiCad 10 · Core kartı E4, Dock kartları E · Prototip için elektriksel ve mekanik hedefler

Bu sürümdeki referanslar [şema ve kart kaynaklarına](../hardware), [işlev haritasına](../hardware/inputs/rev-d-pin-functions.csv) ve [yerleşim ölçülerine](layout-brief.md) aittir. Sayısal varsayımlar [denetim raporunda](../reports/rev-e/README.md) ayrılmıştır. Rev B, Rev C, Rev D ve altı katmanlı sürüm belgeleri geçmiş revizyonlara aittir.

## Ürün ve bağlantılar

| İşlev | Rev E |
|---|---|
| Ana işlemci | Core U1 ESP32-P4NRW32X, v3.x için tasarım, paket içinde 32 MB PSRAM, U3 W25Q128JVSIQ 16 MB harici flash |
| Telsiz | U2 ESP32-C5-WROOM-1U-N8R8, C54951858 siparişinde [v1.2](reference/espressif_PCN20251201_C5.pdf), 3,3 V SDIO, harici 2,4/5 GHz anten. Anten boşluğunu, kablo bükümünü ve son kasa içi performansı doğrulayın |
| Ekran | Startek KD040WXFID017, 480 × 480, iki veri şeridi MIPI DSI. 20 kontaklı J2 Hirose FH34SRJ-20S-0.5SH(50) |
| Kablolu ağ | Core U7 IP101GRI RMII, P1 → temas kartı → sekiz telli takım → Dock J2 Würth 7499010121A, 10/100 Mbit/s. RJ45 LED uçları kullanılmıyor |
| USB-C | Core J1 servis ve güç. Dock J1 yalnız güç ve kaynak algılama. Her ikisinde GCT USB4105-GF-A |
| Arka yüz | Core P1 yirmi düz hedef, Dock'ta on dört yay. Alternatif aksesuar için USB ve V_ACC, Dock ile birlikte kullanılmaz. V_ACC ışık çizgisini de besler, ışık açıkken P1.b9 5 V taşır |
| Işık çizgisi | Core J4 JST SM03B-SRSS-TB. Kasadaki adreslenebilir 5 V LED şeridi için GND, veri ve 5 V. Şerit ve kablosu Core dizgisine dahil değil |
| Mekanik | Core 8 katman 1,2 mm, taban 4 katman 1,6 mm, temas kartı 2 katman 1,2 mm. [Rev E çekmecesinde](../mechanical/dock/maratus-rev-e-drawer.stl) C101, R103, USB gövdesi ve alt yüz elemanları için cepler var |

### Kaynak seçimi

- **Dock** için regüle 5 V kullanın. J1'de yük altında 4,75–5,25 V hedeflenir. Type-C kaynağın 1,5 A veya 3 A ilanı, ya da en az 1,5 A sağlayan doğrulanmış BC1.2 DCP/CDP gerekir. Varsayılan USB akımıyla sıradan PC portunda açılmaya güvenmeyin. PD yüksek gerilim sözleşmesi yok. RJ45 yalnız veri taşır. PoE'li tesisatta uyumlu izole aktif ayırıcı gerekir.
- **Dock tabanında** VIN → U6 TPS259531DSGR → VSAFE → U2/U3 TPS2553DBVR → PATH_A/B → iki ayrı yay → Core VIN. Yollar yalnız Core üzerinde birleşir. R107/R108 22,1 kΩ ±%1 ile her kolun DC sınırlama eğrisi 1,076–1,264 A. U6 akım ayarı normalde R115 1,54 kΩ ile 1,339 A nominal. U7 ve Q3 yalnız iki CC çıkışı da düşükken 4,02 kΩ R119'u paralel bağlar. Bu durumda nominal sınır 1,836 A. Bunlar yük talebi veya garantili asgari akım değildir.
- U5 [TPS70933DBVR](reference/tps709.pdf) VSAFE üzerinden CC_3V3 üretir. **U5.3 EN açık kalır**. TI §7.4 dahili akım kaynağı öngörüyor ve EN'in IN'e bağlanmamasını istiyor. C106 1 µF, C107 4,7 µF. Kartı yalnız 5 V kaynaktan besleyin. U5'in kendi 30 V giriş aralığı sistem için geçerli değildir. U1 TUSB320LAIRWBR alıcı modunda. OUT1 düşükse D3 üzerinden ALLOW_N düşer. U4 BQ24392RSER doğrudan VIN'dedir. CHG_AL_N düşük ve CHG_DET yüksek olduğunda Q2 de izni verebilir. Q1 iki kolu birlikte açar. D3, BC1.2 izninin CC_OUT1'i aşağı çekmesini önler. D2 CC uçlarını, D4 şarj algılama D± uçlarını korur. J1'de yüksek voltajlı PD desteği bulunmaz.
- **Core** üzerinde U6 TPS2121RUXR IN1 arka VIN, IN2 J1 VBUS. Çıkış 5V_SYS. XREF ve ST geri beslemesiyle yeterli VIN tercih edilir. Kaynak değişiminde reset ve ana bilgisayara ters akım prototipte incelenecek. U15 TPS3700 ve U14 TS3USB31E servis D± yolunu VBUS'a göre ayırır. Doğrudan Core için giriş akım iznini uygulama belirler.
- Servis J1 VBUS için R708 [31,6 kΩ](reference/yageo_rt_series.pdf), R709 [3,92 kΩ](reference/vishay_tnpw_e3.pdf) kullanılır. İkisi de 0402, %0,1 ve 25 ppm/K. U15 B nominalde 3,62 V yükselişte U14 OE'yi aşağı çeker ve 3,57 V düşüşte serbest bırakır. [Üç koşulun hesabı ve kaynakları](../reports/rev-e/README.md#2-servis-portunun-vbus-algılaması) USB 2.0 oturum eşiğini, Type-C 5 V ayrılma hedefini ve D701 üzerinden geri besleme ihtimalini kapsar. GPIO24/25 USB Serial/JTAG anahtarı Type-C durum yönetimini üstlenmez.
- Dock J2 kılıfı ve 8 numaralı uç CHASSIS hattında. GND'ye C105 1 nF ve paralel R103 1 MΩ %1 [RV1206](reference/yageo_rv_series.pdf) üzerinden bağlı. Direncin 500 V çalışma sınırı, sistemin darbe dayanımını belirlemez. Dokunulabilir gövde ve kablo ile ESD testi gerekir.
- Core L401 sipariş kodu [LPS4018-472MRC](reference/coilcraft_lps4018.pdf), 4,7 µH. U17.5 ve C510.1 için ön yüzde TP501, yerel dönüş için TP502 bulunur.
- U13 TPS62130RGTR ve L101 5V_SYS'den 3V3 üretir. R119 31,6 kΩ ve R120 10,1 kΩ, her ikisi ±%0,1. Nominal çıkış 3,303 V. U4 TLV62569DBVR VDD_HP üretir. P4'ün dahili LDO çıkışları FLASH, PSRAM ve MIPI yüklerine gider. Panel IOVCC 1,8 V. U8 TPS61169 arka ışığı, U9 TPS2553 aksesuar ve ışık çizgisi beslemesi V_ACC'yi sürer. R409 5,62 Ω ±%1 ile tam parlaklıkta nominal LED akımı 36,30 mA.
- U1.75 VDD_LDO girişinde C247, C226 ve C248 doğrudan üst katmandan bağlı. U1.71 VDDO_FLASH çıkışından U1.30 VDD_FLASH_IO'ya giden bağlantı iki via arasında In2.Cu ve B.Cu üzerinden paralel ilerler. U3.8 de VDD_FLASH üzerindedir. [Geometri hedefleri ve açık kalan mesafe](layout-brief.md) ayrı izleniyor.
- U17 [TPS7A2033PDBVR](reference/tps7a20.pdf), 5V_SYS girişinden PHY_3V3 üretir. EN ana 3V3'ü izler. C509 4,7 µF, C510 22 µF. IP101GRI U7.13 ve U7.31 ile C501–504, R512 ve R514–517 bu kaynağa bağlı. RMII'nin iki ucundaki tolerans farkını azaltmak için P4 VDD_IO_4 (U1.62), VDD_IO_6 (U1.96), C220, C232 ve GPIO35/36 dirençleri R214/215 de PHY_3V3 üzerinde. Bu besleme her zaman gereklidir. Ethernet kullanılmasa bile U17 takılır. U1.51 VDD_USBPHY ana 3V3 üzerinde. Ana 3V3'e C306–308 toplam 66 µF, C309–310 ise toplam 200 nF ekler. Başlangıçta PHY reseti düşük tutulur. Her iki 3,3 V kaynağı kararlı olmadan P4 RMII sürücüleri ve MDIO çekmesi arasında kaçak beslemeyi ölçün.
- P4_EN ve C5_EN için U10/U16 TLV803EA29DBZR, açık drenaj, nominal 2,93 V. Ana 3,3 V besleme çalışma aralığı her iki ESP için 3,0–3,6 V. U7.13 ve U7.31 için [IP101G R01 Tablo 10](reference/IP101G_preliminary_datasheet_lcsc.pdf) 3,135–3,465 V. Bu daha dar aralık yük ucunda ayrıca kontrol edilir. Gözetmen devresi tek başına besleme gözetim testini karşılamaz.

### Açılış ve hata durumları

[P4 tasarım rehberinin](reference/esp-hardware-design-guidelines-en-master-esp32p4.pdf) 2 ve 5 numaralı tablolarına göre CHIP_PU yükselmeden en az 50 µs önce dış 3,3 V beslemeler kararlı olmalı. Sıfırlamada en az 1 ms düşük seviye ve açılışta 3 ms strap tutma süresi sağlanır. [C5 modülü](reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf) için değerler 50 µs, 50 µs ve 3 ms. U17'nin veri sayfasındaki açılış süresi 1 µF ve 1 mA için. Gerçek yükle U10 ve U16 serbest bırakılmadan önce iki kaynağın kararlılığını ölçün. Bu gözetmenler yalnız ana 3V3'ü görür. Harici UART veya GPIO sürücüleri enerjisiz kartı beslememeli.

[IP101G ön veri sayfasının](reference/IP101G_preliminary_datasheet_lcsc.pdf) 14, 17 ve 18 numaralı tabloları [test sırasına](rev-e-bringup.md) aktarılmıştır. R513, GPIO51'i aşağı çeker. PHY'nin tüm kaynakları ve 25 MHz kararlı olana kadar reseti düşük tutun. Uygulama ilk açılışta ve yeniden başlatmada PHY adresini, saati ve linki doğrulasın. 50 MHz clock gelmeden RMII başlatılmamalı. GPIO35 hem P4 strap hem TXD1 işlevindedir. Programlayıcı bu pini Ethernet çalışırken serbest bırakmalı.

### Işık çizgisi

- **J4** ön yüzde, kartın sağ kenarında. 1 GND, 2 veri, 3 5 V. Kartta sırasıyla −, D ve + yazar. [JST SH](reference/jst_sr_sz.pdf) fişi SHR-03V-S-B, krimp ucu SSH-003T-P0.2-H. Takılı yükseklik 2,95 mm, panelin altında kalır. Fişi kart gövdeye girmeden takın, sonra yer kalmaz.
- **5 V** U9 üzerinden gelir. Akım sınırı 524–638 mA, J4 uçları 0,7 A. Arka yüze takılan aksesuar da aynı sınırı paylaşır. C707 10 µF ve C706 100 nF konektörün yanında. GPIO13 açılışta düşüktür, ışık kapalı başlar. J4'te veya P1.b9'da kısa devre olursa U9 akımı sınırlar ve GPIO14 düşer.
- **Veri** GPIO33'ten çıkar. [SN74LVC1T45](reference/sn74lvc1t45.pdf) U18 seviyeyi 3,3 V'tan 5 V'a yükseltir, R710 470 Ω seridir. 5 V ile beslenen WS2812B türlerinin bir kısmı yüksek seviye için en az 3,5 V ister. V_ACC kapalıyken U18'in çıkışı yüksek empedanstadır ve P4 LED'leri veri hattından beslemez. R711 100 kΩ açılışta hattı düşük tutar. TP219 veri, TP103 5 V, TP502 GND ölçüm noktasıdır.
- LED'ler tek tek programlanır. 50 LED tam beyazda yaklaşık 1,8 A ister. U9 ve kaynak bunu veremez. Yazılım LED'lerin toplam akımını sınırlamalıdır. Dock'taki sınır [aşağıda](#dock-uygulama-örneği).

### Hoparlör

- **LS701** [FUET FS-1340](reference/fuet_fs-1340.pdf), 13 × 13 × 4 mm, 8 Ω, anma gücü 1,0 W, en çok 1,5 W. Yüzeye lehimlenir. Konuşma ve melodi çalar. Rezonansı yaklaşık 1 kHz'tir, bunun altındaki bas zayıf kalır. Aynı pedlere oturan ikinci seçenek [Same Sky CMS-131304-SMT-TR](reference/cms-131304-smt-tr.pdf), anma gücü 0,7 W. O takılırsa sayısal seviye her durumda en çok −2 dB olmalıdır.
- **U19** [MAX98357AETE+T](reference/max98357a.pdf) sayısal sesi (I2S) alır ve hoparlörü 5V_SYS'ten sürer. Ayrı bir ses çeviricisi gerekmez. GAIN_SLOT 5V_SYS'e bağlı, kazanç 6 dB. Tam seviyede çıkış yaklaşık 2,54 Vrms, 8 Ω'da 0,8 W olur. Kazanç toleransıyla da hoparlörün 1 W anma gücü aşılmaz.
- **Yazılım.** Standart I2S, 16 bit, 16–48 kHz örnekleme. Yükselteç sol kanalı çalar. Önce saatleri başlatın, sonra GPIO6'yı yükseltin. Kapatırken önce sesi sıfıra indirip GPIO6'yı düşürün. GPIO6 boştayken U19 içindeki 100 kΩ direnç sesi kapalı tutar. 700 Hz altını yazılımda süzün, böylece hoparlör boşuna zorlanmaz.
- **Akım.** Tam seviyede 5V_SYS'ten en çok 0,5 A tepe çekilir. Tam seviye yalnız Core kendi USB-C'sinden beslenirken ve V_ACC kapalıyken kullanılabilir. Dock'ta veya ışık çizgisi açıkken sayısal seviye en çok −6 dB olmalıdır. O zaman tepe 0,15 A'in altında kalır ve toplam yük U6'nın 2,00 A'lik en düşük sınırını [aşmaz](../reports/rev-e/transient.txt).
- **Kayıtlar** için ek bellek gerekmez. ADPCM ile saniyesi yaklaşık 8 kB, MP3 ile 4 kB'tır. 16 MB flash içinde her 1 MB alan yaklaşık iki ile dört dakika konuşma tutar.
- **Hava odası.** Hoparlörün arkasındaki hava, karttaki dört yarıktan gövdenin tabanındaki kapalı odaya geçer. Oda duvarının üstüne 0,5 mm kapalı gözenekli köpük konur. Ses önden çıkar ve alt kenardaki sol delik sırasına gider. Hoparlörün ön kenarına ve iki yanına yumuşak köpük konur. Köpük olmazsa kasanın içindeki hava sesin çoğunu yutar.

## P4 yazılım bağlantıları

| Sinyal | GPIO | İlk açılış ve kullanım |
|---|---|---|
| Ekran | 2, 3 | BL PWM ve aktif düşük panel reseti. Reset sırasında ışığı kapatın. LDO3'ü 2,5 V yapın. TP204, 1,8 V ve 3,3 V hazırken paneli üretici sırasıyla başlatın |
| Ses | 5, 6, 7, 8 | I2S DIN, yükselteç açma, LRCLK, BCLK. GPIO6 yüksekken ses açık, açılışta düşük. [Ayrıntı](#hoparlör) |
| Tuş | 9 | Aktif düşük |
| Aksesuar | 10/11, 12, 13, 14 | IO1/IO2, INT_N, PWR_EN, FLT_N. GPIO13 açılışta düşüktür. Dock'ta yalnız ışık çizgisi için ve aşağıdaki profille açılır |
| Işık çizgisi | 33 | LED verisi, RMT ile (Espressif `led_strip`). 5 V için GPIO13. GPIO14 düşerse kapatın, kendiliğinden yeniden denemeyin |
| Kaynak ve kimlik | 15, 16, 17 | ST, ACC_ID_ADC, VSYS_SENSE. 1 kΩ kimlik ve 10 kΩ çekme ile yaklaşık 0,30 V. VSYS için 200/100 kΩ bölücü ve 100 nF. ADC'leri kalibre edin |
| Core USB-C | 18/19, 24/25 | CC1/CC2 ADC ve servis DM/DP. Kaynak izni kesinleşmeden yüksek yük açmayın |
| C5 SDIO | 42/41/43/44/39/40 | CLK/CMD/D0/D1/D2/D3, slot 1, GPIO matrisi, 4 bit. R302–307 0 Ω, R308–312 ve R318 51 kΩ |
| C5 denetimi | 0, 45, 46, 47, 48 | WAKE, EN açık drenaj, BOOT normalde yüksek, C5 RX, C5 TX. R313 ve R316 takılır, R314 ve R315 boş kalır |
| RMII alıcı | 28/29/30 | CRS_DV, RXD0, RXD1. PHY reseti ve strap örneklemesi boyunca giriş |
| RMII verici | 34/35/49 | TXD0, TXD1, TX_EN. Yükleme aparatı GPIO35'i normal açılışta serbest bırakır |
| PHY yönetimi | 31/52, 51, 50 | MDC/MDIO, aktif düşük reset, 50 MHz harici giriş. R506 takılı, R508 boş. PHY adresi 1, başlangıçta MDC en çok 2,5 MHz |
| Servis UART | 37/38 | TXD/RXD. İndirme için TP207 düşük, TP208 yüksek iken TP206 ile reset |

### Dock uygulama örneği

[revd_dock.h](../hardware/firmware-reference/revd_dock.h) mikrodenetleyici sürücüsü içermez. Güç ve temas durumunu doğrulayan uygulama, kaynak her değiştiğinde durumu sıfırlar ve her 1 ms'de bir ölçülmüş 5V_SYS ile örneği çağırır. Kimlik tek başına kaynak seçimini göstermez. Bilinmeyen kaynakta PWM, ses ve V_ACC kapalı kalır.

- Başlangıç için 50 ms boyunca 4,4–5,5 V, çalışma sırasında 4,2 V altı veya 5,5 V üstünde durdurma uygulanır. Bu eşikler geçici proje tercihleridir. Bölücünün yaklaşık 6,7 ms zaman sabiti mikrosaniyelik olayları gizler.
- Başlangıçta aydınlatma en çok %80, ses sırasında %20'dir. 5V_SYS en az 100 ms kesintisiz 4,65 V veya üzerinde kalırsa sınırlar %100 ve %40'a çıkar. 4,55 V altına düşünce düşük profile dönülür. Ses istenince önce PWM düşürülür, 10 ms beklenir. Sayısal ses seviyesi en çok −6 dB'dir. Ses bırakılınca aydınlatma her ms en fazla bir puan artar. Ses, akım ve LCD limitlerini ölçün. Kaynak değişimi ve hata halinde uygulama kendi yüklerini de kapatmalıdır.
- Işık çizgisi istenince ekran ışığı en çok %50 olur, 10 ms sonra V_ACC açılır. LED'lerin boştaki akım dahil toplam ortalaması en çok 100 mA'dir. Ses sırasında ekran ışığı %10, LED'ler 80 mA ile sınırlanır. Core Dock'un kaynak sınıfını okuyamaz. Bu yüzden sınırlar 1,5 A kaynağa göre [hesaplandı](../reports/rev-e/dock-paths.txt). LED'ler darbeli çalışır, tepe akımı ortalamanın üzerindedir ve ölçülmelidir.
- Bu profil yükün dengeli bölündüğünü varsayar. Tek yayla çalışmayı veya her adaptörde tam parlaklığı desteklemez. Hızlı koruma ve akım paylaşımı donanım üzerinde ayrıca doğrulanır.

### Sıcaklık ve güç yönetimi

[revd_thermal.h](../hardware/firmware-reference/revd_thermal.h) iki yonganın geçerli iç sıcaklığını saniyede bir değerlendirir. Uygulama değeri onda bir °C cinsinden verir. Eski, geçersiz veya eksik ölçümü işaretler. Durum kaynak geçişleri boyunca korunur. 65 °C'de ekran ışığının tavanı %50 olur, ses ve ışık çizgisi kapanır ve uygulamaya işlemci ile radyo yükünü azaltma isteği gider. 75 °C'de ekran ışığı da kapanır ve gerekli olmayan işler bekletilir. 60 °C altında ardışık 20 ölçümle bir kademe geri dönülür. Bunlar prototip için seçilmiş eşiklerdir. Ürün limitleri, işlemci sıcaklığı ile cam, arka yüz ve panel sıcaklığı birlikte ölçülerek belirlenir.

Örnek, gerçek sensör sürücüsünü, görev hızını veya Wi-Fi yayın sıklığını değiştirmez. Uygulama bu işlemleri üstlenmelidir. [P4](https://docs.espressif.com/projects/esp-idf/en/stable/esp32p4/api-reference/peripherals/temp_sensor.html) ve [C5](https://docs.espressif.com/projects/esp-idf/en/stable/esp32c5/api-reference/peripherals/temp_sensor.html) iç sensörleri ortam sıcaklığını doğrudan ölçmez.

## Bağlantı ve kabul belgeleri

[İlk enerji verme, kablo dizilimi ve kabul ölçümleri](rev-e-bringup.md) • [Montaj satırları](../reports/rev-e/assembly.csv) • [KiCad doğrulamaları](../reports/rev-e/checks.txt) • [Yerel üretici belgeleri](reference)

[P4 v3.x geçiş kılavuzu](reference/esp32-p4-chip-revision-v3.x_user_guide_en.pdf) ve [P4 veri sayfası](reference/esp32-p4_datasheet_en.pdf) parça seçimi ve strap kontrolleri için kullanılır. [C5 modül belgesi](reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf), [C5 SDIO rehberi](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c5/schematic-checklist.html#sdio) ve [SDMMC host belgesi](https://docs.espressif.com/projects/esp-idf/en/stable/esp32p4/api-reference/peripherals/sdmmc_host.html) sürücü ayarlarına temel oluşturur.
