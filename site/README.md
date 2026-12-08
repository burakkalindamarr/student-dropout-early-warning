# Akademik İçgörü

**Canlı site:** https://akademik-icgoru.vercel.app

Akademik İçgörü, üniversite öğrencilerinde okulu bırakma riskini tahmin eden bitirme projesinin web sitesidir. Risk iki zaman noktasında tahmin edilir:

- **Dönem başı:** kayıt sırasında bilinen 15 bilgiyle.
- **1. dönem sonu:** bu bilgilere ilk dönemin 6 akademik göstergesi eklenerek, toplam 21 bilgiyle.

Tahminleri CatBoost modelleri yapar. Her tahminin hangi bilgilerden etkilendiği SHAP yöntemiyle gösterilir.

## Sayfalar

| Sayfa | İçerik |
|---|---|
| **Genel Bakış** | Araştırmanın amacı ve temel sonuçları: 3.630 öğrencilik analiz örneklemi, dönem başı ROC-AUC 0,800, 1. dönem sonu ROC-AUC 0,925, okulu bırakma oranı %39,15. |
| **Veri Seti Analizi** | Örneklemin nasıl seçildiği ve hedef değişkenin dağılımı. Bir değişken seçilerek öğrencilerin dağılımı ve okulu bırakma oranı incelenebilir. |
| **Öğrenci Analizi** | Örnek öğrencilerin ya da yüklenen bir CSV dosyasındaki öğrencilerin risk tahmini ve risk kademesi. Liste aranabilir ve kademeye göre süzülebilir. |
| **Öğrenci Detayı** | Bir öğrencinin tahmini okulu bırakma olasılığı ve bu tahmini en çok etkileyen beş bilgi. |
| **Tek Öğrenci Tahmini** | Bir öğrencinin bilgileri forma girilerek risk tahmini alınır. |
| **Model Performansı** | Çapraz doğrulama sonuçları, iki aşamanın karşılaştırması, CatBoost ile lojistik regresyonun karşılaştırması ve farklı risk eşiklerindeki başarı. |
| **Açıklanabilir Yapay Zekâ** | İki modelde hangi bilgilerin tahmine ne kadar katkı yaptığı (global SHAP). |
| **Model ve Yöntem** | Araştırmanın adımları (veri hazırlama, değişken seçimi, model eğitimi, değerlendirme, açıklama), iki aşamada kullanılan bilgiler, veri sızıntısını önlemek için çıkarılan değişkenler ve araştırmanın sınırlılıkları. |

## Risk kademeleri

Her öğrenci tahmini olasılığa göre üç kademeden birine yerleştirilir: **Yüksek risk**, **İzlenecek** ve **Düşük risk**.

## Veri

Site, Portekiz'deki bir yükseköğretim kurumunun açık verisiyle eğitilmiş modelleri kullanır: *UCI Predict Students' Dropout and Academic Success* (Realinho ve ark., 2021, CC BY 4.0). Sonucu henüz belli olmayan öğrenciler analize alınmamıştır. Cinsiyet yalnızca denetim için gösterilir, model girdisi değildir.

## Önemli notlar

- Site yalnızca akademik sunum ve gösterim içindir. Tahminler öğrenciler hakkında otomatik karar vermek için kullanılmamalıdır.
- Siteye yalnızca sentetik veri girin. Gerçek öğrenci verisi girmeyin ve yüklemeyin.
- SHAP değerleri tahmine katkıyı gösterir; okulu bırakmanın nedenini göstermez.
