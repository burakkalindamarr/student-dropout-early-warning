# Makine öğrenmesi

[Proje özeti](../README.md) · [Model kartı](docs/MODEL_KARTI.md) · [Değerlendirme tabloları](reports/tables/) · [Web uygulaması](../site/README.md)

Bu dizin veri hazırlama, model eğitimi ve değerlendirme kodunu içerir. Web uygulaması, aynı dizindeki [tahmin modülünü](src/predict.py) ve [TreeSHAP hesaplamalarını](src/explain.py) kullanır.

| Aşama | Model girdileri | Girdi şeması | Genel değişken katkıları |
|---|---|---|---|
| `kayit` | 15 kayıt değişkeni | [kayit.json](models/kayit.json) | [Kayıt modeli](reports/figures/shap_global_final_kayit.png) |
| `donem1` | 15 kayıt değişkeni ve 6 akademik gösterge | [donem1.json](models/donem1.json) | [İlk dönem sonu modeli](reports/figures/shap_global_final.png) |

## Kurulum ve testler

Proje Python 3.12 kullanır. [Bağımlılık sürümleri](requirements.txt) kayıtlı modellerle uyumluluk için sabitlenmiştir. Aşağıdaki komutlar depo kökünden macOS veya Linux üzerinde çalıştırılır.

~~~bash
python3.12 -m venv ml/.venv
source ml/.venv/bin/activate
python -m pip install -r ml/requirements.txt
python -m pytest -q site/server
cd ml
python -m pytest -q -rs tests
~~~

[Eğitilmiş modeller](models/) ile tahmin üretmek için ham veri gerekmez. Ham veri dosyası bulunmadığında bu dosyaya bağlı testler atlanır. Yalnızca güvenilir kaynaklardan edinilen `.joblib` dosyalarını yükleyin.

Yerel web uygulamasını başlatmak için depo kökünde `python site/serve.py` komutunu çalıştırın. Uygulamaya [127.0.0.1:8000](http://127.0.0.1:8000/) adresinden erişilebilir.

## Tahmin arayüzü

`predict_student` tek bir kayıt için Python sözlüğü, `predict_batch` birden fazla kayıt için pandas DataFrame nesnesi kabul eder. Beklenen sütunlar ilgili modelin JSON dosyasındaki `features` listesinde tanımlıdır. Kodlanmış alanlar için [kategori sözlüğündeki](docs/kategori_sozlugu.json) sayısal değerler kullanılır.

Aşağıdaki örnek, `ml/` dizininden çalıştırıldığında [sentetik bir profili](../site/server/examples.json) her iki modelle değerlendirir.

~~~python
import json
from pathlib import Path

from src.predict import predict_student

path = Path("../site/server/examples.json")
profile = json.loads(path.read_text(encoding="utf-8"))["rows"][0]["record"]

for stage in ("kayit", "donem1"):
    result = predict_student(profile, stage=stage)
    print(stage, result["risk_probability"], result["tier_label"])
~~~

| Çıktı alanı | İçerik |
|---|---|
| `stage`, `model_version` | Tahmin aşaması ve model sürümü |
| `risk_probability` | Üç ondalık basamağa yuvarlanmış Dropout olasılığı |
| `tier`, `tier_label` | Risk kademesinin kodu ve etiketi |
| `top_factors` | `feature`, `label`, `value`, `shap` ve `direction` alanlarıyla yerel TreeSHAP katkıları. Gösterilen katkı sıfırsa yön nötrdür. |
| `group_effects` | Birinci dönem ve kayıt değişkenlerinin grup bazında toplam SHAP katkısı |
| `flags` | Eğitimde görülmemiş kod, eğitim aralığı dışındaki değer veya birinci dönemde sıfır değerlendirme uyarıları |

Eksik alanlar, sayısal olmayan değerler ve [girdi kurallarını](src/config.py) ihlal eden kayıtlar `ValueError` üretir. [Web API’si](../site/server/api.py) girdi şemasını `GET /api/schema`, tahmin işlemini `POST /api/predict` üzerinden sunar.

Uygulama, üç ondalık basamağa yuvarlanmış olasılığı kullanır. Risk kademeleri `p < 0,30` için düşük risk, `0,30 ≤ p < 0,50` için izlenecek ve `p ≥ 0,50` için yüksek risk olarak tanımlanmıştır. Değerlendirme tablolarında ham olasılık kullanıldığından sınıra yakın tahminler farklı sınıflara atanabilir.

## Ham veri ve rapor üretimi

[UCI veri setindeki](https://archive.ics.uci.edu/dataset/697) noktalı virgülle ayrılmış `data.csv` dosyası yerel olarak `ml/data/raw/data_3.csv` yoluna kaydedilir. Ham veri Git’e dahil edilmez. Model üst bilgilerindeki `data_sha256` alanı eğitimde kullanılan dosyanın özetini içerir. [Veri hazırlama aşamasında](src/data.py) `Enrolled` sınıfı dışlanır ve kalan 3.630 kayıt için `Dropout = 1`, `Graduate = 0` hedefi oluşturulur.

Komutlar `ml/` dizininde çalıştırılır.

| Komut | İşlem |
|---|---|
| `python -m src.train` | [Eğitim](src/train.py) iki CatBoost modelini analiz örnekleminin tamamında yeniden eğitir. Mevcut model ve JSON dosyalarının üzerine yazar. |
| `MPLBACKEND=Agg python -m src.report` | [Raporlama](src/report.py) değerlendirme için her katta geçici modeller eğitir. Genel SHAP hesaplarında kayıtlı modelleri kullanır. Yalnızca raporları günceller. |
| `MPLBACKEND=Agg python -m src.error_analysis` | [Ek hata analizi](src/error_analysis.py) seçilmiş yanlış pozitif ve yanlış negatif tahminlerin TreeSHAP katkılarını ilgili katın modeliyle hesaplar. |

## Değerlendirme protokolü

[Model karşılaştırmasında](src/evaluate.py) üç tekrarlı beş katlı tabakalı çapraz doğrulama uygulanır. [Modeller](src/models.py) aynı eğitim ve doğrulama bölümlerini kullanır. Ön işleme her katın eğitim bölümünde öğrenilir. Rastgelelik tohumu 42’dir.

| Çıktı | Hesaplama yöntemi |
|---|---|
| [Model karşılaştırması](reports/tables/cv_karsilastirma.csv) | CatBoost, lojistik regresyon, Random Forest ve `DummyClassifier` için üç tekrarın toplam 15 değerlendirmesi üzerinden hesaplanan ROC-AUC, Average Precision ve Brier skorları |
| [Burs değişkeninin çıkarılması](reports/tables/duyarlilik_burs.csv) ve [değerlendirmeye girmeyenlerin dışlanması](reports/tables/duyarlilik_sifir_degerlendirme_haric.csv) | Aynı çapraz doğrulama düzeninde yürütülen iki ayrı duyarlılık analizi |
| [Karışıklık matrisleri](reports/tables/siniflandirma_ve_karisiklik_matrisi.csv), [eşik ve alt grup tabloları](reports/tables/), [kalibrasyon grafiği](reports/figures/kalibrasyon_final.png) | Ayrı bir beş katlı çapraz doğrulamada her kayıt, o kaydı eğitimde görmeyen modelle değerlendirilir (out-of-fold, OOF). Karışıklık matrislerinde karar eşiği 0,50’dir. |
| [Genel TreeSHAP grafikleri](reports/figures/) | Kaydedilmiş modellerin 3.630 kayıt üzerindeki ortalama mutlak SHAP katkıları |

Ek hata analizindeki seçilmiş örnekler tüm hataları temsil etmez. [Arşivlenen sonuçlar](reports/archive/) farklı bir çalışma ortamında üretilmiştir. Ana değerlendirme ile aralarındaki farklar [hata analizi raporunda](docs/OOF_HATA_ANALIZI.md) belgelenmiştir.

Veri seti atfı ve lisans bilgileri [proje belgesinde](../README.md#veri-ve-atıf) yer alır.
