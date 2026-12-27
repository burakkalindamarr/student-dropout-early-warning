"""Veri hattı testleri: hedef tanımı ve sızıntı korumaları."""
from pathlib import Path

import pytest

from src.data import FEATURE_SETS, RAW_PATH, get_xy, load_data

YASAKLI = ["Target", "dropout", "2nd sem", "Unemployment", "Inflation", "GDP", "Debtor", "Tuition"]
HASSAS_CIKARILAN = ["Gender", "Nationality", "International", "Educational special needs"]


@pytest.fixture(scope="module")
def df():
    if not Path(RAW_PATH).exists():
        pytest.skip("Ham veri yok: README'deki 'Ham veri ve rapor üretimi' bölümüne bakın")
    return load_data()


def test_hedef_ikili_ve_enrolled_yok(df):
    assert set(df["dropout"].unique()) == {0, 1}
    assert "Enrolled" not in set(df["Target"])
    assert len(df) == 3630


@pytest.mark.parametrize("ad", list(FEATURE_SETS))
def test_sizinti_yok(ad):
    for kolon in FEATURE_SETS[ad]:
        assert not any(y in kolon for y in YASAKLI), f"Yasaklı sütun modelde: {kolon}"


@pytest.mark.parametrize("ad", list(FEATURE_SETS))
def test_nihai_kumelerde_hassas_sutun_yok(ad):
    assert not set(HASSAS_CIKARILAN) & set(FEATURE_SETS[ad])


@pytest.mark.parametrize("ad", ["final_kayit", "final"])
def test_bursuz_kumede_yalniz_burs_cikar(ad):
    beklenen = [c for c in FEATURE_SETS[ad] if c != "Scholarship holder"]
    assert len(beklenen) == len(FEATURE_SETS[ad]) - 1
    assert FEATURE_SETS[f"{ad}_bursuz"] == beklenen


def test_nihai_kume_boyutlari(df):
    assert get_xy(df, "final_kayit")[0].shape[1] == 15
    assert get_xy(df, "final")[0].shape[1] == 21


def test_eksik_deger_yok(df):
    assert df[FEATURE_SETS["final"]].isna().sum().sum() == 0
