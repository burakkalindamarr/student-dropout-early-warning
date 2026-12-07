# GitHub Actions OOF hata analizi (7 Aralık 2026)

Kaynak: [47914691137 numaralı çalışma, error-analysis işi](https://github.com/burakkalindamarr/student-dropout-early-warning/actions/runs/47914691137). Veri SHA-256 doğrulandı; 3630 öğrenci, 1421 Dropout, 2209 Graduate. Python 3.12.16, CatBoost 1.2.10, scikit-learn 1.9.1, Linux x64. Seed 42, 5 tabakalı kat, karar eşiği 0,5. SHAP toplamsallığı her seçilen örnekte kod tarafından doğrulandı. CSV'ler başarılı deney adımının günlüklerinden (altı ondalık basamağa yuvarlanmış) alınmıştır.

Eski OOF matrisiyle eşitlik kontrolü başarısızdır: kayıt TP/TN/FP/FN 853/1824/385/568 (eski 834/1822/387/587); dönem1 1082/2059/150/339 (eski 1082/2060/149/339). Veri aynı, farkın nedeni henüz kesinleşmedi; platform ve çalışma ortamı farkı olasıdır. Bu tablolar eski metriklerin yerine geçmez. Aynı ortamda standart OOF fonksiyonuyla karşılaştırma ayrıca yapılacaktır.

Dört hata tipi/aşama kombinasyonunun her birinde eşik yakınındaki ve eşikten en uzak hata seçildi. Bunlar temsili örnekler değildir. Örneğin dönem1 yanlış pozitifinde p=0,988831, geçilen ders sayısı SHAP +3,462165 log-odds; yanlış negatifinde p=0,014552, geçilen ders sayısı -1,582335, dönem notu -1,060229 log-odds. Katkılar nedensel etki değildir. Gerçek öğrenci kimliği veya tam girdi profili paylaşılmamıştır.
