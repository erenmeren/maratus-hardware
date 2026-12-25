# Maratus Rev E · Prototip kabul planı

Core ve Dock kartları E5 sürümüdür.

Bu planın hiçbir kutusu fiziksel olarak tamamlanmadı. Her deneyde kart seri numarası ve çip işaretleri, [PCB özeti](../reports/rev-e/boards.sha256), yazılım sürümü, kullanılan yük, kaynak, kablo, ortam sıcaklığı, cihaz modeli, prob, bant genişliği ve ham iz kaydedilmeli. Limit dışında enerji vermeyi durdurun. Önce şema, lehim ve besleme sorunu çözülmeli.

## 1. Üretimden önce ve enerjisiz montaj

- [ ] [Dizgiyi](../reports/rev-e/assembly.csv), [ped raporunu](../reports/rev-e/factory.txt), [istisnaları](layout-brief.md), [imalat talimatını](../reports/rev-e/FABRICATION.md), gerçek üretici yığınını ve son Gerber'i birlikte imalatçıya kontrol ettirin. Katman sırası, dielektrik kalınlık, bitmiş bakır, empedans kuponu, düzlemsel dolgulu ve bakır kaplı via, 0,20 mm ped, maske köprüsü, 0201 yerleşimi ve şablon için yazılı CAM sonucu alın.
- [ ] U1 P4NRW32X ve U2 C5-WROOM-1U-N8R8 işaretlerini, P4 v3.x uygunluğunu, panel varyantını ve gerçek J2 mandal yönünü doğrulayın. R314/R315/R508 boş. Core şablonunda E5 Gerber arşivindeki `maratus-core-F_Paste.gtp` üzerinde bu üç konumda açıklık bulunmadığını doğrulayın. Core arka yüzünde SW701, D703 ve P1 soketi elle monte edilir. Dock tabanında ön 24 ve arka 14 otomatik yerleşimi, özellikle arka yüzde U7, Q3 ve R103'ü kontrol edin. J2 ve J3 elle takılır. R103 RV1206FR-071ML, Core R709 TNPW04023K92BEED (3,92 kΩ, %0,1, 25 ppm/K, 0402) ve L401 LPS4018-472MRC işaretini veya makara etiketini doğrulayın.
- [ ] Üç PCB de E5 olmalı. Kartların üzerindeki yazıyı okuyun. Kartları ve gövdeyi enerjisiz deneyin. 24 pin gövdenin deliklerinden sürtmeden geçmeli. Core ters çevrilince oturmamalı. Zorlamayın. Core'u takma ve çıkarma kuvvetini ölçün, soketin veri sayfası bunu vermiyor. Takarken kart USB-C gövdesine dayanır, J1'in lehimlerini 50 takmadan sonra inceleyin. M4 pirinç yuvanın gövdeyi çatlatmadığını, vidanın 24 pini tam oturttuğunu ve mıknatısların yönünü kontrol edin.
- [ ] Kapak kapalıyken USB-C kablosunu dışarıdan çekin. Kablo bağı yükü taşımalı, fiş oynamamalı. Fişin gövde boyu 25,5 mm'yi, kablo çapı 4,5 mm'yi aşarsa sığmaz. LAN tıpasının ağızda durduğunu ve tırnakla çıktığını deneyin. Tuş deliğinden tuşa parmakla basın.
- [ ] Kablo ve temas kartını Core'dan ayırarak her iki besleme ucunu tek tek izleyin. 5 V yalnız başlığın b1 ve b2 pinlerine gelmeli. a5, b11 ve b12 yalnız ışık çizgisine gider ve Core'suz gerilim taşımamalı. b3–b10, a9 ve a10 Dock'ta boştur. İki kolu beslemeden önce ortak GND ve yalıtımı sınayın.
- [ ] X-ray/AOI ile P4 parçalı EP, U6, U7, U13, ESD dizileri ve Dock U1/U6 altında ıslanma, lehim köprüsü ve via içine lehim kaçmasını kontrol edin. J1 kılıfı ve sabitleme delikleri, iki USB-C konnektörü, J2, soket, başlık, kablo ve kapaklar için numuneyle ölçü alın.
- [ ] 5V_SYS, 3V3, PHY_3V3, VDD_HP, VDD_FLASH, VDD_PSRAM, VDD_MIPI, VSAFE, CC_3V3 ve LED_A ile GND arasında kalıcı kısa devre olmadığını denetleyin. Devre içindeki koruma diyotları ve kondansatörlerin etkisini hesaba katın. U17.3 → 3V3. **Dock U5.3 boş kalmalı**. [TI TPS709 §7.4](reference/tps709.pdf) EN ucunun VIN'e bağlanmamasını ister.
- [ ] Paneli enerjisizken [20 satırın tamamıyla](../reports/rev-e/fpc.txt) eşleyin. Önden bakışta panel 20 → J2.1, panel 1 → J2.20. İki katlama ve burulmasız montaj varsayımı gerçek temas yüzüyle aynı olmalı. Panel 4/2 → LED_A/K. Kabloyu enerji altında çıkarmayın. C404 ve LED_A üzerindeki gerilimi kontrol edip boşalmasını bekleyin.
- [ ] Dock J3 ve temas kartı J1'de işaretli 1 numaralı uçtan itibaren aşağıdaki sırayı süreklilik ölçümüyle bulun. PATH_A ve PATH_B Core takılmadan önce birbirine bağlanmamalı. Kablo düz olmalı, 1 numara 1 numaraya gider. Hazır kablolarda ters dizilim de satılır, iki ucu ölçün. ACC_ID ile GND arasında 1 kΩ.

| Uç | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| J3 → J1 | PATH_A | PATH_B | GND | TX+ | TX− | GND | RX+ | RX− |

## 2. Ayrı ayrı açılış

- [ ] Akım sınırlı 5 V kaynak, uygun USB-C kaynak denetleyicisi ve akım ölçümü kullanın. Önce panel, Dock ve aksesuar ayrık, ışık kapalı ve resetler düşük olsun. Kısa devre taramasından sonra yükleri kademeli artırın. Akım sınırlaması yüzünden oluşan çökmeyi adaptör ve kart hatasından ayırın. 5 V dışındaki PD gerilimlerini veya pasif PoE'yi uygulamayın.
- [ ] Core'da TP101 5V_SYS, TP102 ana 3V3, TP103 V_ACC, TP104 GND. Ölçümde kısa toprak yayı veya diferansiyel prob ile aynı elemanın dönüşünü kullanın. TP102'yi U2.2 ve U1 yakınındaki 3V3 ile eşzamanlı karşılaştırın. U17 girişini C509'da, çıkışını TP501 ve TP502 çiftiyle ölçün. C510, C220/C232 ve U7.13/31 ile karşılaştırın.
- [ ] TP201 ve C249 VDD_HP, TP202 VDD_FLASH, TP203 VDD_PSRAM, TP204 VDD_MIPI. FLASH'ı [W25Q128JV](reference/W25Q128JV_RevF_03272018.pdf) besleme uçlarında da ölçün. P4'ün dinamik HP ayarı ve yazılımla açılan MIPI LDO'su için çalışma evresini kaydedin. [P4 tablo 5-2 ve açılış zamanlaması](reference/esp32-p4_datasheet_en.pdf) geçerli.
- [ ] Flash okumayı PSRAM ve DSI yüküyle birlikte çalıştırın. Aynı tetiklemede U1.71 yakınında C222.1, U1.30 yakınında C209.1 ve harici flash U3.8 üzerinde, her biri yerel GND'ye göre minimum, maksimum, çınlama ve toparlanma süresini kaydedin. [DC modeli](../reports/rev-e/flash.txt) geçici çökme ve çınlamayı kapsamıyor.
- [ ] Aynı yükte SDIO ve C5 yayınını etkinleştirin. C247.1 ile C248.1'de 3V3 ve U1.85 yakınında C230.1 gerilimini kısa toprak bağlantılı problarla kontrol edin. VDD_HP'yi C249.1'de kaydedin. RMII_TXD1 kurulum, tutma ve seviye kontrollerini R214'ün yeni konumuyla tekrar edin.
- [ ] TP206 P4_EN, TP207 GPIO35, TP208 GPIO36, TP209/210 UART0. Normal açılışta GPIO35'i bırakın. Yüklemede GPIO35 düşük, GPIO36 yüksek olmalı. Strap tutma süresinden sonra Ethernet'i etkinleştirmeden önce aparatı ayırın. USB iki yönde numaralandırma, ROM logu, yonga revizyonu, flash ve sıcak PSRAM stres sınaması yapın.
- [ ] TP301 C5_EN, TP302 C5_BOOT, TP303/304 UART, TP305/306 GPIO27/26 ve TP307 WAKE. P4 GPIO45 sadece açık drenaj. C5 GPIO25 yüksek, MTDI düşük ile SDIO örnekleme kenarını doğrulayın. Uygun harici anten bağlanmadan RF yayınını başlatmayın. [C5 modülünün](reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf) ve [değişiklik bildiriminin](reference/espressif_PCN20251201_C5.pdf) gelen ürünle uyumunu kontrol edin.
- [ ] Tabanı önce yapay yükle çalıştırın. U6 önünde VIN, sonrasında VSAFE, U5 çıkışında CC_3V3, OUT1/OUT2 ve CC_3A ölçün. [TPS709](reference/tps709.pdf) ile gerçek yükte ilk açılış, hızlı yeniden takma ve [TUSB320LAI Tablo 3](reference/tusb320lai.pdf) durum geçişlerini kaydedin.
- [ ] Kaynaksız, varsayılan Type-C akımı, SDP, BC1.2 DCP/CDP, 1,5 A ve 3 A Type-C, iki fiş yönü, yavaş takma ve 3 A'den 1,5 A'e geri çekilmeyi deneyin. Kollar yalnız 3 A ilanında, OUT1 ve OUT2 ikisi de düşükken açılmalı. 3 A'den geri çekilince kapanmalı. İki kolu ayrı ve toplam ölçün. Yük altında VBUS'u, kaynağın akım iznini, [TPS2553](reference/tps2553.pdf) sınırlamasını ve [TPS259531](reference/tps2595.pdf) tekrar denemelerini kaydedin.

### Servis portu ve RJ45

- [ ] Core'u Dock'tan besleyin. Akım sınırlı USB test düzeneğinde J1 VBUS'u 0→5→0 V tarayın. Bilgisayara harici VBUS uygulamayın. J1 VBUS, U14.1 OE, D+, TP501/502 ve 5V_SYS'i izleyin. [Statik modele](../reports/rev-e/revision.txt) göre başlangıçta yükselişte 3,581–3,668 V'ta OE düşük, düşüşte 3,500–3,631 V'ta yüksek olmalı. Sıcak ve soğuk ölçümleri ilgili tolerans satırıyla karşılaştırın. Ölçüm belirsizliğini dahil edin. Bağlanma 0,8–4,0 V içinde, ayrılma 3,67 V'u aşmadan ve en yüksek PHY_3V3 üzerinde gerçekleşmeli. Ayrılma üst sınırında hesaplanan pay yalnız 22 mV.
- [ ] Dock açıkken J1'i aniden çıkarın. Ters akımı, VBUS boşalmasını ve OE'nin yükseldiğini kaydedin. D+ çekmesiyle anahtar kilitlenmemeli, tekrar bağlanma veya ana bilgisayara geri besleme olmamalı. USB bağlantı zamanını ilgili durumda en çok 1 s, 5 V Type-C alıcısının eşik altı ayrılma geçişini en çok 40 ms hedefiyle ayrı doğrulayın. OE kenarı tek başına bu testleri karşılamaz.
- [ ] Ardından iki kablo yönünde Dock ile ve yalnız J1 ile numaralandırma, indirme, askıdan dönüş, yeniden takma ve kaynak geçişlerini deneyin. İzin verilen akımı aşmayın. Tam yükü yalnız yeterli akım sağlayan veri portunda sınayın. 4,75 V kaynak ve 0,25 Ω kablo örneğinde J1'de yaklaşık 4,42 V beklenir. Servis kesilirse VBUS, U6 seçimi, 5V_SYS ve 3V3'ü aynı anda inceleyin.
- [ ] CHASSIS ile GND arasındaki R103 ve C105 yolunu enerjisiz teyit edin. Gerçek kabloyla uzun süre Ethernet yükü uygulayın. Yetkin laboratuvarda RJ45 kılıfına ESD testinde Ethernet hata sayaçları, reset, USB bağlantısı ve kalıcı hasarı kaydedin.

### Işık çizgisi

- [ ] Enerjisizken temas kartında J2.1 ile GND, J2.3 ile P1.b12, U1.3 ile P1.b11 ve U1.1 ile P1.a5 sürekliliğini, J2 uçları arasında kısa devre olmadığını kontrol edin. Kablonun üç telini şeridin GND, DIN ve 5 V uçlarına kadar tek tek izleyin. Hazır kabloların renkleri standart değil. Ters besleme LED'leri bozar.
- [ ] Şerit takılı değilken GPIO13'ü açın. J2.3'te 5 V'u, J2.2'de 0–5 V veriyi, V_ACC kapalıyken J2.2 ve J2.3'te artık gerilimi ölçün. J2.3'ü 0,10 ve 0,50 A yükleyin. Akım sınırlı kaynakla J2.3'ü GND'ye kısa devre edin. GPIO14 düşmeli, 5V_SYS ve 3V3 üzerindeki çökmeyi kaydedin.
- [ ] Şeridi takın. Açılış akımını, LED'ler sönükken akımı, tek renk ve gökkuşağında ortalama ve tepe akımı ölçün. Yazılımdaki 100 mA sınırını bu ölçümle ayarlayın. Ses ve Wi-Fi yayını sırasında 5V_SYS'in en düşük değerini kaydedin. LED verisinde hata ve titreme olmamalı.
- [ ] Halkanın kanala oturduğunu, dudağının Core'u kaldırmadığını ve 24 pinin sonuna kadar girdiğini kontrol edin. LED'lerin tek tek seçilip seçilmediğine, halkanın sönükken nasıl göründüğüne bakın. Core halkaya dayanmamalı, arka yüzü kabuğa oturmalı.
- [ ] Şerit yokken, takılı ve sönükken, takılı ve yanarken iki bantta Wi-Fi menzilini ve paket kaybını karşılaştırın. Işık sürekli açıkken Dock'un ve Core'un sıcaklığını ölçün. Halkaya ESD testini yetkin laboratuvarda yapın. J2'de ayrı bir ESD koruması yok.

### Hoparlör

- [ ] LS701'in dört lehimini ve düz oturduğunu kontrol edin. Enerjisizken 1 ve 2 numaralı uçlar arasında yaklaşık 8 Ω ölçün. Karttan yüksekliği 4,2 mm'yi aşmamalı, ekran kuyruğuna değmemeli.
- [ ] GPIO6 düşükken U19'un beslemesini ve çıkışlarını ölçün. Sonra −20 dB'de 1 kHz ile başlayın. −6 dB ve 0 dB'de 5V_SYS akımının ortalamasını ve tepesini, 5V_SYS ve 3V3 çökmesini kaydedin. −6 dB'de tepe 0,15 A'i, tam seviyede 0,5 A'i aşmamalı.
- [ ] 200 Hz ile 10 kHz arasında yavaş tarama yapın. Cızırtı, tıkırtı ve gövde titreşimi olmamalı. Konuşma kaydını hava odasının köpüğü ve hoparlörün çevresindeki köpük varken ve yokken, hoparlörün alt kenarı ince silikonla kapatılmışken, mıknatıslar takılıyken ve takılı değilken, masada ve Dock'ta dinleyin. Ses düzeyini 10 cm ve 1 m'de ölçün. Açma ve kapamada patlama sesi olmamalı.
- [ ] Ses çalarken Wi-Fi menzilini, Ethernet hatalarını ve ekran titremesini kontrol edin. Tam seviyede 10 dakika sonra U19 ve hoparlör sıcaklığını ölçün.

## 3. Ölçüm dosyaları

[Gerilim aracı](../tools/revd_scope.py) UTF-8 CSV, noktalı ondalık, virgül ayraç, saniye ve volt kullanır. Kararlı çalışma penceresini seçin. İlk sütun `time_s` ve ardından tabloda belirtilen kanallardan en az biri gerekir. Yükselen zaman damgaları, tepe ve en düşük değer, sınır dışı diziler ve gözlenen süre raporlanır. Başlangıç rampalarını ve güç kesme evresini ayrıca inceleyin. Tek bir örnek ihlali görünüyorsa süresi bilinemez. Örnekler arasındaki olaylar, prob belirsizliği ve gözetmenin cevabı ayrıca incelenmeli.

| CSV kanalı | Kabul aralığı | Yorum |
|---|---|---|
| p4_v, c5_v | 3,0–3,6 V | Yonga ana beslemeleri. 2,9886 V ayrıca en yüksek düşen reset köşesi |
| phy13_v, phy31_v | 3,135–3,465 V | [IP101G Tablo 10](reference/IP101G_preliminary_datasheet_lcsc.pdf) |
| io4_v, io6_v | 3,135–3,465 V | U1.62/96 için ortak ray proje hedefi. P4 IO tek başına 1,65–3,6 V |
| hp_v, psram_v | 0,99–1,30 V ve 1,65–1,95 V | P4 tablo 5-2 |
| mipi_v, usbphy_v | 2,25–2,75 V ve 2,97–3,63 V | P4 tablo 5-2 |
| dock_vin_v | 4,75–5,25 V | USB 5 V ±%5 |
| vsafe_v | 4,3–6,5 V | Alt sınır U5 hat regülasyonu için tarama, üst sınır U2/U3 çalışma değeri. 7 V mutlak üst sınırdır. Normalde 5 V beklenir |
| cc3_v | 3,135–3,465 V | 3,3 V ±%5 proje taraması |

[Zamanlama aracı](../tools/revd_timing.py) için her numune ve test koşulu ayrı bir CSV olur. Başlık `metric,value_ns,uncertainty_ns`. Ölçülen aralık ve toplam zaman belirsizliği nanosaniye cinsinden yazılır. Aynı ölçüm birden çok satırda yer alabilir. Eksik ölçüm, tek ihlal veya belirsizlik payıyla yetersiz sonuç başarısız çıkış kodu üretir. Ham dalgadan aralığı belirlemek ve işaret seviyesini doğrulamak ölçümü yapan kişiye aittir.

| Ölçüm | Ölçülen aralık ve kriter |
|---|---|
| p4_stable, c5_stable | İlgili tüm beslemeler kararlı hale geldikten EN yükselene kadar her biri ≥50 µs. P4 için VDD_IO_4 ve VDD_IO_6 dahil veri sayfasındaki tüm başlangıç kaynakları |
| p4_reset, c5_reset | EN sıfırlama eşiği altında sırasıyla ≥1 ms ve ≥50 µs |
| p4_strap_hold, c5_strap_hold | EN yükselişinden sonra strap seviyelerinin korunması ≥3 ms |
| phy_power_spread | PHY beslemeleri arasındaki en büyük geliş farkı ≤30 ms |
| phy_power_lead, phy_x1_lead | Tüm beslemelerin ve X1'in geçerli olduğu andan U7.32 yükselene kadar sırasıyla ≥11 ve ≥10 ms |
| phy_reset | U7.32 düşük ≥10 ms |
| phy_strap_setup, phy_strap_hold | Reset kalkışına göre strap kararlılığı önce ≥10 µs ve sonra ≥2,63 ms |
| phy_clock_wait | Reset kalkışından saat gerektiren ilk işleme ≥10 ms. Harici 50 MHz'nin kararlı olduğunu ayrıca doğrulayın |
| rmii_tx_setup, rmii_tx_hold | U7.10 yükselen kenarına göre U7.5/8/9 kurulum ≥4 ns ve tutma ≥2 ns |
| rmii_rx_delay | U7.10 yükselişinden RXDV/RXD'ye ≤12 ns. P4 alıcı marjı ayrıca incelenir |

Kaynaklar [Espressif P4 rehberi Tablo 2 ve 5](reference/esp-hardware-design-guidelines-en-master-esp32p4.pdf), [C5 modülü](reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf) ve [IC Plus R01 Tablo 14, 17 ve 18](reference/IP101G_preliminary_datasheet_lcsc.pdf). Son belge ön sürümdür.

```sh
python3 tools/revd_scope.py gerilim.csv
python3 tools/revd_timing.py zamanlama.csv
```

## 4. Birleşik çalışma ve çevre

- [ ] USB-C ve Dock ayrı, birlikte, iki takma sırası, kısa kesinti, yükte çıkarma ve kontak sekmesi. Kaynak seçimi, geri akım, ST, 5V_SYS, 3V3, PHY_3V3, U10/U16 çıkışları ve yeniden başlama nedenini kaydedin. Akım sınırlı düzenekte tek pin kaybı, farklı temas direnci ve korumanın toparlanmasını doğrulayın. Giriş düşüşlerinde flaş yazımı ve dosya bütünlüğünü sınayın.
- [ ] Kalibre edilmiş gerilimle [Dock profilini](../hardware/firmware-reference/revd_dock.h) uygulayın. Kimlik ve güç kaynağı birlikte doğrulanmalı. V_ACC Dock'ta yalnız ışık çizgisi için ve profilin izniyle açılmalı. Tam ekran ışığı, tam ses ve ışık çizgisi birlikteyken 5V_SYS'i ve iki kolun akımını kaydedin. Hiçbiri kısılmamalı. Uygulama C5'i devreye alıp durdururken ve tam yükte işlemci, PSRAM, DSI, Ethernet ve iki bantta Wi-Fi trafiği üretirken tepeleri kaydedin. SDIO hata sayaçları, paket kaybı, reset ve kilitlenme olmamalı.
- [ ] PHY adresi 1, 25/50 MHz doğruluğu, strap, MDC/MDIO, 10/100 bağlantı, uzun/kısa kablo ve sıcak yeniden bağlama. TXD0/1 ve TX_EN yüksek seviyesi PHY VDDIO'nun %80'inin üzerinde, düşük seviye %20'sinin altında ve ölçüm belirsizliği kadar ek paylı olmalı. R508 takılmamalı. Manyetikler, soket, kablo ve konnektörle birlikte TDR, göz, çınlama, EMI/ESD ve izolasyonu inceleyin.
- [ ] Panelde IOVCC, reset, TP401 TE, DSI renk çubukları, dokümandaki güç sırası, ışık titremesi ve boş ekrandan dönüş. TP402/403'te LED gerilimi ve tam görevde R409 üzerindeki akım. [Startek §5.4](reference/KD040WXFID017_spec_v1.2.pdf) 35 mA alt, 40 mA tipik verir. Ömür için 40 mA yukarısını hedeflemeyin. Tam parlaklık ve sıcaklık aralığını ölçmeden parlaklık taahhüdü vermeyin. Kullanıcı tuşu, aksesuar ID, aksesuar USB ve hata girişi ayrı test edilir.
- [ ] Kapalı kasa serbest ve Dock üzerinde, hedef alt/üst ortamda, sürekli yük ve kısıtlanmış yükte termal denge. U1/U2 iç sensörlerini panel, cam, arka yüz, U17, U13, U4, U8, Dock güç anahtarları ve soket sıcaklığı ile birlikte kaydedin. [Örnek ısı politikasının](../hardware/firmware-reference/revd_thermal.h) azaltma, bekleme, eksik sensör ve toparlanma hallerini gerçek yükte doğrulayın. Dokunma güvenliği ve son ürün uygunluğunu yetkin laboratuvar değerlendirmeli.
- [ ] Tepsi, vidalar, mıknatıs kuvveti, yanlış yönde takma, düşme ve ekran basıncı. Soket ve başlık için 50 takma çevrimi ve her 10 çevrimde kontak direnci ile link kontrolü proje dayanım deneyi olarak önerilir.
- [ ] Core Dock'suz ve USB-C ile çalışırken arka soketin dokuz GPIO'sunu, 3V3'ünü ve P1.b12'yi [uç listesine](rear-socket.md) göre deneyin. P1.b12'yi kısa devre edin, GPIO14 düşmeli.
- [ ] Uygulama tarafında ağ geçişi, ekran içerikleri, kesintide kayıt bütünlüğü, güncelleme ve geri dönüş, üretim yapılandırması ve ürün güvenlik kontrollerini ayrı test ortamında tamamlayın. Ölçüm dosyaları ve düzeltme kaydı olmadan seri üretime geçmeyin.
