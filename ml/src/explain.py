"""SHAP açıklamaları: CatBoost'un yerleşik TreeSHAP hesabı (log-odds ölçeğinde)."""
import matplotlib.pyplot as plt
import pandas as pd
from catboost import Pool

from src.data import CATEGORICAL, get_xy
from src.models import build_model
from src.predict import shap_direction


def fit_final(df, feature_set, model_name="catboost"):
    """Nihai modeli TÜM veriyle eğitir. Not: performans için değil, açıklama/dağıtım için."""
    X, y = get_xy(df, feature_set)
    return build_model(model_name, list(X.columns)).fit(X, y), X


def shap_table(pipe, X):
    """Her öğrenci x her değişken için SHAP katkısı (pozitif = riski artırır) + taban değer."""
    Xt = pipe[:-1].transform(X)                       # CatBoost'un gördüğü hâl (kategorikler metin)
    cat = [c for c in Xt.columns if c in CATEGORICAL]
    model = pipe.named_steps["clf"].model_            # sarmalayıcının içindeki gerçek CatBoost
    sv = model.get_feature_importance(Pool(Xt, cat_features=cat), type="ShapValues")
    vals = pd.DataFrame(sv[:, :-1], columns=Xt.columns, index=X.index)
    return vals, float(sv[0, -1])                     # son sütun: taban değer (ortalama log-odds)


def plot_global(vals, top=15, path=None):
    """Ortalama |SHAP|: modelin genel olarak en çok dayandığı değişkenler."""
    imp = vals.abs().mean().sort_values().tail(top)
    fig, ax = plt.subplots(figsize=(7, 5))
    imp.plot.barh(ax=ax)
    ax.set_xlabel("Ortalama |SHAP| (log-odds)")
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=150)
    return fig


def explain_student(vals, X, i, top_k=5):
    """Tek öğrenci için riski en çok artıran/azaltan değişkenler (web arayüzü bu tabloyu kullanır)."""
    t = pd.DataFrame({"degisken": vals.columns, "deger": X.iloc[i].values, "shap": vals.iloc[i].values})
    t = t.reindex(t["shap"].abs().sort_values(ascending=False).index).head(top_k)
    t = t.round(3)
    t["yon"] = t["shap"].map(shap_direction)
    return t.reset_index(drop=True)
