"""Offline ablation evaluation for Engine 4 Opportunity Matching.

Computes real Precision@5, Recall@5, and NDCG@5 across 4 curated student personas
graded 0/1/2 against the 20 curated job descriptions in `data/processed/job_descriptions.json`,
comparing:
1. Explicit Keyword Coverage Only (w_req=0.80, w_pref=0.20, w_sem=0.00)
2. Semantic Embedding Only        (w_req=0.00, w_pref=0.00, w_sem=1.00)
3. Hybrid Combined Ranker         (w_req=0.55, w_pref=0.15, w_sem=0.30)
"""

from __future__ import annotations

import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
DATA_PROCESSED = REPO_ROOT / "data" / "processed"
ARTIFACTS_DIR = REPO_ROOT / "ml" / "artifacts"
sys.path.insert(0, str(BACKEND_DIR))

from app.ai.embeddings import cosine_similarity, embed_texts  # noqa: E402
from app.ai.nlp_extractor import extract_skills_from_text  # noqa: E402

PERSONAS = [
    {
        "name": "Data Analytics Fresher",
        "text": "Target role: Data Analyst. Strong in SQL, Python, Pandas, Excel, Statistics, Data Visualization, Exploratory Data Analysis, Power BI.",
        "skills": ["SQL", "Python", "Pandas", "Excel", "Statistics", "Data Visualization", "Exploratory Data Analysis", "Power BI"],
        "relevant_grades": {
            "Data Analyst Intern": 2,
            "Business Intelligence Analyst": 2,
            "Risk Data Analyst": 2,
            "Product Analyst Intern": 2,
            "Data Science Intern (Open Data)": 1,
            "Junior Data Scientist": 1,
        },
    },
    {
        "name": "ML & NLP Student",
        "text": "Target role: AI / NLP Engineer. Python, Machine Learning, Scikit-learn, Natural Language Processing, RAG & Vector Search, Large Language Models, Model Evaluation, FastAPI.",
        "skills": ["Python", "Machine Learning", "Scikit-learn", "Natural Language Processing", "RAG & Vector Search", "Large Language Models", "Model Evaluation", "FastAPI"],
        "relevant_grades": {
            "AI / NLP Engineer Intern": 2,
            "Machine Learning Engineer Trainee": 2,
            "Applied ML Intern": 2,
            "Junior Data Scientist": 2,
            "AI Research Intern": 2,
            "Data Science Intern (Open Data)": 1,
        },
    },
    {
        "name": "Full-Stack Web Developer",
        "text": "Target role: Full-Stack Developer. JavaScript, TypeScript, React, HTML & CSS, REST APIs, Node.js, PostgreSQL, Git & GitHub, Authentication & JWT.",
        "skills": ["JavaScript", "TypeScript", "React", "HTML & CSS", "REST APIs", "Node.js", "PostgreSQL", "Git & GitHub", "Authentication & JWT"],
        "relevant_grades": {
            "Full-Stack Developer Trainee": 2,
            "Backend Node.js Developer": 2,
            "Backend Developer Intern (Python/FastAPI)": 1,
            "QA Automation Intern": 1,
        },
    },
    {
        "name": "Cloud & DevOps Enthusiast",
        "text": "Target role: Cloud Engineer. Docker, Cloud Platforms, Operating Systems, Computer Networks, CI/CD, Terraform, Kubernetes, Git & GitHub.",
        "skills": ["Docker", "Cloud Platforms", "Operating Systems", "Computer Networks", "CI/CD", "Terraform", "Kubernetes", "Git & GitHub"],
        "relevant_grades": {
            "Cloud Engineer Intern": 2,
            "Junior DevOps Engineer": 2,
            "Cybersecurity Analyst Trainee": 1,
            "Backend Developer Intern (Python/FastAPI)": 1,
        },
    },
]


def dcg_at_k(rels: list[int], k: int) -> float:
    return sum(((2**r - 1) / math.log2(i + 2)) for i, r in enumerate(rels[:k]))


def ndcg_at_k(ranked_titles: list[str], grades: dict[str, int], k: int = 5) -> float:
    rels = [grades.get(t, 0) for t in ranked_titles[:k]]
    ideal = sorted(grades.values(), reverse=True)[:k]
    idcg = dcg_at_k(ideal, k)
    return (dcg_at_k(rels, k) / idcg) if idcg > 0 else 0.0


def evaluate_config(
    jobs: list[dict],
    job_skills_list: list[tuple[set[str], set[str]]],
    job_vecs: np.ndarray,
    persona_vecs: np.ndarray,
    w_req: float,
    w_pref: float,
    w_sem: float,
    k: int = 5,
) -> dict:
    p_vals, r_vals, ndcg_vals = [], [], []
    for idx, p in enumerate(PERSONAS):
        p_skills = set(p["skills"])
        grades = p["relevant_grades"]
        total_rel = sum(1 for g in grades.values() if g > 0)
        scored = []
        for j_idx, job in enumerate(jobs):
            req, pref = job_skills_list[j_idx]
            req_cov = len(p_skills & req) / len(req) if req else 0.0
            pref_cov = len(p_skills & pref) / len(pref) if pref else 0.0
            sem = cosine_similarity(persona_vecs[idx], job_vecs[j_idx])
            score = w_req * req_cov + w_pref * pref_cov + w_sem * sem
            scored.append((score, job["job_title"]))
        scored.sort(key=lambda x: x[0], reverse=True)
        top_titles = [t for _, t in scored[:k]]
        hits = sum(1 for t in top_titles if grades.get(t, 0) > 0)
        p_vals.append(hits / k)
        r_vals.append(hits / total_rel if total_rel else 0.0)
        ndcg_vals.append(ndcg_at_k(top_titles, grades, k))

    return {
        "precision_at_5": round(float(np.mean(p_vals)), 4),
        "recall_at_5": round(float(np.mean(r_vals)), 4),
        "ndcg_at_5": round(float(np.mean(ndcg_vals)), 4),
    }


def main() -> None:
    taxonomy = json.loads((DATA_PROCESSED / "skills_taxonomy.json").read_text(encoding="utf-8"))
    jobs = json.loads((DATA_PROCESSED / "job_descriptions.json").read_text(encoding="utf-8"))

    job_skills_list = []
    job_texts = []
    for jd in jobs:
        matches = extract_skills_from_text(jd["raw_description"], taxonomy)
        req = {m.skill_name for m in matches if m.requirement_type == "required"}
        pref = {m.skill_name for m in matches if m.requirement_type == "preferred"}
        job_skills_list.append((req, pref))
        job_texts.append(f"{jd['job_title']} at {jd['company_name']}. {jd['raw_description']}")

    job_vecs = embed_texts(job_texts)
    persona_vecs = embed_texts([p["text"] for p in PERSONAS])

    ablation = {
        "keyword_only": evaluate_config(jobs, job_skills_list, job_vecs, persona_vecs, 0.80, 0.20, 0.00),
        "semantic_only": evaluate_config(jobs, job_skills_list, job_vecs, persona_vecs, 0.00, 0.00, 1.00),
        "hybrid_55_15_30": evaluate_config(jobs, job_skills_list, job_vecs, persona_vecs, 0.55, 0.15, 0.30),
    }
    out = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "benchmark_note": "4 manually graded student personas x 20 curated job descriptions (relevance 0/1/2).",
        "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
        "ablation": ablation,
    }
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = ARTIFACTS_DIR / "matching_ablation.json"
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
