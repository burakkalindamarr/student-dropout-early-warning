"""İç içe (nested) CV: hiperparametre seçimi iç döngüde, tarafsız performans dış döngüde."""
import pandas as pd
from sklearn.model_selection import RandomizedSearchCV, RepeatedStratifiedKFold, StratifiedKFold, cross_validate

from src.data import RANDOM_STATE, get_xy
from src.evaluate import SCORING
from src.models import build_model

# Arama uzayları ('clf__' ön eki: pipeline içindeki 'clf' adımının parametresi demek)
PARAM_GRIDS = {
    "logreg": {"clf__C": [0.01, 0.03, 0.1, 0.3, 1, 3, 10]},   # C: düzenlileştirme gücünün tersi
    "catboost": {"clf__depth": [4, 6, 8],
                 "clf__learning_rate": [0.03, 0.05, 0.1],
                 "clf__iterations": [300, 500]},
}


def nested_cv(df, feature_set, model_name, n_iter=8, outer_repeats=1):
    """Dış döngü: 5 kat (performans ölçümü). İç döngü: 3 kat (ayar seçimi)."""
    X, y = get_xy(df, feature_set)
    search = RandomizedSearchCV(
        build_model(model_name, list(X.columns)), PARAM_GRIDS[model_name],
        n_iter=n_iter,
        scoring="average_precision",   # ayar seçim ölçütü: PR-AUC (başvuruda belirtilen, dengesiz sınıflar)
        cv=StratifiedKFold(3, shuffle=True, random_state=RANDOM_STATE),
        random_state=RANDOM_STATE, refit=True)
    outer = RepeatedStratifiedKFold(n_splits=5, n_repeats=outer_repeats, random_state=RANDOM_STATE)
    res = cross_validate(search, X, y, cv=outer, scoring=SCORING,
                         return_estimator=True, error_score="raise")
    ozet = {"kume": feature_set, "model": model_name}
    for k in SCORING:
        v = res[f"test_{k}"] * (-1 if k == "brier" else 1)
        ozet[k] = f"{v.mean():.3f} ± {v.std():.3f}"
    secilen = pd.DataFrame([e.best_params_ for e in res["estimator"]])   # her dış katta seçilen ayarlar
    return ozet, secilen
