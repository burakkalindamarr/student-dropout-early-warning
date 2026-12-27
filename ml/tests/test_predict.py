"""Depodaki eğitilmiş modellerle tahmin katmanı testleri.

Bu testler ham veri dosyası GEREKTİRMEZ: examples/ klasöründeki örnek öğrencileri kullanır.
"""
import json
from math import exp

import pandas as pd
import pytest

from src import config
from src.data import FEATURE_SETS
from src.explain import shap_table
from src.predict import ROOT, load_model, predict_batch, predict_student, risk_ve_kademe

pytestmark = pytest.mark.skipif(
    not (ROOT / config.MODELS_DIR / "donem1.joblib").exists(), reason="Model eğitilmemiş: python -m src.train")


@pytest.fixture(scope="module")
def ornekler():
    return pd.read_csv(ROOT / "examples" / "ornek_ogrenciler.csv")


@pytest.fixture(scope="module")
def tek():
    return json.loads((ROOT / "examples" / "ornek_ogrenci.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("stage", ["kayit", "donem1"])
def test_cikti_sozlesmesi(ornekler, stage):
    _, meta = load_model(stage)
    s = predict_student(ornekler.iloc[0][meta["features"]].to_dict(), stage)
    assert set(s) >= {"risk_probability", "tier", "tier_label", "top_factors", "group_effects", "flags"}
    assert 0.0 <= s["risk_probability"] <= 1.0
    assert s["tier"] in config.TIER_LABELS
    assert len(s["top_factors"]) == 5


def test_ornek_json_calisir(tek):
    assert predict_student(tek, "donem1")["tier"] in config.TIER_LABELS


@pytest.mark.parametrize("stage", ["kayit", "donem1"])
def test_model_ust_bilgisi(stage):
    model, meta = load_model(stage)
    assert meta["stage"] == stage
    assert list(model.feature_names_in_) == meta["features"] == FEATURE_SETS[config.STAGES[stage]]
    assert list(model.named_steps["clf"].cat_features) == meta["categorical_features"]
    assert list(model.classes_) == [0, 1]
    assert meta["thresholds"] == config.THRESHOLDS


@pytest.mark.parametrize("stage", ["kayit", "donem1"])
def test_shap_toplami_model_olasiligini_verir(stage, tek):
    model, meta = load_model(stage)
    X = pd.DataFrame([tek], columns=meta["features"])
    contributions, base = shap_table(model, X)
    score = base + contributions.iloc[0].sum()
    assert 1 / (1 + exp(-score)) == pytest.approx(model.predict_proba(X)[0, 1])


def test_sifir_shap_katkisi_notr_etiketlenir(monkeypatch, tek):
    def shap_fixture(model, X):
        values = pd.DataFrame(0.0, columns=X.columns, index=X.index)
        values.iloc[0, :3] = [0.2, -0.1, -0.0001]
        return values, 0.0

    monkeypatch.setattr("src.predict.shap_table", shap_fixture)
    factors = predict_student(tek, top_k=4)["top_factors"]
    assert [factor["direction"] for factor in factors] == [
        "riski artırıyor", "riski azaltıyor", "nötr katkı", "nötr katkı",
    ]
    assert [factor["shap"] for factor in factors] == [0.2, -0.1, 0.0, 0.0]


def test_kademe_goruntulenen_olasilikla_tutarli(ornekler):
    for r in predict_batch(ornekler, "donem1"):
        assert r["tier"] == risk_ve_kademe(r["risk_probability"], config.THRESHOLDS)[1]


def test_yuvarlama_siniri():
    # 0,4996 ekranda 0,500 görünür; kademe de ekrandaki değere göre 'yuksek' olmalı
    assert risk_ve_kademe(0.4996, config.THRESHOLDS) == (0.5, "yuksek")
    assert risk_ve_kademe(0.4994, config.THRESHOLDS) == (0.499, "izlenecek")


def test_171_ve_171_0_ayni_sonuc(tek):
    _, meta = load_model("donem1")
    ondalik = {k: (float(v) if k in meta["categorical_features"] else v) for k, v in tek.items()}
    a, b = predict_student(tek), predict_student(ondalik)
    assert a["risk_probability"] == b["risk_probability"]
    assert not a["flags"] or a["flags"] == b["flags"]


@pytest.mark.parametrize("alan, deger", [
    ("Age at enrollment", -5), ("Age at enrollment", 14), ("Admission grade", 9999),
    ("Scholarship holder", 7), ("Course", -1), ("Course", 171.5),
    ("Curricular units 1st sem (approved)", -1), ("Curricular units 1st sem (grade)", 25),
])
def test_imkansiz_deger_reddedilir(tek, alan, deger):
    with pytest.raises(ValueError, match="Geçersiz girdi"):
        predict_student({**tek, alan: deger})


def test_gecilen_ders_kayitliyi_asamaz(tek):
    with pytest.raises(ValueError, match="aşamaz"):
        predict_student({**tek, "Curricular units 1st sem (enrolled)": 5, "Curricular units 1st sem (approved)": 6})


def test_bilinmeyen_kod_reddedilmez_uyari_verir(tek):
    s = predict_student({**tek, "Course": 424242})
    assert any("eğitim verisinde yok" in f for f in s["flags"])


def test_aralik_disi_deger_uyari_verir(tek):
    s = predict_student({**tek, "Age at enrollment": 90})
    assert any("aralığının" in f for f in s["flags"])


def test_eksik_alan_reddedilir():
    with pytest.raises(ValueError, match="Eksik alanlar"):
        predict_student({"Course": 171}, "donem1")


def test_bos_ve_sayisal_olmayan_deger_reddedilir(tek):
    with pytest.raises(ValueError):
        predict_student({**tek, "Course": None}, "donem1")
    with pytest.raises(ValueError, match="Sayısal olmayan"):
        predict_student({**tek, "Course": "abc"}, "donem1")


def test_bilinmeyen_asama():
    with pytest.raises(ValueError, match="Bilinmeyen aşama"):
        predict_student({}, "yok")


def test_gercek_egitim_verisi_dogrulamadan_gecer():
    # Sert kurallar gerçek veriyi yanlışlıkla reddetmemeli
    from pathlib import Path

    from src.data import RAW_PATH, load_data
    from src.predict import _validate
    if not Path(RAW_PATH).exists():
        pytest.skip("Ham veri yok")
    for stage in ("kayit", "donem1"):
        _, meta = load_model(stage)
        X, uyarilar = _validate(load_data(), meta)
        assert len(X) == 3630 and not any(uyarilar)
