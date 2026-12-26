# Maratus Rev E · Tasarım şartnamesi

26 Aralık 2026 · KiCad 10 · Core E5, Dock tabanı ve temas kartı E8 · Prototip için elektriksel ve mekanik hedefler

Bu sürümdeki referanslar [şema ve kart kaynaklarına](../hardware), [işlev haritasına](../hardware/inputs/rev-d-pin-functions.csv) ve [yerleşim ölçülerine](layout-brief.md) aittir. Sayısal varsayımlar [denetim raporunda](../reports/rev-e/README.md) ayrılmıştır. Rev B, Rev C, Rev D ve altı katmanlı sürüm belgeleri geçmiş revizyonlara aittir.

## Ürün ve bağlantılar

| İşlev | Rev E |
|---|---|
| Ana işlemci | Core U1 ESP32-P4NRW32X, v3.x için tasarım, paket içinde 32 MB PSRAM, U3 W25Q128JVSIQ 16 MB harici flash |
| Telsiz | U2 ESP32-C5-WROOM-1U-N8R8, C54951858 siparişinde [v1.2](reference/espressif_PCN20251201_C5.pdf), 3,3 V SDIO, harici 2,4/5 GHz anten. Anten boşluğunu, kablo bükümünü ve son kasa içi performansı doğrulayın |
| Ekran | Startek KD040WXFID017, 480 × 480, iki veri şeridi MIPI DSI. 20 kontaklı J2 Hirose FH34SRJ-20S-0.5SH(50) |
| Kablolu ağ | Core U7 IP101GRI RMII, P1 → temas kartı → on telli hazır kablo → Dock J2 Würth 7499010121A, 10/100 Mbit/s. RJ45 LED uçları kullanılmıyor. Ethernet isteğe bağlıdır, kullanılmıyorsa Dock'taki ağza tıpa takılır |
| USB-C | Core J1 servis ve güç, ağzı gövde yüzünden 0,6 mm içeride. Dock J1 kapağın altında, yalnız güç, 9 V PD. Her ikisinde GCT USB4105-GF-A |
| Arka yüz | Core P1, 2 × 12 dişi soket, 2,54 mm. Dock'ta karşılığı 24 pinli erkek başlık. Dock yokken geliştirici soketidir: dokuz boş GPIO, USB, 3V3 ve anahtarlı 5 V. [Uç listesi ve sınırlar](rear-socket.md). Dock'ta V_ACC yalnız ışığın anahtarını açar, ışık açıkken P1.b12 5 V taşır |
| Işık çizgisi | Dock'ta. Tabandaki ayrı dönüştürücüden beslenir. Temas kartı J2 JST S3B-PH-SM4-TB, Dock'un üst kenarındaki adreslenebilir 5 V LED şeridine 5 V, veri ve GND verir. Core tek başınayken ışık yoktur. Şerit ve kablosu dizgiye dahil değil |
| Mekanik | Core 8 katman 1,2 mm, taban 4 katman 1,6 mm, temas kartı 2 katman 1,6 mm. Core Dock'a 24 pinle ve içeriden M4 vidayla bağlanır, dört mıknatıs konumlar. Taban kartı dört M2 vidayla gövdenin direklerine asılır. Alt plaka vidasızdır. USB-C fişini, fişle arka duvar arasında duran bir [kilit parçası](../mechanical/dock/maratus-rev-e-usb-lock.stl) tutar |

### Kaynak seçimi

- **Dock** 9 V veren bir USB-C PD adaptörü ister, 9 V'ta en az 2 A (18 W ve üzeri). 9 V sunmayan 5 V adaptörde, bilgisayar portunda, BC1.2 adaptörde ve A–C kabloda kapalı kalır. RJ45 yalnız veri taşır. PoE'li tesisatta uyumlu izole aktif ayırıcı gerekir.
- **Dock tabanında** J1 → VBUS_9V → iki eş dönüştürücü [TPS62933](reference/tps62933.pdf), her biri 3 A. U9 Core için 5V_DOCK üretir: kablonun iki teli → iki ayrı pin → Core VIN. U10 yalnız ışık çizgisi için 5V_LED üretir. U8 [HUSB238](reference/husb238.pdf) adaptörden 9 V ister: R120 6,04 kΩ gerilimi, R121 10,5 kΩ en az 2 A'i seçer. İki çıkış da 53,6 kΩ ve 10 kΩ ile 5,09 V, tolerans dahil 4,92–5,26 V. Dönüştürücüler Dock'ta olduğu için kablodaki kayıp Core'a yansımaz.
- **9 V şartı donanımdadır.** 100 kΩ ve 19,6 kΩ, iki dönüştürücüyü J1'de en geç 7,94 V'ta açar (nominal 7,31 V) ve 6,18 V'un üstünde kapatır (nominal 6,93 V). 5 V'ta kalan kaynak onları hiç açmaz. **R120 açık kalırsa U8 20 V ister.** Dönüştürücüler 30 V'a dayanır, ama D1 ısınır ve giriş kondansatörleri 25 V'luktur: ilk enerjiden önce R120'yi ölçün. D1 SMAJ10CA girişi, D2 CC uçlarını korur. J1'in D± uçları boştur. Core'a giden kollarda tek tek akım sınırı yok, toplamı Core'un U6 girişi sınırlar (en az 2,00 A). Bir JST PH ucu 2 A taşır.
- **Core** üzerinde U6 TPS2121RUXR IN1 arka VIN, IN2 J1 VBUS. Çıkış 5V_SYS. XREF ve ST geri beslemesiyle yeterli VIN tercih edilir. Kaynak değişiminde reset ve ana bilgisayara ters akım prototipte incelenecek. U15 TPS3700 ve U14 TS3USB31E servis D± yolunu VBUS'a göre ayırır. Doğrudan Core için giriş akım iznini uygulama belirler.
- Servis J1 VBUS için R708 [31,6 kΩ](reference/yageo_rt_series.pdf), R709 [3,92 kΩ](reference/vishay_tnpw_e3.pdf) kullanılır. İkisi de 0402, %0,1 ve 25 ppm/K. U15 B nominalde 3,62 V yükselişte U14 OE'yi aşağı çeker ve 3,57 V düşüşte serbest bırakır. [Üç koşulun hesabı ve kaynakları](../reports/rev-e/README.md#2-servis-portunun-vbus-algılaması) USB 2.0 oturum eşiğini, Type-C 5 V ayrılma hedefini ve D701 üzerinden geri besleme ihtimalini kapsar. GPIO24/25 USB Serial/JTAG anahtarı Type-C durum yönetimini üstlenmez.
- Dock J2 kılıfı ve 8 numaralı uç CHASSIS hattında. GND'ye C105 1 nF ve paralel R103 1 MΩ %1 [RV1206](reference/yageo_rv_series.pdf) üzerinden bağlı. Direncin 500 V çalışma sınırı, sistemin darbe dayanımını belirlemez. Dokunulabilir gövde ve kablo ile ESD testi gerekir.
- Core L401 sipariş kodu [LPS4018-472MRC](reference/coilcraft_lps4018.pdf), 4,7 µH. U17.5 ve C510.1 için ön yüzde TP501, yerel dönüş için TP502 bulunur.
- U13 TPS62130RGTR ve L101 5V_SYS'den 3V3 üretir. R119 31,6 kΩ ve R120 10,1 kΩ, her ikisi ±%0,1. Nominal çıkış 3,303 V. U4 TLV62569DBVR VDD_HP üretir. P4'ün dahili LDO çıkışları FLASH, PSRAM ve MIPI yüklerine gider. Panel IOVCC 1,8 V. U8 TPS61169 arka ışığı, U9 TPS2553 V_ACC'yi sürer, arka soketteki aygıtı besler, Dock'ta ışığın anahtarını açar. R409 5,62 Ω ±%1 ile tam parlaklıkta nominal LED akımı 36,30 mA.
- U1.75 VDD_LDO girişinde C247, C226 ve C248 doğrudan üst katmandan bağlı. U1.71 VDDO_FLASH çıkışından U1.30 VDD_FLASH_IO'ya giden bağlantı iki via arasında In2.Cu ve B.Cu üzerinden paralel ilerler. U3.8 de VDD_FLASH üzerindedir. [Geometri hedefleri ve açık kalan mesafe](layout-brief.md) ayrı izleniyor.
- U17 [TPS7A2033PDBVR](reference/tps7a20.pdf), 5V_SYS girişinden PHY_3V3 üretir. EN ana 3V3'ü izler. C509 4,7 µF, C510 22 µF. IP101GRI U7.13 ve U7.31 ile C501–504, R512 ve R514–517 bu kaynağa bağlı. RMII'nin iki ucundaki tolerans farkını azaltmak için P4 VDD_IO_4 (U1.62), VDD_IO_6 (U1.96), C220, C232 ve GPIO35/36 dirençleri R214/215 de PHY_3V3 üzerinde. Bu besleme her zaman gereklidir. Ethernet kullanılmasa bile U17 takılır. U1.51 VDD_USBPHY ana 3V3 üzerinde. Ana 3V3'e C306–308 toplam 66 µF, C309–310 ise toplam 200 nF ekler. Başlangıçta PHY reseti düşük tutulur. Her iki 3,3 V kaynağı kararlı olmadan P4 RMII sürücüleri ve MDIO çekmesi arasında kaçak beslemeyi ölçün.
- P4_EN ve C5_EN için U10/U16 TLV803EA29DBZR, açık drenaj, nominal 2,93 V. Ana 3,3 V besleme çalışma aralığı her iki ESP için 3,0–3,6 V. U7.13 ve U7.31 için [IP101G R01 Tablo 10](reference/IP101G_preliminary_datasheet_lcsc.pdf) 3,135–3,465 V. Bu daha dar aralık yük ucunda ayrıca kontrol edilir. Gözetmen devresi tek başına besleme gözetim testini karşılamaz.

### Açılış ve hata durumları

[P4 tasarım rehberinin](reference/esp-hardware-design-guidelines-en-master-esp32p4.pdf) 2 ve 5 numaralı tablolarına göre CHIP_PU yükselmeden en az 50 µs önce dış 3,3 V beslemeler kararlı olmalı. Sıfırlamada en az 1 ms düşük seviye ve açılışta 3 ms strap tutma süresi sağlanır. [C5 modülü](reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf) için değerler 50 µs, 50 µs ve 3 ms. U17'nin veri sayfasındaki açılış süresi 1 µF ve 1 mA için. Gerçek yükle U10 ve U16 serbest bırakılmadan önce iki kaynağın kararlılığını ölçün. Bu gözetmenler yalnız ana 3V3'ü görür. Harici UART veya GPIO sürücüleri enerjisiz kartı beslememeli.

[IP101G ön veri sayfasının](reference/IP101G_preliminary_datasheet_lcsc.pdf) 14, 17 ve 18 numaralı tabloları [test sırasına](rev-e-bringup.md) aktarılmıştır. R513, GPIO51'i aşağı çeker. PHY'nin tüm kaynakları ve 25 MHz kararlı olana kadar reseti düşük tutun. Uygulama ilk açılışta ve yeniden başlatmada PHY adresini, saati ve linki doğrulasın. 50 MHz clock gelmeden RMII başlatılmamalı. GPIO35 hem P4 strap hem TXD1 işlevindedir. Programlayıcı bu pini Ethernet çalışırken serbest bırakmalı.

### Işık çizgisi

- **Yeri.** Dock kabuğunun üst kenarında, Core'un hemen altında. 2,7 mm genişliğinde bir LED şeridi kabuktaki kanalda durur ve yarı saydam bir halkayı aydınlatır. Halka Dock'un üst kenarıdır. 0,9 mm'lik dudağı Core'un yuvarlatılmış arka kenarına girer ve aradaki boşluğu kapatır. Core halkayı yerinde tutar.
- **J2** temas kartının arka yüzünde. 1 5 V, 2 veri, 3 GND, uç başına 2 A. JST PH fişi PHR-3.
- **5 V** tabandaki U10'dan kendi teliyle gelir. Temas kartındaki [TPS2553](reference/tps2553.pdf) U2 onu V_ACC ile (GPIO13, P1.b12, R107 ve R105 üzerinden) açar ve R104 23,2 kΩ ile 1,02–1,21 A'de sınırlar. GPIO13 açılışta düşüktür, ışık kapalı başlar. C104 470 µF, LED'lerin aynı anda yanan darbelerini karşılar. Şeritteki kısa devre Core'un beslemesine dokunmaz ve GPIO14'ü düşürmez.
- **Veri** GPIO22'den P1.b11 üzerinden gelir. [SN74LVC1T45](reference/sn74lvc1t45.pdf) U1 seviyeyi 3,3 V'tan 5 V'a yükseltir, R102 470 Ω seridir. U1'in 3,3 V'u P1.a5'ten gelir. 5 V ile beslenen WS2812B türlerinin bir kısmı yüksek seviye için en az 3,5 V ister. U1'in 5 V tarafı U2'nin arkasındadır: ışık kapalıyken çıkışı yüksek empedanstadır ve P4 LED'leri veri hattından beslemez. R103 100 kΩ açılışta hattı düşük tutar.
- **Sıcaklık.** Temas kartındaki termistör TH101 ([Murata NCP15XH103F03RC](reference/murata_ntc_r44e.pdf), 10 kΩ) iki işe yarar. [TPS3700](reference/tps3700.pdf) U3, kart 78–84 °C'a ulaşınca U2'yi yazılımsız kapatır ve yaklaşık 1 °C altında yeniden bırakır. Aynı gerilim R108 100 kΩ üzerinden P1.b9'a, Core'un GPIO20'sine (ADC1 kanal 4) gider: 25 °C'ta 1500 mV, 50 °C'ta 850 mV, 70 °C'ta 517 mV. 0,2 V altı kısa devre, 3,1 V üstü kopuk termistördür, ikisi de çok sıcak sayılmalı. Kopuk termistörde U3 kesemez, bunu yazılım yakalar. GPIO20 Dock'ta giriş kalmalıdır. [Hesap](../reports/rev-e/dock-heat.txt), ölçüm değil.
- GPIO22 Dock dışında geliştiriciye açıktır. Yazılım ışık verisini yalnız Dock kimliği doğrulanınca göndermelidir.
- LED'ler tek tek programlanır. 50 LED tam beyazda yaklaşık 1,8 A ister ve 9 W ısı üretir, dar kanal bunu atamaz. Bu yüzden ortalama toplam 1 A'dir. [Hesap](../reports/rev-e/light.txt) şeridi 1 A'de oda sıcaklığının 38–50 °C üstünde gösterir. Bunun için kanalın iç duvarına altı parça alüminyum bant yapışır, tabandaki altı yarıktan geçip kabuğun iç yüzüne iner. Bantsız 67–84 °C olur. Bu tahminle şerit 25 °C odada 75 °C'yi bulabilir: kabuk ASA, halka şeffaf PC basılır. PLA yumuşar, PETG sınırdadır.

### Hoparlör

- **LS701** [FUET FS-1340](reference/fuet_fs-1340.pdf), 13 × 13 × 4 mm, 8 Ω, anma gücü 1,0 W, en çok 1,5 W. Yüzeye lehimlenir. Konuşma ve melodi çalar. Rezonansı yaklaşık 1 kHz'tir, bunun altındaki bas zayıf kalır. Aynı pedlere oturan ikinci seçenek [Same Sky CMS-131304-SMT-TR](reference/cms-131304-smt-tr.pdf), anma gücü 0,7 W. O takılırsa sayısal seviye her durumda en çok −2 dB olmalıdır.
- **U19** [MAX98357AETE+T](reference/max98357a.pdf) sayısal sesi (I2S) alır ve hoparlörü 5V_SYS'ten sürer. Ayrı bir ses çeviricisi gerekmez. GAIN_SLOT 5V_SYS'e bağlı, kazanç 6 dB. Tam seviyede çıkış yaklaşık 2,54 Vrms, 8 Ω'da 0,8 W olur. Kazanç toleransıyla da hoparlörün 1 W anma gücü aşılmaz.
- **Yazılım.** Standart I2S, 16 bit, 16–48 kHz örnekleme. Yükselteç sol kanalı çalar. Önce saatleri başlatın, sonra GPIO6'yı yükseltin. Kapatırken önce sesi sıfıra indirip GPIO6'yı düşürün. GPIO6 boştayken U19 içindeki 100 kΩ direnç sesi kapalı tutar. 700 Hz altını yazılımda süzün, böylece hoparlör boşuna zorlanmaz.
- **Akım.** Tam seviyede 5V_SYS'ten en çok 0,5 A tepe çekilir. Dock'ta tam seviye ışık çizgisi açıkken de kullanılabilir, çünkü Dock yeterli gücü olan kaynakla açılır. Core kendi USB-C'sinden beslenirken kaynak 3 A ilan etmiyorsa sayısal seviye en çok −6 dB olmalıdır. O zaman tepe 0,15 A'in altında kalır. Arka sokete takılan bir aygıt P1.b12'den besleniyorsa da −6 dB geçerlidir, yoksa toplam yük U6'nın 2,00 A'lik en düşük sınırını [aşabilir](../reports/rev-e/transient.txt).
- **Kayıtlar** için ek bellek gerekmez. ADPCM ile saniyesi yaklaşık 8 kB, MP3 ile 4 kB'tır. 16 MB flash içinde her 1 MB alan yaklaşık iki ile dört dakika konuşma tutar.
- **Hava odası.** Hoparlörün arkasındaki hava, karttaki dört yarıktan gövdenin tabanındaki kapalı odaya geçer. Oda duvarının üstüne 0,5 mm kapalı gözenekli köpük konur. Ses önden çıkar ve alt kenardaki sol delik sırasına gider. Hoparlörün ön kenarına ve iki yanına yumuşak köpük konur. Köpük olmazsa kasanın içindeki hava sesin çoğunu yutar.

## P4 yazılım bağlantıları

| Sinyal | GPIO | İlk açılış ve kullanım |
|---|---|---|
| Ekran | 2, 3 | BL PWM ve aktif düşük panel reseti. Reset sırasında ışığı kapatın. LDO3'ü 2,5 V yapın. TP204, 1,8 V ve 3,3 V hazırken paneli üretici sırasıyla başlatın |
| Ses | 5, 6, 7, 8 | I2S DIN, yükselteç açma, LRCLK, BCLK. GPIO6 yüksekken ses açık, açılışta düşük. [Ayrıntı](#hoparlör) |
| Tuş | 9 | Aktif düşük. [Wi-Fi kurulumunda](#wi-fi-kurulumu) kısa ve uzun basma |
| Arka soket | 10/11, 12, 20/21/22, 26/27/32 | Dokuz boş GPIO, 100 Ω seri dirençli. [Önerilen kullanım](rear-socket.md) |
| Aksesuar 5 V | 13, 14 | PWR_EN, FLT_N. GPIO13 açılışta düşüktür. Dock'ta yalnız ışık çizgisi için açılır |
| Işık çizgisi | 22 | Yalnız Dock'ta. LED verisi, RMT ile (Espressif `led_strip`), arka soketin b11 ucundan. 5 V için GPIO13. GPIO14 düşerse kapatın, kendiliğinden yeniden denemeyin |
| Dock sıcaklığı | 20 | Yalnız Dock'ta. ADC1 kanal 4, arka soketin b9 ucu. Giriş kalmalı. [Gerilimler](#ışık-çizgisi) |
| Kaynak ve kimlik | 15, 16, 17 | ST, ACC_ID_ADC, VSYS_SENSE. 1 kΩ kimlik ve 10 kΩ çekme ile yaklaşık 0,30 V. VSYS için 200/100 kΩ bölücü ve 100 nF. ADC'leri kalibre edin |
| Core USB-C | 18/19, 24/25 | CC1/CC2 ADC ve servis DM/DP. Kaynak izni kesinleşmeden yüksek yük açmayın. 1,5 A kaynakta ses en çok −6 dB, 3 A kaynakta tam |
| C5 SDIO | 42/41/43/44/39/40 | CLK/CMD/D0/D1/D2/D3, slot 1, GPIO matrisi, 4 bit. R302–307 0 Ω, R308–312 ve R318 51 kΩ |
| C5 denetimi | 0, 45, 46, 47, 48 | WAKE, EN açık drenaj, BOOT normalde yüksek, C5 RX, C5 TX. R313 ve R316 takılır, R314 ve R315 boş kalır |
| RMII alıcı | 28/29/30 | CRS_DV, RXD0, RXD1. PHY reseti ve strap örneklemesi boyunca giriş |
| RMII verici | 34/35/49 | TXD0, TXD1, TX_EN. Yükleme aparatı GPIO35'i normal açılışta serbest bırakır |
| PHY yönetimi | 31/52, 51, 50 | MDC/MDIO, aktif düşük reset, 50 MHz harici giriş. R506 takılı, R508 boş. PHY adresi 1, başlangıçta MDC en çok 2,5 MHz |
| Servis UART | 37/38 | TXD/RXD. İndirme için TP207 düşük, TP208 yüksek iken TP206 ile reset |

### Wi-Fi kurulumu

Core'da dokunmatik yoktur. Kayıtlı Wi-Fi yoksa ekran iki yol gösterir ve tuşla biri seçilir. Süreler başlangıç değerleridir, cihazda denenmedi.

- **Tuş.** 0,5 s'den kısa basma öbür yola geçer. Basılı tutunca 0,3 s sonra bir çubuk dolmaya başlar ve 1,5 s'de dolunca yol seçilir. Erken bırakılırsa seçim yapılmaz. Yol açıkken kısa basma seçeneklere döner.
- **Telefon.** C5 kendi ağını açar (SoftAP, WPA2, her cihazda ayrı şifre). Ekrandaki QR (`WIFI:T:WPA;S:…;P:…;;`) telefonu bu ağa alır. Ağ ve şifre cihazın kendi sayfasında girilir, ardından eşleştirme kodu görünür.
- **Bilgisayar.** Core'un J1'i, P4'ün USB Serial/JTAG'i (GPIO24/25) ve Web Serial kullanan bir sayfa (Chrome, Edge). Sayfa hesaba girişliyse eşleştirmeyi de yapabilir. Core Dock'tayken güç Dock'tan gelir. Dock'un J1'i veri taşımaz.
- **Seçim kullanıcınındır.** Ekran seçim yapılana kadar bekler: ne süre dolunca ne de USB kablosu takılınca bir yol kendiliğinden açılır. Core Dock'tayken tuş alt plakanın altındadır, kurulum için plaka çıkarılır ya da Core Dock'a konmadan önce kurulur.
- **Ethernet.** Kablo takılı ve bağlantı varsa Wi-Fi kurulumu atlanır.

### Dock uygulama örneği

[revd_dock.h](../hardware/firmware-reference/revd_dock.h) mikrodenetleyici sürücüsü içermez. Güç ve temas durumunu doğrulayan uygulama, kaynak her değiştiğinde durumu sıfırlar ve her 1 ms'de bir ölçülmüş 5V_SYS ile örneği çağırır. Kimlik tek başına kaynak seçimini göstermez. Bilinmeyen kaynakta PWM, ses ve V_ACC kapalı kalır.

- Başlangıç için 50 ms boyunca 4,3–5,5 V, çalışma sırasında 3,9 V altı veya 5,5 V üstünde durdurma uygulanır. Bu eşikler geçici proje tercihleridir. Bölücünün yaklaşık 6,7 ms zaman sabiti mikrosaniyelik olayları gizler.
- Ekran ışığı, ses ve ışık çizgisi birbirini kısmaz. Üçü birlikte tam seviyede [hesaplandı](../reports/rev-e/dock-paths.txt): tek tele ve Core girişinin sınırına 325 mA, Core dönüştürücüsünün 3 A'ine 1,3 A, 2 A'lik adaptöre 128 mA kalır. En düşük 5V_SYS 4,36 V. Ekran ışığı açılırken her ms en fazla bir puan artar.
- LED'lerin boştaki akım dahil toplam ortalaması en çok 1 A'dir. Tek renk (0,6 A) ve gökkuşağı (0,9 A) tam parlaklıkta bunun altındadır. Beyaz için yazılım 1 A veren sabit düzeyi, yaklaşık %56'yı kullanır. Bu düzey ekrana ve sese göre değişmez, yalnız [çok sıcak odada](#sıcaklık-ve-güç-yönetimi) ışık kapanır. LED'ler darbeli çalışır, tepe akımı ortalamanın üzerindedir ve ölçülmelidir.
- Hesapta bir tel veya pin tümüyle kopuk olsa da kalan tel 2 A sınırının altında kalır. Bu bir arıza payıdır, tek telle çalışma hedeflenmez. Akım paylaşımı donanım üzerinde ayrıca doğrulanır.

### Sıcaklık ve güç yönetimi

Cihaz 50 °C'lik odada Dock'ta ve Dock'suz çalışmalıdır. Çok sıcak odada ışık çizgisi kapanır ve ekran kısılır, oda normale dönünce ikisi de kendiliğinden geri gelir. [revd_thermal.h](../hardware/firmware-reference/revd_thermal.h) iki yonganın iç sıcaklığını ve Dock'taki TH101'i saniyede bir değerlendirir:

| Durum | Ne zaman | Ne olur | Geri dönüş |
|---|---|---|---|
| Normal | | Hiçbir şey kısılmaz | |
| Azaltma | Yonga 85 °C, ölçüm eksik veya açılış | Yalnız arka plandaki işlemci ve radyo işleri ertelenir | 80 °C altında 20 s |
| Sıcak | Yonga 90 °C veya Dock'un içi 70 °C | Işık kapanır, ekran en çok %40, yazılım güncellemesi başlamaz | Dock'ta yonga 70 °C ve Dock'un içi 44 °C altında 5 dakika, Core tek başına 80 °C altında 5 dakika |
| Durdurma | Yonga 95 °C | Ekran, ses ve ışık kapanır | 80 °C altında 10 dakika |

Geri dönüş eşikleri düşüktür, çünkü ışık ve ekran geri gelince Dock'un içi yeniden ısınır. Daha yakın eşiklerde ışık modelde saatte birkaç kez açılıp kapandı. Core ile Dock'u birlikte hesaplayan ısı modeline göre ışık yaklaşık 40–45 °C odada kapanır ve 32–37 °C'ta geri gelir. 50 °C odada, normal kullanımda işlemci Core tek başınayken 81–84 °C, Dock'ta ışık kapalı ve ekran %40 iken 79–87 °C kalır. İşlemci ve Wi-Fi saatlerce tam yükte çalışırsa sıcak odada durdurma devreye girer. Bunlar tahmindir, eşikler ilk cihazda ölçülüp ayarlanır.

- **Yazılım donarsa.** Sıcaklığı okuyan görev bir watchdog altında çalışmalı. P4 yeniden başlayınca GPIO13 düşer ve ışık kapanır. Donma sürerse U3 ışığı 78–84 °C'ta tek başına keser. Dönüştürücüler, güç anahtarları ve ses yükselteci kendi içlerinde 135–165 °C'ta durur. P4 ve C5'in veri sayfasında kendiliğinden kapanma yoktur.
- **Isı yastığı.** Durgun hava ısıyı kötü iletir. Yumuşak bir yastık, kartın arkası ile gövdenin tabanı arasındaki 4,0 mm boşluğu doldurur ve ısıyı odaya bakan büyük yüzeye taşır. Yeri kartın koordinatlarında x 20–54, y 9–44 mm, yani 34 × 35 mm. Hesapta işlemciyi Core tek başınayken 3–6 °C, Dock'ta 1,5–3 °C soğutur. Yastık kartı itmemeli: kart 10 N'da 0,12–0,17 mm eğilir. İşlemci ile ekran arasına yastık konmaz, yalnız 2–3 °C kazandırır ve ekranda 90 °C'a varan sıcak bir nokta yapar, ekranın sınırı 85 °C'tır.

Örnek, gerçek sensör sürücüsünü, görev hızını veya Wi-Fi yayın sıklığını değiştirmez. Uygulama bu işlemleri üstlenmelidir. [P4](https://docs.espressif.com/projects/esp-idf/en/stable/esp32p4/api-reference/peripherals/temp_sensor.html) ve [C5](https://docs.espressif.com/projects/esp-idf/en/stable/esp32c5/api-reference/peripherals/temp_sensor.html) iç sensörleri ortam sıcaklığını doğrudan ölçmez.

## Bağlantı ve kabul belgeleri

[İlk enerji verme, kablo dizilimi ve kabul ölçümleri](rev-e-bringup.md) • [Montaj satırları](../reports/rev-e/assembly.csv) • [KiCad doğrulamaları](../reports/rev-e/checks.txt) • [Yerel üretici belgeleri](reference)

[P4 v3.x geçiş kılavuzu](reference/esp32-p4-chip-revision-v3.x_user_guide_en.pdf) ve [P4 veri sayfası](reference/esp32-p4_datasheet_en.pdf) parça seçimi ve strap kontrolleri için kullanılır. [C5 modül belgesi](reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf), [C5 SDIO rehberi](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c5/schematic-checklist.html#sdio) ve [SDMMC host belgesi](https://docs.espressif.com/projects/esp-idf/en/stable/esp32p4/api-reference/peripherals/sdmmc_host.html) sürücü ayarlarına temel oluşturur.
