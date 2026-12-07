"""Eşik metriklerinde sınıf yönü ve ham olasılık sınırı."""
from pytest import approx

from src.metrics import threshold_metrics


def test_esik_metrikleri_ham_olasiligi_kullanir():
    result = threshold_metrics([1, 1, 0, 0, 0], [0.5, 0.4996, 0.6, 0.8, 0.2], 0.5)

    assert [result[key] for key in ("tp", "tn", "fp", "fn")] == [1, 1, 2, 1]
    assert result["duyarlilik"] == 0.5
    assert result["kesinlik"] == approx(1 / 3)
    assert result["yanlis_alarm"] == approx(2 / 3)
    assert result["f1"] == 0.4
    assert result["accuracy"] == 0.4
