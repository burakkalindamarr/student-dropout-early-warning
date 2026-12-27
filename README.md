# Akademik İçgörü

**Üniversite öğrencilerinde okulu bırakma riskinin erken tahmini**

[Web uygulaması](https://akademik-icgoru.vercel.app/) · [Model kartı](ml/docs/MODEL_KARTI.md) · [Kurulum ve deneyler](ml/README.md) · [Değerlendirme sonuçları](ml/reports/tables/cv_karsilastirma.csv)

Bu bitirme projesi, okulu bırakan öğrencilerle mezunları ayırt etmek için iki CatBoost modelini karşılaştırır. İlk model kayıt bilgilerini, ikinci model ise kayıt bilgilerine ek olarak ilk dönem sonuçlarını kullanır. Web uygulaması, her iki modelin risk tahminlerini ve TreeSHAP ile hesaplanan değişken katkılarını gösterir.

## Veri ve yöntem

Çalışmada Portekiz’deki tek bir yükseköğretim kurumuna ait 4.424 kayıttan oluşan [UCI veri seti](https://doi.org/10.24432/C5MC89) kullanılmıştır. Eğitimi devam eden 794 öğrenci (`Enrolled`) analiz dışında bırakılmıştır. Analize alınan 3.630 öğrencinin 1.421’i okulu bırakmış (`Dropout`), 2.209’u mezun olmuştur (`Graduate`). Pozitif sınıf `Dropout` olarak tanımlanmıştır.

Kayıt modeli 15 değişken kullanır. İlk dönem sonu modelinde bu değişkenlere, geçilen ders sayısı ve dönem not ortalaması dâhil altı akademik gösterge eklenir. CatBoost, lojistik regresyon, Random Forest ve sınıf oranını kullanan bir referans model aynı veri bölümlerinde karşılaştırılmıştır. Her bölümde ön işleme adımları yalnızca eğitim verisine göre belirlenmiştir.

## Bulgular

| CatBoost modeli | Değişken sayısı | ROC-AUC | Average Precision | Brier skoru |
|---|---:|---:|---:|---:|
| Kayıt | 15 | 0,800 ± 0,016 | 0,719 ± 0,028 | 0,176 ± 0,008 |
| İlk dönem sonu | 21 | 0,925 ± 0,011 | 0,916 ± 0,009 | 0,097 ± 0,006 |

Tabloda üç kez tekrarlanan beş katlı tabakalı çapraz doğrulamadan elde edilen ortalamalar ve standart sapmalar yer alır. İlk dönem göstergelerinin eklenmesiyle ortalama ROC-AUC 0,800’den 0,925’e yükselmiştir. [Karışıklık matrisleri](ml/reports/tables/siniflandirma_ve_karisiklik_matrisi.csv) ayrı bir beş katlı çapraz doğrulamada üretilen tahminlere ve 0,50 karar eşiğine dayanır.

## Kapsam ve sınırlılıklar

Veri seti, öğrencilerin okulu bıraktıkları tarihi içermediğinden riskin ne kadar erken saptanabildiği ölçülememiştir. Çalışma geriye dönüktür. Modeller farklı bir kurumda veya ileriye dönük bir çalışmada doğrulanmamıştır. Alt grup analizinde burs alan öğrencilerde ve 20 yaşını aşmamış öğrencilerde duyarlılık daha düşük bulunmuştur. SHAP değerleri modelin tahminini açıklar ve nedensel ilişki göstermez.

Uygulama yalnızca sentetik profillerle akademik gösterim için tasarlanmıştır. Model çıktıları gerçek öğrenciler hakkında karar vermek için kullanılmamalıdır.

## Depo yapısı

| Dizin | İçerik |
|---|---|
| [`ml/src/`](ml/src/) | Veri hazırlama, model eğitimi, değerlendirme, tahmin ve açıklanabilirlik |
| [`ml/models/`](ml/models/) | Eğitilmiş modeller ve girdi şemalarını içeren JSON dosyaları |
| [`ml/reports/`](ml/reports/) | Sonuç tabloları, grafikler ve arşivlenmiş ek analizler |
| [`ml/docs/`](ml/docs/) | Model kartı, kategori sözlüğü ve hata analizi |
| [`ml/tests/`](ml/tests/) | Veri, model ve tahmin testleri |
| [`site/`](site/README.md) | Web arayüzü ve tahmin API’si |

## Veri ve atıf

- Realinho, V., Vieira Martins, M., Machado, J. ve Baptista, L. (2021). *Predict Students' Dropout and Academic Success*. UCI Machine Learning Repository. [Veri seti DOI](https://doi.org/10.24432/C5MC89)
- Realinho, V., Machado, J., Baptista, L. ve Martins, M. V. (2022). *Predicting Student Dropout and Academic Success*. Data, 7(11), 146. [Makale DOI](https://doi.org/10.3390/data7110146)

Kod [MIT lisansı](LICENSE) ile yayımlanmıştır. Veri seti CC BY 4.0 lisansına tabidir.
