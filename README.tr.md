# Recording Space Preflight

[English](README.md) · Sürüm 0.1.0 (alfa)

Uzun ekran kaydına başlamadan önce **ne kadar boş disk alanı gerekebileceğini**
tahmin eden, ek Python bağımlılığı olmayan küçük bir araç. Disk alanı azaldığında
kayıt kesilebilir veya performans sorunları yaşanabilir. Kayıt klasörü de C:
dışında bir sürücüde olabilir. Benzer koşullarda hazırlanan kısa bir örnek,
videoyu açmaya veya göndermeye gerek kalmadan yaklaşık kapasiteyi gösterir.

Araç **salt okunurdur**. Örnek dosyanın yalnızca boyutunu ve istenirse mevcut
hedef klasörün boş alanını sorgular. Kayıt yapmaz; dosya içeriğini okumaz,
onarmaz, silmez veya taşımaz.

## Hızlı başlangıç

Python 3.9 veya daha yeni bir sürüm gerekir. Arşivi açıp proje klasöründe
`python -m recording_space_preflight --help` çalıştırın. Windows'ta
`python` yerine `py -3`, macOS/Linux'ta `python3` kullanmak gerekebilir.

1. Hedef kayıtla aynı kodlayıcı, çözünürlük, kare hızı, ses ayarı ve benzer
   ekran hareketiyle kısa bir örnek kaydedin.
2. Dosyanın gerçek süresini oynatıcıdan veya dosya özelliklerinden öğrenin.
   Örnek yeterince temsil edici olmalı: örneğin 60–120 saniye.
3. Kaydın gerçekten yazılacağı klasörü (mutlaka C: değil) kullanın veya
   oradaki mevcut boş alanı bayt olarak elle girin.

**Gerçek hedef örneği (Windows PowerShell):**

```powershell
py -3 -m recording_space_preflight --sample-file "C:\Users\Example\Videos\sample.mp4" --sample-seconds 60 --minutes 45 --dest "D:\Recordings" --lang tr
```

Yollar örnektir; kendi mevcut dosyanız ve klasörünüzle değiştirin. Boşluklu
yolları tırnak içine alın. macOS/Linux'ta kendi işletim sisteminizin
yol yazımını kullanın.

**Elle girilen, tekrarlanabilir örnek (her işletim sistemi):**

```sh
python -m recording_space_preflight --sample-bytes 8388608 --sample-seconds 60 --minutes 45 --free-bytes 2147483648 --reserve-mib 0 --lang tr
```

Bu yapay örnekte 60 saniyelik 8 MiB dosya ile 45 dakikalık kayıt için tahmini
çıktı 360 MiB, varsayılan %25 ek pay 90 MiB, sıfır rezerv kullanıldığında
gerekli boş alan 450 MiB olur. Olağan çalıştırmada buna ayrıca
**varsayılan 1024 MiB boş alan rezervi** eklenir; `--reserve-mib` ile
değiştirilebilir. Seçilen pay bir planlama aracıdır, her cihaz veya uygulama
için garanti değildir.

### İsteğe bağlı yerel kurulum

Yukarıdaki modül komutu için yalnızca Python gerekir. Ortamda setuptools
>=77 (bazı sürümlerde wheel de) varsa, tercihen bir sanal ortamda
`python -m pip install --no-build-isolation .` ile komut kurulabilir.
Ardından `recording-space-preflight --help` çalıştırılabilir. Çalışma
zamanında başka Python paketi gerekmez. Paket deposunda yayımlandığı iddia
edilmez.

## Seçenekler ve çıktı

| Girdi | Açıklama |
| --- | --- |
| `--sample-file PATH` / `--sample-bytes N` | Mevcut örneğin boyutu veya elle girilen bayt sayısı (biri) |
| `--sample-seconds N` | Örneğin gerçek süresi (pozitif tam saniye) |
| `--target-seconds N` / `--minutes N` | Planlanan süre (biri, pozitif tam sayı) |
| `--dest DIR` / `--free-bytes N` | Mevcut hedef klasörün ölçülen alanı veya elle girilen boş bayt (biri) |
| `--margin-percent N` | Negatif olmayan ek yüzde (varsayılan 25) |
| `--reserve-mib N` | Negatif olmayan ek rezerv (varsayılan 1024 MiB) |
| `--lang en\|tr` | Rapor dili (varsayılan İngilizce); komut sözdizimi ve yardım İngilizcedir. |
| `--json` | Yol içermeyen, sürüm 1 şemalı sayısal rapor |

Ayraç, ondalık bölüm veya birim eki olmayan tam sayı girin. 1 MiB =
1.048.576 bayttır. Sayısal komut girdileri en fazla 19 basamaklı olabilir.

Çıktı ve ek yüzde tam bayta **yukarı** yuvarlanır:

```text
tahmini_çıktı  = yukarı_yuvarla(örnek_bayt × hedef_saniye / örnek_saniye)
ek_pay         = yukarı_yuvarla(tahmini_çıktı × ek_yüzde / 100)
gerekli_alan   = tahmini_çıktı + ek_pay + rezerv_bayt
alan_açığı     = en_büyük(0, gerekli_alan - boş_bayt)
```

Çıkış kodları: **0** tahmine göre yeterli alan (rezerv dahil); **1**
tahmini alan açığı; **2** geçersiz girdi veya okunamayan yol.
`--json` raporu `schema_version: 1`, bayt/saniye cinsinden sayısal alanları,
`fits_estimate` mantıksal değerini ve `free_space_source` olarak
`measured` (ölçülen) veya `manual` (elle girilen) bilgisini içerir.
Geçersiz girdi başarılı bir rapor üretmez. Rapor dili JSON alanlarını
değiştirmez.

Başarılı raporda açık dosya yolu, adı veya cihaz kimliği bulunmaz. Sayısal
bilgiler yine de kişisel ayrıntıları açığa çıkarabilir; paylaşmadan önce
kontrol edin. Araç ağ isteği veya telemetri göndermez.

## Sınırları

- Yaklaşık bir kapasite hesabıdır. Kayıt kalitesini veya kaydın tamamlanacağını
  garanti etmez. İçerik, değişken bit hızı, ayarlar ve başka işlemler
  gerçek ihtiyacı değiştirebilir.
- Yalnızca bir hedefin o andaki boş alanını denetler. Geçici dosyalar başka
  diske yazılabilir. Dosya sistemi boyut sınırını, kotaları, izinleri,
  bulut eşitlemeyi ve kayıt uygulamasının süre sınırını denetlemez.
- İçeriği incelemez; sesin veya görüntünün sağlamlığını, kare düşüşünü,
  takılmayı veya erken bitiş nedenini belirleyemez.
- Elle girilen değer doğru kabul edilir. Seçilen klasörün gerçekten
  kayıt hedefi olup olmadığını araç bilemez.
- Özgün kayıtları ve yedekleri koruyun. Alan açığı varsa önce hedefi ve
  mevcut boş alanı kontrol edin; ayrım yapmadan dosya silmeyin.

## Test ve katkı

```sh
python -m unittest discover -s tests -v
```

Testler yapay sayılar ve geçici örnek dosyalar kullanır. Önerilen GitHub Actions
iş akışı yayımlanan depoda etkinleştirilirse Windows, Linux ve macOS üzerinde
çalışır. Kaynak arşivi, GitHub'da testlerin çalıştırıldığı anlamına gelmez.
[Katkı](CONTRIBUTING.md) ve [Güvenlik](SECURITY.md) belgelerine bakın.

## Lisans

MIT. [LICENSE](LICENSE).
