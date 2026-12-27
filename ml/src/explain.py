"""CatBoost TreeSHAP katkıları ve genel önem grafiği."""
import pandas as pd
from catboost import Pool


def shap_table(pipe, X):
    """Log-odds ölçeğindeki katkıları ve modelin başlangıç puanını döndürür."""
    features = pipe[:-1].transform(X)
    classifier = pipe.named_steps["clf"]
    categories = [c for c in features.columns if c in classifier.cat_features]
    pool = Pool(features, cat_features=categories)
    values = classifier.model_.get_feature_importance(pool, type="ShapValues")

    # Son sütun başlangıç puanı, diğer sütunlar özgün değişkenlerin katkılarıdır.
    contributions = pd.DataFrame(values[:, :-1], columns=features.columns, index=X.index)
    return contributions, float(values[0, -1])


def plot_global(vals, top=15, path=None):
    """Ortalama |SHAP|: modelin genel olarak en çok dayandığı değişkenler."""
    import matplotlib.pyplot as plt

    imp = vals.abs().mean().sort_values().tail(top)
    fig, ax = plt.subplots(figsize=(7, 5))
    imp.plot.barh(ax=ax)
    ax.set_xlabel("Ortalama |SHAP| (log-odds)")
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=150)
    return fig
