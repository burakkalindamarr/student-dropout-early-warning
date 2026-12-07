# Model Kartı — Okul Bırakma Riski Erken Tahmin Modeli (v1.0.0)

Bu belge, modelin ne yaptığını, nasıl değerlendirildiğini ve **nerede güvenilmemesi gerektiğini** açıklar. Tüm sayılar `python -m src.report` çıktısındandır (`reports/tables/`).

## 1. Model özeti

| | |
|---|---|
| Tür | CatBoost sınıflandırıcı (500 iterasyon, öğrenme oranı 0,05, derinlik 6; hiperparametre ayarı performansı değiştirmediği için sabit) |
| Çıktı | Okulu bırakma olasılığı (0–1) ve risk kademesi |
| Aşamalar | `kayit` (dönem başı, 15 değişken) ve `donem1` (1. dönem sonu, 21 değişken) |
| Karşılaştırma modeli | Lojistik regresyon; taban çizgisi: sınıf oranını tahmin eden basit model |
| Açıklama | SHAP (CatBoost yerleşik TreeSHAP), log-odds ölçeğinde |
| Eğitim | Nihai modeller tüm veriyle (n = 3630) eğitilir; performans kanıtı çapraz doğrulama sonuçlarıdır, eğitim skoru değil |

## 2. Kullanım amacı

**Amaç:** Akademik danışmanların destek sunabileceği öğrencileri erken belirlemelerine yardım eden bir **karar destek** aracı.

**Kapsam dışı kullanımlar:**

- Öğrenciye ilişkin otomatik karar (kayıt silme, burs kesme, kabul reddi vb.).
- Öğrencileri etiketleyerek ayırmak ya da damgalamak.
- Bu modelin eğitildiği kurumdan (Portekiz'de bir yükseköğretim kurumu) farklı bir kurumda yerel doğrulama yapılmadan kullanılması.
- Bireysel nedensellik iddiası (ör. "bursu olduğu için bırakmayacak").

## 3. Veri

- **Kaynak:** UCI, *Predict Students' Dropout and Academic Success* (Realinho ve ark., 2021; CC BY 4.0). Portekiz'de bir politeknik enstitüde kayıtlı lisans öğrencileri.
- **Etiket:** `Dropout = 1`, `Graduate = 0`. Etiket kurum kayıtlarından alınmıştır ve dersin normal süresinin sonundaki durumu ifade eder. Etiketin ayrıntılı operasyonel tanımı (ör. kurum değiştirenlerin kodlanması) bu çalışmada bağımsız olarak doğrulanmamıştır, kaynak makaleye bağlıdır.
- **Örneklem:** 4424 öğrenciden `Enrolled` (sonucu henüz belli olmayan) öğrenciler çıkarıldıktan sonra 3630 öğrenci; Dropout oranı %39,1.
- **Eksik veri:** Yok (veri setinin yayımlayıcıları ön işlemeyi tamamlamıştır).

### Kullanılan ve kullanılmayan değişkenler

| Grup | Karar | Gerekçe |
|---|---|---|
| `Target` | Hedef | — |
| 2. dönem göstergeleri (6) | Çıkarıldı | Tahmin anında bilinmez |
| Makroekonomik değişkenler (işsizlik, enflasyon, GDP) | Çıkarıldı | Öğrenciye değil döneme özgü; dönemi ezberleme riski |
| `Debtor`, `Tuition fees up to date` | Çıkarıldı | Dönem içinde, muhtemelen bırakmanın sonucu olarak değişir (zamansal sızıntı) |
| `Educational special needs`, `International`, `Nationality` | Çıkarıldı | %95'ten fazlası tek değer; model öğrenemez, alt grup değerlendirmesi yapılamaz |
| `Gender` | Çıkarıldı | Hassas değişken; performansa katkısı gürültü düzeyinde (ROC-AUC 0,926 → 0,925). Cinsiyet **denetimde** kullanılır |
| 15 kayıt değişkeni | Kullanıldı (`kayit`) | Bölüm, başvuru yolu, yaş, burs, giriş notu, ebeveyn öğrenim/meslek vb. |
| 6 birinci dönem göstergesi | Kullanıldı (`donem1` = kayıt + 6) | Sayılan, kayıtlı, değerlendirilen, geçilen ders, not ortalaması, değerlendirmesiz ders |

**Veriye bakıldıktan sonra verilen kararlar (şeffaflık notu):** Ana değişken kümesi (25 değişken) başvuruda önceden tanımlıydı. Nihai kümedeki dört çıkarım sonradan, değişken dağılımlarına (sabit sütunlar) ve bir ablasyon denemesine (cinsiyet) dayanarak yapılmıştır. Ebeveyn öğrenim ve meslek değişkenlerinin çıkarılması da denendi; birinci dönem modelinde performansa katkısı görülmedi, ancak yalnızca kayıt modelinde küçük bir katkı (ROC-AUC ≈ 0,794 → 0,804) görüldüğü ve kayıt öncesi bilgi az olduğu için **bilinçli olarak tutuldu**. Bu değişkenler değiştirilemez sosyoekonomik arka planın vekilidir (bkz. Sınırlılıklar).

## 4. Değerlendirme yöntemi

- **Çapraz doğrulama:** 3 tekrarlı 5 katlı tabakalı CV; tüm modeller aynı katlarda değerlendirilir. Ön işleme her katın içinde `Pipeline` ile yapılır.
- **Hiperparametre:** İç içe (nested) CV ile denendi (PR-AUC ile seçim). Ayar performansı anlamlı değiştirmedi ve seçilen ayarlar katlar arasında tutarsızdı; bu yüzden sabit ayarlar kullanıldı.
- **Metrikler:** ROC-AUC, PR-AUC (taban çizgisi = Dropout oranı) ve Brier skoru. ± değerleri katlar arası standart sapmadır; katlar eğitim verisini paylaştığı için bağımsız değildir ve gerçek belirsizlik biraz daha geniştir.
- **Güven aralıkları:** Out-of-fold tahminler üzerinde 1000 bootstrap. Yalnızca "hangi öğrencilerin örneklendiği" belirsizliğini yakalar.
- **Önceki denemeler:** Proje başında aynı veri üzerinde tek bir %80/%20 bölmeyle ön deneyler yapıldı ve test kümesine birden fazla kez bakıldı. Bu nedenle ana kanıt olarak o bölme değil, yukarıdaki CV kullanılmıştır.

## 5. Sonuçlar

### 5.1 Model karşılaştırması (CV, ortalama ± std)

| Aşama | Model | ROC-AUC | PR-AUC | Brier (düşük iyi) |
|---|---|---|---|---|
| `kayit` | Taban çizgisi | 0,500 ± 0,000 | 0,391 ± 0,001 | 0,238 ± 0,000 |
| `kayit` | Lojistik regresyon | 0,798 ± 0,013 | 0,713 ± 0,024 | 0,177 ± 0,006 |
| `kayit` | **CatBoost** | **0,800 ± 0,016** | **0,719 ± 0,028** | **0,176 ± 0,008** |
| `donem1` | Taban çizgisi | 0,500 ± 0,000 | 0,391 ± 0,001 | 0,238 ± 0,000 |
| `donem1` | Lojistik regresyon | 0,921 ± 0,009 | 0,911 ± 0,009 | 0,099 ± 0,005 |
| `donem1` | **CatBoost** | **0,925 ± 0,011** | **0,916 ± 0,009** | **0,097 ± 0,006** |

**Yorum:** Birinci dönem bilgisi eklenince ROC-AUC 0,80'den 0,92'ye çıkıyor; fark dalgalanmanın yaklaşık on katı. İki model birbirinden **istatistiksel olarak ayırt edilemiyor**; CatBoost, kategorik değişkenlerin SHAP açıklamalarının orijinal sütun düzeyinde kalması ve önceden belirlenen plana uygunluk nedeniyle seçildi, performans üstünlüğü nedeniyle değil.

### 5.2 Bootstrap %95 güven aralıkları (nihai CatBoost, out-of-fold)

| Aşama | ROC-AUC | PR-AUC |
|---|---|---|
| `kayit` | 0,798 [0,784; 0,812] | 0,712 [0,686; 0,735] |
| `donem1` | 0,923 [0,913; 0,932] | 0,915 [0,904; 0,926] |

### 5.3 Duyarlılık analizi: 1. dönemde hiç değerlendirmeye girmeyen öğrenciler çıkarılırsa (`donem1`, n = 3309, Dropout oranı %35,5)

| Model | ROC-AUC | PR-AUC | Brier |
|---|---|---|---|
| Taban çizgisi | 0,500 ± 0,000 | 0,355 ± 0,000 | 0,229 ± 0,000 |
| Lojistik regresyon | 0,916 ± 0,015 | 0,897 ± 0,016 | 0,097 ± 0,009 |
| CatBoost | 0,917 ± 0,012 | 0,899 ± 0,013 | 0,096 ± 0,008 |

321 öğrenci çıkarılınca ROC-AUC 0,925 → 0,917. **Performans bu gruptan gelmiyor.** (İki örneklem aynı öğrencileri içermediği için kesin bir eşleşmiş karşılaştırma değildir.)

### 5.4 Kalibrasyon

Nihai modellerin out-of-fold kalibrasyon eğrisi `reports/figures/kalibrasyon_final.png` dosyasındadır. `donem1` modelinde eğri köşegene çok yakındır (Brier 0,098). `kayit` modelinde (Brier 0,177) eğri genel olarak köşegene yakındır; en yüksek risk bölmesinde model riski hafif abartır (tahmin ≈ 0,88, gerçekleşen ≈ 0,82), 0,5 civarındaki bölmede hafif küçümser (tahmin ≈ 0,49, gerçekleşen ≈ 0,55). Bu sapmalar, bölme başına yaklaşık 360 öğrenciden gelen örnekleme belirsizliğinin sınırındadır. Alt gruplarda ortalama tahmin, gerçek orana yakındır (aşağıdaki tablolara bakın, `kayit` modelinde cinsiyet grupları istisnadır); ek kalibrasyon uygulanmadı.

### 5.5 Eşik tabloları

Risk kademeleri varsayılan olarak olasılık ≥ 0,5 *Yüksek risk*, 0,3–0,5 *İzlenecek*. Eşikler bir **politika** kararıdır; aşağıdaki tablo seçimin sonuçlarını gösterir.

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

**Dikkat:** *Kesinlik* ve *işaretlenen öğrenci oranı* bu veri setinin Dropout oranına (%39,1) bağlıdır. Dropout oranı daha düşük bir kurumda aynı eşikte kesinlik belirgin düşer ve işaretlenen oran değişir. Duyarlılık ve yanlış alarm oranı bu kaymadan daha az etkilenir. Dönem başı (`kayit`) modelinde 0,3 eşiği öğrencilerin yarısından fazlasını işaretler; bu aşamada model bir **sıralama ve ilk bakış** aracı olarak, kesin sınıflandırıcı olarak değil, kullanılmalıdır.

### 5.6 Alt grup analizi (eşik = 0,5)

Cinsiyet modele girdi **değildir**; denetimde kullanılır. Duyarlılık = gerçekten bırakanların yakalanma oranı, yanlış alarm = bırakmayanların işaretlenme oranı. `ort. tahmin` ile `Dropout oranı` ne kadar yakınsa o grupta kalibrasyon o kadar iyidir.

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

0,3 eşiği için tablolar `reports/tables/*_alt_gruplar.csv` dosyalarındadır.

**Bulgular:**

1. **Gruplar içinde olasılıklar büyük ölçüde kalibre.** İstisna: `kayit` modelinde cinsiyet grupları (kadınlar için ortalama tahmin 0,334 > gerçek 0,302; erkekler için 0,504 < gerçek 0,561). Cinsiyet modele girmediği için erkeklerin riski ortalama ~6 puan düşük tahmin ediliyor.
2. **Tek eşikte yakalama oranları gruplar arasında eşit değil.** Dropout oranı düşük gruplarda (kadınlar, ≤ 20 yaş, burslular) model daha az alarm veriyor, dolayısıyla hem yanlış alarm hem duyarlılık düşük. Gruplar içinde kalibre bir modelde taban oranları farklıyken eşit duyarlılık ile eşit yanlış alarm oranı aynı anda sağlanamaz (bkz. Chouldechova, 2017; Kleinberg ve ark., 2016). Bu bir hata değil, bilinen bir denge; ancak **raporlanması gerekir**.
3. **En ciddi sapma burslu öğrencilerde.** `donem1` modelinde duyarlılık 0,425 (burssuzlarda 0,796), ROC-AUC 0,816 (diğerlerinde 0,926). Model yalnızca bu gruba düşük risk atamıyor, grup içinde bırakanları ayırt etmekte de zayıf. 0,3 eşiğinde duyarlılık ~0,53. `kayit` modelinde burslu öğrencilerde duyarlılık 0,119, yani dönem başında bu grup için "Yüksek risk" kademesi pratikte neredeyse hiç tetiklenmiyor.
4. **Genç öğrencilerde (≤ 20 yaş) duyarlılık düşük:** `donem1` 0,635, `kayit` 0,286.
5. **Değerlendirilemeyen gruplar:** Uluslararası öğrenciler (n = 86) ve özel eğitim ihtiyacı olan öğrenciler (n = 40) örneklem küçüklüğü nedeniyle **hiçbir iddia yapılamayacak kadar küçüktür**. Bu grupların model tarafından nasıl ele alındığı bilinmemektedir.

### 5.7 Açıklanabilirlik (SHAP)

Nihai `donem1` modeli (21 değişken) için ortalama |SHAP| değerleri (log-odds), ilk 10 değişken (tam liste: `reports/tables/shap_final_ortalama.csv`, grafik: `reports/figures/shap_global_final.png`):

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

**Grup düzeyinde:** Bir öğrenci için grup içindeki SHAP katkıları önce toplanıp sonra mutlak ortalama alındığında, 6 birinci dönem göstergesinin etkisi (2,007) 15 kayıt değişkeninin etkisinin (0,912) yaklaşık 2,2 katıdır. Kayıt değişkenleri de ihmal edilebilir değildir; bu, yalnızca kayıt bilgisiyle elde edilen ROC-AUC ≈ 0,80 ile tutarlıdır. Ebeveyn bilgilerinden yalnızca babanın öğrenim durumu ilk 10'a girer (en alt sırada), yani ebeveyn değişkenlerinin birinci dönem modeline katkısı sınırlıdır. Değişken başına etki hesabı değil, grup toplamıdır; gruplar farklı büyüklüktedir (6 ve 15 değişken).

SHAP değerlerini yorumlarken:

- SHAP **modelin davranışını** açıklar, nedensellik göstermez. "Burslu olmak riski azaltıyor" ifadesi, modelin bu örüntüyü kullandığı anlamına gelir, bir müdahalenin sonucunu göstermez.
- İlişkili değişkenler (geçilen, kayıtlı, değerlendirilen ders sayısı, not) katkıyı paylaşır ve ters işaretli katkılar birbirini kısmen götürebilir. Bu yüzden arayüzde **grup düzeyindeki toplam etki** (`group_effects`) tek tek katkılardan önce gösterilmelidir.
- Nihai model tüm veriyle eğitildiği için SHAP değerleri eğitim verisi üzerindedir; performans kanıtı değil, açıklama içindir.

### 5.8 Duyarlılık analizi: burs değişkeni çıkarılırsa

`Scholarship holder` değişkeninin kayıt anında mı yoksa dönem içinde mi belirlendiği belirsizdir (bkz. Sınırlılıklar). Değişken çıkarılıp aynı CV ile (CatBoost) yeniden değerlendirildi:

| Aşama | Değişken kümesi | ROC-AUC | PR-AUC | Brier |
|---|---|---|---|---|
| `kayit` | Burs dahil (15) | 0,800 ± 0,016 | 0,719 ± 0,028 | 0,176 ± 0,008 |
| `kayit` | Burs hariç (14) | 0,776 ± 0,016 | 0,695 ± 0,026 | 0,185 ± 0,007 |
| `donem1` | Burs dahil (21) | 0,925 ± 0,011 | 0,916 ± 0,009 | 0,097 ± 0,006 |
| `donem1` | Burs hariç (20) | 0,922 ± 0,010 | 0,912 ± 0,009 | 0,099 ± 0,006 |

**Yorum:** `donem1` modeli burs bilgisine neredeyse bağımlı değildir (ROC-AUC farkı 0,003, dalgalanma içinde). `kayit` modelinde fark daha belirgindir (0,024): dönem başı tahmin performansının bir kısmı burs bilgisine dayanmaktadır. Burs bilgisi gerçekte kayıt sonrasında belirleniyorsa, `kayit` modelinin 0,80'lik ROC-AUC değeri **iyimser** olabilir; bu durumda daha güvenilir tahmin 0,78 civarındadır. Bu analiz sızıntıyı kanıtlamaz, yalnızca belirsizliğin büyüklüğünü gösterir. Burs değişkeni, modelde tutulmaya devam edilmektedir.

## 6. Sınırlılıklar

1. **Tek kurum, tek ülke.** Genellenebilirlik bilinmiyor. Başka bir kurumda yerel doğrulama ve olasılık kalibrasyonu yeniden yapılmalıdır. Bu veri setindeki Dropout oranı (%39,1) tipik bir kurumdan yüksek olabilir.
2. **Etiket nedeni ayırt etmez.** Akademik, mali, kişisel ve kurum değişikliği nedenleri tek sınıfta toplanır.
3. **Seçilim yanlılığı.** `Enrolled` öğrenciler eğitimde yok; arayüzde skor göstereceğimiz hâlâ okuyan öğrencileri model hiç görmedi.
4. **`Scholarship holder` değişkeninin ölçüm zamanı belirsizdir.** Kayıt anında mı yoksa dönem içinde mi belirlendiği veri belgesinde net değildir; sızıntı olasılığı dışlanamaz. Bu değişken kullanıldı; çıkarılırsa dönem başı modelinin ROC-AUC'si 0,800'den 0,776'ya, 1. dönem modelinin 0,925'ten 0,922'ye düşer (bkz. 5.8). Burslu öğrenciler ayrıca model performansının en zayıf olduğu gruptur.
5. **Ebeveyn öğrenim ve meslek değişkenleri** değiştirilemez sosyoekonomik arka planın vekilidir. Müdahaleye konu edilemezler ve sınıf temelli ayrımcılık riski taşırlar. Bu değişkenler arayüzde bir öğrenciyi "riskli" yapan ana neden olarak sunulmamalıdır.
6. **Cinsiyetin modelden çıkarılması adaleti sağlamaz.** Bölüm, yaş gibi değişkenler vekil görevi görür; cinsiyet grupları arasındaki yakalama farkı cinsiyet çıkarıldıktan sonra da sürmektedir.
7. **Sıfır değerlendirmeli öğrenciler** (321 kişi; bunların %76,6'sı Dropout). Bu grupta model ayırt edici değil; arayüz bu öğrencilere uyarı gösterir.
8. **Kesinlik ve işaretlenen oran** bu veri setinin taban oranına bağlıdır (bkz. 5.5).
9. **Gerçek dünya etkisi ölçülmedi.** Modelin kullanımının öğrencilerin bırakma oranlarını azalttığına dair bir kanıt yoktur; bu çalışma yalnızca tahmin doğruluğunu inceler.
10. **Küçük sayısal farklar:** Aynı kodun farklı makinelerde ürettiği olasılıklar yaklaşık ±0,02 düzeyinde farklı olabilir.

## 7. Etik değerlendirme ve kullanım önerileri

- **İnsan gözetimi:** Çıktı bir danışmanın değerlendirmesinin yerine geçmez, onu destekler. Öğrenci hakkında karar, modelin skoruna dayandırılmamalıdır.
- **Damgalama riski:** "Riskli" etiketi öğrencinin kendisiyle paylaşılmamalı ya da yalnızca destek sunma amacıyla kullanılmalıdır. Arayüz dili "destek ihtiyacı" gibi damgalamayan ifadeleri tercih etmelidir.
- **Adillik izleme:** Dağıtım sonrasında alt grup performansı düzenli izlenmelidir (bu depodaki `fairness.py` ve `report.py` yeniden kullanılabilir).
- **Gizlilik:** Öğrenci verisi kişisel veridir; 6698 sayılı KVKK kapsamında amaçla sınırlılık, erişim kontrolü ve saklama süresi gereklidir.
- **Eşikler** kurumun destek kapasitesine göre belirlenmelidir; işaretlenen öğrenci sayısı kapasiteyi aşıyorsa eşik yükseltilmeli ya da yalnızca en yüksek riskli öğrenciler listelenmelidir.

## 8. Tekrarlanabilirlik

- Tüm rastgelelik `RANDOM_STATE = 42` ile sabitlenmiştir.
- Her modelin `models/<aşama>.json` dosyası, eğitim verisinin SHA-256 özetini, değişken listesini, kütüphane sürümlerini ve eğitim zamanını içerir.
- Tabloların tamamı `python -m src.report` ile yeniden üretilir.
- Tahmin katmanı girdileri doğrular: imkânsız değerler (negatif yaş, 0/1 dışı burs, 0–200 dışı not, geçilen ders > kayıtlı ders) reddedilir; eğitimde görülmemiş kategori kodları ve eğitim aralığı dışındaki değerler uyarı (`flags`) olarak döner. Kategorik kodlar `171` ve `171.0` biçiminde aynı işlenir (testlerle korunur).

## 9. Kaynaklar

- Realinho, V., Machado, J., Baptista, L., & Martins, M. V. (2022). Predicting Student Dropout and Academic Success. *Data*, 7(11), 146. https://doi.org/10.3390/data7110146
- Realinho, V., Vieira Martins, M., Machado, J., & Baptista, L. (2021). *Predict Students' Dropout and Academic Success* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5MC89
- Chouldechova, A. (2017). Fair prediction with disparate impact. *Big Data*, 5(2), 153–163.
- Kleinberg, J., Mullainathan, S., & Raghavan, M. (2017). Inherent trade-offs in the fair determination of risk scores. *ITCS 2017*.
- Mitchell, M., ve ark. (2019). Model cards for model reporting. *FAT\* 2019*.
