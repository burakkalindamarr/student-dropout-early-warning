"""Alt grup (adillik) analizi: out-of-fold tahminler üzerinde grup bazlı hata oranları."""
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

MIN_N, MIN_POS = 100, 30   # bunun altındaki gruplar 'küçük örneklem' diye işaretlenir


def subgroup_report(groups, y, p, threshold=0.5):
    """groups: öğrencilerle aynı sırada grup etiketleri (pd.Series). Her grup için metrik tablosu."""
    y = np.asarray(y); p = np.asarray(p)
    rows = []
    for g in sorted(groups.unique(), key=str):
        m = (groups == g).to_numpy()                 # bu gruptaki öğrencilerin maskesi
        yy, pp = y[m], p[m]
        pred = pp >= threshold                        # 'riskli' etiketi
        pos, neg = (yy == 1).sum(), (yy == 0).sum()
        rows.append({
            "grup": g, "n": m.sum(), "dropout_orani": yy.mean(),
            "ort_tahmin": pp.mean(),                                   # kalibrasyon kontrolü: dropout_orani'na yakın olmalı
            "isaretlenen": pred.mean(),
            "duyarlilik": (pred & (yy == 1)).sum() / pos if pos else np.nan,    # gerçek Dropout'ların kaçı yakalandı
            "yanlis_alarm": (pred & (yy == 0)).sum() / neg if neg else np.nan,  # Graduate'lerin kaçına boşuna alarm
            "roc_auc": roc_auc_score(yy, pp) if pos and neg else np.nan,
            "uyari": "küçük örneklem" if (m.sum() < MIN_N or min(pos, neg) < MIN_POS) else "",
        })
    return pd.DataFrame(rows).round(3)
