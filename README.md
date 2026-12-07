# Üniversite Öğrencilerinde Okul Bırakma Riskinin Erken Tahmini

Bu üniversite bitirme projesi, kayıt sırasında ve birinci dönem sonunda elde edilebilen bilgilerle okul bırakma riskinin ne ölçüde tahmin edilebildiğini inceler. Çalışma, Portekiz'deki bir yükseköğretim kurumunun açık verileriyle yapılan geriye dönük bir ikili sınıflandırma değerlendirmesidir. Uygulama yalnızca akademik sunum ve demonstrasyon amacı taşır. Gerçek öğrenciler üzerinde kullanılmayacaktır.

**Canlı araştırma demosu** · [Akademik İçgörü](https://akademik-icgoru.vercel.app/)

## Sonuç özeti

| Aşama | Değişken sayısı | ROC-AUC | PR-AUC (AP) |
|---|---:|---:|---:|
| Kayıt | 15 | 0,800 | 0,719 |
| Kayıt + 1. dönem | 21 | 0,925 | 0,916 |

Değerler, CatBoost için 3 tekrarlı 5 katlı tabakalı çapraz doğrulama ortalamalarıdır. PR-AUC, Average Precision (AP) ile hesaplanmıştır. Kayıt ve birinci dönem bilgileri arasındaki farkı değerlendiren bu çalışma ileriye dönük erken uyarı başarısını doğrulamaz. Özellikle burslu ve 20 yaş ve altındaki öğrencilerde duyarlılık daha düşüktür. Karşılaştırma, eşik sonuçları ve sınırlılıklar [model kartında](ml/docs/MODEL_KARTI.md) yer alır.

## Depo yapısı

| Yol | İçerik |
|---|---|
| [`ml/src/`](ml/src/) ve [`ml/tests/`](ml/tests/) | Veri hazırlama, değerlendirme, rapor üretimi, tahmin ve otomatik testler |
| [`ml/models/`](ml/models/) | Eğitilmiş iki CatBoost modeli ve JSON üst bilgileri |
| [`ml/examples/`](ml/examples/) | Açık UCI veri setinden alınan tahmin örnekleri |
| [`ml/reports/`](ml/reports/) | Değerlendirme tabloları ve grafikler |
| [`ml/docs/`](ml/docs/) | Model kartı ve kategori sözlüğü |

Ortam kurulumu, yerel örnek tahmin, ham veri ve rapor komutları [makine öğrenmesi dokümantasyonunda](ml/README.md) yer alır.

## Veri ve atıf

- Realinho, V., Vieira Martins, M., Machado, J. ve Baptista, L. (2021). *Predict Students' Dropout and Academic Success*. UCI Machine Learning Repository. CC BY 4.0. [Veri seti DOI](https://doi.org/10.24432/C5MC89)
- Realinho, V., Machado, J., Baptista, L. ve Martins, M. V. (2022). *Predicting Student Dropout and Academic Success*. Data, 7(11), 146. [Makale DOI](https://doi.org/10.3390/data7110146)
- Kod lisansı [MIT](LICENSE).
