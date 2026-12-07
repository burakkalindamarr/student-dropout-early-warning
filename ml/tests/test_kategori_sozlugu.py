"""Kategori sözlüğünün iki modelle uyumunu denetler; ham veri ve joblib gerekmez."""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BINARY_FIELDS = ("Daytime/evening attendance", "Displaced", "Scholarship holder")


def _read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def fields():
    return _read_json(ROOT / "docs" / "kategori_sozlugu.json")["fields"]


@pytest.mark.parametrize("stage", ["kayit", "donem1"])
def test_kategori_sozlugu_modelle_uyumlu(fields, stage):
    meta = _read_json(ROOT / "models" / f"{stage}.json")
    expected = meta["categorical_codes"].copy()
    assert set(expected) == set(meta["categorical_features"])
    for name in BINARY_FIELDS:
        assert meta["numeric_ranges"][name] == [0, 1]
        expected[name] = [0, 1]

    assert set(fields) == set(expected), "Eksik veya fazla kategori alanı var"
    assert set(fields) <= set(meta["features"])

    for name, codes in expected.items():
        field = fields[name]
        assert isinstance(field["label"], str) and field["label"].strip(), name
        options = field["options"]
        values = [option["value"] for option in options]
        assert all(type(value) is int for value in values), name
        assert len(values) == len(set(values)), f"Tekrarlanan kod: {name}"
        assert set(values) == set(codes), f"Model ile kod uyuşmazlığı: {name}"
        assert all(
            isinstance(option["label"], str) and option["label"].strip()
            for option in options
        ), f"Boş veya geçersiz etiket: {name}"
