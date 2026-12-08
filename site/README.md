# Akademik İçgörü — sitenin depodaki kopyası

Bu klasör, ekibin yayındaki sitesinin (https://akademik-icgoru.vercel.app) depoda çalışan kopyasıdır.

- **Ön yüz** (`index.html`, dört CSS dosyası, üç JS dosyası, `variable-analysis.json`, `shap_kayit_ortalama.csv`) canlı siteden indirildi ve bayt bayt aynıdır. Bu dosyaları elle değiştirmeyin; canlı site güncellenirse yeniden indirin.
- **Arka uç** (`server/api.py`) canlı sitenin `/api/schema` ve `/api/predict` uçlarının yeniden yazılmış hâlidir. Tahminler `ml/` paketindeki `predict_batch` ile üretilir. Risk, kademe ve SHAP değerleri burada yeniden hesaplanmaz; modelin çıktısı olduğu gibi döner.
- **Yerel sunucu** (`serve.py`) yalnızca Python standart kütüphanesiyle çalışır. Sayfa dosyalarını ve iki API ucunu sunar.

## Çalıştırma

`ml/requirements.txt` içindeki sürümler Python 3.12 ister (daha yeni Python'a numpy 1.26.4 kurulmaz). Depo kökünden bir kez kurun:

```
uv venv .venv --python 3.12
uv pip install --python .venv\Scripts\python.exe -r ml/requirements.txt
```

Sonra çalıştırın:

```
.venv\Scripts\python.exe site/serve.py          # http://127.0.0.1:8000
.venv\Scripts\python.exe site/serve.py 8080     # başka bir port
```

Tarayıcıda `http://127.0.0.1:8000/?asama=donem1#genel-bakis` adresini açın.

Arka uç testleri: `python -m pytest site/server`

## Canlı siteyle karşılaştırma (2026-12-08)

- Bütün sayfa dosyaları canlı siteyle bayt bayt aynı.
- Yedi sayfanın metni aynı.
- `/api/schema` yanıtı aynı.
- `/api/predict` canlı siteyle aynı 49 istekle denendi; Örnek 3 ve 4 dışında hepsi aynı. Bu istekler şunları kapsadı:
  - örnek analiz,
  - tek öğrenci tahmini,
  - CSV yükleme ve CSV hata mesajları,
  - detay bağlantısı.
- Detay bağlantısı ile tek öğrenci tahmini tarayıcıda da denendi.

## Bilinen farklar

1. **Örnek 3 ve Örnek 4.** Bu iki sentetik profilin girdileri canlı sitenin sunucusunda duruyor ve dışarıdan okunamıyor. `server/examples.json` içindekiler bu iki satır için yaklaşık değerlerdir:

   | | Canlı site | Bu kopya |
   |---|---|---|
   | Örnek 3, 1. dönem sonu | %85 | %84,3 |
   | Örnek 4, 1. dönem sonu | %8,6 | %7,8 |
   | Örnek 3, dönem başı (listede Örnek 2) | %77,5 | %66,5 |
   | Örnek 4, dönem başı (listede Örnek 3) | %6 | %8,1 |

   Canlı çıktılardan girdileri geri bulmak için yapılan arama birebir sonuç vermedi. Ekipten gerçek kayıtlar gelince bu iki satırı değiştirin. Örnek 1 ve Örnek 2 birebir aynı çıktıyı verir.
2. **Detay bağlantıları.** Bağlantılar HMAC ile imzalanır. Canlı sitenin imza anahtarı bilinmediği için canlı siteden kopyalanan bir detay bağlantısı burada açılmaz; buradaki bağlantı da canlı sitede açılmaz. Bağlantıların sunucu yeniden başlayınca da geçerli kalması için anahtarı ortam değişkeniyle verin:

   ```
   RECEIPT_SECRET=uzun-rastgele-bir-değer python site/serve.py
   ```

   Anahtar verilmezse her açılışta yeni bir anahtar üretilir. Anahtarı depoya yazmayın.
3. **Yayın.** Vercel veya başka bir barındırma için ayar eklenmedi. Bu kopya yerelde çalıştırmak içindir.

## Veri

Site yalnızca sentetik örneklerle kullanılmalıdır. Gerçek öğrenci verisi girmeyin veya yüklemeyin (KVKK).
