"""Tekrarlı tabakalı çapraz doğrulama ile model değerlendirme."""
import pandas as pd
from sklearn.model_selection import RepeatedStratifiedKFold, cross_validate

from src.data import RANDOM_STATE, get_xy
from src.models import build_model

# Eşikten bağımsız CV metrikleri. Accuracy ve F1 ayrıca OOF raporunda hesaplanır.
SCORING = {
    "roc_auc": "roc_auc",
    "pr_auc": "average_precision",
    "brier": "neg_brier_score",   # sklearn "büyük = iyi" ister, bu yüzden işareti eksi
}


def get_cv():
    """5 kat x 3 tekrar. Sabit seed: her model AYNI katlarda test edilir (adil karşılaştırma)."""
    return RepeatedStratifiedKFold(n_splits=5, n_repeats=3, random_state=RANDOM_STATE)


def evaluate(df, feature_set: str, model_name: str) -> dict:
    """Bir (değişken kümesi, model) çiftini CV ile değerlendirir; ortalama ve std döndürür."""
    X, y = get_xy(df, feature_set)
    model = build_model(model_name, list(X.columns))
    res = cross_validate(model, X, y, cv=get_cv(), scoring=SCORING, n_jobs=1, error_score="raise")
    out = {"kume": feature_set, "model": model_name}
    for k in SCORING:
        vals = res[f"test_{k}"] * (-1 if k == "brier" else 1)  # Brier'i tekrar pozitif yap
        out[k] = f"{vals.mean():.3f} ± {vals.std():.3f}"
    return out


def compare(df, feature_sets, model_names) -> pd.DataFrame:
    """Tüm kombinasyonları değerlendirip tek tabloda toplar."""
    rows = [evaluate(df, fs, m) for fs in feature_sets for m in model_names]
    return pd.DataFrame(rows)
