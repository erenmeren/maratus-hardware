# Maratus Core ve Dock · Rev D mühendislik incelemesi

21 Aralık 2026 · `codex/core-dock-rev-d` · Rev C başlangıcı `bc4bb3e` · KiCad 10.0.9

**Karar — seri üretimi bekletin.** Elektriksel bağlantılar, yerleşim, üretim kaynakları ve sayısal kontroller bu dalda güncellendi. Numune siparişinden önce işlemci tedariki, üreticinin bu yığın ve pedler için yazılı üretilebilirlik yanıtı, P4 besleme çıkışları için yerleşim incelemesi ve yazılımın güvenli açılış davranışı gerekli. İlk parti ölçüm amaçlı olmalı.

[Tasarım şartnamesi](../../docs/design-spec.md) · [Yerleşim ve istisnalar](../../docs/layout-brief.md) · [Numune ölçüm planı](../../docs/rev-d-bringup.md) · [PCB özetleri](boards.sha256) · [Şema ve giriş dosyaları](inputs.sha256) · [Montaj](assembly.csv) · [Elle montaj ve kablo](manual.csv)

## Bir bakışta kararlar

| Öncelik | Rev D'de yapılan | Açık kabul ölçütü |
|---|---|---|
| 1 | IP101GRI ve P4'ün RMII GPIO beslemeleri aynı düşük gürültülü regülatörde. C510 22 µF | Açılışta iki kaynak ve reset sırası, TX yüksek seviye payı, PHY pinlerinde 3,135–3,465 V |
| 1 | C5 yayını için ana hatta 66 µF ek kapasite ve iki yerel 100 nF. 2,93 V reset gözetmenleri korundu | Tüm koşullarda P4 ve C5 uçlarında 3,0–3,6 V. Yayın ve kaynak geçişinde reset, veri hatası ve ters akım olmamalı |
| 1 | Dock akım limiti 1,5 A ve 3 A ilanına göre donanımla değişiyor. U5 yüksek giriş gerilimine dayanıklı | Kaynak sınıfını, BC1.2 algılamasını, yük paylaşımını, tek yay kaybını, ani takmayı ve kısıtlı yazılım profilini ölçün |
| 1 | Yedi RMII izi genişletildi. Dört dahili besleme bağlantısı kısaltıldı. Rev C'deki yedi yerleşim istisnasından altısı kapandı | Altı kısa besleme çıkışı ve bir proje sapması açık. Via dolgu, ince pedler, empedans ve dizgi için CAM onayı gerekli |
| 1 | Sıcaklık ve güç politikası için test edilebilir C örnekleri eklendi | Uygulama yazılımına bağlanmalı. Özellikle kapalı ve Dock'a takılı halde işlemci, radyo ve yüzey sıcaklığı izlenmeli |
| 2 | Panelin 20 bağlantısı, kablo yönü ve ışık akımı tekrar hesaplandı. Çekmece değişti | Gerçek panel, temas yüzü, arka kablo, ışık parlaklığı ve çıkış darbeleri kontrol edilmeli |

**Katmanlar.** Core 8 katman ve 1,2 mm, Dock tabanı 4 katman ve 1,6 mm, temas kartı 2 katman ve 1,2 mm kalınlıkta bırakıldı. İç katmanlar kesintisiz dönüş ve besleme alanı sağlıyor. QFN ped aralığı, kaynak akımı, ekran sürücüsü toleransı ve ısı çıkışını katman sayısı tek başına çözmüyor. Bu revizyonda bunlara ayrı müdahale edildi.

**Güç.** RJ45 10/100 veri taşır. Dock için regüle 5 V USB-C gerekir. Dahili PoE alıcısı yok. Tek Ethernet kablosuyla kurulacaksa uygun, izole ve aktif PoE ayırıcının kısa USB-C güç ve Ethernet veri çıkışlarını kullanın. Ayırıcının 5 V portu da akım iznini doğru bildirmeli. Pasif PoE ve yüksek gerilimli PD uygulanmamalı.

## Denetim nasıl yapıldı

Önce pin görevleri ve güç alanları, sonra şema ile PCB eşleşmesi, yön ve kablo, ardından bakır ve modeller kontrol edildi. Önceki hesap tablosu ve eski raporlar kabul eşiği olarak kullanılmadı. Mevcut üretim betikleri ve bazı analiz modelleri uyarlanarak korundu. Yeni pin karşılaştırmaları, tolerans hesapları, farklı kesit çözümü, fiziksel ped ve kablo sayımları eklendi. Bu çalışma üretici incelemesi ya da ikinci bir laboratuvar doğrulaması sağlamaz.

| Kapsam | Gerçek çıktı ve sınırı |
|---|---|
| [Şema ve PCB](checks.txt) | Çalıştırılan KiCad ERC ve DRC kurallarında üç kartta sıfır bulgu, sıfır kopuk bağlantı ve sıfır şema–PCB farkı. Projede kapalı kategoriler raporda yazılı. Varsayılan uyarılar da dahil her KiCad kategorisinin çalıştığı iddia edilmiyor |
| [Pin görevleri](../../hardware/inputs/rev-d-pin-functions.csv) | Core 834, taban 180 ve temas 30 şema/PCB pin eşleşmesi. Bunların sırasıyla 409, 114 ve 28 tanesi ayrı görev tablosuyla karşılaştırılıyor. Pasifler ve çoklu pedler ayrıca kontrol ediliyor |
| [Pin haritası](pinmap.txt) ve [bağlantı](netlist.txt) | 36 ve 56 denetimde sıfır hata. Core 266 öğe, 210 ağ. Şemada ve haritada aynı yorum hatasının kalabilmesi nedeniyle kritik uçlar fiziksel kabul planında da var |
| [Yerleşim](layout.txt) | 191 başarılı kontrol, 0 hata, 0 uyarı, 1 açık proje istisnası ve 76 bilgi satırı. [Kasıtlı hata deneyi](negative.txt) C231/C248 eksikliğini, C248'in yalnız düzlemden bağlanmasını, MIPI/FLASH kopukluğunu ve tekil FLASH kollarındaki kopma veya daralmaları reddetti |
| [Üretim](handoff.txt) | Ön yüz otomatik dizgi kodları, miktarları, yerleştirme referansları ve 8/4/2 bakır katmanlı Gerber paketleri karşılaştırıldı. [Ek DFM taraması](dfm.txt) 0,20 mm delik–bakır kuralında ihlal bulmadı. [İnce pedler](factory.txt) için üretici görüşü yine gerekli |
| [FPC](fpc.txt) | [Startek v1.2 s.6–7](../../docs/reference/KD040WXFID017_spec_v1.2.pdf) ve [Hirose](../../docs/reference/hirose_fh34.pdf) ön görünümüne göre 20/20 tutarlı. İki kat ve burulmasız montajda J2.1 panel 20'ye gelir. Panel 4 ve 2 sırasıyla ışık artı ve eksi uçlarıdır |

## 1. Core beslemesi, açılış ve RF yükü

**Ayrı Ethernet beslemesi.** [IC Plus IP101G R01 tablolar 10–11 ve 14](https://docs.wiznet.io/img/products/w7500/overview/IP101G_DS_R01_20121224.pdf#page=56) bir ön veri sayfasıdır. VDDIO ve AVDD33 için alt sınır 3,135 V. [Espressif P4 tablo 5-2 ve DC özellikleri](https://documentation.espressif.com/esp32-p4_datasheet_en.pdf) ve [C5 modülü](../../docs/reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf) ana 3,3 V beslemenin 3,0 V'a inmesine izin verir. Eski ortak beslemede ESP çalışmaya devam ederken PHY tanımlı aralığın dışına çıkabilirdi.

[U17 TPS7A2033PDBVR](https://www.ti.com/lit/ds/symlink/tps7a20.pdf) 5V_SYS'den beslenir, EN ana 3V3'e bağlı. Seçilen doğruluk koşullarındaki 3,2505–3,3495 V aralığı bakır kayıpları öncesi her iki yönde 115,5 mV bırakıyor. P4 IO4/6 beslemelerini ana hatta bırakmak, toleransların zıt uçlarında 0,8 × (3,219 − 3,3495) = −104,4 mV ile P4 çıkış garantisini PHY gereksiniminin altına düşürürdü. U1.62/96, C220/C232, R214/R215, R512 ve strap dirençleri artık PHY ile ortak kaynaktan besleniyor.

**Kalan zayıflık.** P4 VOH minimumu ve PHY VIH minimumu kendi beslemelerinin %80'i. Ortak ideal kaynakta ileri yönde garanti edilen ilave DC pay **0 mV**. Gerilim düşümü ve dönüş farkı bunu daha da azaltabilir. Bu, gerçek yüksek seviyenin ölçülmüş değeri hakkında bilgi vermez. Gönderim ve alım seviyelerini, kurulum ve tutma sürelerini trafik altında alıcı pininde ölçün. Aynı banklardaki UART ve harici GPIO'ları kart kapalıyken beslemeyin. Ethernet kapalı kullanımda da U17 takılmalı.

[U17 hesapları](power.txt) 60 mA PHY ve 20 mA P4 IO varsayımıyla yapıldı. C509 4,7 µF, C510 22 µF. Toplam 42,40 µF nominal çıkıştan gerilim altında 24,14 µF, ilave %20 tolerans ve %15 sıcaklık azaltmasıyla 16,41 µF kalıyor. TI etkin sınırı 0,47–200 µF, ESR en çok 100 mΩ. 25 mΩ ve 80 mA tam akım açığı varsayımında 20 µs sonunda 3,1822 veya 3,1510 V, 40 µs sonunda 3,1159 veya 3,0535 V bulunuyor. **40 µs senaryosu geçmiyor.** Süre varsayımdır. En yüksek kapasitede 1 ms'de şarj için yaklaşık 170 mA artı yük gerekir. Veri sayfasındaki 1 µF ve 1 mA ile ölçülen açılış süresi bu kart için garanti oluşturmaz. U17'ye bağlı işlemci IO gruplarını harici ağır yükte kullanmayın. 260 mA üst senaryosunda regülatör tek başına yaklaşık 0,52 W kaybedebilir.

**Ana 3V3.** [TPS62130](../../docs/reference/tps62130.pdf) çıkışı R119/R120 ile nominal 3,303 V. Geri besleme akımı ve başlangıç toleransları dahil güç tasarrufu senaryosu 3,2190–3,4038 V. Bu veri sayfası noktası 22 µF koşulunda geçerli. C306–308 ve C309/310 sonrasında kartta 161,6 µF nominal, DC gerilimle yaklaşık 101,26 µF var. Modül iç kapasitesinin yarısı eklenirse 117,96 µF. MLCC modeli dağılımı ve gerçek yük adımı ölçülmeli.

[TLV803E](../../docs/reference/tlv803e.pdf) U10 ve U16 için 2,93 V seçimi korunuyor. En yüksek düşen eşik 2,9886 V ve ESP çalışma sınırından düşük. Reset görmemek kabul için yeterli kanıt sağlamaz. [Gerilim geçiş modeli](transient.txt) ile [akım açığı taraması](radio.csv) farklı soruları sınar. İlkinde 403 mA verici adımında yaklaşık 3,195 V hesaplandı. İkincisinde minimum başlangıç, 25 mΩ ve 20 µs boyunca hiç yeni akım sağlanmadığı varsayımında kart tek başına 3,1293 V, modül katkısıyla 3,1406 V. Yayın süresi ile regülatörün akım açığı süresi farklı büyüklüklerdir.

**Kaynak devri.** [TPS2121](../../docs/reference/tps2121.pdf) için ideal ST ile arka girişi alma ve bırakma nominal olarak 4,604 ve 3,995 V. [Köşe hesabı](power.txt) karşılaştırıcı için ayrıca varsayılan ±40 mV kullanır. İki kaynağın takılma sırasını ve birbirine ters akımı ölçün. [Besleme boşluğu eğrisinde](transfer.svg) 4,60 V başlangıç, 22 µF etkin kapasite, 1,8 A ve 20 µs kesintide 5V_SYS yaklaşık 2,93 V'a düşebilir. Bu zorlanma örneği U6'nın böyle bir kesinti ürettiğini göstermiyor. P4_EN RC gecikmesi hızlı düşüşlerde beslemenin gerisinde kalabilir. Donanım brownout işlevini, kayıt bütünlüğünü ve hatadan geri dönüşü sınayın.

### Dönüştürücü dalgaları ve bakır

[ngspice sonuçlarında](buck.txt) 12 kontrol geçti, 27 gözlem kaydedildi. [TPS62130 veri sayfası](https://www.ti.com/lit/ds/symlink/tps62130.pdf) şekil 9-20, 9-32 ve 9-33 ile kıyaslandığında TI SLVM436C modelinde frekans yaklaşık %1, düşüm %50 ve aşım %36 daha az. Düşüm 2,00 ve aşım 1,55 ile büyütüldü. Bunlar referans grafiğine dayanan mühendislik katsayıları. C5 için +403 mA adımında alt değer 3,283 V, 0,3 A → 1,31 A tam adımında 3,255 V, yük kalktığında üst değer 3,339 V. Bu rakamlar nominal geri besleme ayarıyla hesaplandı.

[TLV62569](https://www.ti.com/lit/ds/symlink/tlv62569.pdf) için SLVMBW3A modelinde LDRV düğümünü iki kez süren bir evirici satırı ngspice uyarlamasında kaldırıldı. [Kaynak ve yöntem](../../tools/sim_buck.py) açık. Referans devre karşılaştırmasında en büyük fark %29. P4'ün FB_DCDC ile dinamik ayarı modellenmiyor. Üç VDD_HP durumunda 0,2 A → 1,16 A ve boşaltma için 1,181–1,233 V görüldü. [Espressif v3.x](../../docs/reference/esp32-p4-chip-revision-v3.x_user_guide_en.pdf) için harici geri besleme ağı takılı. Açılış ve yazılım denetimindeki gerilimleri ayrıca ölçün.

[İkinci hesap](waveforms.txt) 10 ns aralıklı kaydedilmiş geçiş pencerelerine başlangıç DC köşelerini ve [bakır kayıplarını](copper.txt) ayrıca ekler. U2'de 3V3 için 2,3 mV gidiş ve dönüş ile 3,1689–3,4410 V, U1'de HP için 14,1 mV ile 1,1203–1,2585 V. Sırasıyla 3,0–3,6 V ve 0,99–1,30 V içinde kaldı. Gerçek C5 akımı, bileşen sıcaklığı, HP düzeltmesi, paket ve tam kapasitör dağılımı birlikte modellenmedi. Tüm olası yükleri kapsayan bir alt veya üst sınır çıkarılamaz.

[3V3 dalgaları](buck-3v3.png) · [HP dalgaları](buck-vdd_hp.png) · [U13 referansı](buck-sheet-tps.png) · [U4 referansı](buck-sheet.png) · [Modele verilen geometrinin ve devre değerlerinin karşılaştırması](model-inputs.txt)

[PDN hesabında](pdn.txt) sadece kapasitör ve via yaklaşımıyla 200 MHz'de HP için 140 mΩ, via endüktansı iki katına çıkınca 225 mΩ bulundu. 95 mΩ proje hedefi aşılır. Kapasitörler arası tepeler 49 ve 72 mΩ. Üretici bu kart için bir PDN eğrisi yayımlamıyor. 1,16 A'lik tam yük adımını 200 MHz'in tamamına yaymak da kaba bir tarama. Gerçek yük spektrumu ve yerel gerilimler ölçülmeli. Ham rapordaki bilgi sınıfına rağmen bu konu açık tutuldu.

## 2. Dock giriş sınırlaması

[TI TUSB320LAI Tablo 3](https://www.ti.com/lit/ds/symlink/tusb320lai.pdf) ve [BQ24392 Tablo 1–2](../../docs/reference/bq24392.pdf) durumları için [16 mantık birleşimi](power.txt) tarandı. OUT1 düşük olduğunda D3 ile kol izni, iki çıkış birden düşük olduğunda U7 ve Q3 ile ek limit direnci devreye girer. Q2'nin BC izni [D3](../../docs/reference/bat54ws_diodes.pdf) sayesinde CC_OUT1'i sürmez. [U7 NOR](../../docs/reference/sn74lvc1g02.pdf) çıkışı yalnız CC 3 A durumunda yükselir. D4, D± hatlarını korur. Bu mantık anahtarlama süresini, analog eşikleri ve kontak sekmesini sınamaz.

| Kaynak | İzin | U6 toplam akım ayarı | Hesap aralığı |
|---|---|---|---|
| Varsayılan USB veya SDP, ek izin yok | Kapalı | — | — |
| Type-C 1,5 A veya uygun BC1.2 DCP/CDP | Açık | 1,54 kΩ → 1,339 A | 1,220–1,460 A |
| Type-C 3 A | Açık | 1,54 kΩ ∥ 4,02 kΩ → 1,836 A | 1,673–2,003 A |

[TPS2595 denklem 4](https://www.ti.com/lit/ds/symlink/tps2595.pdf) ile dirençlerin ±%1 toleransı ve ilave **varsayılan ±%8 hassasiyet** kullanıldı. Bu aralıklar TI garantisi taşımıyor. 1,5 A tarafında kaynağa kalan tahmini pay yalnız 40 mA. U4 ve giriş tarafındaki diğer akımları da ölçün. Akım ilanı 3 A olsa bile kart 3 A sürekli yük için tasarlanmadı. BQ24392 bazı özel şarj imzalarına da izin verebilir. Her USB-A adaptörünün veya sıradan PC portunun uygun olduğu sonucuna varılamaz.

[TPS2553 denklem 1–3](https://www.ti.com/lit/ds/symlink/tps2553.pdf) ile 22,1 kΩ ±%1 için kol başına 1,076–1,264 A hesaplandı. [120 durağan durum](dock-paths.txt) örneğinde J1 4,75 V, %85 verim ve kollarda 50/150 mΩ ek direnç için şu sonuçlar alınır. Kablo dönüşü, iki PCB bakırı, sınırlayıcılar, Core seçici, işlemci, radyo ve PHY bu hesapta var.

| Işık ve ses | A / B akımı | Toplam giriş tahmini | 5V_SYS | Düşük akım ayarında yorum |
|---|---|---|---|---|
| %100 ve ses | 0,800 / 0,547 A | 1,352 A | 4,269 V | Alt köşeyi yaklaşık 132 mA aşıyor |
| %100 sessiz | 0,702 / 0,480 A | 1,186 A | 4,328 V | Yaklaşık 34 mA kalır |
| %80 sessiz | 0,666 / 0,455 A | 1,126 A | 4,350 V | Düşük profil |
| %20 ve ses | 0,655 / 0,448 A | 1,108 A | 4,356 V | Düşük profil |

[Örnek yazılım](../../hardware/firmware-reference/revd_dock.h) 5V_SYS ve doğrulanmış kaynak bilgisini kullanır. Başlangıçta %80 aydınlatma, sesle %20. Yeterli gerilim oluşursa %100 ve sesle %40. Sesi başlatmadan önce ışığı kısıp 10 ms bekler. V_ACC kapalı kalır. Akım iznini taşıyan yeni bir veri hattı eklenmedi. P4 tek başına 3 A ilanını doğrudan okumaz. Bir yayı kaybetmek hâlâ yükün kesilmesine yol açabilir.

**Takma darbesi.** [96 giriş örneği](hotplug.csv) için [ham VIN tepesi](hotplug.txt) 7,628 V'a ulaşıyor. 69 senaryoda 6 V, 50 senaryoda 7 V aşılıyor. U6 girişinin 20 V mutlak sınırı altında kalınması, çıkışın doğrulandığı anlamına gelmez. U6 çıkışına ait dinamik model yok. 5,5–5,9 V sınırlama başlangıcı kısa tepe garantisi sağlamaz.

Bu nedenle U5 için [TPS70933DBVR](https://www.ti.com/lit/ds/symlink/tps709.pdf) kullanıldı. IN çalışma sınırı 30 V. EN açık, C106 1 µF, C107 4,7 µF. C107 tahmini 3,27 µF, sıcaklık ve tolerans azaltmasıyla 2,50 µF. §8.1.1 etkin alt sınırı 1,5 µF. ESR ölçülmeli. VSAFE üzerindeki U2/U3 için üst çalışma sınırı 6,5 V ve mutlak sınır 7 V. Ham VIN üzerindeki BQ24392'nin algılama sırasında 4,75–5,25 V görmesi gerekiyor. 5 V dışında bir adaptör kullanılmamalı.

## 3. İşaret bütünlüğü ve yerleşim

[Espressif PCB rehberi](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32p4/pcb-layout-design-esp32p4.html) ile [ölçülen yerleşim](../../docs/layout-brief.md) yan yana verildi. RMII'de yedi hattın dar bölümleri 0,152 mm'ye çıkarıldı. 2B nominal kesitte 61,96 Ω olan eski daralma yerine 51,69 Ω bulundu. Saat dalları 40,71 / 40,75 mm. 50 MHz için IP101G Tablo 17 TX kurulum 4 ns ve tutma 2 ns ister. Tablo 18 RX gecikmesi en çok 12 ns. Alıcı ve verici uçlarını gerçek saatte ölçün.

[Kesit hesapları](sections.txt) ve [ikinci yöntem](impedance.txt) nominal düz iletkenler içindir. DSI 39,6770–39,8448 mm, seri parçalar ve dallar hesaba katıldığında USB-C servis farkı iki fiş yönünde ayrı ayrı yaklaşık 25,8 mil. SDIO CLK'a göre −22 ile +29 mil. Katman geçişi, seri eleman, USB anahtarı, FPC, kontak ve gerçek kablo kayıpları için tam kanal ölçümü gerekir.

**Yüksek hızlı geçişler.** [openEMS sonuçları](em.txt), [DSI D1](dsi-d1-inner.csv) ve [Ethernet TX](eth-tx-via.csv) yalnız iki küçük bölgeyi inceler. [Son PCB karşılaştırmasında](model-inputs.txt) yığın, via ve port verileri eşleşti. ETH bölgesinde tamsayı poligon karşılaştırmasındaki en büyük alan farkı 1,44 × 10⁻⁷ mm². [Çözücü uyarılarında](em-warnings.txt) üç küçük zaman adımı ve sekiz kullanılmamış bakır kutu bildirildi. Bunların sayısal etkisi ayrıca ayrıştırılmadı. Modelde iletken kaybı yok ve lehim maskesi varsayımsal. Tek hat empedansı referans kontrolü 58,89 Ω, analitik değer 59 Ω. 0,1–2,5 GHz taramasında en büyük diferansiyel yansıma DSI için −18,5 dB, Ethernet için −17,2 dB. 1 GHz'e kadarki yansımalar sırasıyla −25,4 ve −23,2 dB. Bunlardan tüm kanala ait göz açıklığı, EMI veya Ethernet uygunluğu çıkarılamaz.

**Açık geometri.** U1.26/54/91 çıkışlarında 0,298 mm, U1.75/76/77 çıkışlarında 0,254 mm bakır var. P4 rehberi VDD_HP ana yolları ile VDD_LDO ve VDD_DCDCC için 0,508 mm öneriyor. 0,35 mm adım ve 0,20 mm ped ile bu genişliği tam ped merkezinden başlatmak komşuya taşar. Özellikle U1.75 ve U1.77 için Espressif görüşü alınmalı. [Besleme çıkışları ve komşu pinler](../../docs/layout-brief.md) ayrı incelendi.

[Bakır hesabında](copper.txt) U1'in dört HP girişine eşit paylaştırılan 1,16 A senaryosunda en yüksek gidiş kaybı ilk Rev D'de 15,2 mV, son yerleşimde 13,8 mV. Ayrı GND senaryosundaki U1 dönüşü 0,3 mV. Bu iki varsayımın toplamı dalga taramasında kullanıldı. Hesap girişleri nominal bakır kalınlığı, 18 µm varsayılan delik kaplaması ve 20 °C. Hızlı değişimdeki endüktif kayıp bu DC hesabına dahil değil.

**V5 kapandı.** U1.75 ile C248 arasındaki yol 5,04 mm ve iki viadan doğrudan 2,89 mm'ye indi. C247 0,55 mm, C226 2,47 mm. Proje hedefleri sırasıyla C248 için 3 mm, C247 için 1,5 mm ve C226 için 2,5 mm. Üçünde de pedler arası hat üst katmanda kalıyor. 3V3 düzlemine bağlı güç via'ları ayrıca korunuyor. Önceki C248 istisnası kaldırıldı.

### FLASH beslemesi

[Önce ve sonra](supply-routing.svg) görseli aynı ölçekte KiCad iz ve pedlerini gösterir. **V8 açık.** U1.71 ile U1.30 ped merkezleri arasındaki yatay ve dikey farklar 8,20 ve 6,80 mm. En kısa düz çizgi 10,65 mm. Proje hedefi 10 mm. Via derinliğini katmadan gerçek yol 13,00 mm'den 11,32 mm'ye indi. Bu sayısal uzunluk hedefini Espressif vermiyor. V8a iki viayı paylaşan B.Cu ve In2.Cu kollarını ayrı ayrı sınar. İki kolun her birinde 9,639 mm'nin 8,739 mm'si 1,10 mm genişlikte. Ortak via arızasına karşı yedeklilik yok.

| [DC direnç modeli](../../tools/revd_flash.py) | [İlk Rev D, a681800](flash-a681800.txt) | [Son çizim](flash.txt) | Azalma |
|---|---:|---:|---:|
| U1.71 → U1.30, işlemci flash giriş beslemesi | 12,064 mΩ | 6,765 mΩ | %43,9 |
| U1.71 → U3.8, harici bellek beslemesi | 41,889 mΩ | 37,105 mΩ | %11,4 |

Her PCB'de VDD_FLASH bakırı ve via gövdeleri 20 °C'de nominal katman kalınlıkları ve 18 µm delik kaplama varsayımıyla çözüldü. Her yük tek başına incelendi. Tabloda 12,5 µm ızgara sonuçları var. 25 µm ızgarada U1.30 için 12,168 ve 6,877 mΩ çıktı. Yüzdeler yalnız besleme bakırı için geçerli. Paket, LDO, dönüş yolu ve dinamik davranış modele dahil değil. [PDN yaklaşımı](pdn.txt) da iki paralel kolun tam alan çözümünü vermiyor. C222 ve C209 uçlarıyla U3.8'de eşzamanlı gerilim ve çınlama ölçülmeli.

Yeni sonuç için `python3 tools/revd_flash.py` çalıştırın. Eski kartla karşılaştırmak için `git show a681800:hardware/core/maratus-core.kicad_pcb > out/revd/core-a681800.kicad_pcb` ve ardından `python3 tools/revd_flash.py out/revd/core-a681800.kicad_pcb` kullanın. Rapor başında ilgili PCB'nin SHA256 özeti bulunur.

## 4. Ekran ve sıcaklık

**Tam parlaklık.** [Startek v1.2 §5.4](../../docs/reference/KD040WXFID017_spec_v1.2.pdf) 35 mA alt, 40 mA tipik gösteriyor. 40 mA üstünde ışık ömrü kısalabilir. Bu yüzden 40 mA proje hedefi olarak alındı. [TPS61169 s.5 ve §7.2.2](https://www.ti.com/lit/ds/symlink/tps61169.pdf) 25 °C ve üzerinde tam görev için 188–220 mV veriyor. [R409 hesabı](panel.txt) ±%1 direnç ve 2,5 µA FB payıyla 35 mA için en çok 5,318 Ω, 40 mA hedefi için en az 5,556 Ω gerektiriyor. Aralıklar kesişmiyor.

5,62 Ω değerini ömür ve yükü gözeterek korudum. Tam görevde başlangıç aralığı 33,118–39,544 mA. [0603 sıcaklık katsayısı](../../docs/reference/uniroyal_thick_film_0603W.pdf) ile +60 K senaryosu 32,726–40,024 mA. Bazı panellerde beklenen parlaklık sağlanamayabilir. 40 mA veri sayfasında mutlak üst sınır olarak verilmemiş. 35–40 mA her birimde kesin şart olacaksa daha dar toleranslı bir sürücü veya birim başına akım ve parlaklık kalibrasyonu gerekir. 25 °C altına bu VREF aralığı taşınmamalı.

[L401 satın alma kodu](../../docs/reference/coilcraft_lps4018.pdf) LPS4018-472MRC, 4,7 µH ±%20. Şema değer metnindeki eski ML son eki yerine siparişte montaj listesindeki MRC kullanılmalı. [D401](https://www.onsemi.com/pdf/datasheet/mbr0540t1-d.pdf#page=2) için 40 V ters dayanım, U8 açık yük algılamasının en yüksek 39 V değerine yalnız 1 V ek pay verir. 1 A tekrarlı akım değeri 20 kHz kare dalga koşuluna ait. 0,846 A'a ulaşan hesap örnekleri MHz'de yeterliliği kanıtlamaz. Panel sökük denemeyi güvenli bir yük fikstüründe yapın. LED_A ve BL_SW tepesini, C404 dalgalanmasını ve LED akımını ayrı kaydedin.

**Termal karar.** [Bakır dağılımıyla nominal yük](thermal.txt), [yüksek yük](thermal-stress.txt) ve [kapalı kasa modeli](housing.txt) farklı fiziksel yaklaşımlar kullanır. Haritalar iç havaya göre yerel artışı gösterir. Kapalı kasa hesabı oda sıcaklığına göre ortalama PCB ve yüzey değerleri verir. Bu iki sonucu üst üste toplamayın.

| 25 °C oda, varsayılan arka yüz ısı atımı | Durum | Ortalama PCB | Panel | Arka yüz | Cam |
|---|---|---|---|---|---|
| %100 | Normal | 54,0 °C | 45,4 °C | 40,7 °C | 43,9 °C |
| %100 | Yüksek | 74,1 °C | 54,3 °C | 50,8 °C | 52,1 °C |
| %50 | Yüksek | 83,5 °C | 58,4 °C | 64,6 °C | 55,9 °C |
| %50 | Yalnız yarım ışık | 79,2 °C | 53,8 °C | 61,8 °C | 51,7 °C |
| %50 | Işık, CPU ve radyo azaltılmış | 64,1 °C | 47,2 °C | 51,9 °C | 45,6 °C |
| %25 | Yüksek | 94,2 °C | 63,0 °C | 80,4 °C | 60,1 °C |

Arka yüz çarpanları ölçülen Dock kapama oranı değildir. Dış taşınım ve radyasyon için hassasiyet deneyi. Dock'un kendi kaybı, yerel temas iletimi ve gerçek hava akımı bilinmiyor. Bunlar eklem sıcaklığı, dokunma güvenliği veya ürün ortam sınırı olarak kullanılamaz. [Normal yük haritası](thermal.png) ve [yüksek yük haritası](thermal-stress.png) ölçüm noktalarını seçmeye yardım eder.

[Isı örneği](../../hardware/firmware-reference/revd_thermal.h) iki çipten geçerli ölçüm ister. 65 °C'de en fazla %50 ışık, sessiz çalışma ve daha düşük işlemci/radyo yükü ister. 75 °C'de ışığı kapatıp gerekli olmayan işleri durdurmayı ister. 60 °C altında 20 ardışık saniyede bir kademe toparlanır. Bu eşikler proje tercihi. [C testleri](profile.txt) yalnız mantığı sınar. Ürün firmware'i, sürücüler ve radyo güç politikası ayrı depoda entegre edilmeli. Donanıma uygulanmış bir termal kapatma iddiası yok.

## 5. İmalat, mekanik ve tedarik

- [JLCPCB genel sınırları](https://jlcpcb.com/capabilities/pcb-capabilities) 0,25 × 0,25 mm asgari SMD pedi yayımlıyor. Üretici paket desenlerindeki ince çıkışlar dahil Core'da 186 ve tabanda 16 fiziksel pedin en az bir boyutu daha küçük. P4'te pedleri körlemesine genişletmek 0,35 mm adımda açıklığı azaltır. Bu parçalara özel CAM ve dizgi onayı olmadan sipariş vermeyin.
- [Via dolgu kılavuzuna](https://jlcpcb.com/help/article/via-in-pad-pofv-guide) göre 0,20 mm matkapta 0,35 mm ve üzeri via pedi hedefi sağlanıyor. Merkezleri numaralı SMD bakırına düşen 214 Core ve 60 taban via'sı sayıldı. Kısmi kesişimler bu sayım dışında. Reçine dolgu, düzleme ve bakırla kapama ile son şablonu doğrulayın. [Hassas ped dökümü](factory.txt) aynı numarayı paylaşan fiziksel parçaları ayrı değerlendirdi.
- [Mekanik kontrolde](mechanical.txt) modellenen parçalar arasında nominal çakışma bulunmadı. 12 Core öğesi basitleştirilmiş kutu, Dock'taki bazı bileşenler de dış hacimle temsil edildi. Eksik STEP modellerine üretici geometrisi kesinliği atfedilemez. FPC geniş alanında 0,37 mm, panel altında 0,50 mm ve taban üzerinde 0,71 mm pay var. Temas kartı arkasında gerçek tel dönüşünü, lehimi, mıknatıs kuvvetini ve yay stroğunu kontrol edin. [Rev D çekmecesi](../../mechanical/dock/maratus-rev-d-drawer.stl) bu taban içindir.
- [Otomatik dizgi](assembly.csv) Core 227 ve taban 32 kalem. [Manuel işler](manual.csv) Core 3, taban 18, temas kartı 16 referans. P1 için **20 ayrı düz hedef**, karşısında **14 yay** var. PHR-8 gövde J3 ucunda. Diğer uçta sekiz tel J1'e lehimlenir. [JST PH](../../docs/reference/jst_ePH.pdf) için sekiz SPH-002T-P0.5S krimp seçeneği eklendi. 2 A değeri AWG24 koşulunda. Sigorta, tel, yay ve temas paylaşımı ayrıca doğrulanmalı. Panel, anten, kablo kesim boyu ve mekanik malzemeleri ayrıca satın alma planına ekleyin.

### Stok kontrolü

[21 Aralık JLCPCB katalog kaydı](sourcing.csv) 85 farklı kodun 80'ini stokta ve beşini stoksuz gösterdi. Bu yalnız sayfa durumudur. Miktar, termin ve belirli üretim partisinin uygunluğu doğrulanmadı. Hiçbir sipariş verilmedi.

| Kritik parça | Tedarik eylemi |
|---|---|
| Core U1 ESP32-P4NRW32X · C54540373 | [JLCPCB](https://jlcpcb.com/partdetail/Espressif-ESP32-P4NRW32X/C54540373) ve [DigiKey](https://www.digikey.com/en/products/detail/espressif-systems/ESP32-P4NRW32X/30310797) stok görünmedi. [Mouser](https://eu.mouser.com/en/ProductDetail/Espressif-Systems/ESP32-P4NRW32X?qs=bDnubaabCY%252ByOK%2FxMNoznw%3D%3D) ve Espressif kanalı üzerinden yazılı termin veya konsinye doğrulanmalı. Eski P4 revizyonuna doğrudan dönülmemeli |
| Dock U1 TUSB320LAIRWBR · C132554 | [DigiKey aynı kodu listeliyor](https://www.digikey.com/en/products/detail/texas-instruments/TUSB320LAIRWBR/5722618). Montaj evine dışarıdan temin imkânı sorulmalı |
| Core R111/R113 · C20014212 | 22,6 kΩ %0,1 [Panasonic ERA-2VEB2262X](https://au.mouser.com/en/ProductDetail/Panasonic-Industry/ERA-2VEB2262X?qs=sGAEpiMZZMtG0KNrPCHnjRpfexHZHoPI8hfWtRVIdmqzw82%252BsB5%2F8A%3D%3D) |
| Core R120 · C4306675 | 10,1 kΩ %0,1 [Vishay TNPW040210K1BYTD](https://www.digikey.com/en/products/detail/vishay-dale/TNPW040210K1BYTD/7659410) |
| Core R709 · C1704777 | 3,40 kΩ %0,1 [Vishay MCS04020D3401BE100](https://www.digikey.com/en/products/detail/vishay/MCS04020D3401BE100/2801781). [TE CPF0402B3K4E1](https://www.digikey.com/en/products/detail/te-connectivity-passive-product/CPF0402B3K4E1/2729370) yalnız inceleme adayı. Tolerans, sıcaklık katsayısı ve paket doğrulanmadan ikame edilmedi |

U2 modül siparişinde [Espressif PCN20251201](https://documentation.espressif.com/PCN20251201_Upgrade_of_ESP32-C5_Series_Products.pdf) ve [yerel kopya](../../docs/reference/espressif_PCN20251201_C5.pdf) ile C54951858'in v1.2 işaretini eşleyin. Harici 2,4/5 GHz anten, konnektör ve gerçek kablo temin edilmeli.

## Tekrar doğrulama

[Üretim sırası](../../README.md) kaynak betiklerinden KiCad ve CAM önizlemelerine kadar adımları içerir. Bu denetimde uzun çözümler ayrı süreçlerde çalıştı. Son değişikliklerden sonra dijital ve ilgili model kontrolleri tekrarlandı. Uzun çözümlerin geometri ve eleman girdileri [son kartla karşılaştırıldı](model-inputs.txt). [Kontrol dizisi](../../tools/check_all.sh) aynı adımları sırayla çalıştırır. [Temiz üretim testi](rebuild.txt) kopyalanmış bir PCB, şema ve proje kütüphanesi kullanmadan üç PCB, 12 KiCad şema ve 11 yerel kütüphane dosyasını ayrı klasörde yeniden oluşturdu. 26 dosyanın tamamı bayt bayt aynı. Testte aynı KiCad sürümü, kurulu kütüphaneler ve aynı Espressif alt modülü kullanıldı. Farklı sürümlerde yeniden kontrol gerekli. Stok sorgusu ayrıca isteğe bağlıdır.

```sh
tools/check_all.sh digital
tools/test_revd_rebuild.sh
tools/check_all.sh all
sha256sum -c reports/rev-d/boards.sha256
sha256sum -c reports/rev-d/inputs.sha256
sha256sum -c out/fab/rev-d/preview.sha256
python3 tools/revd_sourcing.py
```

Sıfır çıkış kodu yalnız yürütülen kontrollerin tamamlandığını ifade eder. [Gerilim](scope-selftest.txt) ve [zamanlama](timing-selftest.txt) yazılımlarının test girdileri sentetiktir. Fiziksel numune kabulü için [ölçüm planındaki](../../docs/rev-d-bringup.md) kayıtlar eksik.
