"""ML artifact loader for Engine 1 career prediction models and K-Means clustering."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

ARTIFACTS_DIR = Path(__file__).resolve().parents[3] / "ml" / "artifacts"


class CareerMLPredictor:
    """Loads serialized scikit-learn/XGBoost career classifier + metrics metadata."""

    def __init__(self, artifacts_dir: Path = ARTIFACTS_DIR):
        self.artifacts_dir = artifacts_dir
        self.model = None
        self.label_encoder = None
        self.kmeans_bundle = None
        self.metadata: dict = {}
        self._load()

    def _load(self) -> None:
        model_path = self.artifacts_dir / "career_classifier.joblib"
        encoder_path = self.artifacts_dir / "career_label_encoder.joblib"
        meta_path = self.artifacts_dir / "career_metrics.json"
        kmeans_path = self.artifacts_dir / "kmeans_archetypes.joblib"

        if model_path.exists() and encoder_path.exists():
            try:
                self.model = joblib.load(model_path)
                self.label_encoder = joblib.load(encoder_path)
                logger.info("Loaded serialized career classifier from %s", model_path)
            except Exception as exc:
                logger.warning("Failed to load career classifier: %s", exc)

        if meta_path.exists():
            try:
                self.metadata = json.loads(meta_path.read_text(encoding="utf-8"))
            except Exception as exc:
                logger.warning("Failed to load career metrics metadata: %s", exc)

        if kmeans_path.exists():
            try:
                self.kmeans_bundle = joblib.load(kmeans_path)
            except Exception as exc:
                logger.warning("Failed to load K-Means bundle: %s", exc)

    @property
    def is_available(self) -> bool:
        return self.model is not None and self.label_encoder is not None

    @property
    def model_version(self) -> str:
        return str(self.metadata.get("selected_model_version", "deterministic-only"))

    def predict_role_probabilities(self, feature_row: dict[str, float]) -> dict[str, float]:
        """Predict class probabilities for each career role title."""
        if not self.is_available:
            return {}
        feature_names: list[str] = self.metadata.get("feature_names", [])
        if not feature_names:
            return {}
        ordered = {col: float(feature_row.get(col, 0.0)) for col in feature_names}
        df = pd.DataFrame([ordered], columns=feature_names)
        probs = self.model.predict_proba(df)[0]
        labels = self.label_encoder.inverse_transform(np.arange(len(probs)))
        return {str(label): float(prob) for label, prob in zip(labels, probs, strict=True)}

    def predict_archetype(self, feature_row: dict[str, float]) -> dict | None:
        """Assign student to the nearest exploratory K-Means student archetype."""
        if not self.kmeans_bundle:
            return None
        pipeline = self.kmeans_bundle["pipeline"]
        cols = self.kmeans_bundle["feature_names"]
        names = self.kmeans_bundle["cluster_names"]
        df = pd.DataFrame([{c: float(feature_row.get(c, 0.0)) for c in cols}], columns=cols)
        cluster_id = int(pipeline.predict(df)[0])
        return {
            "cluster_id": cluster_id,
            "archetype_label": names.get(str(cluster_id), f"Cluster {cluster_id}"),
        }


_predictor: CareerMLPredictor | None = None


def get_career_ml_predictor() -> CareerMLPredictor:
    global _predictor
    if _predictor is None:
        _predictor = CareerMLPredictor()
    return _predictor
