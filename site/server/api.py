"""Akademik İçgörü sitesinin /api/schema ve /api/predict uçları.

Tahminler ml/ paketindeki predict_batch ile üretilir. Risk, kademe ve SHAP değerleri burada
yeniden hesaplanmaz; modelin çıktısı olduğu gibi döndürülür. Hata mesajları ve yanıt biçimi
canlı sitedeki (akademik-icgoru.vercel.app) API ile aynıdır.
"""
import base64
import csv
import hashlib
import hmac
import io
import json
import math
import os
import re
import secrets
import sys
import zlib
from pathlib import Path

SITE = Path(__file__).resolve().parents[1]
ML = SITE.parent / "ml"
if str(ML) not in sys.path:
    sys.path.insert(0, str(ML))

import pandas as pd  # noqa: E402
from src import config  # noqa: E402
from src.predict import load_model, predict_batch  # noqa: E402

STAGES = ("kayit", "donem1")
CSV_LIMITS = {"bytes": 262144, "rows": 200}
EXAMPLES = json.loads((Path(__file__).with_name("examples.json")).read_text(encoding="utf-8"))["rows"]

# Detay bağlantısı (receipt) imzası. Yayında RECEIPT_SECRET ortam değişkeni verilmeli;
# verilmezse her açılışta yeni bir anahtar üretilir ve eski bağlantılar geçersiz olur.
_SECRET = os.environ.get("RECEIPT_SECRET", "").encode("utf-8") or secrets.token_bytes(32)

INVALID_RECEIPT = "Öğrenci detay bağlantısı geçersiz."
FILL_ALL = "Seçilen aşamanın bütün alanlarını doldurun."


class ApiError(Exception):
    def __init__(self, detail, status=400):
        super().__init__(detail)
        self.detail = detail
        self.status = status


def _label(feature):
    return config.FEATURE_LABELS.get(feature, feature)


def _features(stage):
    return load_model(stage)[1]["features"]


def dumps(obj):
    return json.dumps(obj, ensure_ascii=False).encode("utf-8")


# ---------- /api/schema ----------

def schema():
    categories = json.loads((ML / "docs" / "kategori_sozlugu.json").read_text(encoding="utf-8"))
    return {
        "models": {s: load_model(s)[1] for s in STAGES},
        "categories": categories,
        "example": EXAMPLES[0]["record"],
        "csv_limits": CSV_LIMITS,
    }


# ---------- detay bağlantısı ----------

def _sign(data):
    return hmac.new(_SECRET, data.encode("ascii"), hashlib.sha256).hexdigest()


def make_receipt(row):
    raw = json.dumps({"v": 1, "row": row}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    data = base64.urlsafe_b64encode(zlib.compress(raw)).decode("ascii").rstrip("=")
    return data + "." + _sign(data)


def read_receipt(receipt, stage):
    if not isinstance(receipt, str) or receipt.count(".") != 1:
        raise ApiError(INVALID_RECEIPT)
    data, sig = receipt.split(".")
    if not hmac.compare_digest(sig, _sign(data)):
        raise ApiError(INVALID_RECEIPT)
    try:
        payload = json.loads(zlib.decompress(base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))))
        row = payload["row"]
    except Exception:
        raise ApiError(INVALID_RECEIPT)
    if payload.get("v") != 1 or not isinstance(row, dict) or row.get("stage") != stage:
        raise ApiError(INVALID_RECEIPT)
    return row


# ---------- girdiler ----------

def _number(text):
    if re.fullmatch(r"[+-]?\d+", text):
        return int(text)
    value = float(text)
    if not math.isfinite(value):
        raise ValueError(text)
    return value


def parse_csv(text, stage):
    if not isinstance(text, str) or not text.strip():
        raise ApiError("CSV dosyası boş.")
    if len(text.encode("utf-8")) > CSV_LIMITS["bytes"]:
        raise ApiError("CSV dosyası çok büyük. En fazla 256 KB yükleyin.")
    feats = _features(stage)
    reader = csv.reader(io.StringIO(text.lstrip("﻿")))
    header = [h.strip() for h in next(reader, [])]
    if len(header) == 1 and ";" in header[0]:
        raise ApiError("CSV ayıracı virgül (,) olmalı. Aşamaya ait CSV şablonunu kullanın.")
    if len(set(header)) != len(header):
        raise ApiError("Satır 1: Aynı sütun adı birden fazla kez kullanılmış.")
    missing = [f for f in feats if f not in header]
    if missing:
        raise ApiError("Satır 1: Eksik sütun: " + ", ".join(f"{_label(f)} ({f})" for f in missing))
    if any(h not in feats for h in header):
        raise ApiError("Satır 1: Bu aşamanın şablonunda bulunmayan sütunlar var. "
                       "Yalnızca şablondaki sütunları yükleyin.")

    rows = []
    for cells in reader:
        if not any(c.strip() for c in cells):
            continue
        line = reader.line_num
        if len(cells) != len(header):
            raise ApiError(f"Satır {line}: Sütun sayısı başlıkla eşleşmiyor. "
                           "Alanları virgülle, ondalıkları noktayla ayırın.")
        rows.append((line, cells))
    if not rows:
        raise ApiError("CSV dosyasında veri satırı yok. Şablona en az bir satır ekleyin.")
    if len(rows) > CSV_LIMITS["rows"]:
        raise ApiError(f"CSV dosyasında en fazla {CSV_LIMITS['rows']} veri satırı olabilir.")

    items = []
    for line, cells in rows:
        record = {}
        for name, cell in zip(header, cells):
            cell = cell.strip()
            if cell == "":
                raise ApiError(f"Satır {line}, sütun {_label(name)}: Değer boş.")
            try:
                record[name] = _number(cell)
            except ValueError:
                raise ApiError(f"Satır {line}, sütun {_label(name)}: Sayısal bir değer girin.")
        items.append((f"CSV satır {line}", line, {f: record[f] for f in feats}))
    return items


def parse_manual(record, stage):
    feats = _features(stage)
    if not isinstance(record, dict) or set(record) != set(feats):
        raise ApiError(FILL_ALL)
    for f in feats:
        v = record[f]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ApiError(f"{_label(f)}: Geçerli bir sayısal değer girin.")
    return [("Tek öğrenci", 1, {f: record[f] for f in feats})]


def examples(stage):
    feats = _features(stage)
    rows = [e for e in EXAMPLES if stage in e["stages"]]
    return [(f"Örnek {i}", i, {f: e["record"][f] for f in feats}) for i, e in enumerate(rows, 1)]


def _csv_rows(message, lines):
    """Modelin 'satır 1, 2' biçimindeki sıra numaralarını CSV dosyasındaki satır numaralarına çevirir."""
    def repl(m):
        parts = []
        for p in m.group(1).split(", "):
            parts.append(str(lines[int(p) - 1]) if p.isdigit() and 0 < int(p) <= len(lines) else p)
        return "(CSV satır " + ", ".join(parts) + ")"
    return re.sub(r"\(satır ([^)]*)\)", repl, message)


# ---------- /api/predict ----------

def predict(body):
    try:
        payload = json.loads(body.decode("utf-8") if isinstance(body, bytes) else body)
    except (ValueError, UnicodeDecodeError):
        raise ApiError("İstek geçerli JSON içermiyor.")
    if not isinstance(payload, dict):
        raise ApiError("Geçersiz istek biçimi.")
    stage = payload.get("stage")
    if stage not in STAGES:
        raise ApiError("Geçerli bir tahmin aşaması seçin.")
    source = payload.get("source")
    if source == "restore":
        return {"row": read_receipt(payload.get("receipt"), stage)}
    if source == "example":
        items = examples(stage)
    elif source == "csv":
        items = parse_csv(payload.get("csv"), stage)
    elif source == "manual":
        items = parse_manual(payload.get("record"), stage)
    else:
        raise ApiError("Geçerli bir analiz türü seçin.")

    frame = pd.DataFrame([rec for _, _, rec in items], columns=_features(stage))
    try:
        results = predict_batch(frame, stage=stage)
    except ValueError as e:
        message = str(e)
        if source == "csv":
            message = _csv_rows(message, [line for _, line, _ in items])
        raise ApiError(message)

    rows = []
    for (rid, _, rec), res in zip(items, results):
        row = {**res, "id": rid, "course": rec["Course"], "source": source}
        row["receipt"] = make_receipt(row)
        rows.append(row)
    return {"rows": rows}


def handle(method, path, body=b""):
    """(durum kodu, yanıt sözlüğü) döndürür."""
    try:
        if path == "/api/schema":
            if method != "GET":
                raise ApiError("Bu uç nokta bir GET isteği bekliyor.", 405)
            return 200, schema()
        if path == "/api/predict":
            if method != "POST":
                raise ApiError("Bu uç nokta bir POST isteği bekliyor.", 405)
            return 200, predict(body)
        raise ApiError("Uç nokta bulunamadı.", 404)
    except ApiError as e:
        return e.status, {"detail": e.detail}
    except Exception:
        return 500, {"detail": "Model servisine şu anda ulaşılamıyor. Bir süre sonra yeniden deneyin."}
