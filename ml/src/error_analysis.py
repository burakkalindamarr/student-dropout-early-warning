"""OOF hata analizi: örnek seçimi ve aynı kat modelinden TreeSHAP.
ml/ dizininde: MPLBACKEND=Agg python -m src.error_analysis
"""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold
from src import config
from src.data import RANDOM_STATE, get_xy, load_data
from src.models import build_model
from src.explain import shap_table
from src.metrics import threshold_metrics

OUT = Path("reports/tables")
THRESHOLD = 0.5
TOP_K = 5

def analyze(df, stage, fs):
    X, y = get_xy(df, fs)
    y = y.to_numpy()
    p = np.full(len(y), np.nan)
    candidates = []
    cv = StratifiedKFold(5, shuffle=True, random_state=RANDOM_STATE)
    for fold, (train, test) in enumerate(cv.split(X, y), 1):
        assert not np.intersect1d(train, test).size
        model = build_model("catboost", list(X.columns))
        model.fit(X.iloc[train], y[train])
        probs = model.predict_proba(X.iloc[test])[:, 1]
        p[test] = probs
        for typ, mask in (
            ("FP", (y[test] == 0) & (probs >= THRESHOLD)),
            ("FN", (y[test] == 1) & (probs < THRESHOLD)),
        ):
            positions = np.flatnonzero(mask)
            if not positions.size:
                continue
            # Her katta en yakın ve en uzak hatayı belirle; sonra küresel seçim.
            distance = np.abs(probs[positions] - THRESHOLD)
            chosen = sorted(set([positions[distance.argmin()], positions[distance.argmax()]]))
            rows = X.iloc[test[chosen]]
            shap, base = shap_table(model, rows)
            for j, local_pos in enumerate(chosen):
                contrib = shap.iloc[j]
                prob = float(probs[local_pos])
                logit = float(base + contrib.sum())
                reconstructed = float(1 / (1 + np.exp(-logit)))
                if not np.isclose(reconstructed, prob, atol=1e-6):
                    raise RuntimeError("SHAP toplamı OOF olasılığıyla uyuşmuyor.")
                top = contrib.abs().sort_values(ascending=False, kind="stable").head(TOP_K).index
                candidates.append(dict(asama=stage, hata=typ, kat=fold,
                    gercek=int(y[test[local_pos]]), tahmin=int(prob >= THRESHOLD),
                    olasilik=prob, uzaklik=abs(prob-THRESHOLD), taban_log_odds=base,
                    toplam_log_odds=logit,
                    factors=[(str(f), float(contrib[f])) for f in top]))
    if not np.isfinite(p).all():
        raise RuntimeError("OOF tahminleri eksik.")
    summary = {"asama": stage, **threshold_metrics(y, p, THRESHOLD)}
    examples = []
    for typ in ("FP", "FN"):
        items = sorted((c for c in candidates if c["hata"] == typ),
                       key=lambda c: (c["uzaklik"], c["kat"]))
        if not items:
            continue
        selected = [("esige_en_yakin", items[0])]
        if items[-1] is not items[0]:
            selected.append(("en_yuksek_guvenli_hata", items[-1]))
        for label, item in selected:
            for rank, (feature, shap) in enumerate(item["factors"], 1):
                examples.append({**{k:v for k,v in item.items() if k != "factors"},
                    "secim":label, "sira":rank, "degisken":feature,
                    "shap_log_odds":shap,
                    "yon":"riski_artirir" if shap > 0 else "riski_azaltir" if shap < 0 else "notr"})
    return summary, examples

def main():
    df = load_data()
    if len(df) != 3630 or int(df["dropout"].sum()) != 1421:
        raise ValueError("Beklenen analiz örneklemi (3630, 1421 Dropout) bulunamadı.")
    summaries, examples = [], []
    for stage, fs in config.STAGES.items():
        summary, cases = analyze(df, stage, fs)
        summaries.append(summary)
        examples.extend(cases)
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(summaries).to_csv(OUT / "oof_hata_ozeti.csv", index=False)
    pd.DataFrame(examples).to_csv(OUT / "oof_hata_ornekleri.csv", index=False)
    print(pd.DataFrame(summaries).to_string(index=False))
    print(pd.DataFrame(examples).to_string(index=False))

if __name__ == "__main__":
    main()
