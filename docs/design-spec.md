# Maratus Rev C · Tasarım şartnamesi

21 Aralık 2026 · KiCad 10 · Prototip için elektriksel ve mekanik hedefler

Bu sürümdeki referanslar [şema ve kart kaynaklarına](../hardware), [işlev haritasına](../hardware/inputs/rev-c-pin-functions.csv) ve [yerleşim ölçülerine](layout-brief.md) aittir. Sayısal varsayımlar [denetim raporunda](../reports/rev-c/README.md) ayrılmıştır. Rev B ve altı katmanlı sürüm belgeleri geçmiş revizyonlara aittir.

## Ürün ve bağlantılar

| İşlev | Rev C |
|---|---|
| Ana işlemci | Core U1 ESP32-P4NRW32X, v3.x için tasarım, dahili PSRAM, U3 W25Q128JVSIQ 16 MB harici flash |
| Telsiz | U2 ESP32-C5-WROOM-1U-N8R8, 3,3 V SDIO, harici 2,4/5 GHz anten. Anten boşluğunu, kablo bükümünü ve son kasa içi performansı doğrulayın |
| Ekran | Startek KD040WXFID017, 480 × 480, iki veri şeridi MIPI DSI. 20 kontaklı J2 Hirose FH34SRJ-20S-0.5SH(50) |
| Kablolu ağ | Core U7 IP101GRI RMII, P1 → temas kartı → sekiz telli takım → Dock J2 Würth 7499010121A, 10/100 Mbit/s. RJ45 LED uçları kullanılmıyor |
| USB-C | Core J1 servis ve güç. Dock J1 yalnız güç ve kaynak algılama. Her ikisinde GCT USB4105-GF-A |
| Arka yüz | Core P1 yirmi düz hedef, Dock'ta on dört yay. Alternatif aksesuar için USB ve V_ACC, Dock ile birlikte kullanılmaz |
| Mekanik | Core 8 katman 1,2 mm, taban 4 katman 1,6 mm, temas kartı 2 katman 1,2 mm. [Rev C çekmecesinde](../mechanical/dock/maratus-rev-c-drawer.stl) C101 için cep gerekir |

### Kaynak seçimi

- **Dock** için regüle 5 V kullanın. J1'de yük altında 4,75–5,25 V hedeflenir. Type-C kaynağın 1,5 A veya 3 A ilanı, ya da en az 1,5 A sağlayan doğrulanmış BC1.2 DCP/CDP gerekir. Varsayılan USB akımıyla sıradan PC portunda açılmaya güvenmeyin. PD yüksek gerilim sözleşmesi yok. RJ45 yalnız veri taşır. PoE'li tesisatta uyumlu izole aktif ayırıcı gerekir.
- **Dock tabanı** üzerinde U5 TLV75533PDBVR, U1 TUSB320LAIRWBR'yi 3,3 V ile besler. Taban U4 BQ24392RSER VBUS'tan çalışır. Taban U6 TPS259531DSGR elektronik sigorta J1 VIN girişinden VSAFE üretir. U2, U3 ve U5 yalnız VSAFE üzerinden beslenir. R113/R114 eşit 10 kΩ, R115 1 kΩ. Taban U6 akım ayarı yaklaşık 2,04 A, ana akım sınırını U2 ve U3 belirler. D± yalnız algılamada kullanılır. U1 OUT1 veya U4'ün iki koşulunu birleştiren Q2, ALLOW_N'yi düşürür. Q1, U2/U3 TPS2553DBVR anahtarlarını açar. R107/R108 39,2 kΩ ±%1. PATH_A ve PATH_B ayrı ayrı J3'e gider ve yalnız Core VIN'de birleşir. 3 A ilanı akım limitini yükseltmez.
- **Core** üzerinde U6 TPS2121RUXR IN1 arka VIN, IN2 J1 VBUS. Çıkış 5V_SYS. XREF ve ST geri beslemesiyle yeterli VIN tercih edilir. Kaynak değişiminde reset ve ana bilgisayara ters akım prototipte incelenecek. U15 TPS3700 ve U14 TS3USB31E servis D± yolunu VBUS'a göre ayırır. Doğrudan Core için giriş akım iznini uygulama belirler.
- U13 TPS62130RGTR ve L101 5V_SYS'den 3V3 üretir. R119 31,6 kΩ ve R120 10,1 kΩ, her ikisi ±%0,1. Nominal çıkış 3,303 V. U4 TLV62569DBVR VDD_HP üretir. P4'ün dahili LDO çıkışları FLASH, PSRAM ve MIPI yüklerine gider. Panel IOVCC 1,8 V. U8 TPS61169 arka ışığı, U9 TPS2553 aksesuar beslemesini sürer. R409 5,62 Ω ±%1 ile tam parlaklıkta nominal LED akımı 36,30 mA.
- P4_EN ve C5_EN için U10/U16 TLV803EA29DBZR, açık drenaj, nominal 2,93 V. Ana 3,3 V besleme çalışma aralığı her iki ESP için 3,0–3,6 V. U7.13 ve U7.31 için [IP101G R01 Tablo 10](reference/IP101G_preliminary_datasheet_lcsc.pdf) 3,135–3,465 V. Bu daha dar aralık yük ucunda ayrıca kontrol edilir. Gözetmen devresi tek başına besleme gözetim testini karşılamaz.

## P4 yazılım bağlantıları

| Sinyal | GPIO | İlk açılış ve kullanım |
|---|---|---|
| Ekran | 2, 3 | BL PWM ve aktif düşük panel reseti. Reset sırasında ışığı kapatın. LDO3'ü 2,5 V yapın. TP204, 1,8 V ve 3,3 V hazırken paneli üretici sırasıyla başlatın |
| Buzzer ve tuş | 6, 9 | Buzzer için kısa 4 kHz, %50 görev. Tuş aktif düşük |
| Aksesuar | 10/11, 12, 13, 14 | IO1/IO2, INT_N, PWR_EN, FLT_N. Dock'ta GPIO13 düşük kalır |
| Kaynak ve kimlik | 15, 16, 17 | ST, ACC_ID_ADC, VSYS_SENSE. 1 kΩ kimlik ve 10 kΩ çekme ile yaklaşık 0,30 V. VSYS için 200/100 kΩ bölücü ve 100 nF. ADC'leri kalibre edin |
| Core USB-C | 18/19, 24/25 | CC1/CC2 ADC ve servis DM/DP. Kaynak izni kesinleşmeden yüksek yük açmayın |
| C5 SDIO | 42/41/43/44/39/40 | CLK/CMD/D0/D1/D2/D3, slot 1, GPIO matrisi, 4 bit. R302–307 0 Ω, R308–312 ve R318 51 kΩ |
| C5 denetimi | 0, 45, 46, 47, 48 | WAKE, EN açık drenaj, BOOT normalde yüksek, C5 RX, C5 TX. R313 ve R316 takılır, R314 ve R315 boş kalır |
| RMII alıcı | 28/29/30 | CRS_DV, RXD0, RXD1. PHY reseti ve strap örneklemesi boyunca giriş |
| RMII verici | 34/35/49 | TXD0, TXD1, TX_EN. Yükleme aparatı GPIO35'i normal açılışta serbest bırakır |
| PHY yönetimi | 31/52, 51, 50 | MDC/MDIO, aktif düşük reset, 50 MHz harici giriş. R506 takılı, R508 boş. PHY adresi 1, başlangıçta MDC en çok 2,5 MHz |
| Servis UART | 37/38 | TXD/RXD. İndirme için TP207 düşük, TP208 yüksek iken TP206 ile reset |

### Dock uygulama örneği

[revc_dock.h](../hardware/firmware-reference/revc_dock.h) mikrodenetleyici sürücüsü içermez. Güç ve temas durumunu doğrulayan uygulama, kaynak her değiştiğinde durumu sıfırlar ve her 1 ms'de bir ölçülmüş 5V_SYS ile örneği çağırır. Kimlik tek başına kaynak seçimini göstermez. Bilinmeyen kaynakta PWM, ses ve V_ACC kapalı kalır.

- Başlangıç için 50 ms boyunca 4,4–5,5 V, çalışma sırasında 4,2 V altı veya 5,5 V üstünde durdurma uygulanır. Bu eşikler geçici proje tercihleridir. Bölücünün yaklaşık 6,7 ms zaman sabiti mikrosaniyelik olayları gizler.
- Başlangıçta aydınlatma en çok %55, ses sırasında %5'tir. 5V_SYS en az 100 ms kesintisiz 4,65 V veya üzerinde kalırsa sınırlar %75 ve %25'e çıkar. 4,55 V altına düşünce düşük profile dönülür. Ses istenince önce PWM düşürülür, 10 ms beklenir. Ses bırakılınca aydınlatma her ms en fazla bir puan artar. Ses, akım ve LCD limitlerini ölçün. Kaynak değişimi ve hata halinde uygulama kendi yüklerini de kapatmalıdır.
- Bu profil yükün dengeli bölündüğünü varsayar. Tek yayla çalışmayı veya her adaptörde tam parlaklığı desteklemez. Hızlı koruma ve akım paylaşımı donanım üzerinde ayrıca doğrulanır.

## Bağlantı ve kabul belgeleri

[İlk enerji verme, kablo dizilimi ve kabul ölçümleri](../reports/rev-c/README.md) • [Montaj satırları](../reports/rev-c/assembly.csv) • [KiCad doğrulamaları](../reports/rev-c/checks.txt) • [Yerel üretici belgeleri](reference)

[P4 v3.x geçiş kılavuzu](reference/esp32-p4-chip-revision-v3.x_user_guide_en.pdf) ve [P4 veri sayfası](reference/esp32-p4_datasheet_en.pdf) parça seçimi ve strap kontrolleri için kullanılır. [C5 modül belgesi](reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf), [C5 SDIO rehberi](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c5/schematic-checklist.html#sdio) ve [SDMMC host belgesi](https://docs.espressif.com/projects/esp-idf/en/stable/esp32p4/api-reference/peripherals/sdmmc_host.html) sürücü ayarlarına temel oluşturur.
