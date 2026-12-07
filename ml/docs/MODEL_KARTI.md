# Model Kartı — Okul Bırakma Riski Erken Tahmin Modeli (v1.0.0)

Bu model kartı, üniversite bitirme projesindeki iki CatBoost modelinin yöntemini, sonuçlarını ve sınırlılıklarını açıklar. Değerlendirme çıktıları [rapor dizininde](../reports/) yer alır.

## 1. Model özeti

| | |
|---|---|
| Tür | CatBoost sınıflandırıcı (500 iterasyon, öğrenme oranı 0,05, derinlik 6) |
| Çıktı | Okulu bırakma olasılığı (0–1) ve risk kademesi |
| Aşamalar | `kayit` (dönem başı, 15 değişken) ve `donem1` (1. dönem sonu, 21 değişken) |
| Nihai karşılaştırma | CatBoost, lojistik regresyon, Random Forest ve sınıf oranını tahmin eden `DummyClassifier(strategy="prior")` taban çizgisi |
| Açıklama | SHAP (CatBoost yerleşik TreeSHAP), log-odds ölçeğinde |
| Eğitim | Nihai modeller tüm veriyle (n = 3630) eğitilir; performans çapraz doğrulamada değerlendirilir |

## 2. Kullanım amacı

Çalışma, kayıt ve birinci dönem bilgileriyle okul bırakma riskinin geriye dönük olarak ne ölçüde ayırt edilebildiğini inceler. Tahmin ve TreeSHAP çıktıları akademik sunum ve demonstrasyon içindir. Uygulama gerçek öğrenciler üzerinde ya da öğrenciye ilişkin karar süreçlerinde kullanılmayacaktır.

## 3. Veri

- **Kaynak:** UCI, *Predict Students' Dropout and Academic Success* (Realinho ve ark., 2021; CC BY 4.0). Veri, Portekiz'deki tek bir yükseköğretim kurumuna kayıtlı lisans öğrencilerinden gelir.
- **Etiket:** `Dropout = 1`, `Graduate = 0`. Etiket kurum kayıtlarından alınmıştır ve dersin normal süresinin sonundaki durumu ifade eder. Etiketin ayrıntılı operasyonel tanımı (ör. kurum değiştirenlerin kodlanması) bu çalışmada bağımsız olarak doğrulanmamıştır, kaynak makaleye bağlıdır.
- **Örneklem:** 4424 öğrenciden `Enrolled` (sonucu henüz belli olmayan) öğrenciler çıkarıldıktan sonra 3630 öğrenci; Dropout oranı %39,1.
- **Eksik veri:** Yok (veri setinin yayımlayıcıları ön işlemeyi tamamlamıştır).

### Kullanılan ve kullanılmayan değişkenler

| Grup | Karar | Gerekçe |
|---|---|---|
| `Target` | Hedef | — |
| 2. dönem göstergeleri (6) | Çıkarıldı | Tahmin anında bilinmez |
| Makroekonomik değişkenler (işsizlik, enflasyon, GDP) | Çıkarıldı | Döneme özgü göstergeler, dönem örüntülerinin öğrenilmesi riski |
| `Debtor`, `Tuition fees up to date` | Çıkarıldı | Dönem içinde değişebilir. Ölçüm zamanı nedeniyle zamansal sızıntı riski taşır |
| `Educational special needs`, `International`, `Nationality` | Çıkarıldı | Her sütunda kayıtların %95'inden fazlası aynı değeri taşır. Nadir kategoriler için gözlem sayısı sınırlıdır |
| `Gender` | Çıkarıldı | Hassas değişken. Ön değişken çıkarma denemesinde ROC-AUC farkı küçüktü. Cinsiyet alt grup denetiminde kullanılır |
| 15 kayıt değişkeni | Kullanıldı (`kayit`) | Bölüm, başvuru yolu, yaş, burs, giriş notu, ebeveyn öğrenim/meslek vb. |
| 6 birinci dönem göstergesi | Kullanıldı (`donem1` = kayıt + 6) | Sayılan, kayıtlı, değerlendirilen, geçilen ders, not ortalaması, değerlendirmesiz ders |

İlk deneydeki 19 kayıt ve 6 birinci dönem değişkeninden dört kayıt alanı veri incelendikten sonra çıkarıldı. Böylece nihai kümeler 15 ve 21 değişkene indi. Sonradan yapılan seçimler, elde edilen performans tahminlerinin iyimser olmasına yol açabilir. Ebeveyn öğrenim ve meslek bilgileri kayıt modelindeki ön inceleme sonrasında korundu. Bu alanlar sosyoekonomik arka planın dolaylı göstergeleridir.

## 4. Değerlendirme yöntemi

- ROC-AUC, PR-AUC (AP) ve Brier skoru **3 tekrarlı 5 katlı tabakalı çapraz doğrulamadan** gelir. Tüm modeller aynı katlarda değerlendirilir. Ön işleme her katın içinde `Pipeline` ile yapılır. Tablolardaki ± değerleri katlar arası standart sapmadır.
- PR-AUC, `average_precision` (Average Precision, AP) yöntemiyle hesaplanır. Sabit olasılık veren taban çizgisinin AP değeri Dropout oranına karşılık gelir. ROC-AUC ve AP temel metriklerdir.
- Duyarlılık, kesinlik, yanlış alarm oranı, F1, accuracy ve karışıklık matrisi **5 katlı out-of-fold (OOF)** tahminlerden gelir. Her satır, kendisini eğitimde görmeyen modelin ham Dropout olasılığıyla değerlendirilir. Ana karar eşiği **0,5** olup eşitlik pozitif sınıfa dahildir.
- Bootstrap güven aralıkları OOF tahminleri üzerinde 1000 öğrenci yeniden örneklemesiyle hesaplanır. Bu işlem, model eğitimi ve değişken seçiminin belirsizliğini bütünüyle kapsamaz.
- Ön deneylerde tek bir %80/%20 bölme ve ayrı iç içe çapraz doğrulama denemeleri kullanıldı. Ön deney skorları nihai tablolara dahil edilmedi. Ana karşılaştırma CatBoost, lojistik regresyon, Random Forest ve `DummyClassifier` modellerini içerir. Random Forest için 500 ağaç, `min_samples_leaf=3`, seed 42 ve kategorik girdilerde kat içi one-hot kodlama kullanılır.

## 5. Sonuçlar

### 5.1 Model karşılaştırması (CV, ortalama ± std)

| Aşama | Model | ROC-AUC | PR-AUC (AP) | Brier |
|---|---|---|---|---|
| `kayit` | Taban çizgisi | 0,500 ± 0,000 | 0,391 ± 0,001 | 0,238 ± 0,000 |
| `kayit` | Lojistik regresyon | 0,798 ± 0,013 | 0,713 ± 0,024 | 0,177 ± 0,006 |
| `kayit` | Random Forest | 0,795 ± 0,012 | 0,714 ± 0,018 | 0,180 ± 0,004 |
| `kayit` | **CatBoost** | **0,800 ± 0,016** | **0,719 ± 0,028** | **0,176 ± 0,008** |
| `donem1` | Taban çizgisi | 0,500 ± 0,000 | 0,391 ± 0,001 | 0,238 ± 0,000 |
| `donem1` | Lojistik regresyon | 0,921 ± 0,009 | 0,911 ± 0,009 | 0,099 ± 0,005 |
| `donem1` | Random Forest | 0,914 ± 0,010 | 0,903 ± 0,009 | 0,112 ± 0,004 |
| `donem1` | **CatBoost** | **0,925 ± 0,011** | **0,916 ± 0,009** | **0,097 ± 0,006** |

Birinci dönem göstergeleri eklendiğinde CatBoost'un ROC-AUC ortalaması 0,800'den 0,925'e yükseldi. CatBoost ve lojistik regresyonun gözlemlenen performansları iki aşamada da birbirine yakındır. Random Forest sonuçları 7 Aralık 2026 tarihinde araştırmacının yerel ortamında 3630 satırla `compare(df, ["final_kayit", "final"], ["rf"])` komutundan alınmıştır; bu güncellemede bağımsız olarak yeniden çalıştırılmamıştır. Farkların istatistiksel anlamlılığı gösterilmemiştir. CatBoost, kategorik değişkenleri doğrudan işleyebildiği ve yerleşik TreeSHAP katkılarını özgün değişkenler düzeyinde ürettiği için tercih edildi.

### 5.2 Bootstrap %95 güven aralıkları (nihai CatBoost, out-of-fold)

| Aşama | ROC-AUC | PR-AUC (AP) |
|---|---|---|
| `kayit` | 0,798 [0,784; 0,812] | 0,712 [0,686; 0,735] |
| `donem1` | 0,923 [0,913; 0,932] | 0,915 [0,904; 0,926] |

### 5.3 Duyarlılık analizi: 1. dönemde hiç değerlendirmeye girmeyen öğrenciler çıkarılırsa (`donem1`, n = 3309, Dropout oranı %35,5)

| Model | ROC-AUC | PR-AUC (AP) | Brier |
|---|---|---|---|
| Taban çizgisi | 0,500 ± 0,000 | 0,355 ± 0,000 | 0,229 ± 0,000 |
| Lojistik regresyon | 0,916 ± 0,015 | 0,897 ± 0,016 | 0,097 ± 0,009 |
| CatBoost | 0,917 ± 0,012 | 0,899 ± 0,013 | 0,096 ± 0,008 |

Bu duyarlılık analizi mevcut üç modelle sınırlıdır; Random Forest yalnızca ana karşılaştırmada değerlendirilmiştir.

321 öğrenci çıkarıldığında CatBoost'un ROC-AUC değeri 0,917 oldu. Alt örneklemde de yüksek ayırt etme performansı gözlendi. Bu analiz farklı örneklemler üzerindeki sonuçları karşılaştırır.

### 5.4 Kalibrasyon

[Kalibrasyon grafiği](../reports/figures/kalibrasyon_final.png) OOF olasılıklarını on nicelik diliminde gözlenen Dropout oranlarıyla karşılaştırır. Bu tek 5 katlı OOF hesabında Brier skoru `kayit` için 0,177 ve `donem1` için 0,098'dir. Bölüm 5.1'deki 0,176 ve 0,097 değerleri ise tekrarlı çapraz doğrulama ortalamalarıdır. Ek kalibrasyon uygulanmadı.

### 5.5 Eşik tabloları

Eşik tablolarında ham OOF olasılığı eşiğe eşit veya daha yüksekse tahmin pozitiftir. Demo kademeleri üç ondalığa yuvarlanmış olasılığı kullanır. Düşük risk için `p < 0,3`, izlenecek için `0,3 ≤ p < 0,5`, yüksek risk için `p ≥ 0,5` koşulu geçerlidir. Bu yuvarlama nedeniyle eşik sınırındaki bazı örneklerin demo kademesi ile ham OOF sınıflaması farklı olabilir.

**`donem1`**

| Eşik | Duyarlılık | Kesinlik | Yanlış alarm | İşaretlenen öğrenci oranı |
|---|---|---|---|---|
| 0,2 | 0,887 | 0,726 | 0,215 | 0,479 |
| 0,3 | 0,849 | 0,792 | 0,144 | 0,420 |
| 0,4 | 0,802 | 0,835 | 0,102 | 0,376 |
| 0,5 | 0,761 | 0,879 | 0,067 | 0,339 |
| 0,6 | 0,725 | 0,913 | 0,044 | 0,311 |

**`kayit`**

| Eşik | Duyarlılık | Kesinlik | Yanlış alarm | İşaretlenen öğrenci oranı |
|---|---|---|---|---|
| 0,2 | 0,901 | 0,517 | 0,541 | 0,682 |
| 0,3 | 0,828 | 0,580 | 0,386 | 0,559 |
| 0,4 | 0,726 | 0,636 | 0,267 | 0,446 |
| 0,5 | 0,587 | 0,683 | 0,175 | 0,336 |
| 0,6 | 0,461 | 0,727 | 0,111 | 0,248 |

Kesinlik ve işaretlenen örnek oranı, veri setindeki %39,1 Dropout oranıyla ilişkilidir. Kayıt modelinde 0,3 eşiği, bu örneklemde öğrencilerin yarısından fazlasını işaretler.

#### 0,5 eşiğinde F1, accuracy ve karışıklık matrisi

OOF olasılıklarından doğrudan hesaplanan sonuçlar [CSV tablosunda](../reports/tables/siniflandirma_ve_karisiklik_matrisi.csv) yer alır. Pozitif sınıf Dropout, negatif sınıf Graduate'tir. TP ve TN doğru pozitif ve doğru negatif, FP ve FN yanlış pozitif ve yanlış negatif sayılarıdır.

| Aşama | F1 | Accuracy | TP | TN | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| `kayit` | 0,631 | 0,732 | 834 | 1822 | 387 | 587 |
| `donem1` | 0,816 | 0,866 | 1082 | 2060 | 149 | 339 |

### 5.6 Alt grup analizi (eşik = 0,5)

Cinsiyet bilgisi yalnızca alt grup denetiminde kullanılır. Duyarlılık, grupta okulu bırakanların yakalanma oranıdır. Yanlış alarm oranı, mezun olup pozitif işaretlenenlerin oranıdır. Ortalama tahmin ile gözlenen Dropout oranının yakınlığı, grubun yalnızca ortalamasındaki uyumu gösterir. Kalibrasyonun tüm olasılık aralığında sağlandığı sonucunu desteklemez.

**`donem1`**

| Değişken | Grup | n | Dropout oranı | Ort. tahmin | Duyarlılık | Yanlış alarm | ROC-AUC |
|---|---|---|---|---|---|---|---|
| Cinsiyet | 0 (kadın) | 2381 | 0,302 | 0,309 | 0,712 | 0,053 | 0,910 |
| Cinsiyet | 1 (erkek) | 1249 | 0,561 | 0,532 | 0,812 | 0,111 | 0,925 |
| Yaş | ≤ 20 | 2080 | 0,261 | 0,256 | 0,635 | 0,046 | 0,889 |
| Yaş | 21–25 | 646 | 0,457 | 0,451 | 0,776 | 0,103 | 0,929 |
| Yaş | > 25 | 904 | 0,646 | 0,635 | 0,872 | 0,131 | 0,936 |
| Burs | Yok | 2661 | 0,484 | 0,475 | 0,796 | 0,095 | 0,926 |
| Burs | Var | 969 | 0,138 | 0,138 | 0,425 | 0,023 | 0,816 |

**`kayit`**

| Değişken | Grup | n | Dropout oranı | Ort. tahmin | Duyarlılık | Yanlış alarm | ROC-AUC |
|---|---|---|---|---|---|---|---|
| Cinsiyet | 0 (kadın) | 2381 | 0,302 | 0,334 | 0,508 | 0,141 | 0,790 |
| Cinsiyet | 1 (erkek) | 1249 | 0,561 | 0,504 | 0,668 | 0,277 | 0,762 |
| Yaş | ≤ 20 | 2080 | 0,261 | 0,264 | 0,286 | 0,067 | 0,759 |
| Yaş | 21–25 | 646 | 0,457 | 0,462 | 0,637 | 0,288 | 0,767 |
| Yaş | > 25 | 904 | 0,646 | 0,639 | 0,841 | 0,572 | 0,698 |
| Burs | Yok | 2661 | 0,484 | 0,483 | 0,636 | 0,273 | 0,751 |
| Burs | Var | 969 | 0,138 | 0,144 | 0,119 | 0,014 | 0,730 |

[Alt grup tabloları](../reports/tables/) 0,3 ve 0,5 eşiğinin sonuçlarını içerir.

- Burslu öğrencilerde 0,5 eşiğindeki duyarlılık `kayit` için 0,119 ve `donem1` için 0,425'tir. Burssuz öğrencilerde değerler sırasıyla 0,636 ve 0,796'dır.
- 20 yaş ve altındaki öğrencilerde duyarlılık `kayit` için 0,286 ve `donem1` için 0,635'tir.
- Cinsiyetin modelden çıkarılması tek başına adaleti sağlamaz. Grupların duyarlılık ve yanlış alarm oranları farklıdır. Kayıt modelinde kadınlar için ortalama tahmin 0,334 ve gözlenen oran 0,302, erkekler için ise sırasıyla 0,504 ve 0,561'dir.
- Uluslararası öğrenciler (n = 86) ile özel eğitim ihtiyacı olan öğrenciler (n = 40) için örneklem sınırlıdır. Bu gruplar için güvenilir performans sonucu raporlanmamıştır.

### 5.7 Açıklanabilirlik (SHAP)

Her iki model için global TreeSHAP grafiği ve ortalama mutlak katkı tablosu üretilir. Ölçek log-odds'tur. [Kayıt grafiği](../reports/figures/shap_global_final_kayit.png) ve [kayıt tablosu](../reports/tables/shap_final_kayit_ortalama.csv), 15 değişkeni özetler. Aşağıda 21 değişkenli modelin ilk 10 değişkeni yer alır. [Birinci dönem grafiği](../reports/figures/shap_global_final.png) · [Tam tablo](../reports/tables/shap_final_ortalama.csv)

| # | Değişken | Ort. \|SHAP\| |
|---|---|---|
| 1 | 1. dönem: geçilen ders | 1,729 |
| 2 | 1. dönem: not ortalaması | 0,516 |
| 3 | Kayıt yaşı | 0,392 |
| 4 | Bölüm | 0,381 |
| 5 | Burslu | 0,367 |
| 6 | 1. dönem: kayıtlı olunan ders | 0,361 |
| 7 | Başvuru yolu | 0,167 |
| 8 | 1. dönem: sayılan (muaf) ders | 0,116 |
| 9 | Giriş notu | 0,112 |
| 10 | Babanın öğrenim durumu | 0,096 |

İlişkili değişkenler katkıyı paylaşabilir ve ters işaretli değerler birbirini kısmen dengeleyebilir. Bu nedenle yerel bir açıklamada tekil katkılarla birlikte `group_effects` alanındaki toplam katkılar da incelenebilir. Sıfır katkı nötrdür. Global önem değerleri kaydedilmiş modellerin eğitim verisindeki davranışını özetler. SHAP katkıları nedensellik veya bir müdahalenin etkisi hakkında kanıt sağlamaz.

### 5.8 Duyarlılık analizi: burs değişkeni çıkarılırsa

`Scholarship holder` değişkeninin kayıt anında mı yoksa dönem içinde mi belirlendiği belirsizdir (bkz. Sınırlılıklar). Değişken çıkarılıp aynı CV ile (CatBoost) yeniden değerlendirildi:

| Aşama | Değişken kümesi | ROC-AUC | PR-AUC (AP) | Brier |
|---|---|---|---|---|
| `kayit` | Burs dahil (15) | 0,800 ± 0,016 | 0,719 ± 0,028 | 0,176 ± 0,008 |
| `kayit` | Burs hariç (14) | 0,776 ± 0,016 | 0,695 ± 0,026 | 0,185 ± 0,007 |
| `donem1` | Burs dahil (21) | 0,925 ± 0,011 | 0,916 ± 0,009 | 0,097 ± 0,006 |
| `donem1` | Burs hariç (20) | 0,922 ± 0,010 | 0,912 ± 0,009 | 0,099 ± 0,006 |

Burs değişkeni çıkarıldığında ROC-AUC farkı `kayit` modelinde 0,024, `donem1` modelinde 0,003'tür. Burs bilgisi kayıt sonrasında belirleniyorsa, kayıt modelinin 0,800 değeri iyimser olabilir. Bu analiz ölçüm zamanını doğrulamaz. Burs bilgisi nihai modellerde yer alır.

### 5.9 Bireysel hata analizi (ek deney)

`python -m src.error_analysis` komutu aynı 5 katlı OOF düzeninde hatalı tahminlerin TreeSHAP açıklamalarını ilgili test katının modeliyle üretir. Her aşamada yanlış pozitif ve yanlış negatiflerden eşiğe en yakın ve en yüksek güvenli örnekler seçilir; temsilî veya rastgele örneklem oldukları iddia edilmez. Sonuçlar `reports/tables/oof_hata_ozeti.csv` ve `reports/tables/oof_hata_ornekleri.csv` dosyalarına yazılır. Deney tamamlanmış, aynı GitHub Actions ortamında standart OOF hesabıyla hata matrisi eşleşmiştir. [Hata analizi ve ortam farkları](OOF_HATA_ANALIZI.md) ayrı olarak belgelenmiştir.

## 6. Sınırlılıklar

- Veri Portekiz'deki tek bir yükseköğretim kurumuna aittir. Bağımsız dış doğrulama yapılmamıştır. Sonuçlar Türkiye'deki üniversitelere doğrudan genellenemez.
- Veri setinde okul bırakma tarihleri yer almaz. Çalışma geriye dönük ikili sınıflandırmadır ve tahminin bırakma olayından ne kadar önce yapılabildiği ölçülmemiştir. İleriye dönük erken uyarı başarısı doğrulanmamıştır.
- `Enrolled` sınıfı analiz dışında tutulmuştur. Sonucu henüz belli olmayan öğrenciler için model performansı bu değerlendirmeyle bilinemez.
- Burs bilgisinin ölçüm zamanı belirsizdir. Sonradan yapılan değişken seçimi çapraz doğrulama performansını iyimser gösterebilir.
- Cinsiyeti dışarıda bırakmak adaleti garanti etmez. Burslu ve genç öğrencilerde duyarlılık düşüktür. Grup ortalamalarının yakınlığı tam kalibrasyon kanıtı değildir.
- Ebeveyn bilgileri sosyoekonomik arka planın dolaylı göstergeleridir. SHAP, modelin bu bilgileri nasıl kullandığını açıklar ve nedensellik göstermez.
- Modelin okul bırakma oranını azalttığı gösterilmemiştir. Uygulama akademik demonstrasyon amaçlıdır.

## 7. Tekrarlanabilirlik

Çapraz doğrulama ve bootstrap için rastgelelik tohumu 42'dir. [ML kurulum ve rapor adımları](../README.md#ham-veri-ve-rapor-üretimi) veri yolunu ve komutları belirtir. Model JSON üst bilgileri veri SHA-256 özetini, değişken sırasını ve eğitim kütüphanelerinin sürümlerini içerir. Rapor komutu geçici değerlendirme modelleri kurar ve global SHAP için depodaki eğitilmiş modelleri okur.

## 8. Kaynaklar

- Realinho, V., Machado, J., Baptista, L., & Martins, M. V. (2022). Predicting Student Dropout and Academic Success. *Data*, 7(11), 146. https://doi.org/10.3390/data7110146
- Realinho, V., Vieira Martins, M., Machado, J., & Baptista, L. (2021). *Predict Students' Dropout and Academic Success* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5MC89
- Chouldechova, A. (2017). Fair prediction with disparate impact. *Big Data*, 5(2), 153–163.
- Kleinberg, J., Mullainathan, S., & Raghavan, M. (2017). Inherent trade-offs in the fair determination of risk scores. *ITCS 2017*.
- Mitchell, M., ve ark. (2019). Model cards for model reporting. *FAT\* 2019*.
