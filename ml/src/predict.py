"""Arayüzün çağıracağı tahmin katmanı.

Kullanım:
    from src.predict import predict_student, predict_batch
    sonuc = predict_student({...}, stage="donem1")
"""
import json
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from catboost import Pool

from src import config
from src.data import SEM1

ROOT = Path(__file__).resolve().parents[1]          # proje kökü (çağıran kodun çalışma klasöründen bağımsız)
EVAL_COL = "Curricular units 1st sem (evaluations)"
ENROLLED_COL = "Curricular units 1st sem (enrolled)"
APPROVED_COL = "Curricular units 1st sem (approved)"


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


def risk_ve_kademe(p: float, thresholds: dict):
    """Ekranda gösterilen (3 basamağa yuvarlanmış) olasılıkla kademeyi AYNI değerden üretir.
    Böylece '0,500' gösterilip 'İzlenecek' etiketlenmesi gibi tutarsızlık oluşmaz."""
    p_yuvarlak = round(float(p), 3)
    return p_yuvarlak, _tier(p_yuvarlak, thresholds)


def _satirlar(mask) -> str:
    """Hatalı satırların (1'den başlayan) numaralarını kısa bir metne çevirir."""
    idx = [int(i) + 1 for i in np.flatnonzero(np.asarray(mask))]
    return ", ".join(map(str, idx[:5])) + (" ..." if len(idx) > 5 else "")


def _validate(df: pd.DataFrame, meta: dict):
    """Girdiyi doğrular ve temizler.

    - İmkânsız değerler (negatif yaş, 0/1 dışı burs, 200 üstü not vb.) ValueError ile reddedilir.
    - Eğitimde görülmemiş kategori kodları ve eğitim aralığı dışındaki değerler reddedilmez,
      bunun yerine o öğrenci için uyarı (flag) üretilir. Döndürür: (X, uyarılar).
    """
    eksik = [c for c in meta["features"] if c not in df.columns]
    if eksik:
        raise ValueError(f"Eksik alanlar: {eksik}")
    X = df[meta["features"]].copy().reset_index(drop=True)     # sütun sırası eğitimdekiyle aynı olmalı
    if X.isna().any().any():
        raise ValueError("Eksik değer var; model eksik veriyle eğitilmedi, tahmin üretilmez.")
    for c in X.columns:
        try:
            X[c] = pd.to_numeric(X[c], errors="raise")       # kodlar ve notlar sayı olmalı
        except (ValueError, TypeError):
            raise ValueError(f"Sayısal olmayan değer: {config.FEATURE_LABELS.get(c, c)}")

    hatalar = []
    for c in X.columns:
        s, ad = X[c], config.FEATURE_LABELS.get(c, c)
        kural = {"min": 0, "integer": True} if c in meta["categorical_features"] else config.HARD_RULES.get(c, {})
        if not np.isfinite(s).all():
            hatalar.append(f"{ad}: sonsuz değer (satır {_satirlar(~np.isfinite(s))})")
            continue
        if kural.get("integer") and (s % 1 != 0).any():
            hatalar.append(f"{ad}: tam sayı olmalı (satır {_satirlar(s % 1 != 0)})")
        if "min" in kural and (s < kural["min"]).any():
            hatalar.append(f"{ad}: {kural['min']} değerinden küçük olamaz (satır {_satirlar(s < kural['min'])})")
        if "max" in kural and (s > kural["max"]).any():
            hatalar.append(f"{ad}: {kural['max']} değerinden büyük olamaz (satır {_satirlar(s > kural['max'])})")
    if ENROLLED_COL in X.columns and APPROVED_COL in X.columns:   # mantıksal tutarlılık
        bozuk = X[APPROVED_COL] > X[ENROLLED_COL]
        if bozuk.any():
            hatalar.append(f"Geçilen ders sayısı kayıtlı ders sayısını aşamaz (satır {_satirlar(bozuk)})")
    if hatalar:
        raise ValueError("Geçersiz girdi: " + "; ".join(hatalar))

    for c in meta["categorical_features"]:
        X[c] = X[c].astype("int64")                          # 171.0 ile 171 AYNI kod olmalı (eğitimde int idi)

    uyarilar = [[] for _ in range(len(X))]
    for c, bilinen in meta.get("categorical_codes", {}).items():
        for i in np.flatnonzero(~X[c].isin(bilinen)):
            uyarilar[i].append(f"{config.FEATURE_LABELS.get(c, c)}: {X[c].iloc[i]} kodu eğitim verisinde yok; "
                               "bu alan için tahmin güvenilir olmayabilir.")
    for c, (lo, hi) in meta.get("numeric_ranges", {}).items():
        for i in np.flatnonzero((X[c] < lo) | (X[c] > hi)):
            uyarilar[i].append(f"{config.FEATURE_LABELS.get(c, c)}: {X[c].iloc[i]:g} eğitim verisinin aralığının "
                               f"({lo:g}–{hi:g}) dışında; tahmin güvenilir olmayabilir.")
    return X, uyarilar


def _shap(model, X: pd.DataFrame):
    """Her öğrenci x değişken için SHAP katkıları (log-odds, pozitif = riski artırır)."""
    Xt = model[:-1].transform(X)
    cat = [c for c in Xt.columns if c in model.named_steps["clf"].cat_features]
    sv = model.named_steps["clf"].model_.get_feature_importance(Pool(Xt, cat_features=list(cat)), type="ShapValues")
    return pd.DataFrame(sv[:, :-1], columns=Xt.columns, index=X.index)


def shap_direction(value: float) -> str:
    """Gösterilen SHAP katkısının yönü."""
    if value > 0:
        return "riski artırıyor"
    if value < 0:
        return "riski azaltıyor"
    return "nötr katkı"


def predict_batch(df: pd.DataFrame, stage: str = "donem1", top_k: int = 5) -> list:
    """Birden çok öğrenci için tahmin listesi döndürür (JSON'a çevrilebilir sözlükler)."""
    model, meta = load_model(stage)
    X, uyarilar = _validate(df, meta)
    proba = model.predict_proba(X)[:, 1]
    shap = _shap(model, X)
    sem1_cols = [c for c in SEM1 if c in shap.columns]

    sonuclar = []
    for i, p in enumerate(proba):
        row_shap = shap.iloc[i]
        top = row_shap.reindex(row_shap.abs().sort_values(ascending=False).index).head(top_k)
        top = top.map(lambda value: round(float(value), 3))
        risk, tier = risk_ve_kademe(p, meta["thresholds"])
        flags = list(uyarilar[i])
        if stage == "donem1" and X.iloc[i][EVAL_COL] == 0:
            flags.append("1. dönemde hiç değerlendirmeye girilmemiş: model bu grupta güvenilir ayrım yapmayabilir, doğrudan inceleyin.")
        sonuclar.append({
            "stage": stage,
            "model_version": meta["model_version"],
            "risk_probability": risk,
            "tier": tier,
            "tier_label": config.TIER_LABELS[tier],
            "top_factors": [{
                "feature": f, "label": config.FEATURE_LABELS.get(f, f),
                "value": X[f].iloc[i].item(), "shap": float(v),
                "direction": shap_direction(v),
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
