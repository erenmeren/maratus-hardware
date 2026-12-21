# Maratus Rev C · Baskı öncesi bağımsız denetim

**21 Aralık 2026 · Rev B ad78077 üzerinden geliştirilmiş prototip adayı**

**Kararım seri baskıyı bekletmek.** Rev C, üç kart arasındaki güç ve veri yollarını üretilebilir bir KiCad tasarımına dönüştürüyor. İlk küçük prototip siparişinden önce FPC yönü, ince güç çıkışları, imalat yığını, dolgu ve şablon teyit edilmeli. Donanım üzerinde ölçüm yapılmadı. Kaynak değişiminde sıfır reset, tam parlaklıkta tüm eşzamanlı yükler ve tüm USB-A adaptörlerle çalışma garanti edilemez.

[Şartname](../../docs/design-spec.md) · [Yerleşim, yığın ve yedi açık sapma](../../docs/layout-brief.md) · [Şema ve PCB sonuçları](checks.txt) · [Montaj listesi](assembly.csv) · [PCB dosya özetleri](boards.sha256)

## Önce bağlantılar

Üretici pin tabloları, paket çizimleri ve amaçlanan işlev için ayrı bir [beklenen bağlantı listesi](../../hardware/inputs/rev-c-pin-functions.csv) kullanıldı. Parça modelinin seçimi, görünüş yönü, NC, DNP, kaynak bölücüleri, alt kart kablosu, yay ve hedef koordinatları ayrıca denetlendi. Geçmiş Excel sonuçları kabul sınırı olarak alınmadı. Önceki test yazılımları da yeni bakır üzerinde yeniden çalıştırıldı. Eski model parametreleri, kapasitör eğrileri ve akım bütçeleri varsayımlar içerir. Üretici gerekliliği, tasarım hedefi ve senaryo birbirinden ayrılmalı.

| Kart | Katman | Şema ve PCB'de pin | Beklenen işlev | Otomatik dizgi | Elle | DNP |
|---|---|---|---|---|---|---|
| [Core](../../hardware/core/maratus-core.kicad_pro) | 8 | 815 | 404 | 219 | 3 | 3 |
| [Dock tabanı](../../hardware/dock-base/maratus-dock-base.kicad_pro) | 4 | 155 | 99 | 31 | 10 | 0 |
| [Temas](../../hardware/dock-contact/maratus-dock-contact.kicad_pro) | 2 | 30 | 28 | 0 | 16 | 6 |

KiCad 10.0.9 ile etkin kurallarda **0 ERC, 0 DRC, 0 açık bağlantı ve 0 şema–PCB uyuşmazlığı**. Toplam 1000 numaralı pin karşılaştırıldı. Bunların 531'i için ayrı işlev beklentisi var. Çok pedli tek bir pin bir kez sayılıyor. Core P1 satırı 20 hedefi temsil ediyor. 8/8 kablo, 20/20 hedef konumu ve 14 takılı yay kontrol edildi. KiCad'de atlanan kategoriler [çıktının](checks.txt) her kart bölümünde listeleniyor. Örneğin eksik courtyard genel denetimi kapalı. Bu yüzden kritik paketler ve eksik 3B gövdeler ayrıca ele alındı.

[Pin eşleme](pinmap.txt) 36, [ağ listesi](netlist.txt) 56 denetimden geçti. [Yerleşim](layout.txt) 181 geçti, 7 açık istisna ve 74 bilgi satırı üretti. Dört uzak dönüş viasına ve alt yüz referansına ilişkin sorunlar giderildi. Kalan dört V5 ve üç V8 sapması [tek tek listelendi](../../docs/layout-brief.md). [Geçici kart kopyasındaki testte](negative.txt) C231 eksikliği ve VDD_MIPI kopukluğu ayrı ayrı hata verdi. P4'ün altı güç pini için dar çıkış incelemeleri bu yedi istisnaya ek risklerdir. Katman sayısını artırmak bu çıkışların paket geometrisini değiştirmez.

## 1 · Reset ve ortak 3,3 V hattı

Core U10 ve U16, [TI TLV803EA29DBZR](../../docs/reference/tlv803e.pdf) açık drenajlı gözetmendir. DBZ paketinde 1 GND, 2 RESET, 3 VDD. Her EN ayrı izlenir. 470 Ω seri direnç ve 10 kΩ çekme ile P4_EN düşük seviyesi yaklaşık beslemenin %4,5'idir. 2,93 V ±%2 düşüş eşiği 2,8714–2,9886 V, en yüksek bırakma eşiği histerezisle yaklaşık 3,0334 V. Bırakma gecikmesi 130–270 ms. Veri sayfasındaki tipik 30 µs ve azami 50 µs algılama gecikmesi belirtilen %10 alt gerilim koşuluna aittir. Her kısa darbenin yok sayılacağı sonucu çıkarılamaz.

| Ölçülmemiş 3V3 örneği | Rev B en yüksek reset eşiğine pay | Rev C en yüksek reset eşiğine pay | ESP 3,0 V alt sınırına pay | PHY 3,135 V alt sınırına pay |
|---|---|---|---|---|
| 3,15 V | +8,4 mV | +161,4 mV | +150 mV | +15 mV |
| 3,08 V | −61,6 mV | +91,4 mV | +80 mV | **−55 mV** |

**En sınırlayıcı parça PHY.** [IP101G R01 Tablo 10](https://docs.wiznet.io/img/products/w7500/overview/IP101G_DS_R01_20121224.pdf#page=56) U7.13 VDDIO ve U7.31 AVDD33 için 3,135–3,465 V verir. Söz konusu belge ön sürümdür. Nihai IP101GRI lotunu üreticiyle teyit edin. [P4](../../docs/reference/esp32-p4_datasheet_en.pdf) ve [C5 modülünde](../../docs/reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf) 3,0–3,6 V gerekir. Reset oluşmaması PHY'nin veya ESP'nin gerilim sınırında kaldığını göstermez. Düşük eşik, hızlı güç kaybında dahili brownout algılama ve düzgün yeniden başlama gereksinimini artırır.

[U13 TPS62130](../../docs/reference/tps62130.pdf) için R119/R120 31,6/10,1 kΩ ±%0,1. 0,8 × (1 + 31,6 / 10,1) yaklaşık 3,303 V. [Köşe hesabında](power.txt) referans, dirençler ve ±100 nA ile PWM sonucu 3,2354–3,3707 V. PSM için üreticinin 22 µF koşulu 3,2190–3,4038 V verir. İki dirençte ters yönde 25 ppm/K × 65 K varsayılırsa 3,2110–3,4122 V elde edilir. Bunlar kaynak ucundaki statik örneklerdir. Yük altındaki fiziksel kapasitörlerin gerilim ve sıcaklık eğrileri ile çalışma modu ayrıca değerlendirilir.

### C5 yayınında bağımsız çökme taraması

[C5 modülü Tablo 6-5](https://documentation.espressif.com/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf#page=33) 5 GHz 802.11a, 6 Mbit/s, 16,5 dBm için 403 mA tepe verir. Bu akımın tamamının bir anda arttığı varsayıldı. Regülatörün bu ek akımı sağlayamadığı süreyi 2, 5, 10, 15 ve 20 µs seçtim. 33/50/66 µF etkin kapasite ile 10/25/50 mΩ ESR, toplam 45 [ngspice örneği](radio.csv) oluşturdu. Sonuçlar ΔV ≈ ΔI × (ESR + Δt/C) ile de karşılaştırıldı.

- 3,219 V başlangıçta, 33 µF ve 25 mΩ için 5 µs sonunda 3,1478 V, 10 µs sonunda 3,0868 V, 20 µs sonunda 2,9646 V.
- 45 denemenin 24'ü PHY alt sınırını, 3'ü ESP alt sınırını ve 3'ü en yüksek reset eşiğini geçti. Bunlar olasılık veya gözlenen reset sayısı ifade etmez. Açığın gerçek süresini ve EN davranışını ölçün.
- [Bakır çözümünde](copper.txt) 3V3 üzerinden U2'ye yaklaşık 1,8 mV, U7'ye 1,3 mV düşüm hesaplandı. GND dönüşü, ESL, eşzamanlı yük ve sıcaklık payı ayrıca gerekir. [PDN](pdn.txt) küçük işaret modelinde 3V3 için 200 MHz'e kadar 35 mΩ, via endüktansı iki katken 57 mΩ bulundu. PHY için 84 mV / 403 mA yaklaşık 208 mΩ bütçedir. VDD_HP için 13,3 MHz ara tepe 49 mΩ iken 200 MHz'de 140 mΩ görülüyor. 95 mΩ proje hedefi tüm bantta sağlanmıyor. 100 kHz altında döngü, yüksek frekansta paket ve gerçek dağıtım sonucu değiştirebilir.

## 2 · Dock girişinin çalışma sınırları

[Würth 7499010121A](../../docs/reference/wurth_7499010121A.pdf) veri içindir. Kartta PoE algılama, sınıflandırma, yalıtılmış güç dönüşümü ve uygun kablo tarafı bağlantıları bulunmuyor. Bu yüzden kabul edilen iki kablolu seçeneği uyguladım. Tek uzun kablo gereken yerde uygun, izole aktif PoE ayırıcıdan kısa RJ45 ve regüle 5 V USB-C çıkış alınabilir. Ayırıcının akım ilanı ve gerilimi yük altında doğrulanmalı. Karta ham veya pasif PoE gerilimi uygulamayın.

### Kaynak ve izin mantığı

- [TUSB320LAI](../../docs/reference/tusb320lai.pdf) U1 üzerinde PORT ve EN_N düşük, ADDR açık, iç Rd etkin. Tablo 3'e göre OUT1 hem 1,5 hem 3 A ilanında düşük. R104/R109/R110 toplamı 899 kΩ. ±%1 uçları 890,01–907,99 kΩ ve izin verilen 855–920 kΩ içinde. [TPD2E2U06](../../docs/reference/tpd2e2u06.pdf) CC koruması var.
- [BQ24392](../../docs/reference/bq24392.pdf) U4, GOOD_BAT yüksek ve D± port algılamasıyla çalışır. Tablo 1–2 uyarınca CHG_AL_N düşük ve CHG_DET yüksek olduğunda Q2 ile izin gelir. [AO3401A](../../docs/reference/ao3401a.pdf) Q1 izin sinyalini aktif yüksek PATH_EN'e çevirir. Başlangıçta çıkışlar kapalı hedeflenir. Yeni 3,3 V sıralamasında GOOD_BAT, CC ve VBUS sinyallerini birlikte sınayın.
- [TPS259531DSGR](../../docs/reference/tps2595.pdf) taban U6, ham giriş ile U2/U3 ve [TLV75533P](../../docs/reference/tlv755p.pdf) U5 arasındadır. 1 kΩ ILM ile yaklaşık 2,04 A ikincil koruma. dVdt boş. EN için eşit 10 kΩ bölücü, 9,2 V giriş örneğinde yaklaşık 4,65 V üst sınır verir. Otomatik yeniden deneme ve aşırı sıcaklık davranışını test edin. U4 ve VBUS_DET kolu ham VIN'de kalır.
- [TPS2553](../../docs/reference/tps2553.pdf) DBV anahtarları U2/U3, ayrı 39,2 kΩ ±%1 limit dirençlerine sahip. TI denklem 1–3 ile bir kolun limiti yaklaşık 0,6008 / 0,6648 / 0,7375 A. İki kol için 1,2017–1,4750 A. 5 mA varsayılan yardımcı tüketimle 1,5 A ilanına kalan en küçük sürekli pay yaklaşık 20 mA. Açılış, hata ve anlık aşım bu hesaba dahil değil. 3 A kaynakta da aynı donanım sınırı geçerli.

| J1 koşulu | Beklenen sonuç |
|---|---|
| 5 V Type-C, 1,5 A veya 3 A ilanı | İki güç kolu açılır |
| USB-A → C, D+/D− bağlı ve test edilmiş en az 1,5 A DCP/CDP | BC1.2 algılamasıyla açılır |
| Varsayılan USB akımı ve SDP, yüksek akım imzası yok | Kollar kapalı kalır |
| Apple veya TomTom benzeri üretici imzası | BQ24392 izin verebilir. Gerçek akım kapasitesini ayırt edemez |
| Yalnız Ethernet | Güç gelmez |

J1'de 4,75–5,25 V hedeflenir. BQ24392'nin önerilen çalışma sınırı bu aralıktadır. Açık D± ile akım ilanı olmayan bir USB-A kablosu desteklenmez. Dock'ta D± için harici ESD dizisi yok. USB-IF uyumluluğu, ESD bağışıklığı ve bütün adaptörlerle çalışma doğrulanmadı.

### Takma darbesi ve kol paylaşımı

[96 ngspice koşulu](hotplug.csv) 5,25 V, kaynak ve kablo toplamı 50/150/250 mΩ, 0,2–2 µH, etkin 2,5–6 µF ve 0,1/10 µs yükselen kenar içerir. [D1 eğrisinin](../../docs/reference/smaj5.0a_vishay.pdf) basit doğrusal modeliyle ham VIN en çok 7,628 V oldu. 69 örnek 6 V'u, 50 örnek 7 V'u geçti. Bu yüzden U5 ile U2/U3'ü VSAFE'e taşıdım. U6 için 5 V koşulunda tipik açılma gecikmesi 149 µs ve eğim 21,9 V/ms. [Modelde](hotplug.txt) U6 aktarım modeli yok. 5,5–5,9 V sınırlama başlangıcı maksimum çıkış darbesini garanti etmez. U5 IN ve EN için önerilen 5,5 V ve mutlak 6 V, TPS2553 IN için mutlak 7 V sınırlarına özellikle hızlı tekrar takmada dikkat edin. Mutlak sınır tasarım hedefi olarak kullanılmaz.

[Dock DC çözümü](dock-paths.txt) 20 °C bakır, 18 µm via kaplama varsayımı, iki ağ çözünürlüğü ve dengeli 1,10 A ile J1–U6 ortak 4,79 mΩ, koruma sonrasından her kol için 18,33 / 12,35 mΩ, ortak GND yaklaşık 2,72 mΩ buldu. Statik hesapta bunlara Dock U6 53 mΩ, kol başına 135 mΩ, ortak dönüş teli 50 mΩ, Core U6 100 mΩ ve Core bakırı 25 mΩ eklendi. Akım sınırlama devredeyken paylaşım doğrusal olmayacaktır.

3V3 stres bütçesi P4 ve HP girişi 430, C5 403, PHY 60, ışık 310, panel 30, 1V8 5, flash ve diğerleri 50 mA ile **1,288 A**. Yalnız C5 tepe değeri ve panelin tipik akımı gibi münferit değerler kaynağa dayanır. Yüklerin birlikte çekildiği varsayımı, %90 verim, PWM orantısı ve 5 V tarafına ek 150 mA ses senaryosu ölçülmedi. Eski 1,11 A rakamı tek bir örnektir. V_ACC kapalıdır.

| J1, pozitif yollar 50/50 mΩ | Yük durumu | 5V_SYS | İki kol toplamı | En yüklü kol |
|---|---|---|---|---|
| 4,75 V | Tam ışık ve ses | 4,334 V | **1,240 A** | **0,629 A** |
| 4,75 V | %55 ışık | 4,431 V | 0,950 A | 0,482 A |
| 4,75 V | %5 ışık ve ses | 4,423 V | 0,974 A | 0,494 A |
| 5,00 V | Tam ışık ve ses | 4,605 V | 1,175 A | 0,596 A |
| 5,00 V | %75 ışık | 4,682 V | 0,948 A | 0,481 A |
| 5,00 V | %25 ışık ve ses | 4,672 V | 0,978 A | 0,497 A |

4,75 V'ta alt tolerans köşesiyle tam yük arasında yaklaşık **38 mA açık** var. [Referans C kodu](../../hardware/firmware-reference/revc_dock.h) ışık ve sesi sıraya alır. [Bilgisayardaki test](profile.txt) zamanlama ve histerezisi kapsar. Bu örnek P4 uygulamasına yüklenmedi. Tek temas kaybı veya 50/500 mΩ gibi aşırı dengesizlik yazılımla giderilemez. Bir kolun limitine girmesi toplamın kesileceğini tek başına kanıtlamaz. Yükü diğer kolun alıp almadığı, ters akım ve sıcaklık birlikte gözlenmeli. Her koşulda tam parlaklık gerekiyorsa donanımda kaynak ilanına göre ayrı akım limiti ve paylaşım düzenlemesi yapılmadan bu sürümü seriye çıkarmayın.

## 3 · Core servis portu, ekran ve güç geçişi

- [TPS2121](../../docs/reference/tps2121.pdf) IN1 arka VIN ve IN2 Core VBUS arasında seçim yapar. XREF geri besleme hesabında Dock'a dönüş nominal 4,604 V, Dock'tan çıkış 3,995 V. Direnç, 3V3 ve varsayılan karşılaştırıcı ofseti nedeniyle gerçek eşikler kayabilir. İki besleme aynı anda takılıyken GPIO15 ile hangi kaynağın seçildiğini kaydedin. Biri takılınca diğerinden kesintisiz devralma garantisi yok.
- [TPS3700](../../docs/reference/tps3700.pdf) ve [TS3USB31E](../../docs/reference/ts3usb31e.pdf) Core servis D± hattını VBUS'a göre ayırır. Core'un kendi USB-C girişinde Dock'un şarj portu algılaması bulunmaz. Doğrudan PC bağlantısında CC ve USB izinleri doğrulanmadan yüksek yükleri açmayın. USB üzerinden geri besleme ve takma sırasını inceleyin.
- [27 kesinti örneğinde](power.txt) 5V_SYS önce 4,60 V, ESR 20 mΩ kabul edildi. Etkin 33 µF ve 1,8 A yükte 5/10/20 µs kesinti için taban 4,291 / 4,019 / 3,473 V. 22 µF ve 20 µs örneğinde 2,928 V. Bu tepe yükler, özellikle geçiş ve dış aksesuar duyarlılığı içindir. Dock'un desteklediği sürekli akım olarak yorumlanamaz. [Klasik geçiş hesabının](transient.txt) 1,11 A, 1,75 A ve ideal kaynak örnekleri doğrudan Core içindir.
- [TPS61169](../../docs/reference/tps61169.pdf) ve [Startek V1.2](../../docs/reference/KD040WXFID017_spec_v1.2.pdf) için tam görevde nominal akım 204 mV / 5,62 Ω = **36,30 mA**. Eski 5,1 Ω nominal 40 mA idi. R409 [0603WAF562KT5E](https://www.lcsc.com/product-detail/C407516.html) ±%1 seçildi. 25 °C ve üstünde verilen 188–220 mV geri besleme ve başlangıç toleranslarıyla 33,12–39,54 mA hesaplanır. [Uniroyal 0603 sıcaklık katsayısıyla](../../docs/reference/uniroyal_thick_film_0603W.pdf) −200 ppm/K yönünde 60 K değişimde üst örnek 40,02 mA. Soğukta, yaşlanmada ve sürücü sapmasında mutlaka ölçün. Üretici 40 mA üzerinin ömrü kısaltabileceğini bildiriyor. 40 mA burada ömür için proje hedefidir. D401 ters gerilim anma değeri ile sürücünün açık LED koruma üst noktası arasında yalnız 1 V var. Açık devreyi panel yerine test yüküyle deneyin. Gerilim sönmeden FPC'yi takmayın.

![33 µF ve 1,8 A besleme geçişi örneği](transfer.svg)

### Dönüştürücü simülasyonu

[TI anahtarlamalı modelleri ile koşular](buck.txt) aynı Core üzerinde başlatma, küçük ve büyük yük adımı ile yük bırakmayı araştırır. [TPS62130 modeli](https://www.ti.com/lit/zip/slvm436) değişmeden kullanılır. [TLV62569 modeli](https://www.ti.com/lit/zip/slvmbw3) için önceki aracın ngspice uyumluluk düzeltmesinde ikinci kez aynı düğümü süren bir invertör çıkartılmıştır. Referans devreyle fark, çökme düzeltme çarpanları ve varsayımlar raporda gösterilir. S1–S4, ESP çalışma aralığına odaklanır. PHY aralığı ayrıca yazılır. Bütün eşiklerin aynı anda karşılandığı sonucu çıkarılmamalıdır.

| Senaryo | Sonuç ve sınırlar |
|---|---|
| [3V3 dalga şekli](buck-3v3.png) | 4,13 / 5,00 / 5,50 V dönüştürücü girişlerinde üç senaryo. C5 için +403 mA adımıyla düzeltilmiş minimum 3,282–3,283 V. 0,30 → 1,31 A adımında 3,251–3,254 V, bırakmada 3,340–3,342 V |
| [HP dönüştürücüsü](buck-vdd_hp.png) | +0,96 A adımı ve bırakmada 1,181–1,233 V. P4 Tablo 5-2 çalışma aralığı 0,99–1,30 V. Yonganın çalışma anında FB_DCDC trim etkisi modelde yok |
| [TPS62130 referansı](buck-sheet-tps.png) | TI grafiğinden okunan 170 mV düşüş yerine modelde 84,9 mV. Kullanılan 2,00 ve 1,55 düzeltme katsayıları tahmin. Grafikler ham simülasyonu, metin düzeltilmiş sonuçları gösterir |
| [TLV62569 referansı](buck-sheet.png) | Veri sayfasındaki örneklerle kıyaslanan ölçütler arasında en yüksek fark %29. Silikon toleranslarını temsil etmez |

Kötümser bir duyarlılık hesabında 3,211 V alt statik örnekten 51 mV çökme ve U7 üzerindeki yaklaşık 1,5 mV bakır düşümü çıkarılınca 3,159 V kalır. PHY alt sınırına pay yaklaşık 24 mV olur. Üst uçta 3,412 V + 40 mV yaklaşık 3,452 V verir ve üst sınıra 13 mV kalır. Bu hesap farklı koşulları birleştirir. **Her iki yönde de U7 uçlarında ölçüm şart.** Ayrı 45 koşuluk kapasitör taraması, akım açığı daha uzun sürerse bu payın tüketilebildiğini gösteriyor. SPICE koşuları devam ederken Core'da yalnız R409'un değeri değişti. U4/U13 modellerinde LED sürücüsü sabit bir yük bütçesiyle temsil edildiği için netlistleri etkilenmedi.

## 4 · Alan, ısı ve kasa

[openEMS sonuçları](em.txt) Core üzerindeki iki yerel geçişi kapsıyor. 1 GHz'e kadar en yüksek diferansiyel yansıma DSI D1 için −25,4 dB, Ethernet TX için −23,2 dB. 2,5 GHz'e kadar sırasıyla −18,5 ve −17,2 dB. [DSI frekans tablosu](dsi-d1-inner.csv) ve [Ethernet tablosu](eth-tx-via.csv) diferansiyel iletim, ortak moda dönüşüm ve gecikmeyi içerir. Çözücü küçük zaman adımı ve sekiz kullanılmayan bakır kutu uyarısı verdi. Çözüm kayıpsız ve sonlandırmalar ideal. Başlangıç geometrisiyle son bakır kesitleri ve vialar karşılaştırıldı. DSI kesitinde varsayılan alt maske poligonu farkı 0,000001 mm²'den azdı. Son R409 değişikliği paket ve bakırı değiştirmedi. Bütün kablo, komponent, konnektör ve anten etkileri için saha ölçümü gerekir.

| Isı modeli | Core'da kayıp | PCB ortalaması / en sıcak nokta | Panel | Arka / ön yüz |
|---|---|---|---|---|
| [Örnek çalışma](thermal.txt) · [harita](thermal.png) | 1,34 W | +27 / +30 °C | +19 °C | +15 / +18 °C |
| [Sürekli yüksek yük](thermal-stress.txt) · [harita](thermal-stress.png) | 2,65 W | +46 / +52 °C | +28 °C | +24 / +26 °C |

Tablo oda sıcaklığına göre artışları verir. Haritaların renkleri kendi iç hava referansına göre ölçeklenir. 0,25 mm ağ, kapalı gövdede durgun hava, her yüzde 5 W/(m²·K), iletken bakır ve basitleştirilmiş panel/gövde modeli kullanıldı. Panel her iki durumda 40 mA ve 0,84 W ile ihtiyatlı tutuldu. Yüksek senaryoda P4 0,90 W, C5 0,75 W sürekli kayıp kabulü var. 40 °C ortamda +52 °C örneği kart üzerinde yaklaşık 92 °C demektir. Bu bir kullanım sıcaklığı onayı sağlamaz. Yonga bağlantı noktası sıcaklığı, Dock'un hava akışını kesmesi ve güneş yükü dahil değildir. [Ayrı parça ısı hesabı](power.txt) farklı referans kartlarına aittir. Bu sayıları harita üstüne doğrudan eklemeyin.

[STEP tabanlı modelde](mechanical.txt) Core panel boşluğu 0,50 mm, geniş şerit altında 0,37 mm. On iki Core parçası ve Dock'taki eksik bazı modeller yaklaşık gövdelerle temsil edildi. Önceki çekmece ile alttaki C101 yaklaşık 2,89 mm³ çakışıyordu. 1,9 mm cep açıldı. [Yeni çekmece](../../mechanical/dock/maratus-rev-c-drawer.stl) ve güncel kartlarla nominal çakışma kalmadı. Gerçek lehim, malzeme çekmesi, vida başı, konnektör toleransı, FPC katı ve kablo kuvveti ayrıca sınanmalı.

## 5 · Sekiz telli takım

Taban J3 üstten 1 numara (24,2 · 21,0) mm, 8 numara (24,2 · 7,0) mm. Aşağıdaki temas kartı koordinatları yay yüzüne bakarken geçerlidir. Lehim yüzünde yön aynalanır. PHR-8 gövde ve tel kesitine uygun terminaller kullanın. [JST PH](../../docs/reference/jst_ePH.pdf) 2 A değerini AWG24 için verir. [BAT Wireless yayı](../../docs/reference/batwireless_BWCD-L5.0W2.0H2.5.pdf) 1,5 A anma değerindedir. Kabloyu büküm ve çekme emniyetiyle gerçek kasada boylandırın.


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

- 1 ve 2 yalnız Core VIN'de birleşir. 3 ve 6 ayrı GND dönüşleridir. 4–5 ve 7–8 için ayrı 100 Ω bükümlü çift kullanın. Konnektörlerde bükümsüz kısmı kısa tutun.
- a1, a4, a7, a10, b3, b8 ve b10 GND. P204 → b4 üzerindeki 1 kΩ kimlik ile Core 10 kΩ çekmesi yaklaşık 0,30 V üretir. Kimlik, doğru oturma ve güç izni ayrı kontrol edilir.
- a8, a9, b5, b6, b7 ve b9 boştur. b9 aksesuar çıkışını Dock'a taşımayın. Temas oturmadan güç ucunun komşu sinyal hedefine değemeyeceğini kontrol edin.

## 6 · İlk açılış ve ölçüm sırası

Her testte kart seri numarası, bileşen lotu, yazılım sürümü, ortam, kaynak modeli, kablo, fiş yönü ve ölçüm düzeneğini saklayın. En kötü dalga kaydını, reset sebebini ve trafik hata sayaçlarını birlikte arşivleyin.

1. **Enerjisiz kontrol.** J1 kılavuzları, U1/U4/U6 yönleri, açık pedler ve via dolgusu, J2 şablonu, DNP ve arkadaki elle dizilecek parçaları mikroskopta kontrol edin. [Hirose FH34](../../docs/reference/hirose_fh34.pdf) için Core J2 gövde merkezi CPL'de X 37,31 ve Y −48,915 mm, açı 180°. Yirmi adet 0,25 × 0,65 mm pasta açıklığını teyit edin. [İki şeritli panel çizimine](../../docs/reference/KD040WXFID017_2lane_mipi.pdf) göre panel pini = 21 − J2 pini varsayımı var. Enerjiden önce adaptörle J2.17 → panel 4 LEDA, J2.19 → panel 2 LEDK, J2.14 → panel 7 IOVCC sürekliliğini ölçün. Ters bağlantı paneli bozabilir.
2. **Panelsiz Core.** Akım sınırlı 5 V ile TP104'e göre TP101 5V_SYS, TP102 3V3, TP201 HP, TP202 FLASH, TP203 PSRAM, TP204 MIPI ve TP206 / TP301 EN izlerini kaydedin. [P4](../../docs/reference/esp32-p4_datasheet_en.pdf) ve [C5](../../docs/reference/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf) beslemeleri kararlı olduktan sonra EN için en az 50 µs bırakın. Reset düşük süresi P4 için en az 1 ms, C5 için 50 µs. TP207 ve TP208 strap seviyelerini açılışta ve programlama sonrasında inceleyin.
3. **C5 ve anten.** Onaylanmış çift bant anteni takın. [SDMMC slot 1](https://docs.espressif.com/projects/esp-idf/en/stable/esp32p4/api-reference/peripherals/sdmmc_host.html) ve [C5 SDIO](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c5/schematic-checklist.html#sdio) ile saat hızını kademeli artırın. 2,4 ve 5 GHz TX, RX, yeniden bağlantı ve SDIO CRC sayaçlarını izleyin. Kasa kapalı ve Dock takılı durumları karşılaştırın.
4. **Dock tek başına.** Önce Core olmadan ayrı yüklerle J3.1 ve J3.2'yi deneyin. İki Type-C yönü, varsayılan, 1,5 A, 3 A, SDP, DCP, CDP ve açık D± durumlarını yürütün. J1 VIN, C115 VSAFE, U5 çıkışı, U1.7, U4.4, U4.10 ve PATH_EN sırasını ölçün. Akım izni yoksa yaylarda besleme bulunmamalı. Canlı kablo, hızlı tekrar takma, düşük giriş ve kaynak çökmesinde aşırı gerilim ve ters akımı kaydedin.
5. **PHY ve kablo.** [IP101G R01 Tablo 14](https://docs.wiznet.io/img/products/w7500/overview/IP101G_DS_R01_20121224.pdf#page=58) uyarınca GPIO51 düşükken güçlerin en az 11 ms, 25 MHz X1 saatinin 10 ms kararlı olması ve resetin en az 10 ms düşük kalması gerekir. Strap kurulum 10 µs, tutma 2,63 ms. İlk yönetim işlemine en az 10 ms pay bırakın. Adres 1 ve GPIO50 girişinde 50 MHz doğrulayın. 10/100 Mbit/s, çift yönlü trafik, farklı switch ve kablolar, CRC ve yeniden anlaşmayı inceleyin.
6. **Ekran ve ses.** Beslemeleri ve reset sırasını doğruladıktan sonra DSI test desenlerini düşük ışıkta başlatın. R409 üstünden akım, D401 ters tepe ve açık LED kapanmasını ölçün. 40 mA ömür hedefini soğukta ve sıcakta sınayın. Buzzer 4 kHz ve %50 görevdeyken 5V_SYS ve arka ışık dalgalanmasını kontrol edin.
7. **En ağır eşzamanlı yük.** Kısa yaylı prob toprağıyla C301/C302, U7.13 ve U7.31 yanları, TP206 ve TP301'i izleyin. Önce 3,135 V altına ve 3,465 V üstüne tetikleyin. ESP uçlarını 3,0–3,6 V ile ayrıca kontrol edin. Tam bant kaydını ve bant sınırlı ripple kaydını ayırın. Aynı olayda 5V_SYS, iki kol akımı, kaynak seçimi ve reset nedenini eşleyin. GPIO17'nin filtreli ADC'si hızlı düşmeleri göremez.
8. **Temas ve iki besleme.** Akım sınırlı düzende yavaş oturtma, tek yay, tek GND, dengesiz direnç, kaynakların iki takma sırası ve iki çıkarma sırasını deneyin. Host VBUS'a geri akım, EN darbesi, kısmi güçlenme, tekrarlı açılış veya hasar varsa tasarımı durdurun. Bir temas arızasında güvenli kapanmayı, sağlıklı takmada kesintisiz ve hatasız çalışmayı hedefleyin.
9. **Isı ve EMC.** En yüksek hedef ortamda kasa kapalı, Dock takılı ve ayrı halde termal kararlılığa kadar çalıştırın. U1, U2, U4, U6, U7, U8, U13, bobinler, kontaklar, panel ve erişilebilir yüzeyleri ölçün. Bileşen sınırlarını ilgili paket ve revizyona göre karşılaştırın. USB, RJ45, yaylar ve tuş için ESD, Ethernet ortak mod, anahtarlama harmonikleri ve radyo ön uygunluk testlerini planlayın.

### Osiloskop kayıtlarını değerlendirme

[Ölçüm aracı](../../tools/revc_scope.py) yalnız kararlı çalışmayı içeren, başlangıç ve kapanıştan kırpılmış CSV bekler. İlk satırda `time_s` ile birlikte kaydedilen kanallardan bir veya daha fazlası olmalı. Kabul edilen gerilim adları `p4_v`, `c5_v`, `phy13_v`, `phy31_v`, `dock_vin_v` ve `vsafe_v`. Zaman saniye, gerilim volt, ondalık işareti nokta, sütun ayracı virgüldür. Kanal isimleri doğrudan ilgili elemanın besleme ayağını ifade eder.

```sh
python3 tools/revc_scope.py kayit.csv
```

Her kanalın alt ve üst değeriyle birlikte limit dışı örnek sayısı, bitişik örnek grubu sayısı ve en uzun gözlenen süre yazılır. Limit dışı örnek varsa çıkış kodu 1'dir. Tek örnek için süre sıfır yazılır, daha kısa darbeler kaçabilir. Gerçek reset kararını EN ve olay kaydıyla doğrulayın. VSAFE için alt limit sadece U5 giriş sınırıdır. TPS2553 ve 3V3 regülasyonunu ayrıca ölçün. [Araç testi](scope-selftest.txt) sentetik veriyle yapıldı.

## Üretim ve tekrarlama

[Üretim belgeleri ve komutlar](../../README.md) · [Yedi kritik parçanın tedarik gözlemi](sourcing.csv) · [Yerel kaynak belgeleri](../../docs/reference)

JLCPCB ürün sayfasındaki durum stok adedi ve rezervasyon anlamına gelmez. U6 [TPS259531DSGR](https://jlcpcb.com/partdetail/TexasInstruments-TPS259531DSGR/C2155674) dahil kesin BOM adedi ve teslimatla yeniden sorgulanmalı. Gerber, delik, CPL, maske ve pasta dosyaları önizlemedir. Alt yüz el dizgisi, yay jig'i, U6 EP lehimi, USB-C konum delikleri ve via-in-pad işlemi için üreticiden DFM isteyin. Bu incelemede hızlı dijital işlem topluca, ağır analizler kendi komutlarıyla ayrı ayrı çalıştırıldı. [PCB dosya özetlerini](boards.sha256) depo kökünden `sha256sum -c reports/rev-c/boards.sha256` ile karşılaştırın.
