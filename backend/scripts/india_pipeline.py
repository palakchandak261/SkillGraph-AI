"""
india_pipeline.py – Complete End-to-End Data Science Pipeline for India Jobs 2023-2024
=======================================================================================
Stages:
  1  Data Loading & Validation
  2  EDA (Exploratory Data Analysis)
  3  Data Preprocessing
  4  NLP Skill Extraction (TF-IDF + Regex)
  5  Job Clustering (KMeans, DBSCAN)
  6  Monthly Demand Aggregation
  7  Time-Series Forecasting
  8  Graph Analytics (NetworkX)
  9  Recommendation Baseline (PMI)
  10 Database Population (SQLite)
  11 Final Report

Run from project root:
    python backend/scripts/india_pipeline.py
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# sys.path manipulation — must happen before any project imports
# ---------------------------------------------------------------------------
import sys
import os

# Resolve project root (two levels up from backend/scripts/)
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.abspath(os.path.join(_SCRIPT_DIR, "..", ".."))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

# ---------------------------------------------------------------------------
# Standard library
# ---------------------------------------------------------------------------
import json
import math
import pickle
import re
import warnings
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

warnings.filterwarnings("ignore")

# ---------------------------------------------------------------------------
# Third-party
# ---------------------------------------------------------------------------
import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from scipy import stats
from sklearn.cluster import DBSCAN, KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import normalize
from statsmodels.tsa.holtwinters import ExponentialSmoothing

import networkx as nx
from networkx.algorithms.community import greedy_modularity_communities

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# ---------------------------------------------------------------------------
# Project imports
# ---------------------------------------------------------------------------
from backend.app.core.config import settings
from backend.app.db.database import Base, engine as _app_engine, init_db
from backend.app.db.models import (
    DatasetSource,
    ForecastResult,
    ForecastRun,
    JobPosting,
    JobSkill,
    ModelEvaluationRun,
    PipelineRun,
    Skill,
    SkillDemandObservation,
)

# ---------------------------------------------------------------------------
# Seeds & constants
# ---------------------------------------------------------------------------
SEED = 42
np.random.seed(SEED)

# ---------------------------------------------------------------------------
# Path helpers (relative to project root – script runs from there)
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(_PROJECT_ROOT)
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw" / "india_jobs"
INTERIM_DIR = DATA_DIR / "interim"
PROCESSED_DIR = DATA_DIR / "processed"
REPORTS_DIR = DATA_DIR / "reports"
MODELS_DIR = PROJECT_ROOT / "models"

for _p in (RAW_DIR, INTERIM_DIR, PROCESSED_DIR, REPORTS_DIR, MODELS_DIR):
    _p.mkdir(parents=True, exist_ok=True)

INDIA_CSV = RAW_DIR / "india_jobs_2023_2024.csv"

# ---------------------------------------------------------------------------
# Comprehensive skill dictionary (200+ skills)
# ---------------------------------------------------------------------------
SKILL_DICT = [
    # Programming languages
    "python", "java", "javascript", "typescript", "c\\+\\+", "c#", "golang", "go",
    "ruby", "php", "swift", "kotlin", "scala", "r programming", "rust", "perl",
    "bash", "shell scripting", "powershell", "matlab",
    # Web frameworks
    "django", "flask", "fastapi", "spring boot", "express\\.?js", "react\\.?js",
    "vue\\.?js", "angular", "next\\.?js", "node\\.?js", "laravel", "rails",
    "asp\\.net", "spring mvc", "hibernate",
    # Data / ML
    "machine learning", "deep learning", "neural network", "nlp",
    "natural language processing", "computer vision", "data science",
    "data analysis", "data engineering", "feature engineering",
    "scikit-learn", "sklearn", "tensorflow", "keras", "pytorch", "xgboost",
    "lightgbm", "catboost", "pandas", "numpy", "matplotlib", "seaborn",
    "statsmodels", "scipy", "huggingface", "transformers", "bert", "gpt",
    "llm", "rag", "langchain", "spacy", "nltk",
    # Databases
    "sql", "mysql", "postgresql", "sqlite", "oracle", "sql server", "nosql",
    "mongodb", "redis", "cassandra", "dynamodb", "elasticsearch", "neo4j",
    "snowflake", "bigquery", "redshift",
    # Cloud & DevOps
    "aws", "azure", "gcp", "google cloud", "docker", "kubernetes", "k8s",
    "terraform", "ansible", "jenkins", "ci/cd", "devops", "sre",
    "linux", "unix", "git", "github", "gitlab", "bitbucket",
    "microservices", "rest api", "graphql", "grpc", "kafka", "rabbitmq",
    # Data Engineering
    "spark", "pyspark", "hadoop", "airflow", "dbt", "etl", "data pipeline",
    "data warehouse", "data lake", "delta lake", "databricks",
    # Analytics & BI
    "tableau", "power bi", "looker", "qlikview", "excel", "google analytics",
    "a/b testing", "statistics", "probability",
    # Mobile
    "android", "ios", "react native", "flutter", "xamarin",
    # Security
    "cybersecurity", "penetration testing", "vulnerability assessment",
    "firewalls", "siem", "owasp", "ssl", "cryptography",
    # Soft skills
    "communication", "leadership", "teamwork", "problem solving",
    "critical thinking", "project management", "agile", "scrum", "kanban",
    "jira", "confluence", "time management", "presentation",
    # India-specific
    "sap", "erp", "salesforce", "crm", "zoho",
    "fintech", "edtech", "healthtech",
    # Other
    "api development", "system design", "object oriented programming",
    "oops", "data structures", "algorithms", "unit testing",
    "selenium", "pytest", "junit", "debugging", "code review",
    "technical documentation", "uml",
]
SKILL_PATTERN = re.compile(
    r"\b(" + "|".join(SKILL_DICT) + r")\b",
    re.IGNORECASE,
)


# ===========================================================================
# Utility helpers
# ===========================================================================

def _safe_json_loads(val):
    """Return parsed JSON or empty list on failure."""
    if pd.isna(val):
        return []
    if isinstance(val, list):
        return val
    try:
        result = json.loads(str(val))
        if isinstance(result, list):
            return result
        return []
    except Exception:
        # Comma-separated fallback
        return [s.strip() for s in str(val).split(",") if s.strip()]


def _banner(title: str):
    print(f"\n{'=' * 70}")
    print(f"  {title}")
    print(f"{'=' * 70}")


def _safe_float(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return np.nan


# ===========================================================================
# STAGE 1 — Data Loading & Validation
# ===========================================================================

def stage1_load_validate() -> pd.DataFrame:
    _banner("STAGE 1 – DATA LOADING & VALIDATION")

    if not INDIA_CSV.exists():
        raise FileNotFoundError(
            f"India jobs CSV not found at {INDIA_CSV}\n"
            "Place india_jobs_2023_2024.csv in data/raw/india_jobs/ and re-run."
        )

    print(f"  Loading {INDIA_CSV} …")
    df = pd.read_csv(INDIA_CSV, low_memory=False)
    print(f"  Shape  : {df.shape[0]:,} rows × {df.shape[1]} columns")
    print(f"  Columns: {list(df.columns)}")

    # ---- Data-type coercions -----------------------------------------------
    # Salary columns
    for col in ("salary_min_lpa", "salary_max_lpa"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Experience columns
    for col in ("experience_min", "experience_max"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Date column
    if "posted_date" in df.columns:
        df["posted_date"] = pd.to_datetime(df["posted_date"], errors="coerce")

    # ---- Validations -------------------------------------------------------
    issues: Dict[str, Any] = {}

    # Salary > 0
    if "salary_max_lpa" in df.columns:
        neg_sal = int((df["salary_max_lpa"] <= 0).sum())
        issues["salary_max_lpa_non_positive"] = neg_sal
        print(f"  salary_max_lpa <= 0 : {neg_sal}")

    if "salary_min_lpa" in df.columns:
        neg_sal_min = int((df["salary_min_lpa"] <= 0).sum())
        issues["salary_min_lpa_non_positive"] = neg_sal_min
        print(f"  salary_min_lpa <= 0 : {neg_sal_min}")

    # Experience >= 0
    if "experience_max" in df.columns:
        neg_exp = int((df["experience_max"] < 0).sum())
        issues["experience_max_negative"] = neg_exp
        print(f"  experience_max < 0  : {neg_exp}")

    # Missing values
    missing_pct = (df.isna().sum() / len(df) * 100).round(2).to_dict()
    issues["missing_pct_per_column"] = missing_pct

    # Duplicates
    dup_count = 0
    if "job_id" in df.columns:
        dup_count = int(df["job_id"].duplicated().sum())
        issues["duplicate_job_ids"] = dup_count
        print(f"  Duplicate job_ids   : {dup_count}")

    # Date range
    if "posted_date" in df.columns and df["posted_date"].notna().any():
        issues["date_range"] = {
            "min": str(df["posted_date"].min()),
            "max": str(df["posted_date"].max()),
        }
        print(f"  Date range          : {issues['date_range']['min']} → {issues['date_range']['max']}")

    # ---- Quality score (simple heuristic) ----------------------------------
    completeness = 100 - np.mean(list(missing_pct.values()))
    validity_pen = min(50, (neg_sal if "salary_max_lpa" in df.columns else 0) / max(1, len(df)) * 100)
    quality_score = round(max(0.0, completeness - validity_pen), 2)
    issues["data_quality_score"] = quality_score
    print(f"  Data quality score  : {quality_score}/100")

    # ---- Save report -------------------------------------------------------
    report = {
        "generated_at": datetime.utcnow().isoformat(),
        "shape": {"rows": df.shape[0], "columns": df.shape[1]},
        "columns": list(df.columns),
        "dtypes": {c: str(t) for c, t in df.dtypes.items()},
        "validation": issues,
    }
    report_path = REPORTS_DIR / "data_quality_report.json"
    with open(report_path, "w") as fh:
        json.dump(report, fh, indent=2, default=str)
    print(f"  Saved → {report_path}")

    return df


# ===========================================================================
# STAGE 2 — EDA
# ===========================================================================

def stage2_eda(df: pd.DataFrame) -> Dict[str, Any]:
    _banner("STAGE 2 – EXPLORATORY DATA ANALYSIS")

    eda: Dict[str, Any] = {}

    # ---- Basic counts ------------------------------------------------------
    eda["total_records"] = int(len(df))
    eda["unique_companies"] = int(df["company"].nunique()) if "company" in df.columns else 0
    eda["unique_titles"] = int(df["title"].nunique()) if "title" in df.columns else 0
    eda["unique_locations"] = int(df["location"].nunique()) if "location" in df.columns else 0
    print(f"  Records          : {eda['total_records']:,}")
    print(f"  Unique companies : {eda['unique_companies']:,}")
    print(f"  Unique titles    : {eda['unique_titles']:,}")
    print(f"  Unique locations : {eda['unique_locations']:,}")

    # ---- Missing values ----------------------------------------------------
    mv = (df.isna().sum() / len(df) * 100).round(2)
    eda["missing_pct"] = mv.to_dict()
    print(f"\n  Missing % (top 5):")
    for col, pct in sorted(eda["missing_pct"].items(), key=lambda x: -x[1])[:5]:
        print(f"    {col}: {pct}%")

    # ---- Duplicate job_id --------------------------------------------------
    eda["duplicate_job_ids"] = int(df["job_id"].duplicated().sum()) if "job_id" in df.columns else 0
    print(f"\n  Duplicate job_ids: {eda['duplicate_job_ids']}")

    # ---- Salary distribution -----------------------------------------------
    sal_col = "salary_max_lpa" if "salary_max_lpa" in df.columns else None
    if sal_col:
        s = df[sal_col].dropna()
        eda["salary_distribution_overall"] = {
            "mean": float(s.mean()), "median": float(s.median()),
            "std": float(s.std()), "min": float(s.min()), "max": float(s.max()),
            "p25": float(s.quantile(0.25)), "p75": float(s.quantile(0.75)),
            "p90": float(s.quantile(0.90)), "p95": float(s.quantile(0.95)),
        }
        print(f"\n  Salary (LPA) overall – mean={eda['salary_distribution_overall']['mean']:.2f}, "
              f"median={eda['salary_distribution_overall']['median']:.2f}, "
              f"std={eda['salary_distribution_overall']['std']:.2f}")

        if "title" in df.columns:
            role_sal = (
                df.groupby("title")[sal_col]
                .agg(["mean", "median", "std"])
                .rename(columns={"mean": "mean_lpa", "median": "median_lpa", "std": "std_lpa"})
                .round(2)
                .head(20)
                .to_dict(orient="index")
            )
            eda["salary_by_role_top20"] = role_sal

    # ---- Experience distribution -------------------------------------------
    exp_col = "experience_max" if "experience_max" in df.columns else None
    if exp_col:
        exp = df[exp_col].dropna()
        bins = [0, 1, 2, 3, 5, 7, 10, 15, 20, 100]
        hist, edges = np.histogram(exp, bins=bins)
        eda["experience_histogram"] = {
            f"{int(edges[i])}-{int(edges[i+1])}yr": int(hist[i])
            for i in range(len(hist))
        }
        print(f"\n  Experience bins: {eda['experience_histogram']}")

    # ---- Top 20 skill frequencies ------------------------------------------
    skills_col = "skills_required" if "skills_required" in df.columns else None
    all_skills_flat: List[str] = []
    if skills_col:
        for val in df[skills_col]:
            parsed = _safe_json_loads(val)
            all_skills_flat.extend([str(s).lower().strip() for s in parsed if s])
        skill_freq = Counter(all_skills_flat).most_common(20)
        eda["top20_skill_frequencies"] = dict(skill_freq)
        print(f"\n  Top 5 skills: {skill_freq[:5]}")

    # ---- Top cities --------------------------------------------------------
    if "location" in df.columns:
        top_cities = df["location"].value_counts().head(20).to_dict()
        eda["top20_cities_by_jobs"] = {str(k): int(v) for k, v in top_cities.items()}
        print(f"\n  Top 3 cities: {list(top_cities.items())[:3]}")

    # ---- Industry distribution ---------------------------------------------
    if "industry" in df.columns:
        ind_dist = df["industry"].value_counts().head(20).to_dict()
        eda["industry_distribution"] = {str(k): int(v) for k, v in ind_dist.items()}

    # ---- Monthly posting trend ---------------------------------------------
    if "posted_date" in df.columns and df["posted_date"].notna().any():
        df["_month"] = df["posted_date"].dt.to_period("M").astype(str)
        monthly_trend = df.groupby("_month").size().to_dict()
        eda["monthly_posting_trend"] = {str(k): int(v) for k, v in sorted(monthly_trend.items())}
        df.drop(columns=["_month"], inplace=True)
        print(f"\n  Monthly trend months: {len(eda['monthly_posting_trend'])}")

    # ---- Correlation: experience_max vs salary_max_lpa ---------------------
    if exp_col and sal_col:
        common = df[[exp_col, sal_col]].dropna()
        if len(common) >= 5:
            r, p = stats.pearsonr(common[exp_col], common[sal_col])
            eda["corr_experience_max_salary_max_lpa"] = {"pearson_r": round(float(r), 4), "p_value": round(float(p), 6)}
            print(f"\n  Correlation exp_max ↔ salary_max_lpa: r={r:.4f}, p={p:.4f}")

    # ---- Save EDA report ---------------------------------------------------
    eda_path = REPORTS_DIR / "eda_report.json"
    with open(eda_path, "w") as fh:
        json.dump(eda, fh, indent=2, default=str)
    print(f"\n  Saved → {eda_path}")

    return eda


# ===========================================================================
# STAGE 3 — Data Preprocessing
# ===========================================================================

def stage3_preprocess(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    _banner("STAGE 3 – DATA PREPROCESSING")

    # ---- Flatten skills column ---------------------------------------------
    skills_col = "skills_required" if "skills_required" in df.columns else None
    if skills_col is None:
        print("  WARNING: 'skills_required' column not found — job_skills_flat will be empty")

    rows = []
    for _, row in df.iterrows():
        job_id = row.get("job_id", row.name)
        skills_raw = _safe_json_loads(row.get(skills_col, [])) if skills_col else []
        for sk in skills_raw:
            norm_sk = str(sk).lower().strip()
            if norm_sk:
                rows.append({
                    "job_id": job_id,
                    "skill": norm_sk,
                    "role": str(row.get("title", "")).strip(),
                    "location": str(row.get("location", "")).strip(),
                    "salary_max_lpa": _safe_float(row.get("salary_max_lpa")),
                    "experience_max": _safe_float(row.get("experience_max")),
                    "posted_date": row.get("posted_date"),
                })

    job_skills_flat = pd.DataFrame(rows)
    print(f"  job_skills_flat shape: {job_skills_flat.shape}")

    # ---- Save cleaned main DataFrame ---------------------------------------
    df_clean = df.copy()
    cleaned_path = INTERIM_DIR / "india_jobs_cleaned.parquet"
    df_clean.to_parquet(cleaned_path, index=False)
    print(f"  Saved cleaned parquet → {cleaned_path}")

    flat_path = INTERIM_DIR / "job_skills_flat.parquet"
    job_skills_flat.to_parquet(flat_path, index=False)
    print(f"  Saved job_skills_flat  → {flat_path}")

    return df_clean, job_skills_flat


# ===========================================================================
# STAGE 4 — NLP Skill Extraction
# ===========================================================================

def stage4_nlp(df: pd.DataFrame, job_skills_flat: pd.DataFrame) -> Dict[str, Any]:
    _banner("STAGE 4 – NLP SKILL EXTRACTION")

    desc_col = next((c for c in df.columns if "description" in c.lower()), None)
    if desc_col is None:
        print("  WARNING: No description column found — skipping TF-IDF")
        metrics = {"tfidf_available": False}
        (REPORTS_DIR / "skill_extraction_metrics.json").write_text(json.dumps(metrics, indent=2))
        return metrics

    texts = df[desc_col].fillna("").astype(str).tolist()
    titles = df["title"].fillna("unknown").astype(str).tolist() if "title" in df.columns else ["unknown"] * len(texts)

    # ---- TF-IDF vectoriser -------------------------------------------------
    tfidf = TfidfVectorizer(
        max_features=5000, ngram_range=(1, 2),
        stop_words="english", min_df=2, max_df=0.95,
    )
    tfidf_matrix = tfidf.fit_transform(texts)
    feature_names = np.array(tfidf.get_feature_names_out())

    # Save TF-IDF model
    tfidf_path = MODELS_DIR / "tfidf_vectorizer.pkl"
    with open(tfidf_path, "wb") as fh:
        pickle.dump(tfidf, fh)
    print(f"  Saved TF-IDF model → {tfidf_path}")

    # ---- Top 15 terms per title cluster ------------------------------------
    unique_titles = pd.Series(titles).value_counts().head(10).index.tolist()
    top_terms_by_title: Dict[str, List[str]] = {}
    for t in unique_titles:
        idx = [i for i, tt in enumerate(titles) if tt == t]
        if not idx:
            continue
        mean_vec = np.asarray(tfidf_matrix[idx].mean(axis=0)).flatten()
        top_indices = mean_vec.argsort()[::-1][:15]
        top_terms_by_title[t] = feature_names[top_indices].tolist()
    print(f"  Top terms computed for {len(top_terms_by_title)} title clusters")

    # ---- Regex-based skill extraction --------------------------------------
    regex_extracted: List[str] = []
    for text in texts:
        found = set(m.lower() for m in SKILL_PATTERN.findall(text))
        regex_extracted.extend(found)
    regex_freq = Counter(regex_extracted).most_common(30)
    print(f"  Regex extracted {len(set(regex_extracted))} unique skill mentions")

    # ---- Compare vs skills_required (precision / recall / F1) -------------
    skills_required_set: Counter = Counter()
    if "skills_required" in df.columns:
        for val in df["skills_required"]:
            for sk in _safe_json_loads(val):
                skills_required_set[str(sk).lower().strip()] += 1

    ref_skills = set(skills_required_set.keys())
    extracted_skills = set([s for s, _ in regex_freq])

    if ref_skills:
        tp = len(ref_skills & extracted_skills)
        fp = len(extracted_skills - ref_skills)
        fn = len(ref_skills - extracted_skills)
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
    else:
        precision = recall = f1 = 0.0

    print(f"  Precision={precision:.4f}  Recall={recall:.4f}  F1={f1:.4f}")

    # ---- Save metrics ------------------------------------------------------
    metrics = {
        "generated_at": datetime.utcnow().isoformat(),
        "tfidf_available": True,
        "vocabulary_size": int(len(feature_names)),
        "top_terms_by_title": top_terms_by_title,
        "top30_regex_skills": dict(regex_freq),
        "comparison_vs_skills_required": {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "true_positives": tp if ref_skills else 0,
            "false_positives": fp if ref_skills else 0,
            "false_negatives": fn if ref_skills else 0,
        },
    }
    metrics_path = REPORTS_DIR / "skill_extraction_metrics.json"
    with open(metrics_path, "w") as fh:
        json.dump(metrics, fh, indent=2)
    print(f"  Saved → {metrics_path}")

    return metrics


# ===========================================================================
# STAGE 5 — Job Clustering
# ===========================================================================

def stage5_clustering(df: pd.DataFrame) -> Dict[str, Any]:
    _banner("STAGE 5 – JOB CLUSTERING (ML)")

    desc_col = next((c for c in df.columns if "description" in c.lower()), None)
    if desc_col is None:
        print("  WARNING: No description column — skipping clustering")
        (REPORTS_DIR / "clustering_metrics.json").write_text(json.dumps({"available": False}, indent=2))
        return {"available": False}

    texts = df[desc_col].fillna("").astype(str).tolist()
    tfidf = TfidfVectorizer(max_features=1000, ngram_range=(1, 2), stop_words="english", min_df=2)
    X = tfidf.fit_transform(texts)
    X_norm = normalize(X)
    feature_names = np.array(tfidf.get_feature_names_out())

    # ---- Elbow method (k=3..12) -------------------------------------------
    inertias, silhouettes = [], []
    k_range = range(3, 13)
    for k in k_range:
        km = KMeans(n_clusters=k, random_state=SEED, n_init=10)
        labels = km.fit_predict(X_norm)
        inertias.append(float(km.inertia_))
        if len(set(labels)) > 1:
            silhouettes.append(float(silhouette_score(X_norm, labels, sample_size=min(2000, X.shape[0]), random_state=SEED)))
        else:
            silhouettes.append(-1.0)

    best_k_idx = int(np.argmax(silhouettes))
    best_k = list(k_range)[best_k_idx]
    print(f"  Elbow method → best k = {best_k} (silhouette = {silhouettes[best_k_idx]:.4f})")

    # ---- Final KMeans k=8 (as requested) -----------------------------------
    km8 = KMeans(n_clusters=8, random_state=SEED, n_init=10)
    labels_km8 = km8.fit_predict(X_norm)
    sil_km8 = float(silhouette_score(X_norm, labels_km8, sample_size=min(2000, X.shape[0]), random_state=SEED)) \
              if len(set(labels_km8)) > 1 else -1.0

    # Cluster labels (top 3 TF-IDF terms per cluster)
    cluster_labels: Dict[int, List[str]] = {}
    for cl in range(8):
        center = km8.cluster_centers_[cl]
        top3_idx = center.argsort()[::-1][:3]
        cluster_labels[cl] = feature_names[top3_idx].tolist()

    # Save KMeans model
    km_path = MODELS_DIR / "kmeans_model.pkl"
    with open(km_path, "wb") as fh:
        pickle.dump(km8, fh)
    print(f"  Saved KMeans model → {km_path}")

    # ---- DBSCAN -----------------------------------------------------------
    dbscan = DBSCAN(eps=0.5, min_samples=5, metric="euclidean", n_jobs=-1)
    labels_db = dbscan.fit_predict(X_norm.toarray())
    n_db_clusters = len(set(labels_db)) - (1 if -1 in labels_db else 0)
    n_noise = int((labels_db == -1).sum())
    sil_db = float(silhouette_score(X_norm, labels_db, sample_size=min(2000, X.shape[0]), random_state=SEED)) \
             if len(set(labels_db) - {-1}) > 1 else -1.0
    print(f"  DBSCAN → {n_db_clusters} clusters, {n_noise} noise points, silhouette={sil_db:.4f}")

    # ---- Save cluster assignments ------------------------------------------
    clusters_df = df[["job_id"]].copy() if "job_id" in df.columns else pd.DataFrame({"job_id": range(len(df))})
    clusters_df["cluster_kmeans8"] = labels_km8
    clusters_df["cluster_dbscan"] = labels_db
    clusters_path = PROCESSED_DIR / "job_clusters.parquet"
    clusters_df.to_parquet(clusters_path, index=False)
    print(f"  Saved → {clusters_path}")

    # ---- Save metrics -------------------------------------------------------
    clustering_metrics = {
        "generated_at": datetime.utcnow().isoformat(),
        "elbow_analysis": {
            "k_range": list(k_range),
            "inertias": inertias,
            "silhouettes": silhouettes,
            "best_k_by_silhouette": int(best_k),
            "best_silhouette": silhouettes[best_k_idx],
        },
        "kmeans8": {
            "n_clusters": 8,
            "silhouette_score": sil_km8,
            "cluster_labels": {str(k): v for k, v in cluster_labels.items()},
            "cluster_sizes": {str(int(k)): int(v) for k, v in zip(*np.unique(labels_km8, return_counts=True))},
        },
        "dbscan": {
            "n_clusters": n_db_clusters,
            "n_noise_points": n_noise,
            "silhouette_score": sil_db,
        },
    }
    cm_path = REPORTS_DIR / "clustering_metrics.json"
    with open(cm_path, "w") as fh:
        json.dump(clustering_metrics, fh, indent=2)
    print(f"  Saved → {cm_path}")

    return clustering_metrics


# ===========================================================================
# STAGE 6 — Monthly Demand Aggregation
# ===========================================================================

def stage6_monthly_demand(job_skills_flat: pd.DataFrame) -> pd.DataFrame:
    _banner("STAGE 6 – MONTHLY DEMAND AGGREGATION")

    if job_skills_flat.empty or "posted_date" not in job_skills_flat.columns:
        print("  WARNING: job_skills_flat is empty or has no posted_date — empty demand df")
        empty = pd.DataFrame(columns=["skill", "month", "job_count", "total_jobs", "demand_share"])
        empty.to_parquet(PROCESSED_DIR / "skill_demand_monthly.parquet", index=False)
        return empty

    jsf = job_skills_flat.copy()
    jsf["posted_date"] = pd.to_datetime(jsf["posted_date"], errors="coerce")
    jsf = jsf.dropna(subset=["posted_date"])
    jsf["month"] = jsf["posted_date"].dt.to_period("M").astype(str)

    # Total distinct jobs per month
    total_per_month = (
        jsf.groupby("month")["job_id"].nunique().rename("total_jobs")
    )

    # Jobs per skill per month
    skill_month = (
        jsf.groupby(["skill", "month"])["job_id"]
        .nunique()
        .reset_index()
        .rename(columns={"job_id": "job_count"})
    )

    skill_month = skill_month.join(total_per_month, on="month")
    skill_month["demand_share"] = skill_month["job_count"] / skill_month["total_jobs"].clip(lower=1)

    # Keep skills with >= 5 observations
    obs_count = skill_month.groupby("skill").size()
    valid_skills = obs_count[obs_count >= 5].index
    skill_month = skill_month[skill_month["skill"].isin(valid_skills)]

    print(f"  Monthly demand rows : {len(skill_month):,}")
    print(f"  Valid skills (≥5 obs): {len(valid_skills):,}")
    print(f"  Month range          : {skill_month['month'].min()} → {skill_month['month'].max()}")

    out_path = PROCESSED_DIR / "skill_demand_monthly.parquet"
    skill_month.to_parquet(out_path, index=False)
    print(f"  Saved → {out_path}")

    return skill_month


# ===========================================================================
# STAGE 7 — Time-Series Forecasting
# ===========================================================================

def _naive_forecast(train: np.ndarray, h: int) -> np.ndarray:
    """Seasonal naive (last value repeated)."""
    return np.full(h, train[-1])


def _linear_forecast(train: np.ndarray, h: int) -> np.ndarray:
    """Linear OLS trend forecast."""
    t = np.arange(len(train))
    slope, intercept, *_ = stats.linregress(t, train)
    future_t = np.arange(len(train), len(train) + h)
    return slope * future_t + intercept


def _hw_forecast(train: np.ndarray, h: int) -> Tuple[np.ndarray, Optional[Any]]:
    """Holt-Winters ExponentialSmoothing forecast."""
    try:
        model = ExponentialSmoothing(
            train, trend="add", seasonal=None, initialization_method="estimated"
        )
        fit = model.fit(optimized=True, disp=False)
        return fit.forecast(h), fit
    except Exception:
        return _linear_forecast(train, h), None


def _mae(actual: np.ndarray, pred: np.ndarray) -> float:
    return float(np.mean(np.abs(actual - pred)))


def _rmse(actual: np.ndarray, pred: np.ndarray) -> float:
    return float(np.sqrt(np.mean((actual - pred) ** 2)))


def _mase(actual: np.ndarray, pred: np.ndarray, train: np.ndarray) -> float:
    """Mean Absolute Scaled Error."""
    naive_errors = np.abs(np.diff(train))
    denom = np.mean(naive_errors) if len(naive_errors) > 0 and np.mean(naive_errors) > 0 else 1.0
    return float(np.mean(np.abs(actual - pred)) / denom)


def stage7_forecasting(skill_demand: pd.DataFrame) -> pd.DataFrame:
    _banner("STAGE 7 – TIME-SERIES FORECASTING")

    if skill_demand.empty:
        print("  WARNING: Empty demand df — skipping forecasting")
        empty = pd.DataFrame()
        empty.to_parquet(PROCESSED_DIR / "skill_forecasts.parquet", index=False)
        (REPORTS_DIR / "forecast_evaluation.json").write_text(json.dumps({"available": False}, indent=2))
        return empty

    H = 6  # forecast horizon
    forecast_rows: List[Dict] = []
    per_skill_metrics: Dict[str, Any] = {}

    skills = skill_demand["skill"].unique()
    print(f"  Forecasting for {len(skills)} skills …")

    for sk in skills:
        series = (
            skill_demand[skill_demand["skill"] == sk]
            .sort_values("month")
            .set_index("month")["demand_share"]
        )
        if len(series) < 6:
            continue

        vals = series.values.astype(float)
        split = int(len(vals) * 0.8)
        train, test = vals[:split], vals[split:]
        if len(test) == 0:
            continue

        # --- Naive ---
        naive_pred = _naive_forecast(train, len(test))
        naive_mae = _mae(test, naive_pred)
        naive_rmse = _rmse(test, naive_pred)

        # --- Linear ---
        lin_pred = _linear_forecast(train, len(test))
        lin_mae = _mae(test, lin_pred)
        lin_rmse = _rmse(test, lin_pred)
        lin_mase = _mase(test, lin_pred, train)

        # --- Holt-Winters ---
        hw_pred_arr, _hw_fit = _hw_forecast(train, len(test))
        hw_mae = _mae(test, hw_pred_arr)
        hw_rmse = _rmse(test, hw_pred_arr)
        hw_mase = _mase(test, hw_pred_arr, train)

        # Select best model
        candidates = {
            "naive": (naive_mae, naive_rmse, _mase(test, naive_pred, train)),
            "linear_ols": (lin_mae, lin_rmse, lin_mase),
            "holt_winters": (hw_mae, hw_rmse, hw_mase),
        }
        best_model = min(candidates, key=lambda m: candidates[m][0])
        best_mae, best_rmse, best_mase = candidates[best_model]

        per_skill_metrics[sk] = {
            "best_model": best_model,
            "mae": round(best_mae, 6),
            "rmse": round(best_rmse, 6),
            "mase": round(best_mase, 6),
            "naive_mae": round(naive_mae, 6),
            "linear_mae": round(lin_mae, 6),
            "hw_mae": round(hw_mae, 6),
            "n_train": int(split),
            "n_test": int(len(test)),
        }

        # Retrain on full series & forecast H steps ahead
        if best_model == "holt_winters":
            fc_vals, hw_full = _hw_forecast(vals, H)
        elif best_model == "linear_ols":
            fc_vals = _linear_forecast(vals, H)
        else:
            fc_vals = _naive_forecast(vals, H)

        # 95% prediction interval (± 1.96 * residual std)
        if best_model == "linear_ols":
            # Compute in-sample fitted values on the full series
            fitted_vals = _linear_forecast(vals, 0) if len(vals) == 0 else (
                np.polyval(np.polyfit(np.arange(len(vals)), vals, 1), np.arange(len(vals)))
            )
            resid_std = float(np.std(vals - fitted_vals) + 1e-9)
        else:
            resid_std = float(np.std(np.diff(vals)) + 1e-9)
        z95 = 1.96

        # Generate future month labels
        last_month = series.index[-1]
        try:
            last_dt = pd.Period(last_month, freq="M")
            future_months = [(last_dt + i + 1).strftime("%Y-%m") for i in range(H)]
        except Exception:
            future_months = [f"future_{i+1}" for i in range(H)]

        for i, (fm, fv) in enumerate(zip(future_months, fc_vals)):
            ci = z95 * resid_std * math.sqrt(i + 1)
            forecast_rows.append({
                "skill": sk,
                "forecast_month": fm,
                "forecast_value": float(fv),
                "lower_95": float(fv - ci),
                "upper_95": float(fv + ci),
                "best_model": best_model,
                "train_mae": round(best_mae, 6),
                "train_rmse": round(best_rmse, 6),
                "train_mase": round(best_mase, 6),
            })

    forecast_df = pd.DataFrame(forecast_rows)
    out_path = PROCESSED_DIR / "skill_forecasts.parquet"
    forecast_df.to_parquet(out_path, index=False)
    print(f"  Forecast rows       : {len(forecast_df):,}")
    print(f"  Skills forecasted   : {forecast_df['skill'].nunique() if not forecast_df.empty else 0}")

    # Aggregate evaluation metrics
    if per_skill_metrics:
        all_mae = [v["mae"] for v in per_skill_metrics.values()]
        all_rmse = [v["rmse"] for v in per_skill_metrics.values()]
        agg = {
            "aggregate_mae": round(float(np.mean(all_mae)), 6),
            "aggregate_rmse": round(float(np.mean(all_rmse)), 6),
            "n_skills_forecasted": len(per_skill_metrics),
        }
    else:
        agg = {"aggregate_mae": None, "aggregate_rmse": None, "n_skills_forecasted": 0}

    eval_report = {
        "generated_at": datetime.utcnow().isoformat(),
        "per_skill_metrics": per_skill_metrics,
        "aggregate": agg,
    }
    eval_path = REPORTS_DIR / "forecast_evaluation.json"
    with open(eval_path, "w") as fh:
        json.dump(eval_report, fh, indent=2)
    print(f"  Saved eval          → {eval_path}")
    print(f"  Saved → {out_path}")

    return forecast_df


# ===========================================================================
# STAGE 8 — Graph Analytics
# ===========================================================================

def stage8_graph(job_skills_flat: pd.DataFrame) -> Dict[str, Any]:
    _banner("STAGE 8 – GRAPH ANALYTICS")

    if job_skills_flat.empty:
        print("  WARNING: job_skills_flat is empty — skipping graph")
        empty_metrics = {"available": False}
        (PROCESSED_DIR / "skill_graph_metrics.json").write_text(json.dumps(empty_metrics, indent=2))
        (PROCESSED_DIR / "skill_cooccurrence_edges.csv").write_text("source,target,weight\n")
        return empty_metrics

    # ---- Build co-occurrence edges -----------------------------------------
    min_cooc = 3
    edge_counts: Counter = Counter()

    for _, grp in job_skills_flat.groupby("job_id")["skill"]:
        skills_in_job = list(set(grp))
        for i in range(len(skills_in_job)):
            for j in range(i + 1, len(skills_in_job)):
                a, b = sorted([skills_in_job[i], skills_in_job[j]])
                edge_counts[(a, b)] += 1

    G = nx.Graph()
    for (a, b), w in edge_counts.items():
        if w >= min_cooc:
            G.add_edge(a, b, weight=w)

    print(f"  Graph: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges (min_cooc={min_cooc})")

    if G.number_of_nodes() == 0:
        metrics = {"available": False, "reason": "No edges above min_cooccurrence"}
        (PROCESSED_DIR / "skill_graph_metrics.json").write_text(json.dumps(metrics, indent=2))
        (PROCESSED_DIR / "skill_cooccurrence_edges.csv").write_text("source,target,weight\n")
        return metrics

    # ---- Centrality measures -----------------------------------------------
    deg_cent = nx.degree_centrality(G)
    page_rank = nx.pagerank(G, alpha=0.85, max_iter=200, weight="weight")

    # Betweenness is expensive on large graphs — sample if needed
    if G.number_of_nodes() > 500:
        print(f"  Large graph ({G.number_of_nodes()} nodes) — sampling betweenness with k=200")
        bet_cent = nx.betweenness_centrality(G, k=200, seed=SEED, weight="weight")
    else:
        bet_cent = nx.betweenness_centrality(G, weight="weight")

    # ---- Communities -------------------------------------------------------
    try:
        communities = list(greedy_modularity_communities(G, weight="weight"))
        community_map = {}
        for ci, comm in enumerate(communities):
            for node in comm:
                community_map[node] = ci
        n_communities = len(communities)
    except Exception as e:
        print(f"  Community detection failed: {e}")
        community_map = {}
        n_communities = 0

    # ---- Top 20 by betweenness ---------------------------------------------
    top20_bet = sorted(bet_cent.items(), key=lambda x: -x[1])[:20]

    # ---- Build metrics dict ------------------------------------------------
    graph_metrics = {
        "generated_at": datetime.utcnow().isoformat(),
        "n_nodes": G.number_of_nodes(),
        "n_edges": G.number_of_edges(),
        "n_communities": n_communities,
        "top20_by_betweenness": [
            {
                "skill": sk, "betweenness": round(b, 6),
                "degree_centrality": round(deg_cent.get(sk, 0), 6),
                "pagerank": round(page_rank.get(sk, 0), 6),
                "community": community_map.get(sk, -1),
            }
            for sk, b in top20_bet
        ],
        "community_assignments": community_map,
        "edge_list_sample": [
            {"source": u, "target": v, "weight": int(d["weight"])}
            for u, v, d in list(G.edges(data=True))[:100]
        ],
    }

    gm_path = PROCESSED_DIR / "skill_graph_metrics.json"
    with open(gm_path, "w") as fh:
        json.dump(graph_metrics, fh, indent=2)
    print(f"  Saved graph metrics → {gm_path}")

    # ---- Edge list CSV -----------------------------------------------------
    edge_rows = [
        {"source": u, "target": v, "weight": int(d["weight"])}
        for u, v, d in G.edges(data=True)
    ]
    edge_df = pd.DataFrame(edge_rows)
    edge_path = PROCESSED_DIR / "skill_cooccurrence_edges.csv"
    edge_df.to_csv(edge_path, index=False)
    print(f"  Saved edge list     → {edge_path} ({len(edge_df):,} edges)")

    return graph_metrics


# ===========================================================================
# STAGE 9 — Recommendation Baseline (PMI)
# ===========================================================================

def stage9_recommendation(job_skills_flat: pd.DataFrame) -> Dict[str, Any]:
    _banner("STAGE 9 – RECOMMENDATION BASELINE (PMI)")

    if job_skills_flat.empty:
        print("  WARNING: job_skills_flat is empty — skipping PMI")
        (MODELS_DIR / "skill_pmi_matrix.pkl").write_bytes(pickle.dumps({}))
        (PROCESSED_DIR / "skill_importance_by_role.json").write_text(json.dumps({}))
        return {}

    # ---- Skill co-occurrence matrix ----------------------------------------
    unique_skills = sorted(job_skills_flat["skill"].unique())
    skill_index = {sk: i for i, sk in enumerate(unique_skills)}
    n = len(unique_skills)

    # Count: jobs per skill, jobs per skill-pair, total jobs
    jobs_by_skill: Counter = Counter()
    pairs_count: Counter = Counter()
    total_jobs = int(job_skills_flat["job_id"].nunique())

    for _, grp in job_skills_flat.groupby("job_id")["skill"]:
        skills_in_job = list(set(grp))
        for sk in skills_in_job:
            jobs_by_skill[sk] += 1
        for i in range(len(skills_in_job)):
            for j in range(i + 1, len(skills_in_job)):
                a, b = tuple(sorted([skills_in_job[i], skills_in_job[j]]))
                pairs_count[(a, b)] += 1

    # ---- Compute PMI -------------------------------------------------------
    # PMI(a, b) = log[ P(a,b) / (P(a) * P(b)) ]
    pmi_dict: Dict[str, Dict[str, float]] = defaultdict(dict)
    for (a, b), co in pairs_count.items():
        p_ab = co / total_jobs
        p_a = jobs_by_skill[a] / total_jobs
        p_b = jobs_by_skill[b] / total_jobs
        if p_a > 0 and p_b > 0 and p_ab > 0:
            pmi_val = float(np.log(p_ab / (p_a * p_b)))
            pmi_dict[a][b] = pmi_val
            pmi_dict[b][a] = pmi_val

    # Save PMI matrix
    pmi_path = MODELS_DIR / "skill_pmi_matrix.pkl"
    with open(pmi_path, "wb") as fh:
        pickle.dump(dict(pmi_dict), fh)
    print(f"  Saved PMI matrix    → {pmi_path}")

    # ---- Skill importance by role ------------------------------------------
    skill_importance: Dict[str, List[Dict]] = {}
    if "role" in job_skills_flat.columns:
        top_roles = job_skills_flat["role"].value_counts().head(20).index.tolist()
        for role in top_roles:
            role_skills = job_skills_flat[job_skills_flat["role"] == role]["skill"]
            if role_skills.empty:
                continue
            skill_counts = Counter(role_skills)
            # Score = freq + sum of PMI with other skills in role
            scored = []
            for sk, freq in skill_counts.items():
                pmi_scores = pmi_dict.get(sk, {})
                role_skill_set = set(skill_counts.keys())
                pmi_sum = sum(pmi_scores.get(other, 0) for other in role_skill_set if other != sk)
                score = freq + pmi_sum
                scored.append({"skill": sk, "frequency": int(freq), "pmi_score": round(pmi_sum, 4), "composite_score": round(score, 4)})
            scored.sort(key=lambda x: -x["composite_score"])
            skill_importance[role] = scored[:20]

    si_path = PROCESSED_DIR / "skill_importance_by_role.json"
    with open(si_path, "w") as fh:
        json.dump(skill_importance, fh, indent=2)
    print(f"  Saved skill importance → {si_path}")

    return skill_importance


# ===========================================================================
# STAGE 10 — Database Population
# ===========================================================================

def stage10_database(
    df: pd.DataFrame,
    job_skills_flat: pd.DataFrame,
    skill_demand: pd.DataFrame,
    forecast_df: pd.DataFrame,
    nlp_metrics: Dict,
    clustering_metrics: Dict,
    forecast_eval: Dict,
):
    _banner("STAGE 10 – DATABASE POPULATION")

    # Use the app's configured engine (SQLite at data/skillgraph.db)
    db_engine = _app_engine
    SessionLocal = sessionmaker(bind=db_engine)

    # ---- Drop & recreate tables (clean slate) ------------------------------
    print("  Dropping and recreating all tables …")
    Base.metadata.drop_all(bind=db_engine)
    init_db()

    db = SessionLocal()
    pipeline_start = datetime.utcnow()

    counters: Dict[str, int] = {}

    try:
        # ------------------------------------------------------------------ #
        # 10.1 Insert Job Postings                                             #
        # ------------------------------------------------------------------ #
        print("  Inserting job_postings …")
        # Determine column mappings
        title_col = next((c for c in df.columns if c == "title"), None) or \
                    next((c for c in df.columns if "title" in c.lower()), None)
        company_col = next((c for c in df.columns if c == "company"), None) or \
                      next((c for c in df.columns if "company" in c.lower()), None)
        loc_col = next((c for c in df.columns if c == "location"), None) or \
                  next((c for c in df.columns if "location" in c.lower()), None)
        desc_col = next((c for c in df.columns if "description" in c.lower()), None)
        emp_col = next((c for c in df.columns if "employment_type" in c.lower()), None)
        ind_col = next((c for c in df.columns if c == "industry"), None)
        date_col = "posted_date" if "posted_date" in df.columns else None
        sal_min_col = "salary_min_lpa" if "salary_min_lpa" in df.columns else None
        sal_max_col = "salary_max_lpa" if "salary_max_lpa" in df.columns else None
        ext_id_col = "job_id" if "job_id" in df.columns else None

        job_postings_map: Dict[Any, int] = {}   # external_id -> db id
        BATCH = 500
        batch_records = []

        for _, row in df.iterrows():
            ext_id = str(row[ext_id_col]) if ext_id_col and pd.notna(row.get(ext_id_col)) else None
            posted = None
            if date_col and pd.notna(row.get(date_col)):
                try:
                    posted = pd.to_datetime(row[date_col]).to_pydatetime()
                except Exception:
                    posted = None

            sal_min = (_safe_float(row[sal_min_col]) * 100_000
                       if sal_min_col and pd.notna(row.get(sal_min_col)) else None)
            sal_max = (_safe_float(row[sal_max_col]) * 100_000
                       if sal_max_col and pd.notna(row.get(sal_max_col)) else None)

            jp = JobPosting(
                external_id=ext_id,
                title=str(row[title_col]) if title_col and pd.notna(row.get(title_col)) else "Unknown",
                company=str(row[company_col]) if company_col and pd.notna(row.get(company_col)) else None,
                location=str(row[loc_col]) if loc_col and pd.notna(row.get(loc_col)) else None,
                description=str(row[desc_col])[:2000] if desc_col and pd.notna(row.get(desc_col)) else None,
                employment_type=str(row[emp_col]) if emp_col and pd.notna(row.get(emp_col)) else None,
                salary_min=sal_min,
                salary_max=sal_max,
                salary_currency="INR",
                industry=str(row[ind_col]) if ind_col and pd.notna(row.get(ind_col)) else None,
                posted_date=posted,
            )
            batch_records.append((ext_id, jp))
            if len(batch_records) >= BATCH:
                for eid, rec in batch_records:
                    db.add(rec)
                db.flush()
                for eid, rec in batch_records:
                    if eid and rec.id:
                        job_postings_map[eid] = rec.id
                batch_records = []

        # Remaining batch
        for eid, rec in batch_records:
            db.add(rec)
        db.flush()
        for eid, rec in batch_records:
            if eid and rec.id:
                job_postings_map[eid] = rec.id

        db.commit()
        counters["job_postings"] = int(db.query(JobPosting).count())
        print(f"    job_postings inserted: {counters['job_postings']:,}")

        # ------------------------------------------------------------------ #
        # 10.2 Insert Skills                                                   #
        # ------------------------------------------------------------------ #
        print("  Inserting skills …")
        all_skill_names = sorted(job_skills_flat["skill"].unique()) if not job_skills_flat.empty else []
        skill_map: Dict[str, int] = {}   # canonical_name -> db id

        for sk_name in all_skill_names:
            existing = db.query(Skill).filter(Skill.canonical_name == sk_name).first()
            if existing:
                skill_map[sk_name] = existing.id
            else:
                sk = Skill(
                    canonical_name=sk_name,
                    taxonomy_source="india_pipeline",
                    category="Technical",
                )
                db.add(sk)
                db.flush()
                skill_map[sk_name] = sk.id

        db.commit()
        counters["skills"] = int(db.query(Skill).count())
        print(f"    skills inserted: {counters['skills']:,}")

        # ------------------------------------------------------------------ #
        # 10.3 Insert Job Skills                                               #
        # ------------------------------------------------------------------ #
        print("  Inserting job_skills …")
        seen_job_skills: set = set()
        js_batch = []
        JSBATCH = 1000

        for _, row in job_skills_flat.iterrows():
            ext_id = str(row["job_id"])
            jp_id = job_postings_map.get(ext_id)
            sk_id = skill_map.get(row["skill"])
            if jp_id is None or sk_id is None:
                continue
            key = (jp_id, sk_id)
            if key in seen_job_skills:
                continue
            seen_job_skills.add(key)
            js_batch.append(JobSkill(
                job_id=jp_id,
                skill_id=sk_id,
                confidence=1.0,
                extraction_method="skills_required_column",
            ))
            if len(js_batch) >= JSBATCH:
                db.bulk_save_objects(js_batch)
                db.flush()
                js_batch = []

        if js_batch:
            db.bulk_save_objects(js_batch)
        db.commit()
        counters["job_skills"] = int(db.query(JobSkill).count())
        print(f"    job_skills inserted: {counters['job_skills']:,}")

        # ------------------------------------------------------------------ #
        # 10.4 Insert Skill Demand Observations                                #
        # ------------------------------------------------------------------ #
        print("  Inserting skill_demand_observations …")
        obs_batch = []
        OBS_BATCH = 1000

        if not skill_demand.empty:
            for _, row in skill_demand.iterrows():
                sk_id = skill_map.get(row["skill"])
                if sk_id is None:
                    continue
                try:
                    period_dt = datetime.strptime(str(row["month"]), "%Y-%m")
                except Exception:
                    continue
                obs_batch.append(SkillDemandObservation(
                    skill_id=sk_id,
                    period_start=period_dt,
                    period_end=period_dt + timedelta(days=30),
                    posting_count=int(row["job_count"]),
                    total_postings=int(row["total_jobs"]),
                    demand_share=float(row["demand_share"]),
                ))
                if len(obs_batch) >= OBS_BATCH:
                    db.bulk_save_objects(obs_batch)
                    db.flush()
                    obs_batch = []

        if obs_batch:
            db.bulk_save_objects(obs_batch)
        db.commit()
        counters["skill_demand_observations"] = int(db.query(SkillDemandObservation).count())
        print(f"    skill_demand_observations: {counters['skill_demand_observations']:,}")

        # ------------------------------------------------------------------ #
        # 10.5 Insert Forecast Runs & Results                                  #
        # ------------------------------------------------------------------ #
        print("  Inserting forecast_runs and forecast_results …")
        fr_count = 0
        fres_count = 0

        if not forecast_df.empty:
            for sk_name, grp in forecast_df.groupby("skill"):
                sk_id = skill_map.get(sk_name)
                if sk_id is None:
                    continue
                first_row = grp.iloc[0]
                fr = ForecastRun(
                    skill_id=sk_id,
                    model_name=str(first_row.get("best_model", "unknown")),
                    mae=float(first_row.get("train_mae", 0.0)) if pd.notna(first_row.get("train_mae")) else None,
                    rmse=float(first_row.get("train_rmse", 0.0)) if pd.notna(first_row.get("train_rmse")) else None,
                    mase=float(first_row.get("train_mase", 0.0)) if pd.notna(first_row.get("train_mase")) else None,
                    selected=True,
                )
                db.add(fr)
                db.flush()
                fr_count += 1

                for _, frow in grp.iterrows():
                    try:
                        period_dt = datetime.strptime(str(frow["forecast_month"]), "%Y-%m")
                    except Exception:
                        continue
                    res = ForecastResult(
                        forecast_run_id=fr.id,
                        period_start=period_dt,
                        forecasted_value=float(frow["forecast_value"]),
                        lower_bound=float(frow["lower_95"]) if pd.notna(frow.get("lower_95")) else None,
                        upper_bound=float(frow["upper_95"]) if pd.notna(frow.get("upper_95")) else None,
                    )
                    db.add(res)
                    fres_count += 1

        db.commit()
        counters["forecast_runs"] = fr_count
        counters["forecast_results"] = fres_count
        print(f"    forecast_runs:    {fr_count}")
        print(f"    forecast_results: {fres_count}")

        # ------------------------------------------------------------------ #
        # 10.6 ModelEvaluationRun records (real metrics)                       #
        # ------------------------------------------------------------------ #
        print("  Inserting model_evaluation_runs …")

        # NLP extraction metrics (Stage 4)
        if nlp_metrics.get("tfidf_available"):
            comp = nlp_metrics.get("comparison_vs_skills_required", {})
            db.add(ModelEvaluationRun(
                model_type="nlp_extraction",
                model_name="TF-IDF + Regex Skill Extractor",
                dataset_version="india_jobs_2023_2024",
                metrics_json=json.dumps({
                    "precision": comp.get("precision"),
                    "recall": comp.get("recall"),
                    "f1": comp.get("f1"),
                    "vocabulary_size": nlp_metrics.get("vocabulary_size"),
                }),
            ))

        # Clustering metrics (Stage 5)
        if clustering_metrics.get("kmeans8"):
            db.add(ModelEvaluationRun(
                model_type="clustering",
                model_name="KMeans k=8",
                dataset_version="india_jobs_2023_2024",
                metrics_json=json.dumps({
                    "silhouette_score": clustering_metrics["kmeans8"].get("silhouette_score"),
                    "best_k_by_elbow": clustering_metrics.get("elbow_analysis", {}).get("best_k_by_silhouette"),
                }),
            ))
            if clustering_metrics.get("dbscan"):
                db.add(ModelEvaluationRun(
                    model_type="clustering",
                    model_name="DBSCAN",
                    dataset_version="india_jobs_2023_2024",
                    metrics_json=json.dumps({
                        "n_clusters": clustering_metrics["dbscan"].get("n_clusters"),
                        "n_noise": clustering_metrics["dbscan"].get("n_noise_points"),
                        "silhouette_score": clustering_metrics["dbscan"].get("silhouette_score"),
                    }),
                ))

        # Forecasting metrics (Stage 7)
        agg = forecast_eval.get("aggregate", {})
        if agg.get("aggregate_mae") is not None:
            db.add(ModelEvaluationRun(
                model_type="forecasting",
                model_name="Best-of-3 (Naive / LinearOLS / HoltWinters)",
                dataset_version="india_jobs_2023_2024",
                metrics_json=json.dumps({
                    "aggregate_mae": agg["aggregate_mae"],
                    "aggregate_rmse": agg["aggregate_rmse"],
                    "n_skills_forecasted": agg["n_skills_forecasted"],
                }),
            ))

        db.commit()
        counters["model_evaluation_runs"] = int(db.query(ModelEvaluationRun).count())
        print(f"    model_evaluation_runs: {counters['model_evaluation_runs']}")

        # ------------------------------------------------------------------ #
        # 10.7 PipelineRun records                                             #
        # ------------------------------------------------------------------ #
        print("  Inserting pipeline_runs …")
        stage_counts = [
            ("data_loading",    counters.get("job_postings", 0),    counters.get("job_postings", 0)),
            ("eda",             counters.get("job_postings", 0),    counters.get("job_postings", 0)),
            ("preprocessing",   counters.get("job_postings", 0),    counters.get("job_skills", 0)),
            ("nlp_extraction",  counters.get("job_postings", 0),    nlp_metrics.get("vocabulary_size", 0)),
            ("clustering",      counters.get("job_postings", 0),    8),
            ("monthly_demand",  counters.get("skill_demand_observations", 0), counters.get("skill_demand_observations", 0)),
            ("forecasting",     counters.get("forecast_runs", 0),   counters.get("forecast_results", 0)),
            ("graph_analytics", counters.get("skills", 0),          counters.get("skills", 0)),
            ("recommendation",  counters.get("skills", 0),          counters.get("skills", 0)),
            ("database_load",   counters.get("job_postings", 0),    counters.get("job_skills", 0)),
        ]
        for stage_name, rec_in, rec_out in stage_counts:
            db.add(PipelineRun(
                stage=stage_name,
                status="completed",
                started_at=pipeline_start,
                completed_at=datetime.utcnow(),
                records_processed=int(rec_in),
                records_output=int(rec_out),
            ))
        db.commit()
        counters["pipeline_runs"] = int(db.query(PipelineRun).count())
        print(f"    pipeline_runs: {counters['pipeline_runs']}")

    except Exception as exc:
        db.rollback()
        print(f"  ERROR in Stage 10: {exc}")
        raise
    finally:
        db.close()

    return counters


# ===========================================================================
# STAGE 11 — Final Report
# ===========================================================================

def stage11_final_report(
    df: pd.DataFrame,
    job_skills_flat: pd.DataFrame,
    skill_demand: pd.DataFrame,
    forecast_df: pd.DataFrame,
    clustering_metrics: Dict,
    nlp_metrics: Dict,
    forecast_eval: Dict,
    db_counters: Dict,
):
    _banner("STAGE 11 – FINAL REPORT")

    # Data quality score
    dq_path = REPORTS_DIR / "data_quality_report.json"
    dq_score = "N/A"
    if dq_path.exists():
        with open(dq_path) as fh:
            dq_data = json.load(fh)
        dq_score = dq_data.get("validation", {}).get("data_quality_score", "N/A")

    # Records per stage
    stage_summary = [
        ("Raw records loaded",          len(df)),
        ("Cleaned records",             len(df)),
        ("Skill-job flat rows",         len(job_skills_flat)),
        ("Monthly demand observations", len(skill_demand)),
        ("Forecast rows",               len(forecast_df)),
        ("DB: job_postings",            db_counters.get("job_postings", 0)),
        ("DB: skills",                  db_counters.get("skills", 0)),
        ("DB: job_skills",              db_counters.get("job_skills", 0)),
        ("DB: demand_observations",     db_counters.get("skill_demand_observations", 0)),
        ("DB: forecast_runs",           db_counters.get("forecast_runs", 0)),
        ("DB: forecast_results",        db_counters.get("forecast_results", 0)),
    ]

    print(f"\n  {'Stage':<40} {'Records':>10}")
    print(f"  {'-'*40} {'-'*10}")
    for label, count in stage_summary:
        print(f"  {label:<40} {count:>10,}")

    # Model performance
    print(f"\n  Model Performance Metrics:")
    if nlp_metrics.get("tfidf_available"):
        c = nlp_metrics.get("comparison_vs_skills_required", {})
        print(f"    NLP Extraction  — Precision={c.get('precision', 'N/A')}, Recall={c.get('recall', 'N/A')}, F1={c.get('f1', 'N/A')}")
    km8 = clustering_metrics.get("kmeans8", {})
    if km8:
        print(f"    KMeans k=8     — Silhouette={km8.get('silhouette_score', 'N/A'):.4f}")
    agg = forecast_eval.get("aggregate", {})
    if agg.get("aggregate_mae") is not None:
        print(f"    Forecasting    — Agg MAE={agg['aggregate_mae']:.6f}, Agg RMSE={agg['aggregate_rmse']:.6f}")

    # Top 10 skills by demand
    print(f"\n  Top 10 Skills by Total Demand:")
    if not job_skills_flat.empty:
        top10 = job_skills_flat["skill"].value_counts().head(10)
        for i, (sk, cnt) in enumerate(top10.items(), 1):
            print(f"    {i:2}. {sk:<35} {cnt:>6,} postings")

    # Top 5 growing skills (highest mean forecast value growth)
    print(f"\n  Top 5 Growing Skills (Forecast):")
    if not forecast_df.empty:
        growth = (
            forecast_df.groupby("skill")["forecast_value"].mean()
            .sort_values(ascending=False)
            .head(5)
        )
        for i, (sk, val) in enumerate(growth.items(), 1):
            print(f"    {i}. {sk:<35} forecast_mean={val:.6f}")

    print(f"\n  Data Quality Score: {dq_score}/100")
    print(f"\n  Pipeline completed at {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC")
    print(f"\n  Artifacts saved to:")
    print(f"    Reports  : {REPORTS_DIR}")
    print(f"    Interim  : {INTERIM_DIR}")
    print(f"    Processed: {PROCESSED_DIR}")
    print(f"    Models   : {MODELS_DIR}")


# ===========================================================================
# Main entry-point
# ===========================================================================

def main():
    print("=" * 70)
    print("  SkillGraph AI — India Jobs End-to-End Pipeline")
    print(f"  Started: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC")
    print("=" * 70)

    # 1. Load & Validate
    df = stage1_load_validate()

    # 2. EDA
    eda_results = stage2_eda(df)

    # 3. Preprocess
    df_clean, job_skills_flat = stage3_preprocess(df)

    # 4. NLP
    nlp_metrics = stage4_nlp(df_clean, job_skills_flat)

    # 5. Clustering
    clustering_metrics = stage5_clustering(df_clean)

    # 6. Monthly demand
    skill_demand = stage6_monthly_demand(job_skills_flat)

    # 7. Forecasting
    forecast_df = stage7_forecasting(skill_demand)

    # Load forecast evaluation report (produced inside stage7)
    eval_path = REPORTS_DIR / "forecast_evaluation.json"
    forecast_eval: Dict = {}
    if eval_path.exists():
        with open(eval_path) as fh:
            forecast_eval = json.load(fh)

    # 8. Graph Analytics
    graph_metrics = stage8_graph(job_skills_flat)

    # 9. Recommendation Baseline
    rec_data = stage9_recommendation(job_skills_flat)

    # 10. Database Population
    db_counters = stage10_database(
        df_clean, job_skills_flat, skill_demand, forecast_df,
        nlp_metrics, clustering_metrics, forecast_eval,
    )

    # 11. Final Report
    stage11_final_report(
        df_clean, job_skills_flat, skill_demand, forecast_df,
        clustering_metrics, nlp_metrics, forecast_eval, db_counters,
    )


if __name__ == "__main__":
    main()
