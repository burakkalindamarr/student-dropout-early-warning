# Makine öğrenmesi

Üniversite bitirme projesinin veri hazırlama, model değerlendirme, açıklanabilirlik ve tahmin kodu bu dizindedir. Tahminler yalnızca akademik demonstrasyon amaçlıdır.

| Aşama | Girdiler | Değişken sayısı |
|---|---|---:|
| `kayit` | Kayıt bilgileri | 15 |
| `donem1` | Kayıt bilgileri ve altı birinci dönem akademik göstergesi | 21 |

## Kurulum ve yerel tahmin

Depo kökünden başlayın. Kaydedilmiş modellerin kütüphane sürümleri [requirements.txt](requirements.txt) dosyasında sabitlenmiştir.

```bash
cd ml
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q -rs tests
```

İki model [models/](models/) altında hazırdır. Aşağıdaki örneği `ml/` dizininde çalıştırın.

```python
import json
from pathlib import Path

from src.predict import predict_student

ogrenci = json.loads(Path("examples/ornek_ogrenci.json").read_text(encoding="utf-8"))
for asama in ("kayit", "donem1"):
    sonuc = predict_student(ogrenci, stage=asama)
    print(asama, sonuc["risk_probability"], sonuc["tier_label"])
```

[JSON örneği](examples/ornek_ogrenci.json) ve [yedi satırlı CSV](examples/ornek_ogrenciler.csv) açık UCI veri setinden alınmıştır. Sentetik örnek, demo için ayrıca üretilen bir profildir. Gerçek öğrenci kayıtlarını demoya girmeyin.

## Tahmin sözleşmesi

`predict_student(record, stage="donem1")` bir sözlük, `predict_batch(dataframe, stage="donem1")` ise bir pandas DataFrame alır. İstenen alanlar ve sıraları [kayıt](models/kayit.json) ve [birinci dönem](models/donem1.json) JSON üst bilgilerindeki `features` listesinde bulunur. [Kategori sözlüğü](docs/kategori_sozlugu.json), kodlanmış alanların Türkçe etiketlerini ve sayısal değerlerini içerir. Örneğin `Course` alanına bölüm etiketi yerine `171` gibi bir sayısal kod gönderilir.

| Çıktı alanı | İçerik |
|---|---|
| `stage`, `model_version` | Tahmin aşaması ve model sürümü |
| `risk_probability` | Üç ondalık basamağa yuvarlanmış Dropout olasılığı |
| `tier`, `tier_label` | Risk kademesinin kodu ve etiketi |
| `top_factors` | `feature`, `label`, `value`, `shap` ve `direction` alanlarıyla yerel TreeSHAP katkıları. Gösterilen katkı sıfırsa yön nötrdür. |
| `group_effects` | Birinci dönem ve kayıt değişkenlerinin grup bazında toplam SHAP katkısı |
| `flags` | Eğitimde görülmemiş kod, eğitim aralığı dışındaki değer veya birinci dönemde sıfır değerlendirme uyarıları |

Eksik, sayısal olmayan veya modelin girdi kurallarını ihlal eden değerler `ValueError` üretir. Örnekler arasında 0/1 dışı burs kodu ve kayıtlı ders sayısını aşan geçilen ders sayısı vardır. Yalnızca güvendiğiniz kaynaktan gelen `.joblib` dosyalarını yükleyin.

Demo, yuvarlanmış olasılık `p` için `p < 0,3` olduğunda düşük risk, `0,3 ≤ p < 0,5` olduğunda izlenecek, `p ≥ 0,5` olduğunda yüksek risk kademesini gösterir. Değerlendirme, yuvarlama öncesindeki olasılığı kullanır. Örneğin ham olasılık 0,4996 ise demo 0,500 ve yüksek risk gösterir. Bu örnek, 0,5 eşikli değerlendirmede negatif sınıflanır.

## Ham veri ve rapor üretimi

[UCI veri sayfasından](https://archive.ics.uci.edu/dataset/697) indirilen 4424 satırlı, noktalı virgülle ayrılmış `data.csv` dosyasını `ml/data/raw/data_3.csv` olarak kaydedin. Ham veri Git'e dahil edilmez. Veri dosyasının SHA-256 özeti, iki modelin JSON üst bilgilerindedir. `Enrolled` sınıfı çıkarıldığında `Dropout` ve `Graduate` sınıflarında toplam 3630 öğrenci kalır.

`ml/` dizininden çalıştırın.

```bash
python -m pytest -q -rs tests
MPLBACKEND=Agg python -m src.report
```

Ham veri olmadan tahmin yapılabilir. Ham veriye bağlı testler dosya yoksa atlanır. Rapor komutu mevcut veriyle değerlendirme katlarında geçici modeller kurar. Global SHAP hesabı, depodaki eğitilmiş modelleri yükler. Rapor komutu model dosyalarının üzerine yazmaz.

| Çıktı | Değerlendirme kaynağı |
|---|---|
| [Model karşılaştırması](reports/tables/cv_karsilastirma.csv) ve duyarlılık analizleri | 3 tekrarlı 5 katlı tabakalı çapraz doğrulama. Ana karşılaştırma CatBoost, lojistik regresyon, Random Forest ve `DummyClassifier` taban çizgisinden oluşur. Sıfır değerlendirme duyarlılık analizi önceki üç modeli kullanır. |
| [Eşik, alt grup ve bootstrap tabloları](reports/tables/) ve [kalibrasyon grafiği](reports/figures/kalibrasyon_final.png) | 5 katlı out-of-fold (OOF) olasılıkları. Her öğrenci kendi örneğini görmeyen bir modelle değerlendirilir. |
| [F1, accuracy ve karışıklık matrisi](reports/tables/siniflandirma_ve_karisiklik_matrisi.csv) | 5 katlı OOF olasılıkları, 0,5 karar eşiği |
| [Global TreeSHAP grafikleri](reports/figures/) ve önem tabloları | Kaydedilmiş iki CatBoost modelinin 3630 analiz satırı üzerindeki ortalama mutlak SHAP katkıları |

ROC-AUC ve Average Precision yöntemiyle hesaplanan PR-AUC (AP) temel metriklerdir. Brier skoru olasılık hatasını özetler. F1 ve accuracy 0,5 eşiğine bağlı yardımcı metriklerdir. [Model kartı](docs/MODEL_KARTI.md) nihai metrikleri, değişken çıkarma gerekçelerini, ön deneylerin kapsamını ve bilimsel sınırlılıkları açıklar.

Veri atfı ve CC BY 4.0 bilgisi [ana README'de](../README.md#veri-ve-atıf), kod lisansı [LICENSE](../LICENSE) dosyasındadır.

### Ek bireysel hata analizi

`ml/` dizininde ham veri mevcutken:

```bash
MPLBACKEND=Agg python -m src.error_analysis
```

Her aşamada 0,5 eşikte OOF yanlış pozitif ve yanlış negatif sayıları ile en yakın/en yüksek güvenli hata örneklerinin ilk beş TreeSHAP katkısı üretilir. Her açıklama öğrenciyi eğitimde görmemiş kat modeline aittir. CSV dosyalarında kimlik veya tam öğrenci kaydı yer almaz; seçilmiş örnekler tüm hataları temsil etmez. Deney tamamlanmıştır: [hata analizi ve doğrulama](docs/OOF_HATA_ANALIZI.md).
