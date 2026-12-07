"""Rapor ve model kartı için tüm nihai sonuç tablolarını üretir: reports/tables/*.csv

Çalıştırma (proje kökünden):  python -m src.report
Süre: birkaç dakika (çapraz doğrulama ve bootstrap içerir).
"""
from pathlib import Path

import pandas as pd

from src import config
from src.calibration import oof_proba
from src.data import FEATURE_SETS, load_data
from src.evaluate import compare
from src.fairness import subgroup_report
from src.metrics import bootstrap_ci, threshold_table

OUT = Path("reports/tables")
EVAL_COL = "Curricular units 1st sem (evaluations)"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    df = load_data()
    df["yas_grubu"] = pd.cut(df["Age at enrollment"], [0, 20, 25, 100], labels=["<=20", "21-25", ">25"])

    # 1) Nihai değişken kümeleriyle tekrarlı CV karşılaştırması (3 tekrar x 5 kat)
    cv = compare(df, list(config.STAGES.values()), ["dummy", "logreg", "catboost"])
    cv.to_csv(OUT / "cv_karsilastirma.csv", index=False)
    print("\n== CV KARŞILAŞTIRMA ==\n", cv.to_string(index=False))

    # 2) Duyarlılık analizi: 1. dönemde hiç değerlendirmesi olmayanlar çıkarılırsa
    df_f = df[df[EVAL_COL] > 0].reset_index(drop=True)
    duy = compare(df_f, ["final"], ["dummy", "logreg", "catboost"])
    duy.to_csv(OUT / "duyarlilik_sifir_degerlendirme_haric.csv", index=False)
    print(f"\n== DUYARLILIK (sıfır değerlendirmeliler hariç, n={len(df_f)}) ==\n", duy.to_string(index=False))

    # 3) Nihai CatBoost modelinin out-of-fold tahminleri üzerinde: güven aralığı, eşik, alt gruplar
    for stage, fs in config.STAGES.items():
        y, p = oof_proba(df, fs, "catboost")
        ci = pd.DataFrame([bootstrap_ci(y, p)])
        ci.to_csv(OUT / f"{stage}_bootstrap_ci.csv", index=False)
        esik = threshold_table(y, p)
        esik.to_csv(OUT / f"{stage}_esik_tablosu.csv", index=False)
        print(f"\n== [{stage}] BOOTSTRAP %95 GA ==\n", ci.to_string(index=False))
        print(f"\n== [{stage}] EŞİK TABLOSU ==\n", esik.to_string(index=False))

        parcalar = []
        for kolon in ["Gender", "yas_grubu", "Scholarship holder"]:
            for t in (0.3, 0.5):
                r = subgroup_report(df[kolon], y, p, threshold=t)
                r.insert(0, "esik", t)
                r.insert(0, "degisken", kolon)
                parcalar.append(r)
        alt = pd.concat(parcalar, ignore_index=True)
        alt.to_csv(OUT / f"{stage}_alt_gruplar.csv", index=False)
        print(f"\n== [{stage}] ALT GRUPLAR ==\n", alt.to_string(index=False))

    # 4) Duyarlılık analizi: burs değişkeni çıkarılırsa (ölçüm zamanı belirsiz olduğu için)
    FEATURE_SETS["final_kayit_bursuz"] = [c for c in FEATURE_SETS["final_kayit"] if c != "Scholarship holder"]
    FEATURE_SETS["final_bursuz"] = [c for c in FEATURE_SETS["final"] if c != "Scholarship holder"]
    burs = compare(df, ["final_kayit", "final_kayit_bursuz", "final", "final_bursuz"], ["catboost"])
    burs.to_csv(OUT / "duyarlilik_burs.csv", index=False)
    print("\n== DUYARLILIK (burs değişkeni çıkarılırsa) ==\n", burs.to_string(index=False))
    print(f"\nTablolar kaydedildi: {OUT}/")


if __name__ == "__main__":
    main()
