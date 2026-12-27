"""Ham veriyi okur, model girdilerini ve hedefi ayırır."""
import pandas as pd

RAW_PATH = "data/raw/data_3.csv"
RANDOM_STATE = 42

# Kategori kodları etiket görevi görür. Örneğin Course bölüm kodudur.
CATEGORICAL = [
    "Marital status", "Application mode", "Course", "Previous qualification",
    "Mother's qualification", "Father's qualification",
    "Mother's occupation", "Father's occupation",
]

# Kayıt modelinin 15 girdisi. Burs bilgisinin ölçüm zamanı belirsizdir.
ENROLLMENT = [
    "Marital status", "Application mode", "Application order", "Course",
    "Daytime/evening attendance", "Previous qualification",
    "Previous qualification (grade)", "Mother's qualification",
    "Father's qualification", "Mother's occupation", "Father's occupation",
    "Admission grade", "Displaced", "Scholarship holder", "Age at enrollment",
]

# İlk dönem bitince altı akademik gösterge daha kullanılabilir.
SEM1 = [
    "Curricular units 1st sem (credited)", "Curricular units 1st sem (enrolled)",
    "Curricular units 1st sem (evaluations)", "Curricular units 1st sem (approved)",
    "Curricular units 1st sem (grade)", "Curricular units 1st sem (without evaluations)",
]

FEATURE_SETS = {
    "final_kayit": ENROLLMENT,
    "final": ENROLLMENT + SEM1,
}

# Yalnızca burs bilgisinin etkisini inceleyen ek karşılaştırmada kullanılır.
for name in ("final_kayit", "final"):
    FEATURE_SETS[f"{name}_bursuz"] = [
        col for col in FEATURE_SETS[name] if col != "Scholarship holder"
    ]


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
