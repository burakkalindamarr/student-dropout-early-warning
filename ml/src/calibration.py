"""Out-of-fold olasılık tahminleri ve kalibrasyon eğrisi."""
import matplotlib.pyplot as plt
from sklearn.calibration import calibration_curve
from sklearn.metrics import brier_score_loss
from sklearn.model_selection import StratifiedKFold, cross_val_predict

from src.data import RANDOM_STATE, get_xy
from src.models import build_model


def oof_proba(df, feature_set, model_name):
    """Her öğrenci için, o öğrenciyi GÖRMEMİŞ bir modelin verdiği risk olasılığı (out-of-fold)."""
    X, y = get_xy(df, feature_set)
    cv = StratifiedKFold(5, shuffle=True, random_state=RANDOM_STATE)   # bölünmüş (partition) CV: herkes tam 1 kez test katında
    model = build_model(model_name, list(X.columns))
    p = cross_val_predict(model, X, y, cv=cv, method="predict_proba")[:, 1]   # [:, 1] = Dropout olasılığı
    return y.to_numpy(), p


def plot_calibration(results, path=None):
    """results: {'etiket': (y, p)}. Köşegene yakın eğri = güvenilir olasılık."""
    fig, ax = plt.subplots(figsize=(5.5, 5))
    ax.plot([0, 1], [0, 1], "k--", label="Mükemmel kalibrasyon")
    for ad, (y, p) in results.items():
        frac, ortalama = calibration_curve(y, p, n_bins=10, strategy="quantile")   # 10 eşit büyüklükte risk grubu
        ax.plot(ortalama, frac, marker="o", label=f"{ad} (Brier {brier_score_loss(y, p):.3f})")
    ax.set_xlabel("Tahmin edilen risk")
    ax.set_ylabel("Gerçekleşen Dropout oranı")
    ax.legend()
    fig.tight_layout()
    if path:
        fig.savefig(path, dpi=150)   # rapora ve README'ye koymak için kaydet
    return fig
