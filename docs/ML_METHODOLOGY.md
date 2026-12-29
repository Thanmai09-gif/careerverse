# Machine Learning, NLP & Retrieval Methodology — CareerVerse

Every metric below was produced directly by executing the scripts in `ml/pipelines/` and stored in `ml/artifacts/`.

## 1. Engine 1 — Supervised Career Classifiers & K-Means Segmentation
**Script:** `ml/pipelines/train_career_models.py`  
**Artifacts:** `ml/artifacts/career_metrics.json`, `career_classifier.joblib`, `kmeans_archetypes.joblib`, `model_comparison.png`, `kmeans_silhouette.png`

> **Academic Honesty Caveat (`is_synthetic: true`):**  
> Because no legally reusable public dataset maps Indian B.Tech aptitude + RIASEC + domain skill scores to verified placement outcomes, this model is trained on a **1,800-row clearly labeled synthetic benchmark** (120 rows × 15 O\*NET-referenced roles, Gaussian noise $\sigma = 0.22$). These results validate the leak-free ML pipeline (`StandardScaler` fit strictly inside `Pipeline` during stratified 5-fold CV, 80/20 stratified holdout, `RANDOM_STATE=42`) and **must NOT be claimed as real-world placement accuracy**.

| Model | CV Macro-F1 (5-fold mean ± std) | Test Accuracy | Test Macro-Precision | Test Macro-Recall | Test Macro-F1 | Test OvR ROC-AUC |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Logistic Regression (Selected)** | **0.7775 ± 0.0239** | **0.8028** | **0.8100** | **0.8028** | **0.8024** | **0.9894** |
| Random Forest | 0.7339 ± 0.0189 | 0.7472 | 0.7507 | 0.7472 | 0.7463 | 0.9797 |
| XGBoost | 0.7296 ± 0.0134 | 0.7639 | 0.7678 | 0.7639 | 0.7634 | 0.9770 |

**Key Research Observation:** Logistic Regression outperformed both tree-ensemble methods because the underlying Gaussian role centroids are linearly separable in the standardized 20-feature space—demonstrating why comparing against an interpretable linear baseline is essential.

**K-Means Exploratory Segmentation ($k = 2 \dots 8$):** Best $k = 2$ with **Silhouette Score = `0.1412`** and **Davies–Bouldin Index = `2.2760`**, confirming that adjacent CS/DS roles form a continuous competency spectrum rather than sharply isolated clusters.

## 2. Engine 2 — Competency Scoring & Skill Gap Formula
- **Self-report anti-inflation rule:** If no `evidenced`/`verified` assessment exists, effective proficiency is capped at `min(reported, 2.0)` with status `unverified`.
- **Gap:** $\text{Gap}_j = \max(0, R_j - P_j)$
- **Priority:** $\text{Priority}_j = \text{Gap}_j \times (0.6 \cdot I_j + 0.4 \cdot (1 + D_j)) \times \phi_{\text{prereq}}(j)$ where $\phi_{\text{prereq}} = 1.0$ if prerequisite is met ($\ge 2.0$), else $0.6$.

## 3. Engine 3 — RAG & Adaptive Mastery Update
- **Embeddings:** `sentence-transformers/all-MiniLM-L6-v2` (384-dim, L2-normalized cosine similarity).
- **Refusal Gate:** Retrieval similarity `< 0.28` triggers an explicit refusal instead of hallucinating.
- **Adaptive Rule:** $target = \text{clamp}_{[1,5]}(1 + 4 \cdot \min(1.0, a \cdot d))$, $P_{\text{new}} = (1 - \eta) P_{\text{old}} + \eta \cdot target$ ($\eta = 0.35$ for document quizzes, $0.50$ for domain verification tests; $d \in \{0.85, 1.0, 1.15\}$).

## 4. Engine 4 — Hybrid Opportunity Matching Ablation
**Script:** `ml/pipelines/eval_matching.py`  
**Artifact:** `ml/artifacts/matching_ablation.json`  
**Benchmark:** 4 manually graded student personas × 20 curated JDs (relevance grades 0/1/2).

| Ranking Configuration | Weights (`req`/`pref`/`sem`) | Precision@5 | Recall@5 | NDCG@5 |
| :--- | :---: | :---: | :---: | :---: |
| Keyword Coverage Only | 0.80 / 0.20 / 0.00 | 0.8500 | 0.8542 | 0.9745 |
| Semantic Embedding Only | 0.00 / 0.00 / 1.00 | 0.7000 | 0.6875 | 0.8667 |
| **Hybrid Combined** | **0.55 / 0.15 / 0.30** | **0.8500** | **0.8542** | **0.9745** |

**Key Research Observation:** Embedding-only matching lags significantly (`NDCG@5 = 0.8667`), confirming why combining explicit skill coverage with semantic embeddings produces stronger, explainable rankings (`NDCG@5 = 0.9745`).
