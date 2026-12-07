# Üniversite Öğrencilerinde Okul Bırakma Riskinin Erken Tahmini — Makine Öğrenmesi Bileşeni

Bu klasör, TÜBİTAK 2209-A başvurusu için hazırlanan projenin **makine öğrenmesi (ML)** kısmını içerir: veri hazırlama, model eğitimi ve değerlendirmesi, açıklanabilirlik (SHAP), alt grup analizi ve web arayüzünün çağıracağı tahmin katmanı.

> **Önemli:** Bu sistem bir **karar destek aracıdır**. Bir öğrenciye ilişkin otomatik karar vermek, ceza ya da yaptırım uygulamak için tasarlanmamıştır. Ayrıntılar için [`docs/MODEL_KARTI.md`](docs/MODEL_KARTI.md) dosyasına bakın.

## Ne yapar?

Bir öğrencinin okulu **bırakma (Dropout)** olasılığını iki aşamada tahmin eder:

| Aşama | Ne zaman kullanılır | Girdi | Değişken sayısı | ROC-AUC (CV) |
|---|---|---|---|---|
| `kayit` | Dönem başı | Yalnızca kayıt bilgileri | 15 | 0,800 ± 0,016 |
| `donem1` | 1. dönem sonu | Kayıt bilgileri + 1. dönem akademik göstergeler | 21 | 0,925 ± 0,011 |

Değerlendirme: 3 tekrarlı, 5 katlı tabakalı çapraz doğrulama (CatBoost). Karşılaştırma modeli lojistik regresyon, performans olarak CatBoost'tan ayırt edilemiyor (0,798 ve 0,921). Tüm sonuçlar ve sınırlılıklar model kartındadır.

## Hızlı başlangıç

### 1. Ortam

```bash
conda create -n basari-riski python=3.12 -y
conda activate basari-riski
pip install -r requirements.txt
```

### 2. Veri

Veri seti depoya **eklenmemiştir** (yeniden dağıtım yerine kaynağından indirilmesi tercih edilir). Kaynak: UCI Machine Learning Repository, *Predict Students' Dropout and Academic Success* (CC BY 4.0), https://archive.ics.uci.edu/dataset/697

İndirilen CSV dosyasını `data/raw/data_3.csv` adıyla kaydedin (ya da `src/data.py` içindeki `RAW_PATH` değerini değiştirin). Dosya `;` ayraçlıdır ve 4424 satır içerir.

### 3. Eğitim, test, rapor tabloları

```bash
python -m src.train        # models/ altına iki modeli (ve .json üst bilgilerini) kaydeder
python -m pytest -q tests  # sızıntı ve tahmin katmanı testleri (ham veri yoksa veriye bağlı testler atlanır)
python -m src.report       # reports/tables/ altına tüm sonuç tablolarını yazar (birkaç dakika)
```

> **Not:** CatBoost sonuçları farklı işlemci ve kütüphane sürümlerinde küçük farklar gösterebilir (ör. tek bir öğrencinin olasılığı yaklaşık ±0,02). Rapordaki sayılar `python -m src.report` ile kendi makinenizde yeniden üretilebilir.

## Web arayüzüne entegrasyon

Arayüz yalnızca `src/predict.py` içindeki iki fonksiyonu çağırır:

```python
from src.predict import predict_student, predict_batch

sonuc = predict_student(kayit_sozlugu, stage="donem1")   # tek öğrenci
liste = predict_batch(dataframe, stage="donem1")          # birden çok öğrenci (risk listesi ekranı)
```

**Girdi:** `models/<aşama>.json` dosyasındaki `features` listesindeki tüm alanları içeren bir sözlük. İmkânsız değerler (negatif yaş, 0/1 dışı burs, 0–200 dışı giriş notu, geçilen ders > kayıtlı ders, tam sayı olmayan kategorik kod vb.), eksik ve sayısal olmayan değerler `ValueError` ile reddedilir. Eğitimde görülmemiş kategori kodları ve eğitim aralığı dışındaki değerler **reddedilmez**, çıktıdaki `flags` listesinde uyarı olarak döner. Kategorik kodlar `171` ya da `171.0` olarak gelse de aynı işlenir.

**Kategori sözlüğü testi:** `ml/` klasöründen `python -m pytest -q tests/test_kategori_sozlugu.py` komutuyla iki modelin kategori uyumu denetlenir. Bu test ham veri veya eğitilmiş `.joblib` dosyası gerektirmez; yalnızca model JSON üst bilgilerini ve kategori sözlüğünü kullanır.

**Hazır örnekler:** `examples/ornek_ogrenci.json` (tek öğrenci) ve `examples/ornek_ogrenciler.csv` (7 öğrenci, her kademeden örnek) modeli denemek için kullanılabilir. Bunlar herkese açık UCI veri setinden alınmıştır.

**Çıktı** (JSON'a doğrudan çevrilebilir):

```json
{
  "stage": "donem1",
  "model_version": "1.0.0",
  "risk_probability": 0.958,
  "tier": "yuksek",
  "tier_label": "Yüksek risk",
  "top_factors": [
    {
      "feature": "Curricular units 1st sem (approved)",
      "label": "1. dönem: geçilen ders",
      "value": 0,
      "shap": 2.935,
      "direction": "riski artırıyor"
    },
    {
      "feature": "Curricular units 1st sem (grade)",
      "label": "1. dönem: not ortalaması",
      "value": 0.0,
      "shap": 0.908,
      "direction": "riski artırıyor"
    }
  ],
  "group_effects": {
    "birinci_donem": 3.067,
    "kayit_bilgileri": 0.462
  },
  "flags": []
}
```

Arayüz için notlar:

- **Risk kademeleri** (`config.py`): olasılık ≥ 0,5 *Yüksek risk*, 0,3–0,5 *İzlenecek*, altı *Düşük risk*. Eşikler bir **politika** kararıdır, kurum kapasitesine göre `config.py` içinden değiştirilebilir (sonra `python -m src.train` ile modeller yeniden kaydedilmelidir).
- **`group_effects` değerini öne çıkarın.** `top_factors` içindeki tek tek değişken katkıları ilişkili değişkenlerde birbirini götürebilir (ör. "kayıtlı ders sayısı riski azaltıyor" ifadesi tek başına yanıltıcı olur). Grup düzeyindeki cümle (örn. "1. dönem akademik performansı riski belirgin artırıyor") daha güvenilirdir.
- **`flags` uyarılarını gösterin.** 1. dönemde hiç değerlendirmesi olmayan öğrenciler için model güvenilir ayrım yapamayabilir.
- **Kodlanmış alanlar.** [`docs/kategori_sozlugu.json`](docs/kategori_sozlugu.json), iki modelin ortak 11 kodlanmış alanı için eğitimde görülen 198 Türkçe seçeneği içerir. Açılır menülerde `fields[alan].options` listesindeki `label` değerini gösterin, modele özgün İngilizce alan adını ve sayısal `value` değerini gönderin. Örneğin bölüm alanında `Course: 171` gönderilir; Türkçe bölüm adı gönderilmez. Portekiz eğitim sistemine özgü etiketler Türkiye'deki eğitim kategorileriyle denklik ifade etmez. Kaynak ve çeviri notları sözlük dosyasındadır.
- **Cinsiyet, uyruk, uluslararası öğrenci ve özel eğitim ihtiyacı** bilgileri modele **girmez**; arayüzün bu bilgileri istemesi gerekmez.

### Güvenlik notu

Modeller `joblib` (pickle) biçiminde saklanır. **Yalnızca güvendiğiniz kaynaktan gelen `.joblib` dosyalarını yükleyin**; kötü niyetli bir dosya yüklenirken kod çalıştırabilir. Modeli yükleyen ortamın `requirements.txt` ile aynı kütüphane sürümlerine sahip olması ve proje kök dizininin Python yolunda (`sys.path`) bulunması gerekir.

Öğrenci verisi **kişisel veridir**. Arayüzün KVKK (6698 sayılı Kanun) kapsamında erişim kontrolü, amaçla sınırlılık ve saklama sürelerine uygun tasarlanması gerekir.

## Proje yapısı

```
ml/
├── data/raw/            # ham veri (depoya eklenmez, bkz. "Veri")
├── examples/            # örnek öğrenci verisi (JSON, CSV): arayüz denemeleri ve testler için
├── models/              # eğitilmiş modeller (.joblib) ve üst bilgileri (.json)
├── notebooks/           # keşif ve deneme defterleri
├── reports/
│   ├── figures/         # kalibrasyon, SHAP grafikleri
│   └── tables/          # python -m src.report çıktıları (CSV)
├── docs/
│   ├── MODEL_KARTI.md    # model kartı: kullanım amacı, sonuçlar, sınırlılıklar
│   └── kategori_sozlugu.json  # Türkçe etiketler ve geçerli kategori kodları
├── src/
│   ├── config.py        # eşikler, aşama adları, Türkçe etiketler
│   ├── data.py          # veri yükleme, hedef tanımı, değişken kümeleri
│   ├── models.py        # model fabrikası (Pipeline)
│   ├── evaluate.py      # tekrarlı tabakalı CV
│   ├── tuning.py        # iç içe (nested) CV ile hiperparametre denemesi
│   ├── calibration.py   # out-of-fold olasılıklar ve kalibrasyon eğrisi
│   ├── metrics.py       # eşik tablosu, bootstrap güven aralığı
│   ├── fairness.py      # alt grup analizi
│   ├── explain.py       # SHAP açıklamaları
│   ├── train.py         # nihai modelleri eğitir ve kaydeder
│   ├── predict.py       # arayüzün çağırdığı tahmin katmanı
│   └── report.py        # tüm sonuç tablolarını üretir
├── tests/               # pytest testleri
├── environment.yml
└── requirements.txt
```

## Yöntem özeti

- **Hedef:** `Dropout = 1`, `Graduate = 0`. Sonucu henüz belli olmayan `Enrolled` öğrenciler analiz dışıdır (n = 3630, Dropout oranı %39,1). Etiket, kurumun akademik kayıtlarından alınmıştır ve dersin normal süresinin sonundaki durumu gösterir.
- **Sızıntı önlemleri:** 2. dönem verileri, makroekonomik değişkenler, borç ve harç durumu modele girmez. Tüm ön işleme (ör. one-hot kodlama) çapraz doğrulama katları içinde, `Pipeline` ile yapılır.
- **Metrikler:** ROC-AUC, PR-AUC (taban çizgisi %39,1) ve Brier skoru. Doğruluk (accuracy) ana metrik değildir.
- **Karşılaştırma:** CatBoost, lojistik regresyon ve taban çizgisi. Hiperparametre ayarı iç içe CV ile denendi ve performansı anlamlı değiştirmedi, bu yüzden sabit ayarlar kullanılır.
- **Kalibrasyon:** Olasılıklar iyi kalibre bulundu, ek kalibrasyon uygulanmadı.
- **Açıklanabilirlik:** CatBoost'un yerleşik TreeSHAP hesabı.
- **Adillik denetimi:** Cinsiyet, yaş grubu ve burs durumuna göre alt grup analizi (cinsiyet modele girdi olmasa da denetimde kullanılır).

## Sınırlılıklar (kısa)

Tek bir Portekiz kurumunun verisi; etiket nedeni ayırt etmiyor; hâlâ okuyan öğrenciler eğitimde yok; burs bilgisinin ölçüm zamanı belirsiz; olasılıklar bu veri setinin Dropout oranına göre kalibre (başka bir kurumda yeniden kalibrasyon gerekir); burslu ve genç öğrencilerde yakalama oranı düşük; SHAP nedensellik göstermez. **Tam liste için model kartına bakın.**

## Atıf ve lisans

- Veri: Realinho, V., Vieira Martins, M., Machado, J., & Baptista, L. (2021). *Predict Students' Dropout and Academic Success* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5MC89 (CC BY 4.0)
- Makale: Realinho, V., Machado, J., Baptista, L., & Martins, M. V. (2022). Predicting Student Dropout and Academic Success. *Data*, 7(11), 146. https://doi.org/10.3390/data7110146
- Kod lisansı: *(ekip kararı ile eklenecek)*

## Ekip

ML bileşeni: Burak Kalındamar · Web arayüzü: Kaan Tokataş · Danışman: Araş. Gör. Simge Coşkun
