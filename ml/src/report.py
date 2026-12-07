"""Model kartının tablolarını ve grafiklerini reports/ altında üretir.

Çalıştırma (ml/ dizininden):  python -m src.report
Süre: birkaç dakika (çapraz doğrulama ve bootstrap içerir).
"""
from pathlib import Path

import pandas as pd
from matplotlib import pyplot as plt

from src import config
from src.calibration import oof_proba, plot_calibration
from src.data import FEATURE_SETS, get_xy, load_data
from src.evaluate import compare
from src.explain import plot_global, shap_table
from src.fairness import subgroup_report
from src.metrics import bootstrap_ci, threshold_metrics, threshold_table
from src.predict import load_model

OUT = Path("reports/tables")
FIGURES = Path("reports/figures")
EVAL_COL = "Curricular units 1st sem (evaluations)"
DECISION_THRESHOLD = 0.5   # OOF değerlendirmesi ham olasılıkla yapılır.
FINAL_MODELS = ["dummy", "logreg", "rf", "catboost"]
SENSITIVITY_MODELS = ["dummy", "logreg", "catboost"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    df = load_data()
    df["yas_grubu"] = pd.cut(df["Age at enrollment"], [0, 20, 25, 100], labels=["<=20", "21-25", ">25"])

    # 1) Nihai değişken kümeleriyle tekrarlı CV karşılaştırması (3 tekrar x 5 kat)
    cv = compare(df, list(config.STAGES.values()), FINAL_MODELS)
    cv.to_csv(OUT / "cv_karsilastirma.csv", index=False)
    print("\n== CV KARŞILAŞTIRMA ==\n", cv.to_string(index=False))

    # 2) Duyarlılık analizi: 1. dönemde hiç değerlendirmesi olmayanlar çıkarılırsa
    df_f = df[df[EVAL_COL] > 0].reset_index(drop=True)
    duy = compare(df_f, ["final"], SENSITIVITY_MODELS)
    duy.to_csv(OUT / "duyarlilik_sifir_degerlendirme_haric.csv", index=False)
    print(f"\n== DUYARLILIK (sıfır değerlendirmeliler hariç, n={len(df_f)}) ==\n", duy.to_string(index=False))

    # 3) Nihai CatBoost modelinin out-of-fold tahminleri üzerinde: güven aralığı, eşik, alt gruplar
    calibration_results = {}
    classification_rows = []
    for stage, fs in config.STAGES.items():
        y, p = oof_proba(df, fs, "catboost")
        calibration_results[{"kayit": "Kayıt", "donem1": "Kayıt + 1. dönem"}[stage]] = (y, p)
        classification_rows.append({"asama": stage, **threshold_metrics(y, p, DECISION_THRESHOLD)})
        ci = pd.DataFrame([bootstrap_ci(y, p)])
        ci.to_csv(OUT / f"{stage}_bootstrap_ci.csv", index=False)
        esik = threshold_table(y, p)
        esik.to_csv(OUT / f"{stage}_esik_tablosu.csv", index=False)
        print(f"\n== [{stage}] BOOTSTRAP %95 GA ==\n", ci.to_string(index=False))
        print(f"\n== [{stage}] EŞİK TABLOSU ==\n", esik.to_string(index=False))

        parcalar = []
        for kolon in ["Gender", "yas_grubu", "Scholarship holder"]:
            for t in (0.3, DECISION_THRESHOLD):
                r = subgroup_report(df[kolon], y, p, threshold=t)
                r.insert(0, "esik", t)
                r.insert(0, "degisken", kolon)
                parcalar.append(r)
        alt = pd.concat(parcalar, ignore_index=True)
        alt.to_csv(OUT / f"{stage}_alt_gruplar.csv", index=False)
        print(f"\n== [{stage}] ALT GRUPLAR ==\n", alt.to_string(index=False))

        # Global açıklamalar depodaki eğitilmiş modelden, performans ise OOF'tan gelir.
        model, _ = load_model(stage)
        X, _ = get_xy(df, fs)
        values, _ = shap_table(model, X)
        importance = values.abs().mean().sort_values(ascending=False)
        importance.round(3).to_csv(OUT / f"shap_{fs}_ortalama.csv", header=["ort_abs_shap"])
        plt.close(plot_global(values, path=FIGURES / f"shap_global_{fs}.png"))

    classification = pd.DataFrame(classification_rows).round(3)
    classification.to_csv(OUT / "siniflandirma_ve_karisiklik_matrisi.csv", index=False)
    print("\n== SINIFLANDIRMA (OOF, eşik 0,5) ==\n", classification.to_string(index=False))
    plt.close(plot_calibration(calibration_results, path=FIGURES / "kalibrasyon_final.png"))

    # 4) Duyarlılık analizi: burs değişkeni çıkarılırsa (ölçüm zamanı belirsiz olduğu için)
    FEATURE_SETS["final_kayit_bursuz"] = [c for c in FEATURE_SETS["final_kayit"] if c != "Scholarship holder"]
    FEATURE_SETS["final_bursuz"] = [c for c in FEATURE_SETS["final"] if c != "Scholarship holder"]
    bursuz = compare(df, ["final_kayit_bursuz", "final_bursuz"], ["catboost"])
    burs = pd.concat([cv[cv["model"] == "catboost"], bursuz]).set_index("kume").loc[
        ["final_kayit", "final_kayit_bursuz", "final", "final_bursuz"]
    ].reset_index()
    burs.to_csv(OUT / "duyarlilik_burs.csv", index=False)
    print("\n== DUYARLILIK (burs değişkeni çıkarılırsa) ==\n", burs.to_string(index=False))
    print(f"\nTablolar {OUT}/, grafikler {FIGURES}/ altında kaydedildi.")


if __name__ == "__main__":
    main()
