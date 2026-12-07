# Üniversite Öğrencilerinde Okul Bırakma Riskinin Erken Tahmini

**Canlı araştırma uygulaması:** [Akademik İçgörü](https://akademik-icgoru.vercel.app/)

Uygulama iki CatBoost modelinin tahminlerini, öğrenci bazında SHAP katkılarını, model performansını ve etkileşimli veri seti analizini sunar. Yalnızca araştırma ve sentetik örneklerle kullanım içindir; gerçek öğrenci verisi yüklemeyin.

Bu depo, **TÜBİTAK 2209-A** başvurusu için hazırlanan erken uyarı projesinin kodunu içerir. Sistem, bir öğrencinin okulu bırakma olasılığını **dönem başında** (kayıt bilgileriyle) ve **1. dönem sonunda** (kayıt bilgileri ve 1. dönem akademik göstergeleriyle) tahmin eder; akademik danışmanların destek sunabileceği öğrencileri, riski neyin artırdığını açıklayarak listeler.

> **Önemli:** Bu sistem bir **karar destek aracıdır**. Öğrenciye ilişkin otomatik karar vermek ya da yaptırım uygulamak için tasarlanmamıştır. Ayrıntılar [`ml/docs/MODEL_KARTI.md`](ml/docs/MODEL_KARTI.md) dosyasındadır.

## Depo yapısı

```
└── ml/     # Veri hazırlama, model eğitimi, değerlendirme ve tahmin
```

| Klasör | İçerik | Sorumlu |
|---|---|---|
| [`ml/`](ml/README.md) | Veri analizi, ön işleme, model eğitimi/değerlendirmesi/optimizasyonu, açıklanabilirlik (SHAP), alt grup analizi, `predict` fonksiyonları | Burak Kalındamar |
**Web arayüzü:** Kaan Tokataş

**Danışman:** Araş. Gör. Simge Coşkun

Web uygulaması Vercel’de yayınlanır. Bu depo ML kodunu, eğitilmiş modelleri ve değerlendirme raporlarını içerir.

## Sonuçların özeti

| Aşama | Ne zaman | ROC-AUC (tekrarlı 5 katlı CV) |
|---|---|---|
| `kayit` | Dönem başı | 0,800 ± 0,016 |
| `donem1` | 1. dönem sonu | 0,925 ± 0,011 |

Veri: UCI *Predict Students' Dropout and Academic Success* (3630 öğrenci, Dropout/Graduate). Yöntem, tüm sonuçlar, alt grup bulguları ve sınırlılıklar model kartında yer alır. Özellikle burslu ve genç öğrencilerde modelin yakalama oranı düşüktür; bu, arayüzde ve kullanımda dikkate alınmalıdır.

## Sunumda demo

1. **Genel Bakış** ekranında dönem başı ve 1. dönem sonu modellerinin ne zaman kullanıldığını gösterin.
2. **Tek Öğrenci Tahmini** ekranındaki hazır sentetik profille risk tahmini oluşturun. Sonuçtaki SHAP katkılarından bir örnek gösterin.
3. **Model Performansı** ekranında iki aşamanın ROC-AUC sonuçlarını karşılaştırın. Veri setinin tek bir Portekiz kurumundan geldiğini ve SHAP katkılarının nedensellik göstermediğini belirtin.

## Yerelde örnek tahmin

Bağımlılıkları `pip install -r ml/requirements.txt` ile kurduktan sonra depo kökünden, Python 3.12 ortamında aşağıdaki örneği çalıştırın. Girdi ve çıktı ayrıntıları [`ml/README.md`](ml/README.md) dosyasındadır.

```python
import json
import sys
from pathlib import Path

sys.path.insert(0, "ml")
from src.predict import predict_student

ogrenci = json.loads(Path("ml/examples/ornek_ogrenci.json").read_text(encoding="utf-8"))
sonuc = predict_student(ogrenci, stage="donem1")
print(sonuc["risk_probability"], sonuc["tier_label"])
```

Başlangıç için gerekenler:

1. Eğitilmiş modeller depoda hazırdır (`ml/models/`), yeniden eğitmek gerekmez. Modellerin eğitildiği kütüphane sürümleri `ml/requirements.txt` ile aynı olmalıdır.
2. Girdi alanları `ml/models/donem1.json` ve `ml/models/kayit.json` dosyalarındaki `features` listesindedir. `Course`, `Application mode` gibi alanlar sayısal **kodlardır**; açılır listelerde [`ml/docs/kategori_sozlugu.json`](ml/docs/kategori_sozlugu.json) dosyasındaki Türkçe etiketleri gösterin ve modele sayısal kodları gönderin. Kullanım ayrıntıları için [`ml/README.md`](ml/README.md).

## Veri

Ham veri depoya eklenmemiştir. UCI sayfasından indirilir (CC BY 4.0): https://archive.ics.uci.edu/dataset/697 — kayıt yeri ve dosya adı için `ml/README.md`'ye bakın.

## Lisans ve atıf

- Kod lisansı: [MIT License](LICENSE)
- Veri: Realinho, V., Vieira Martins, M., Machado, J., & Baptista, L. (2021). *Predict Students' Dropout and Academic Success*. UCI Machine Learning Repository. https://doi.org/10.24432/C5MC89
- Makale: Realinho, V., Machado, J., Baptista, L., & Martins, M. V. (2022). Predicting Student Dropout and Academic Success. *Data*, 7(11), 146. https://doi.org/10.3390/data7110146
