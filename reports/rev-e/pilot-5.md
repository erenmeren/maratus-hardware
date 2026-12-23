# Maratus E2 • Beş takımın üretim kontrolü

**Üreticiye teklif ve CAM incelemesi için verilecek dosya** `out/fab/maratus-rev-e2-5sets.zip`. Beş Core E2, beş Dock tabanı E ve elle dizilecek beş temas kartı E. [İmalat talimatı](FABRICATION.md) ve [Türkçe notlar](CAM.md) bu siparişe göre hazırlandı. Üreticiden teyit alınmadan üretime geçilmemeli.

## 1. Siparişin içeriği

| Tekil kart | Son adet | Her kartta SMT | Toplam SMT | Sonraki işlem |
|---|---:|---|---:|---|
| Core | 5 | 234 ön | 1.170 | Arka D703 ve SW701, 20 P1 hedefi |
| Dock tabanı | 5 | 32 ön, 16 arka | 240 | J2 ve J3 |
| Temas | 5 | Yok | 0 | 14 yay, R101, 8 kablo ucu |

- Arşivi açın. Her iş için yalnız o kartın Gerber ZIP dosyası kullanılır. İki dizgi işinde BOM ve CPL tek kartlık kalmalı. Birim listelerini tekrar beşle çarpmayın. [JLCPCB](https://jlcpcb.com/help/article/common-pcba-after-sales-issues-and-faq) taşıma kenarlarıyla asgari işleme boyutuna ulaşabiliyor. Taban için 46,2 × 25,0 mm bitmiş ölçüyü ve toplam beş adedi yazılı teyit edin.
- Kart başına `.d356` dosyasını üreticiye elektriksel karşılaştırma için verin. Test sonucu 15/15 isteniyor. `pin-reference.csv` tablosundaki 51 işaretin koordinatları yukarıdan bakışla ve CPL ile aynı eksendedir. Arka yüzden görüntülendiğinde işaretleri yalnız bir kez aynalayın. USB-C için A1, diğer satırlarda 1 numaralı ped işaretlenir. Her diyotta pin 1 katot olmayabilir. Özellikle D3 ve U7 yönlerini paket çizimiyle karşılaştırın.
- Core'da U1 için 5 adet ESP32-P4NRW32X, R111/R113 için toplam 10 adet ERA-2VEB2262X ve R120 için 5 adet TNPW040210K1BYTD gerekir. [Katalog kaydı](sourcing.csv) bunları stok dışı gösteriyor. R709 için 5 adet TNPW04023K92BEED kullanılır. Adetler fire ve besleyici payını içermez. Üretici revizyonu, makara etiketi ve alternatifleri önceden onaylanmalı.
- [Elle takılan malzemeler](manual.csv) beş takımda toplam 100 düz hedef, 70 yay, 5 PHR-8 gövde, 40 krimp terminali ve 40 iletken gerektirir. Kablo boyu, kesiti ve temas basıncı gerçek gövdede belirlenmeli. Her kartuşta altı konum boş. Kablo sırası ve yön için [temas haritası](contact-map.svg) ile [ilk enerji planını](../../docs/rev-e-bringup.md) uygulayın.

## 2. Üretim öncesi karar

- [ ] Üretici yığını, empedans kuponu, dolgu ve bakır kapama, 0,20 mm pedler, 0201, panel çizimi ve taşıyıcıdan ayırmayı onayladı. Altı kısa P4 güç çıkışı ve [V8 için 11,32 mm yol](layout.txt) ayrıca incelendi. 10 mm proje hedefi aşılıyor.
- [ ] Dizgi önizlemesi ve yön kontrol edildi. Core R314, R315 ve R508 boş. Şablon 820 ön açıklık içeriyor. J4'ün ağzı kartın sağ kenarına bakıyor. Dock tabanı iki yüz seçildi. Gerçek tedarik planı teyit edildi.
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
| 1,5 A ve 3 A kaynak, VIN/VSAFE tepesi, parlaklık sınırı | | | | | |
| Işık çizgisi J4 uç sırası, 5 V, veri, kısa devre, akım sınırı | | | | | |
| Ethernet, RMII, ekran, VDD_FLASH ve ısıl yük | | | | | |

## 4. Gerber doğrulaması

[Ham kontrol sonucu](cam-5.txt) • [Kod](../../tools/reve_cam.py) • [Şema ve kart özetleri](boards.sha256)

Bağlantılar gerçek Gerber poligonlarından yeniden oluşturuldu. Delikler bakırdan çıkarıldı. Yalnız metalize deliklerin kenarına değen bakır katmanlar elektriksel olarak birleştirildi. Elde edilen bağlantı grupları KiCad IPC-D-356A koordinatları ve şema pinleriyle karşılaştırıldı. Core BZ701'in iki boş mekanik pedi [çizimin ikinci sayfasında](../../docs/reference/cmt-8504-100-smt.pdf#page=2) tanımlı. Testte bir açık ve bir kısa devre senaryosu yalnız IPC kopyalarına uygulandı.

Bu kontrol nominal çizim geometrisini değerlendirir. Gerçek kaplama, üretim toleransları, dizgi makinesinin yön tanımları ve ürünün yük altındaki davranışı üretici ve numune doğrulaması gerektirir. Pasta örtüşmesi lehim hacmi veya baskı kalitesi ölçümü değildir. [Ölçüm sırası ve sınırlar](../../docs/rev-e-bringup.md) geçerlidir.

KiCad 10 ile tam E2 paketi üretildikten sonra isteğe bağlı bağımsız kontrolü çalıştırın. Dosyalar yerel `out/fab` dizinine yazılır.

```sh
uv run --no-project --with gerbonara==1.6.3 --with shapely==2.2.0 python tools/reve_cam.py
```
