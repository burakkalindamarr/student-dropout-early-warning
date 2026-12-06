"""Tahmin katmanı testleri (önce `python -m src.train` ile modeller eğitilmiş olmalı)."""
import pytest

from src import config
from src.data import load_data
from src.predict import ROOT, load_model, predict_batch, predict_student

pytestmark = pytest.mark.skipif(
    not (ROOT / config.MODELS_DIR / "donem1.joblib").exists(), reason="Model eğitilmemiş: python -m src.train")


@pytest.fixture(scope="module")
def df():
    return load_data()


@pytest.mark.parametrize("stage", ["kayit", "donem1"])
def test_cikti_sozlesmesi(df, stage):
    _, meta = load_model(stage)
    s = predict_student(df.loc[0, meta["features"]].to_dict(), stage)
    assert set(s) >= {"risk_probability", "tier", "tier_label", "top_factors", "group_effects", "flags"}
    assert 0.0 <= s["risk_probability"] <= 1.0
    assert s["tier"] in config.TIER_LABELS
    assert len(s["top_factors"]) == 5


def test_kademe_esiklerle_tutarli(df):
    _, meta = load_model("donem1")
    for r in predict_batch(df.head(100)[meta["features"]], "donem1"):
        p, t = r["risk_probability"], config.THRESHOLDS
        beklenen = "yuksek" if p >= t["yuksek"] else "izlenecek" if p >= t["izlenecek"] else "dusuk"
        assert r["tier"] == beklenen


def test_eksik_alan_reddedilir():
    with pytest.raises(ValueError, match="Eksik alanlar"):
        predict_student({"Course": 171}, "donem1")


def test_bos_ve_sayisal_olmayan_deger_reddedilir(df):
    _, meta = load_model("donem1")
    kayit = df.loc[0, meta["features"]].to_dict()
    with pytest.raises(ValueError):
        predict_student({**kayit, "Course": None}, "donem1")
    with pytest.raises(ValueError):
        predict_student({**kayit, "Course": "abc"}, "donem1")


def test_bilinmeyen_asama():
    with pytest.raises(ValueError, match="Bilinmeyen aşama"):
        predict_student({}, "yok")
