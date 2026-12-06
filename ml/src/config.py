"""Proje genelinde kullanılan ayarlar. Eşikler bir POLİTİKA kararıdır; kurum kapasitesine göre değiştirilebilir."""

MODELS_DIR = "models"
MODEL_VERSION = "1.0.0"

# Aşama adı -> src/data.py içindeki değişken kümesi adı
STAGES = {
    "kayit": "final_kayit",   # dönem başı: yalnızca kayıt bilgileri (15 değişken)
    "donem1": "final",        # 1. dönem sonu: kayıt + 1. dönem göstergeleri (21 değişken)
}

# Risk kademeleri: olasılık >= eşik ise o kademe (büyükten küçüğe kontrol edilir)
THRESHOLDS = {"yuksek": 0.5, "izlenecek": 0.3}
TIER_LABELS = {"yuksek": "Yüksek risk", "izlenecek": "İzlenecek", "dusuk": "Düşük risk"}

# Arayüzde gösterilecek Türkçe değişken adları
FEATURE_LABELS = {
    "Marital status": "Medeni durum",
    "Application mode": "Başvuru yolu",
    "Application order": "Başvuru tercih sırası",
    "Course": "Bölüm",
    "Daytime/evening attendance": "Gündüz/akşam eğitimi",
    "Previous qualification": "Önceki öğrenim türü",
    "Previous qualification (grade)": "Önceki öğrenim notu",
    "Mother's qualification": "Annenin öğrenim durumu",
    "Father's qualification": "Babanın öğrenim durumu",
    "Mother's occupation": "Annenin mesleği",
    "Father's occupation": "Babanın mesleği",
    "Admission grade": "Giriş notu",
    "Displaced": "Yerinden edilmiş öğrenci",
    "Scholarship holder": "Burslu",
    "Age at enrollment": "Kayıt yaşı",
    "Curricular units 1st sem (credited)": "1. dönem: sayılan (muaf) ders",
    "Curricular units 1st sem (enrolled)": "1. dönem: kayıtlı olunan ders",
    "Curricular units 1st sem (evaluations)": "1. dönem: değerlendirme sayısı",
    "Curricular units 1st sem (approved)": "1. dönem: geçilen ders",
    "Curricular units 1st sem (grade)": "1. dönem: not ortalaması",
    "Curricular units 1st sem (without evaluations)": "1. dönem: değerlendirmesiz ders",
}
