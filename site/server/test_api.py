"""site/server/api.py testleri. Depo kökünden: python -m pytest site/server"""
import json

import api


def post(payload):
    body = payload if isinstance(payload, bytes) else json.dumps(payload).encode("utf-8")
    return api.handle("POST", "/api/predict", body)


def features(stage):
    return api.schema()["models"][stage]["features"]


def csv_text(stage, *records):
    feats = features(stage)
    lines = [",".join(feats)] + [",".join(str(r[f]) for f in feats) for r in records]
    return "\n".join(lines) + "\n"


EX = api.schema()["example"]


def test_schema_shape():
    s = api.schema()
    assert set(s) == {"models", "categories", "example", "csv_limits"}
    assert s["csv_limits"] == {"bytes": 262144, "rows": 200}
    assert len(features("kayit")) == 15 and len(features("donem1")) == 21


def test_examples_per_stage():
    d1 = post({"source": "example", "stage": "donem1"})[1]["rows"]
    k = post({"source": "example", "stage": "kayit"})[1]["rows"]
    assert [r["id"] for r in d1] == ["Örnek 1", "Örnek 2", "Örnek 3", "Örnek 4"]
    assert [r["id"] for r in k] == ["Örnek 1", "Örnek 2", "Örnek 3"]
    assert d1[0]["risk_probability"] == 0.044 and d1[1]["risk_probability"] == 0.917
    assert k[0]["risk_probability"] == 0.114


def test_row_keys():
    row = post({"source": "manual", "stage": "donem1", "record": EX})[1]["rows"][0]
    assert list(row) == ["stage", "model_version", "risk_probability", "tier", "tier_label", "top_factors",
                         "group_effects", "flags", "id", "course", "source", "receipt"]
    assert row["id"] == "Tek öğrenci" and row["source"] == "manual" and row["course"] == 171


def test_receipt_roundtrip_and_tamper():
    row = post({"source": "example", "stage": "donem1"})[1]["rows"][1]
    status, data = post({"source": "restore", "stage": "donem1", "receipt": row["receipt"]})
    assert status == 200 and data["row"] == {k: v for k, v in row.items() if k != "receipt"}
    bad = row["receipt"][:-1] + ("0" if row["receipt"][-1] != "0" else "1")
    for receipt, stage in ((bad, "donem1"), (row["receipt"], "kayit"), (None, "donem1"), ("x", "donem1")):
        assert post({"source": "restore", "stage": stage, "receipt": receipt}) == \
            (400, {"detail": "Öğrenci detay bağlantısı geçersiz."})


def test_csv_ok_line_numbers():
    text = csv_text("donem1", EX).replace("\n", "\n\n", 1)  # boş satır da sayılır
    rows = post({"source": "csv", "stage": "donem1", "csv": text})[1]["rows"]
    assert [r["id"] for r in rows] == ["CSV satır 3"]


def test_csv_errors():
    feats = features("donem1")
    cases = {
        "": "CSV dosyası boş.",
        ",".join(feats) + "\n": "CSV dosyasında veri satırı yok. Şablona en az bir satır ekleyin.",
        csv_text("donem1", EX).replace(",", ";"): "CSV ayıracı virgül (,) olmalı. Aşamaya ait CSV şablonunu kullanın.",
        csv_text("donem1", dict(EX, **{"Age at enrollment": "abc"})):
            "Satır 2, sütun Kayıt yaşı: Sayısal bir değer girin.",
        csv_text("donem1", EX).rstrip("\n") + ",5\n":
            "Satır 2: Sütun sayısı başlıkla eşleşmiyor. Alanları virgülle, ondalıkları noktayla ayırın.",
    }
    for text, message in cases.items():
        assert post({"source": "csv", "stage": "donem1", "csv": text}) == (400, {"detail": message})
    many = csv_text("donem1", *[EX] * 201)
    assert post({"source": "csv", "stage": "donem1", "csv": many})[1]["detail"] == \
        "CSV dosyasında en fazla 200 veri satırı olabilir."
    bad = csv_text("donem1", EX, dict(EX, **{"Curricular units 1st sem (approved)": 9}))
    assert post({"source": "csv", "stage": "donem1", "csv": bad})[1]["detail"] == \
        "Geçersiz girdi: Geçilen ders sayısı kayıtlı ders sayısını aşamaz (CSV satır 3)"


def test_request_errors():
    assert post(b"{bad") == (400, {"detail": "İstek geçerli JSON içermiyor."})
    assert post(b"[]") == (400, {"detail": "Geçersiz istek biçimi."})
    assert post({"source": "example", "stage": "x"}) == (400, {"detail": "Geçerli bir tahmin aşaması seçin."})
    assert post({"source": "x", "stage": "kayit"}) == (400, {"detail": "Geçerli bir analiz türü seçin."})
    assert post({"source": "manual", "stage": "kayit", "record": EX}) == \
        (400, {"detail": "Seçilen aşamanın bütün alanlarını doldurun."})
    assert api.handle("GET", "/api/predict") == (405, {"detail": "Bu uç nokta bir POST isteği bekliyor."})
    assert api.handle("GET", "/api/yok")[0] == 404
