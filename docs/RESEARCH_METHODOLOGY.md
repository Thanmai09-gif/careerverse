# Research Methodology — CareerVerse

## Research Question
Can combining **structured occupational taxonomies, dual-track competency verification, document-grounded adaptive RAG quizzes, and hybrid opportunity matching** inside a single closed-loop feedback platform improve explainability and reduce self-assessment inflation for student career readiness?

## Methodological Design
1. **Separation of Deterministic Logic vs. Generative AI:** Required role skills, gap sizes, aptitude grading, and matching weights are strictly deterministic. Gemini LLM synthesis is confined to prose explanation and MCQ phrasing from retrieved source chunks, guarded by a cosine similarity refusal gate (`< 0.28`).
2. **Preventing Self-Report Bias:** Unverified student self-ratings are capped at `2.0/5.0` until corroborated by domain tests or document-grounded adaptive quizzes.
3. **Comparative Baseline Evaluation:**
   - Engine 1 compares `LogisticRegression` vs `RandomForest` vs `XGBoost` using leak-free 5-fold stratified CV (`career_metrics.json`).
   - Engine 4 conducts a controlled ablation (`keyword_only` vs `semantic_only` vs `hybrid_55_15_30`) reporting Precision@5, Recall@5, and NDCG@5 (`matching_ablation.json`).
4. **Honest Limitations & Threats to Validity:**
   - Synthetic benchmark dataset for Engine 1 supervised models (real-world validation requires historical university placement data).
   - Small curated JD corpus (20 postings) and 4-persona matching benchmark.
   - macOS arm64 OpenMP conflict (`xgboost` + `faiss-cpu`) mitigated transparently via platform-aware exact vector backend (`rag_pipeline.py`).
