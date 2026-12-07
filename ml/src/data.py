"""Veri yükleme, temizleme ve değişken kümelerinin tanımı."""
import pandas as pd

RAW_PATH = "data/raw/data_3.csv"
RANDOM_STATE = 42  # tekrarlanabilirlik: tüm rastgelelik bu tohuma bağlı

# Kategorik KOD içeren sütunlar: sayı gibi görünür ama sıralama/büyüklük anlamı yoktur.
# (Örn. Course=9500 ile 9238 arasında "uzaklık" yok.) Modelde kategorik muamele görecek.
CATEGORICAL = [
    "Marital status", "Application mode", "Course", "Previous qualification",
    "Nationality", "Mother's qualification", "Father's qualification",
    "Mother's occupation", "Father's occupation",
]

# İlk kayıt kümesi: 19 değişken (bursun ölçüm zamanı belirsiz, Debtor/Tuition dışarıda).
ENROLLMENT = [
    "Marital status", "Application mode", "Application order", "Course",
    "Daytime/evening attendance", "Previous qualification",
    "Previous qualification (grade)", "Nationality", "Mother's qualification",
    "Father's qualification", "Mother's occupation", "Father's occupation",
    "Admission grade", "Displaced", "Educational special needs", "Gender",
    "Scholarship holder", "Age at enrollment", "International",
]

# 1. dönem sonu bilgileri (6 gösterge). 2. dönem ve makro değişkenler bilinçli olarak YOK.
SEM1 = [
    "Curricular units 1st sem (credited)", "Curricular units 1st sem (enrolled)",
    "Curricular units 1st sem (evaluations)", "Curricular units 1st sem (approved)",
    "Curricular units 1st sem (grade)", "Curricular units 1st sem (without evaluations)",
]

FEATURE_SETS = {"kayit": ENROLLMENT, "kayit_ve_1donem": ENROLLMENT + SEM1}


def load_data(path: str = RAW_PATH) -> pd.DataFrame:
    """Ham CSV'yi okur, sütun adlarını düzeltir, ikili hedefi üretir."""
    df = pd.read_csv(path, sep=";")
    df.columns = df.columns.str.strip()                      # 'attendance\t' içindeki gizli tab'ı siler
    df = df.rename(columns={"Nacionality": "Nationality"})   # yazım hatası düzeltmesi
    df = df[df["Target"] != "Enrolled"].copy()               # sonucu kesinleşmemiş kayıtlar dışlanır
    df["dropout"] = (df["Target"] == "Dropout").astype(int)  # Dropout=1, Graduate=0
    return df.reset_index(drop=True)


def get_xy(df: pd.DataFrame, feature_set: str):
    """Seçilen değişken kümesi için (X, y) döndürür. Target sütunu X'e asla girmez."""
    cols = FEATURE_SETS[feature_set]
    return df[cols].copy(), df["dropout"]


# Nihai kümeler: veri incelemesinden sonra yapılan dört çıkarım.
#  - neredeyse sabit sütunlar (%95+ tek değer): Educational special needs, International, Nationality
#  - hassas değişken, ön ablasyonda sınırlı performans farkı: Gender
#  Ebeveyn öğrenim/meslek sütunları bilinçli olarak KALIR: kayıt öncesi bilgi az, kayıt modeline küçük katkı veriyor.
DROPPED_FINAL = ["Educational special needs", "International", "Nationality", "Gender"]
FEATURE_SETS["final_kayit"] = [c for c in ENROLLMENT if c not in DROPPED_FINAL]                  # dönem başı modeli
FEATURE_SETS["final"] = [c for c in FEATURE_SETS["kayit_ve_1donem"] if c not in DROPPED_FINAL]   # 1. dönem sonu modeli
