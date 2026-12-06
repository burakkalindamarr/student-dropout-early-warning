"""Üç model + taban çizgisi için Pipeline fabrikası."""
import numpy as np
from catboost import CatBoostClassifier
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from src.data import CATEGORICAL, RANDOM_STATE


class CatBoostSK(ClassifierMixin, BaseEstimator):
    """CatBoost'u sklearn ile uyumlu sarmalayıcı.

    Neden gerekli? sklearn her katta modeli clone() ile kopyalar ve __init__'e verilen
    parametrelerin DEĞİŞMEDEN saklanmasını bekler. CatBoost cat_features'ı kendi içinde
    değiştirdiği için clone başarısız olur. Burada parametreler olduğu gibi saklanır,
    gerçek CatBoost modeli ise fit() içinde oluşturulur.
    """

    def __init__(self, cat_features=(), iterations=500, learning_rate=0.05,
                 depth=6, random_seed=RANDOM_STATE):
        self.cat_features = cat_features      # değiştirmeden sakla (clone kuralı)
        self.iterations = iterations
        self.learning_rate = learning_rate
        self.depth = depth
        self.random_seed = random_seed

    def fit(self, X, y):
        self.model_ = CatBoostClassifier(     # gerçek model burada kurulur
            iterations=self.iterations, learning_rate=self.learning_rate,
            depth=self.depth, random_seed=self.random_seed, verbose=0, allow_writing_files=False,
            cat_features=list(self.cat_features))
        self.model_.fit(X, y)
        self.classes_ = np.asarray(self.model_.classes_)   # sklearn metrikleri için gerekli
        return self

    def predict_proba(self, X):
        return self.model_.predict_proba(X)

    def predict(self, X):
        return self.model_.predict(X).ravel()


def _to_str(X):
    """Kategorik kodları metne çevirir (CatBoost, kodları sayı değil kategori saymalı)."""
    X = X.copy()
    for c in X.columns:
        X[c] = X[c].astype(str)
    return X


def _split_cols(columns):
    """Verilen sütunları kategorik ve sayısal olarak ayırır."""
    cat = [c for c in columns if c in CATEGORICAL]
    num = [c for c in columns if c not in CATEGORICAL]
    return cat, num


def build_model(name: str, columns: list):
    """name: 'dummy' | 'logreg' | 'rf' | 'catboost'. Tam bir Pipeline döndürür."""
    cat, num = _split_cols(columns)

    if name == "dummy":  # taban çizgisi: hep sınıf oranını tahmin eder
        return DummyClassifier(strategy="prior")

    if name == "catboost":
        # CatBoost kategorikleri kendisi işler; ölçekleme gerekmez
        return Pipeline([
            ("to_str_cat", ColumnTransformer(
                [("cat", FunctionTransformer(_to_str), cat)],
                remainder="passthrough", verbose_feature_names_out=False
            ).set_output(transform="pandas")),
            ("clf", CatBoostSK(cat_features=tuple(cat))),   # tuple: clone için güvenli
        ])

    # lojistik regresyon ve RF: kategorikler one-hot, sayısallar (LR için) ölçekli
    num_step = StandardScaler() if name == "logreg" else "passthrough"
    prep = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), cat),   # test katında yeni kategori gelirse hata vermez
        ("num", num_step, num),
    ])
    if name == "logreg":
        clf = LogisticRegression(max_iter=2000, random_state=RANDOM_STATE)
    elif name == "rf":
        clf = RandomForestClassifier(n_estimators=500, min_samples_leaf=3,
                                     random_state=RANDOM_STATE, n_jobs=-1)
    else:
        raise ValueError(f"Bilinmeyen model: {name}")
    return Pipeline([("prep", prep), ("clf", clf)])
