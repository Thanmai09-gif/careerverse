"""Train & honestly evaluate Engine 1 career classifiers + K-Means segmentation.

IMPORTANT ACADEMIC HONESTY NOTE:
Because no legally reusable public dataset cleanly maps Indian B.Tech aptitude +
RIASEC + domain skill scores to verified post-graduation career outcomes, this script
generates a clearly labeled SYNTHETIC benchmark dataset derived from the 15 O*NET-
referenced role profiles in `data/processed/career_roles.json` with realistic Gaussian
noise and cross-role overlap.

Metrics saved to `ml/artifacts/career_metrics.json` ALWAYS carry `is_synthetic: true`
so they are never misrepresented as real-world placement accuracy.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import matplotlib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    davies_bouldin_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    silhouette_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, StandardScaler
from xgboost import XGBClassifier

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_PROCESSED = REPO_ROOT / "data" / "processed"
ARTIFACTS_DIR = REPO_ROOT / "ml" / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42
SAMPLES_PER_ROLE = 120

RIASEC_KEYS = ["R", "I", "A", "S", "E", "C"]
APT_KEYS = ["logical", "numerical", "analytical", "verbal", "problem_solving"]
DOMAIN_KEYS = [
    "domain_programming",
    "domain_data_db",
    "domain_analytics_bi",
    "domain_ml_ai",
    "domain_web_backend",
    "domain_cloud_devops",
    "domain_core_cs",
    "domain_cybersecurity",
    "domain_soft_skills",
]
CAT_TO_DOMAIN = {
    "Programming": "domain_programming",
    "Data & Databases": "domain_data_db",
    "Analytics & BI": "domain_analytics_bi",
    "Machine Learning & AI": "domain_ml_ai",
    "Web & Backend": "domain_web_backend",
    "Cloud & DevOps": "domain_cloud_devops",
    "Core CS": "domain_core_cs",
    "Cybersecurity": "domain_cybersecurity",
    "Soft Skills": "domain_soft_skills",
}
FEATURE_NAMES = (
    [f"riasec_{k}" for k in RIASEC_KEYS]
    + [f"apt_{k}" for k in APT_KEYS]
    + DOMAIN_KEYS
)


def compute_role_domain_vector(role: dict, skill_cat_map: dict[str, str]) -> dict[str, float]:
    totals = {d: [] for d in DOMAIN_KEYS}
    for comp in role["competencies"]:
        cat = skill_cat_map.get(comp["skill"])
        dom = CAT_TO_DOMAIN.get(cat or "")
        if dom:
            totals[dom].append(float(comp["required"]) / 5.0)
    return {
        d: float(np.mean(vals)) if vals else 0.25
        for d, vals in totals.items()
    }


def generate_synthetic_benchmark(roles: list[dict], skills: list[dict]) -> pd.DataFrame:
    rng = np.random.default_rng(RANDOM_STATE)
    skill_cat_map = {s["name"]: s["category"] for s in skills}
    rows: list[dict] = []

    for role in roles:
        dom_vec = compute_role_domain_vector(role, skill_cat_map)
        riasec = role["riasec_profile"]
        apt_w = role["aptitude_weights"]

        for _ in range(SAMPLES_PER_ROLE):
            row: dict[str, float | str] = {}
            for k in RIASEC_KEYS:
                # Significant noise (sigma=0.22) keeps adjacent roles realistically overlapping.
                row[f"riasec_{k}"] = float(np.clip(rng.normal(riasec[k], 0.22), 0.0, 1.0))
            for k in APT_KEYS:
                # Base aptitude 55–85 scaled by role emphasis + realistic spread.
                center = 50.0 + 110.0 * float(apt_w[k])
                row[f"apt_{k}"] = float(np.clip(rng.normal(center, 15.0), 20.0, 100.0))
            for d in DOMAIN_KEYS:
                # Represent normalized 0–1 domain competency with variance.
                row[d] = float(np.clip(rng.normal(dom_vec[d], 0.22), 0.0, 1.0))
            row["target_role"] = role["title"]
            rows.append(row)

    df = pd.DataFrame(rows).sample(frac=1.0, random_state=RANDOM_STATE).reset_index(drop=True)
    out_csv = DATA_PROCESSED / "career_benchmark_synthetic.csv"
    df.to_csv(out_csv, index=False)
    print(f"Saved synthetic benchmark dataset: {out_csv} ({len(df)} rows, {len(roles)} classes)")
    return df


def plot_model_comparison(results: dict) -> None:
    names = list(results.keys())
    f1s = [results[n]["test_macro_f1"] for n in names]
    accs = [results[n]["test_accuracy"] for n in names]
    x = np.arange(len(names))

    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    ax.bar(x - 0.18, f1s, width=0.35, label="Macro-F1 (Test)")
    ax.bar(x + 0.18, accs, width=0.35, label="Accuracy (Test)")
    ax.set_xticks(x)
    ax.set_xticklabels(names)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Score")
    ax.set_title("Career Classifier Benchmark (SYNTHETIC Dataset — Pipeline Validation Only)")
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(ARTIFACTS_DIR / "model_comparison.png", dpi=150)
    plt.close(fig)


def plot_kmeans_silhouette(scores: dict[int, float]) -> None:
    ks = list(scores.keys())
    vals = list(scores.values())
    fig, ax = plt.subplots(figsize=(6.8, 3.8))
    ax.plot(ks, vals, marker="o", linewidth=2)
    ax.set_xlabel("Number of Clusters (k)")
    ax.set_ylabel("Silhouette Score")
    ax.set_title("K-Means Exploratory Segmentation (Student Profile Archetypes)")
    ax.grid(True, linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(ARTIFACTS_DIR / "kmeans_silhouette.png", dpi=150)
    plt.close(fig)


def main() -> None:
    roles = json.loads((DATA_PROCESSED / "career_roles.json").read_text(encoding="utf-8"))
    skills = json.loads((DATA_PROCESSED / "skills_taxonomy.json").read_text(encoding="utf-8"))

    df = generate_synthetic_benchmark(roles, skills)
    X = df[FEATURE_NAMES]
    le = LabelEncoder()
    y = le.fit_transform(df["target_role"])

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=RANDOM_STATE
    )

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)

    candidates = {
        "LogisticRegression": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(max_iter=1000, random_state=RANDOM_STATE)),
            ]
        ),
        "RandomForest": Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "clf",
                    RandomForestClassifier(
                        n_estimators=220,
                        max_depth=14,
                        min_samples_leaf=2,
                        random_state=RANDOM_STATE,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
        "XGBoost": Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "clf",
                    XGBClassifier(
                        n_estimators=180,
                        max_depth=5,
                        learning_rate=0.08,
                        subsample=0.85,
                        colsample_bytree=0.85,
                        eval_metric="mlogloss",
                        random_state=RANDOM_STATE,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
    }

    results: dict[str, dict] = {}
    best_name = ""
    best_cv_f1 = -1.0
    best_pipe = None

    for name, pipe in candidates.items():
        cv_scores = cross_val_score(pipe, X_train, y_train, cv=cv, scoring="f1_macro")
        pipe.fit(X_train, y_train)
        y_pred = pipe.predict(X_test)
        y_prob = pipe.predict_proba(X_test)

        metrics = {
            "cv_macro_f1_mean": round(float(cv_scores.mean()), 4),
            "cv_macro_f1_std": round(float(cv_scores.std()), 4),
            "test_accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
            "test_macro_precision": round(float(precision_score(y_test, y_pred, average="macro")), 4),
            "test_macro_recall": round(float(recall_score(y_test, y_pred, average="macro")), 4),
            "test_macro_f1": round(float(f1_score(y_test, y_pred, average="macro")), 4),
            "test_roc_auc_ovr": round(float(roc_auc_score(y_test, y_prob, multi_class="ovr")), 4),
        }
        results[name] = metrics
        print(f"{name:20s} | CV F1={metrics['cv_macro_f1_mean']:.4f} | Test F1={metrics['test_macro_f1']:.4f} | Acc={metrics['test_accuracy']:.4f} | AUC={metrics['test_roc_auc_ovr']:.4f}")

        if metrics["cv_macro_f1_mean"] > best_cv_f1:
            best_cv_f1 = metrics["cv_macro_f1_mean"]
            best_name = name
            best_pipe = pipe

    # Save best supervised classifier & label encoder.
    joblib.dump(best_pipe, ARTIFACTS_DIR / "career_classifier.joblib")
    joblib.dump(le, ARTIFACTS_DIR / "career_label_encoder.joblib")
    plot_model_comparison(results)

    # Exploratory K-Means Segmentation across k=2..8.
    scaler_km = StandardScaler()
    X_scaled = scaler_km.fit_transform(X)
    sil_scores: dict[int, float] = {}
    for k in range(2, 9):
        km = KMeans(n_clusters=k, n_init=10, random_state=RANDOM_STATE)
        labels = km.fit_predict(X_scaled)
        sil_scores[k] = round(float(silhouette_score(X_scaled, labels)), 4)

    best_k = max(sil_scores, key=lambda k: sil_scores[k])
    km_pipe = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("kmeans", KMeans(n_clusters=best_k, n_init=15, random_state=RANDOM_STATE)),
        ]
    )
    km_labels = km_pipe.fit_predict(X)
    db_index = round(float(davies_bouldin_score(X_scaled, km_labels)), 4)

    # Assign human-readable archetype labels based on dominant domain in each cluster.
    df_km = df.copy()
    df_km["cluster"] = km_labels
    cluster_names: dict[str, str] = {}
    for cid in range(best_k):
        subset = df_km[df_km["cluster"] == cid]
        top_roles = subset["target_role"].value_counts().head(2).index.tolist()
        cluster_names[str(cid)] = " & ".join(top_roles) + " Track"

    joblib.dump(
        {
            "pipeline": km_pipe,
            "feature_names": FEATURE_NAMES,
            "cluster_names": cluster_names,
            "best_k": best_k,
        },
        ARTIFACTS_DIR / "kmeans_archetypes.joblib",
    )
    plot_kmeans_silhouette(sil_scores)

    metadata = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "is_synthetic": True,
        "dataset_note": (
            "SYNTHETIC benchmark derived from 15 O*NET-referenced career profiles with Gaussian noise "
            "(sigma=0.22). Metrics validate ML pipeline integrity only and DO NOT represent real-world "
            "student placement prediction accuracy."
        ),
        "n_samples": len(df),
        "n_train": len(X_train),
        "n_test": len(X_test),
        "n_classes": len(le.classes_),
        "random_state": RANDOM_STATE,
        "feature_names": FEATURE_NAMES,
        "models": results,
        "selected_model": best_name,
        "selected_model_version": f"{best_name}-synthetic-v1.0",
        "kmeans": {
            "best_k": best_k,
            "silhouette_by_k": {str(k): v for k, v in sil_scores.items()},
            "best_silhouette": sil_scores[best_k],
            "davies_bouldin_index": db_index,
            "cluster_archetypes": cluster_names,
        },
    }
    meta_path = ARTIFACTS_DIR / "career_metrics.json"
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(f"\nSelected model: {best_name} | Best K-Means k={best_k} (sil={sil_scores[best_k]})")
    print(f"Saved metrics & artifacts to {ARTIFACTS_DIR}")


if __name__ == "__main__":
    main()
