"""Eşik analizi ve bootstrap güven aralıkları (out-of-fold tahminler üzerinde)."""
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, confusion_matrix, roc_auc_score

from src.data import RANDOM_STATE


def threshold_table(y, p, thresholds=(0.2, 0.3, 0.4, 0.5, 0.6)):
    """Her eşikte duyarlılık, kesinlik, yanlış alarm oranı ve işaretlenen öğrenci oranı."""
    rows = []
    for t in thresholds:
        tn, fp, fn, tp = confusion_matrix(y, p >= t).ravel()   # karışıklık matrisinin dört hücresi
        rows.append({
            "esik": t,
            "duyarlilik": tp / (tp + fn),        # gerçek Dropout'ların kaçını yakaladık?
            "kesinlik": tp / (tp + fp),          # 'riskli' dediklerimizin kaçı gerçekten Dropout?
            "yanlis_alarm": fp / (fp + tn),      # Graduate'lerin kaçına boşuna alarm verdik?
            "isaretlenen": (tp + fp) / len(y),   # öğrencilerin ne kadarı listeye girdi?
        })
    return pd.DataFrame(rows).round(3)


def bootstrap_ci(y, p, n_boot=1000, seed=RANDOM_STATE):
    """ROC-AUC ve PR-AUC için %95 bootstrap güven aralığı (öğrenciler yeniden örneklenir)."""
    rng = np.random.default_rng(seed)
    n = len(y)
    roc, pr = [], []
    for _ in range(n_boot):
        i = rng.integers(0, n, n)                # yerine koyarak n öğrenci seç
        roc.append(roc_auc_score(y[i], p[i]))
        pr.append(average_precision_score(y[i], p[i]))
    ci = lambda v: f"{np.mean(v):.3f} [{np.percentile(v, 2.5):.3f}, {np.percentile(v, 97.5):.3f}]"
    return {"roc_auc": ci(roc), "pr_auc": ci(pr)}
