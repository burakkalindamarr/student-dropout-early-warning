"""Nihai modelleri eğitir ve models/ klasörüne kaydeder.

Çalıştırma (ml/ dizininden):  python -m src.train
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import catboost
import joblib
import sklearn

from src import config
from src.data import CATEGORICAL, RAW_PATH, FEATURE_SETS, get_xy, load_data
from src.models import build_model


def _sha256(path: str) -> str:
    """Veri dosyasının parmak izi: hangi veriyle eğitildiğini kanıtlamak için."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def train_stage(df, stage: str, out_dir: Path) -> dict:
    """Tek bir aşama için modeli TÜM veriyle eğitir, model ve üst bilgiyi kaydeder."""
    feature_set = config.STAGES[stage]
    X, y = get_xy(df, feature_set)
    model = build_model("catboost", list(X.columns)).fit(X, y)

    meta = {
        "stage": stage,
        "model_version": config.MODEL_VERSION,
        "features": list(X.columns),                                  # arayüzün istemesi gereken girdiler
        "categorical_features": [c for c in X.columns if c in CATEGORICAL],
        "categorical_codes": {c: sorted(int(v) for v in X[c].unique())              # eğitimde görülen kodlar
                              for c in X.columns if c in CATEGORICAL},
        "numeric_ranges": {c: [float(X[c].min()), float(X[c].max())]                # eğitimde görülen aralıklar
                           for c in X.columns if c not in CATEGORICAL},
        "thresholds": config.THRESHOLDS,
        "n_train": int(len(X)),
        "dropout_rate": round(float(y.mean()), 4),
        "target_definition": "1 = Dropout, 0 = Graduate (Enrolled çıkarıldı)",
        "data_sha256": _sha256(RAW_PATH),
        "trained_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "libraries": {"python": sys.version.split()[0], "scikit-learn": sklearn.__version__,
                      "catboost": catboost.__version__},
    }
    joblib.dump(model, out_dir / f"{stage}.joblib")
    (out_dir / f"{stage}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    return meta


def main():
    out_dir = Path(config.MODELS_DIR)
    out_dir.mkdir(exist_ok=True)
    df = load_data()
    for stage in config.STAGES:
        meta = train_stage(df, stage, out_dir)
        print(f"[{stage}] {len(meta['features'])} değişken, {meta['n_train']} öğrenci -> {out_dir / (stage + '.joblib')}")


if __name__ == "__main__":
    main()
