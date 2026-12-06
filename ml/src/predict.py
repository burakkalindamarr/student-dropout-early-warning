"""Arayüzün çağıracağı tahmin katmanı.

Kullanım:
    from src.predict import predict_student, predict_batch
    sonuc = predict_student({...}, stage="donem1")
"""
from functools import lru_cache
from pathlib import Path

import joblib
import json
import pandas as pd
from catboost import Pool

from src import config
from src.data import SEM1

ROOT = Path(__file__).resolve().parents[1]          # proje kökü (çağıran kodun çalışma klasöründen bağımsız)
EVAL_COL = "Curricular units 1st sem (evaluations)"


@lru_cache(maxsize=None)
def load_model(stage: str):
    """Modeli ve üst bilgisini diskten bir kez yükler, sonra bellekten verir."""
    if stage not in config.STAGES:
        raise ValueError(f"Bilinmeyen aşama: {stage!r}. Geçerli: {list(config.STAGES)}")
    d = ROOT / config.MODELS_DIR
    model = joblib.load(d / f"{stage}.joblib")      # YALNIZCA güvenilir kaynaktan gelen dosyaları yükle (pickle)
    meta = json.loads((d / f"{stage}.json").read_text(encoding="utf-8"))
    return model, meta


def _tier(p: float, thresholds: dict) -> str:
    """Olasılığı risk kademesine çevirir."""
    if p >= thresholds["yuksek"]:
        return "yuksek"
    if p >= thresholds["izlenecek"]:
        return "izlenecek"
    return "dusuk"


def _validate(df: pd.DataFrame, meta: dict) -> pd.DataFrame:
    """Girdiyi doğrular: eksik sütun, eksik değer ve sayısal olmayan değer reddedilir."""
    eksik = [c for c in meta["features"] if c not in df.columns]
    if eksik:
        raise ValueError(f"Eksik alanlar: {eksik}")
    X = df[meta["features"]].copy()                  # sütun sırası eğitimdekiyle aynı olmalı
    if X.isna().any().any():
        raise ValueError("Eksik değer var; model eksik veriyle eğitilmedi, tahmin üretilmez.")
    for c in X.columns:
        X[c] = pd.to_numeric(X[c], errors="raise")   # kodlar ve notlar sayı olmalı
    return X


def _shap(model, X: pd.DataFrame):
    """Her öğrenci x değişken için SHAP katkıları (log-odds, pozitif = riski artırır)."""
    Xt = model[:-1].transform(X)
    cat = [c for c in Xt.columns if c in model.named_steps["clf"].cat_features]
    sv = model.named_steps["clf"].model_.get_feature_importance(Pool(Xt, cat_features=list(cat)), type="ShapValues")
    return pd.DataFrame(sv[:, :-1], columns=Xt.columns, index=X.index)


def predict_batch(df: pd.DataFrame, stage: str = "donem1", top_k: int = 5) -> list:
    """Birden çok öğrenci için tahmin listesi döndürür (JSON'a çevrilebilir sözlükler)."""
    model, meta = load_model(stage)
    X = _validate(df, meta)
    proba = model.predict_proba(X)[:, 1]
    shap = _shap(model, X)
    sem1_cols = [c for c in SEM1 if c in shap.columns]

    sonuclar = []
    for i, p in enumerate(proba):
        row_shap = shap.iloc[i]
        top = row_shap.reindex(row_shap.abs().sort_values(ascending=False).index).head(top_k)
        tier = _tier(float(p), meta["thresholds"])
        flags = []
        if stage == "donem1" and X.iloc[i][EVAL_COL] == 0:
            flags.append("1. dönemde hiç değerlendirmeye girilmemiş: model bu grupta güvenilir ayrım yapmayabilir, doğrudan inceleyin.")
        sonuclar.append({
            "stage": stage,
            "model_version": meta["model_version"],
            "risk_probability": round(float(p), 3),
            "tier": tier,
            "tier_label": config.TIER_LABELS[tier],
            "top_factors": [{
                "feature": f, "label": config.FEATURE_LABELS.get(f, f),
                "value": X.iloc[i][f].item(), "shap": round(float(v), 3),
                "direction": "riski artırıyor" if v > 0 else "riski azaltıyor",
            } for f, v in top.items()],
            "group_effects": {                                             # ilişkili değişkenlerin toplam etkisi
                "birinci_donem": round(float(row_shap[sem1_cols].sum()), 3),
                "kayit_bilgileri": round(float(row_shap.drop(sem1_cols).sum()), 3),
            },
            "flags": flags,
        })
    return sonuclar


def predict_student(record: dict, stage: str = "donem1", top_k: int = 5) -> dict:
    """Tek öğrenci: record, {değişken adı: değer} sözlüğü (model json dosyasındaki 'features' alanları)."""
    return predict_batch(pd.DataFrame([record]), stage=stage, top_k=top_k)[0]
