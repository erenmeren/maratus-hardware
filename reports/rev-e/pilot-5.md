# Maratus • Beş takımın üretim kontrolü

**Üreticiye teklif ve CAM incelemesi için verilecek dosya** `out/fab/maratus-rev-e8-5sets.zip`. Beş Core ve beş Dock levhası (her levhada bir taban ve bir temas kartı): Core E5, taban ve temas kartı E8. [İmalat talimatı](FABRICATION.md) ve [Türkçe notlar](CAM.md) bu siparişe göre hazırlandı. Üreticiden teyit alınmadan üretime geçilmemeli.

## 1. Siparişin içeriği

| Tekil kart | Son adet | Her kartta SMT | Toplam SMT | Sonraki işlem |
|---|---:|---|---:|---|
| Core | 5 | 232 ön | 1.160 | Arka D703, SW701 ve P1 soketi |
| Dock levhası (taban ve temas kartı) | 5 | 53 üst | 265 | Köprülerden ayırın, kenarı eğeleyin; J2, J3, J1K, P1K elle |

- Arşivi açın. Her iş için yalnız o işin Gerber ZIP dosyası kullanılır. İki dizgi işinde BOM ve CPL bir Core ve bir levha içindir. Birim listelerini tekrar beşle çarpmayın. [JLCPCB](https://jlcpcb.com/help/article/common-pcba-after-sales-issues-and-faq) taşıma kenarlarıyla asgari işleme boyutuna ulaşabiliyor. Levha için 82,6 × 71,7 mm bitmiş ölçüyü ve toplam beş adedi yazılı teyit edin.
- İş başına `.d356` dosyasını üreticiye elektriksel karşılaştırma için verin. Test sonucu 10/10 (beş Core, beş levha) isteniyor. `pin-reference.csv` tablosundaki 44 işaretin koordinatları yukarıdan bakışla ve CPL ile aynı eksendedir. Arka yüzden görüntülendiğinde işaretleri yalnız bir kez aynalayın. USB-C için A1, diğer satırlarda 1 numaralı ped işaretlenir. Her diyotta pin 1 katot olmayabilir. Özellikle U7 ve Q3 yönlerini paket çizimiyle karşılaştırın.
- Core'da U1 için 5 adet ESP32-P4NRW32X, R111/R113 için toplam 10 adet ERA-2VEB2262X ve R120 için 5 adet TNPW040210K1BYTD, temas kartında U3 için 5 adet TPS3700DSER gerekir. [Katalog kaydı](sourcing.csv) bunları stok dışı gösteriyor. R709 için 5 adet TNPW04023K92BEED kullanılır. Adetler fire ve besleyici payını içermez. Üretici revizyonu, makara etiketi ve alternatifleri önceden onaylanmalı.
- [Elle takılan malzemeler](manual.csv) beş takımda 5 soket (KH-2.54FH-2X12P-H5.0), 5 başlık (PZ254V-12-24P), 10 PH başlık, 5 RJ45, 5 hazır kablo ve küçük parçalar gerektirir. Kablo sırası için [ilk enerji planını](../../docs/rev-e-bringup.md) uygulayın.

## 2. Üretim öncesi karar

- [ ] Üretici yığını, empedans kuponu, dolgu ve bakır kapama, 0,20 mm pedler, 0201, panel çizimi ve taşıyıcıdan ayırmayı onayladı. Altı kısa P4 güç çıkışı ve [V8 için 11,32 mm yol](layout.txt) ayrıca incelendi. 10 mm proje hedefi aşılıyor.
- [ ] Dizgi önizlemesi ve yön kontrol edildi. Core R314, R315 ve R508 boş. Şablon 842 ön açıklık içeriyor. Dock levhasında yalnız üst yüz seçildi. Gerçek tedarik planı teyit edildi.
- [ ] Üretici ilk kartı ayırabiliyorsa kalan dördünden önce AOI, röntgen ve mümkünse işlev testi yapıldı. Bu seçenek yoksa beş kartın aynı tasarım veya dizgi hatasını paylaşabileceği kabul edildi.

## 3. Teslimde her takım için ayrı kayıt

Hiçbir fiziksel test henüz tamamlanmadı. Her sütuna ölçüm dosyasını ve sonucu kaydedin. Herhangi bir anormallikte aynı aşamayı diğer kartlara uygulamadan önce nedenini bulun.

| Kontrol | 01 | 02 | 03 | 04 | 05 |
|---|---|---|---|---|---|
| Seri no, PCB elektrik testi, U1/U2 işaretleri ve AOI | | | | | |
| Enerjisiz polarite, kısa devre, J3–J1, ters takma | | | | | |
| Akım sınırlı ilk açılış, U17 ve P4 güç sırası | | | | | |
| P4 ve C5 yükleme, SDIO, Wi-Fi, reset | | | | | |
| USB iki yön, Dock takılıyken kablo çıkarma ve geri akım | | | | | |
| 9 V PD adaptörde tam yük, 5 V kaynakta kapalı kalma, VBUS_9V/5V_DOCK/5V_LED tepesi | | | | | |
| 24 pinin takma kuvveti, kilit vidası, kablo bağı, tıpalar | | | | | |
| Işık çizgisi, temas kartı J2 uç sırası, 5 V, veri, kısa devre, akım sınırı, 2 saat sonra sıcaklık | | | | | |
| Hoparlör lehimi, ses seviyesi ve akımı, hava odası | | | | | |
| Ethernet, RMII, ekran, VDD_FLASH ve ısıl yük | | | | | |

## 4. Gerber doğrulaması

[Ham kontrol sonucu](cam-5.txt) • [Kod](../../tools/reve_cam.py) • [Şema ve kart özetleri](boards.sha256)

Bağlantılar gerçek Gerber poligonlarından yeniden oluşturuldu. Delikler bakırdan çıkarıldı. Yalnız metalize deliklerin kenarına değen bakır katmanlar elektriksel olarak birleştirildi. Elde edilen bağlantı grupları KiCad IPC-D-356A koordinatları ve şema pinleriyle karşılaştırıldı. Testte bir açık ve bir kısa devre senaryosu yalnız IPC kopyalarına uygulandı.

Bu kontrol nominal çizim geometrisini değerlendirir. Gerçek kaplama, üretim toleransları, dizgi makinesinin yön tanımları ve ürünün yük altındaki davranışı üretici ve numune doğrulaması gerektirir. Pasta örtüşmesi lehim hacmi veya baskı kalitesi ölçümü değildir. [Ölçüm sırası ve sınırlar](../../docs/rev-e-bringup.md) geçerlidir.

KiCad 10 ile tam paket üretildikten sonra isteğe bağlı bağımsız kontrolü çalıştırın. Dosyalar yerel `out/fab` dizinine yazılır.

```sh
uv run --no-project --with gerbonara==1.6.3 --with shapely==2.2.0 python tools/reve_cam.py
```
