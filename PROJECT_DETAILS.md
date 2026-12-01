# SkillGraph AI — Complete Project Documentation

> **Version:** 1.0.0 | **Platform:** Python 3.11+ · React 19 · FastAPI · SQLite  
> **Domain:** Labor Market Intelligence · Career Guidance · Data Science  
> **Focus Market:** India Tech Sector (O\*NET 31.0 + ESCO v1.1.1 + Live APIs)

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [System Architecture](#2-system-architecture)
3. [Technology Stack](#3-technology-stack)
4. [Database Design](#4-database-design)
5. [Data Sources & ETL Pipeline](#5-data-sources--etl-pipeline)
6. [Data Science Techniques](#6-data-science-techniques)
7. [NLP & Skill Extraction](#7-nlp--skill-extraction)
8. [Knowledge Graph Analytics](#8-knowledge-graph-analytics)
9. [Time-Series Forecasting](#9-time-series-forecasting)
10. [Recommendation Engine](#10-recommendation-engine)
11. [Result Verification & Model Evaluation](#11-result-verification--model-evaluation)
12. [API Design & Endpoints](#12-api-design--endpoints)
13. [Frontend Architecture](#13-frontend-architecture)
14. [India Market Intelligence](#14-india-market-intelligence)
15. [Innovative Features](#15-innovative-features)
16. [Mathematical Formulas](#16-mathematical-formulas)
17. [Deployment & Infrastructure](#17-deployment--infrastructure)
18. [Key Numbers & Statistics](#18-key-numbers--statistics)

---

## 1. Project Overview

SkillGraph AI is a **production-grade, AI-powered career intelligence and skill-gap analysis platform** designed for students and job-seekers, particularly those targeting the Indian tech market. It bridges the gap between raw labor-market data and personalized, actionable career guidance.

### Core Problem Solved

Students and early-career professionals face three interconnected challenges:
- **Information asymmetry**: Not knowing what skills employers actually demand.
- **Skill-gap blindness**: Unable to quantify the gap between current skills and target role requirements.
- **Learning prioritization**: No data-backed framework to decide what to study next.

### Six Questions the Platform Answers

| # | Question | Mechanism |
|---|---|---|
| 1 | Is my dream job in demand? | Empirical posting counts + demand status badges |
| 2 | How is demand trending? | Monthly time-series from real job postings |
| 3 | What skills do employers require? | O\*NET importance weights + extraction frequency |
| 4 | Which skills do I already have? | Profile-based weighted coverage formula |
| 5 | What should I learn first? | Multi-factor composite priority scoring |
| 6 | What other careers can my skills unlock? | Jaccard-similarity career mobility matching |

### Data Transparency Commitment

Every metric displayed in the UI is sourced from verifiable data. Where live Indian job APIs are not configured, the platform explicitly discloses this via a data coverage banner and labels survey-based estimates clearly.

---

## 2. System Architecture

```
┌────────────────────────────────────────────────────────────────────────────┐
│  FRONTEND LAYER (React 19 + TypeScript + Vite + Tailwind CSS)              │
│  Port 5173 | 28 Page Components | Axios HTTP Client | React Flow Graphs    │
└──────────────────────────────────┬─────────────────────────────────────────┘
                                   │ REST API (HTTP/JSON)
┌──────────────────────────────────▼─────────────────────────────────────────┐
│  API GATEWAY LAYER (FastAPI + Uvicorn, Port 8000)                          │
│  CORS Middleware → APIRouter (40+ endpoints) → Pydantic v2 Validation      │
└──────────────────────────────────┬─────────────────────────────────────────┘
                                   │
┌──────────────────────────────────▼─────────────────────────────────────────┐
│  SERVICE LAYER (Python Business Logic)                                     │
│  ┌──────────────────┐  ┌───────────────────┐  ┌────────────────────────┐  │
│  │  career_service  │  │intelligence_feats │  │  opportunity_service   │  │
│  │  Skill-Gap Calc  │  │  Early Warning    │  │  Job Posting Matcher   │  │
│  │  Roadmap Gen.    │  │  What-If Sim.     │  │  Match Score Engine    │  │
│  │  Career Mobility │  │  Bridge Finder    │  │                        │  │
│  └──────────────────┘  └───────────────────┘  └────────────────────────┘  │
│  ┌──────────────────┐  ┌───────────────────┐  ┌────────────────────────┐  │
│  │  resume_service  │  │india_market_svc   │  │  data_quality_service  │  │
│  │  PDF/DOCX Parser │  │  INR Salaries     │  │  Market Confidence     │  │
│  │  Zero Retention  │  │  City Mapping     │  │  Quality Report        │  │
│  └──────────────────┘  └───────────────────┘  └────────────────────────┘  │
└──────────────────────────────────┬─────────────────────────────────────────┘
                                   │
┌──────────────────────────────────▼─────────────────────────────────────────┐
│  ML / ANALYTICS MODULES                                                    │
│  ┌────────────────────┐  ┌──────────────────┐  ┌─────────────────────┐    │
│  │  NLP Module        │  │  Graph Module    │  │  Forecasting Module │    │
│  │  skill_extractor   │  │  skill_graph     │  │  forecaster         │    │
│  │  Taxonomy Matching │  │  NetworkX        │  │  Holt-Winters ETS   │    │
│  │  spaCy EntityRuler │  │  Betweenness     │  │  ARIMA / Linear     │    │
│  │  ESCO + O*NET Dict │  │  Community Det.  │  │  Naive Baseline     │    │
│  └────────────────────┘  └──────────────────┘  └─────────────────────┘    │
└──────────────────────────────────┬─────────────────────────────────────────┘
                                   │
┌──────────────────────────────────▼─────────────────────────────────────────┐
│  DATA LAYER (SQLAlchemy ORM + SQLite)                                      │
│  15 Tables: job_postings, skills, occupations, skill_relationships,        │
│  skill_demand_observations, forecast_runs, student_profiles, etc.          │
│  File: backend/data/skillgraph.db                                          │
└──────────────────────────────────┬─────────────────────────────────────────┘
                                   │
┌──────────────────────────────────▼─────────────────────────────────────────┐
│  EXTERNAL DATA SOURCES                                                     │
│  O*NET 31.0 (DoL) → 1,016 occupations, 31,821 mappings                    │
│  ESCO v1.1.1 (EU) → 13,960 skills, 126,051 relations                      │
│  LinkedIn/Kaggle Dataset → ~1,000 postings (Oct 2023–Jan 2024)             │
│  Adzuna India API (live, optional) → Real Indian job postings w/ INR      │
│  JSearch / RapidAPI (live, optional) → Google Jobs India aggregation       │
└────────────────────────────────────────────────────────────────────────────┘
```

### Request Lifecycle

```
User Input → React Component → Axios HTTP call → FastAPI Route Handler
→ Pydantic Schema Validation → Service Layer → SQLAlchemy ORM Query
→ SQLite DB → Response Object → Pydantic Serialization → JSON → UI Render
```

---

## 3. Technology Stack

### Backend

| Library | Version | Role |
|---|---|---|
| Python | 3.11+ | Runtime |
| FastAPI | ≥0.110.0 | REST API framework with OpenAPI docs |
| Uvicorn | ≥0.28.0 | ASGI server |
| SQLAlchemy | ≥2.0.28 | ORM + database migrations |
| Alembic | ≥1.13.1 | Schema migration management |
| Pydantic v2 | ≥2.6.4 | Request/response validation and serialization |
| pydantic-settings | ≥2.2.1 | `.env` configuration management |
| pandas | ≥2.2.1 | DataFrame-based data processing |
| NumPy | ≥1.26.4 | Numerical computations, regression |
| SciPy | ≥1.12.0 | Statistical utilities |
| scikit-learn | ≥1.4.1 | ML utilities and preprocessing |
| statsmodels | ≥0.14.1 | Holt-Winters Exponential Smoothing, ARIMA |
| NetworkX | ≥3.2.1 | Knowledge graph construction and analytics |
| spaCy | ≥3.7.4 | NLP pipeline + EntityRuler for skill extraction |
| matplotlib / seaborn | — | Static visualization (reports) |
| plotly | ≥5.20.0 | Interactive chart data generation |
| pypdf | ≥4.0.0 | PDF résumé text extraction |
| python-docx | ≥1.0.0 | Word document résumé parsing |
| joblib | ≥1.3.2 | Model serialization |
| httpx / aiohttp / requests | — | External API calls |
| pytest | ≥8.1.1 | Automated testing (55 tests) |

### Frontend

| Library | Version | Role |
|---|---|---|
| React | 19.x | UI component framework |
| TypeScript | ~6.0 | Type-safe JavaScript |
| Vite | 8.x | Build tool and dev server |
| Tailwind CSS | 4.x | Utility-first CSS framework |
| Recharts | 3.x | Data visualization (charts, bar, line, radial) |
| @xyflow/react (React Flow) | 12.x | Interactive skill-career knowledge graph |
| React Router DOM | 7.x | Client-side routing (28 pages) |
| Axios | 1.x | HTTP client for API calls |
| Lucide React | 1.x | Icon library |

### Infrastructure

| Component | Technology |
|---|---|
| Containerization | Docker + Docker Compose |
| Database | SQLite (default) / PostgreSQL (optional) |
| API Docs | Swagger UI (`/docs`) + ReDoc (`/redoc`) |
| Environment Config | `.env` file + Pydantic Settings |

---

## 4. Database Design

The platform uses **15 SQLAlchemy ORM tables** in SQLite (swappable to PostgreSQL via `DATABASE_URL`).

### Entity-Relationship Summary

```
DatasetSource ──< JobPosting >── JobSkill >── Skill
                                             │
Occupation >── OccupationSkill >── Skill     │
     │                                       │
     └──< StudentProfile >── StudentSkill >──┘
              │
              └──< SkillRecommendation >── Skill

Skill >── SkillRelationship (self-join, undirected)
Skill >── SkillDemandObservation
Skill >── ForecastRun >── ForecastResult
```

### Table Definitions

#### `skills` — Canonical Skill Taxonomy
```sql
id               INTEGER PRIMARY KEY
canonical_name   VARCHAR(255) UNIQUE NOT NULL  -- "Python", "Machine Learning"
esco_id          VARCHAR(255)                  -- ESCO concept URI
onet_id          VARCHAR(255)                  -- O*NET element ID
taxonomy_source  VARCHAR(100)                  -- ESCO | O*NET | common | custom
category         VARCHAR(100)                  -- Technical | Soft | Tool | Domain
description      TEXT
aliases_json     JSON                          -- ["py", "Python3", "python programming"]
```

#### `occupations` — Canonical Occupation Taxonomy
```sql
id              INTEGER PRIMARY KEY
title           VARCHAR(255) NOT NULL           -- "Data Scientists"
esco_code       VARCHAR(100)                    -- ESCO occupation URI
onet_code       VARCHAR(100)                    -- O*NET SOC code e.g. "15-2051.00"
description     TEXT
taxonomy_source VARCHAR(100)                    -- ONET | ESCO | india_pipeline
aliases_json    JSON                            -- ["Data Scientist", "DS", "ML Scientist"]
```

#### `job_postings` — Ingested Job Listings
```sql
id                INTEGER PRIMARY KEY
source_id         FK → dataset_sources
occupation_id     FK → occupations
title             VARCHAR(512) NOT NULL
normalized_title  VARCHAR(512)                  -- After ETL normalization
company           VARCHAR(255)
location          VARCHAR(255)
normalized_location VARCHAR(255)
description       TEXT
salary_min        FLOAT
salary_max        FLOAT
salary_currency   VARCHAR(10)
posted_date       DATETIME
is_active         BOOLEAN DEFAULT TRUE
```

#### `skill_relationships` — Knowledge Graph Edges
```sql
id               INTEGER PRIMARY KEY
skill_id_1       FK → skills NOT NULL
skill_id_2       FK → skills NOT NULL
relationship_type VARCHAR(50)                   -- co_occurrence | prerequisite | taxonomy
weight           FLOAT NOT NULL                 -- co-occurrence count or importance weight
source           VARCHAR(100)                   -- jaccard | pmi | esco | embedding
UNIQUE (skill_id_1, skill_id_2, relationship_type)
```

#### `skill_demand_observations` — Monthly Time-Series
```sql
id              INTEGER PRIMARY KEY
skill_id        FK → skills NOT NULL
period_start    DATETIME NOT NULL               -- e.g., 2023-10-01
period_end      DATETIME NOT NULL
posting_count   INTEGER                         -- postings mentioning this skill in period
total_postings  INTEGER                         -- total postings in period
demand_share    FLOAT                           -- posting_count / total_postings
unique_employers INTEGER
```

#### `forecast_runs` — Model Evaluation Metadata
```sql
id           INTEGER PRIMARY KEY
skill_id     FK → skills NOT NULL
model_name   VARCHAR(100)                       -- "Linear Trend" | "Exponential Smoothing"
train_start  DATETIME
train_end    DATETIME
test_start   DATETIME
test_end     DATETIME
mae          FLOAT                              -- Mean Absolute Error on test set
rmse         FLOAT                              -- Root Mean Squared Error
mase         FLOAT                             -- Mean Absolute Scaled Error (vs naive)
selected     BOOLEAN                            -- True = best model for this skill
parameters_json JSON
```

#### `student_profiles` — User Profiles
```sql
id                   INTEGER PRIMARY KEY
name                 VARCHAR(255) NOT NULL
target_occupation_id FK → occupations
experience_level     VARCHAR(50)                -- student | junior | mid_level | senior
location             VARCHAR(255)
created_at           DATETIME
updated_at           DATETIME
```

---

## 5. Data Sources & ETL Pipeline

### Data Sources

| Source | Version | Volume | License | Use |
|---|---|---|---|---|
| O\*NET | 31.0 | 1,016 occupations, 31,821 skill mappings | Creative Commons / US DoL | Occupation taxonomy + skill importance scores |
| ESCO | v1.1.1 | 13,960 skills, 3,043 occupations, 126,051 relations | CC BY 4.0, European Commission | Canonical skill taxonomy + occupation-skill mappings |
| LinkedIn/Kaggle Job Postings | 2023–24 | ~702,286 raw → ~1,000 cleaned | Public dataset (Kaggle) | Real job postings for skill extraction + demand analysis |
| Adzuna India API | Live (optional) | Variable | Commercial API | Live Indian job postings with INR salaries |
| JSearch (RapidAPI) | Live (optional) | Variable | Commercial API | Google Jobs India aggregation |
| AmbitionBox / Glassdoor India | Survey 2024 | Static benchmarks | Public surveys | INR salary benchmarks (clearly labeled as estimates) |

### ETL Pipeline Stages (10 Steps)

The `DataPipeline` class in `etl_pipeline.py` implements a full Extract-Transform-Load pipeline:

```
Stage 1: EXTRACT
  → Load largest CSV/parquet from data/raw/ (auto-discovery by file size)
  → Supports: CSV, Parquet, LinkedIn postings.csv (504MB+)

Stage 2: INSPECT
  → Schema report: shape, dtypes, missing counts, sample values
  → Logged to pipeline_log and quality_report dict

Stage 3: STANDARDIZE COLUMNS
  → Regex camelCase → snake_case conversion
  → Strip punctuation, collapse whitespace, lowercase
  → Example: "JobTitle" → "job_title", "listedTime" → "listed_time"

Stage 4: VALIDATE TYPES
  → Coerce salary columns (salary_min, salary_max, med_salary) → numeric
  → Robust date parsing: unix timestamps (ms vs s detection) → datetime
  → Median timestamp value used to distinguish ms vs second epochs

Stage 5: NORMALIZE TEXT
  → HTML tag removal (regex <[^>]+> → space)
  → UTF-8 re-encoding to fix mojibake
  → Applied to description and job_description columns

Stage 6: DEDUPLICATE (Two strategies)
  → Strategy 1: Exact ID dedup (job_id, id, external_id columns)
  → Strategy 2: Content hash dedup — MD5(title+company+description[:200])
  → Reports duplicate_count and duplicate_rate to quality_report

Stage 7: HANDLE MISSING
  → Drop rows with neither title nor description
  → Record field-level missingness stats for quality report

Stage 8: NORMALIZE FIELDS
  → Preserve original_title, original_location
  → Normalize title: strip "Remote/Hybrid/Contract" suffixes, title-case
  → Normalize location: standardize comma spacing, collapse whitespace

Stage 9: SAVE INTERIM
  → Write to data/interim/cleaned_postings.parquet

Stage 10: QUALITY REPORT
  → JSON report: data/reports/data_quality_report.json
  → Contains: completeness %, duplicate rate, description stats,
              date coverage, missing field percentages, pipeline_log
```

### ESCO Integration Pipeline (`esco_integrate.py`, 7 Stages)

```
Stage 1: Load ESCO v1.1.1 CSVs
  → skills_en.csv (preferredLabel, altLabels, hiddenLabels, conceptUri)
  → occupations_en.csv
  → occupationSkillRelations.csv
  → skillSkillRelations.csv

Stage 2: Upsert 13,960 skills → skills table (batch=500)
  → Maps ESCO concept URI → esco_id field
  → Preserves alternate labels in aliases_json

Stage 3: Upsert 3,043 occupations → occupations table

Stage 4: Insert 126,051 occupation-skill relations
  → Batch inserts (batch=2,000)
  → Maps relationType to relationship_type field

Stage 5: Insert 5,818 skill-skill taxonomy relations
  → Stored in skill_relationships table

Stage 6: Rebuild spaCy EntityRuler
  → Loads all preferred + alternative + hidden labels
  → Saves to models/spacy_skill_extractor/
  → ~100,000+ EntityRuler patterns

Stage 7: Recompute NLP extraction metrics
  → Precision, Recall, F1 measured against ground truth
  → Register DatasetSource record in DB
```

---

## 6. Data Science Techniques

### Overview of All DS Techniques Used

| Technique | Algorithm/Method | Module | Purpose |
|---|---|---|---|
| **NLP Extraction** | Taxonomy dictionary matching + regex word-boundary verification | `skill_extractor.py` | Extract canonical skills from job descriptions |
| **NLP Pipeline** | spaCy EntityRuler (rule-based NER) | `esco_integrate.py` | ESCO-aligned skill entity recognition |
| **Graph Construction** | Co-occurrence graph (job posting as observational unit) | `skill_graph.py` | Build skill-skill knowledge graph |
| **Graph Analytics** | Degree centrality, weighted degree, betweenness centrality | `skill_graph.py` | Node importance scoring |
| **Community Detection** | Greedy Modularity Communities (networkx) | `skill_graph.py` | Skill cluster identification |
| **Subgraph Extraction** | Ego-graph BFS with weighted degree pruning | `skill_graph.py` | Focused visualization subgraphs |
| **Time-Series Forecasting** | Holt-Winters Exponential Smoothing (additive trend) | `forecaster.py` | Demand projection with 95% CI |
| **Time-Series Forecasting** | Linear Trend (OLS polyfit) | `forecaster.py` | Baseline trend model |
| **Time-Series Forecasting** | Naive Baseline (last-value carry-forward) | `forecaster.py` | Benchmark for MASE calculation |
| **Model Selection** | Minimum-MAE competition (3 candidates) | `forecaster.py` | Auto-select best forecast model per skill |
| **Demand Analysis** | Monthly demand share = skill_postings / total_postings | `analytics_service.py` | Normalize demand across time periods |
| **Growth Rate** | Linear regression slope per month × 12 / mean_share × 100 | `analytics_service.py`, routes.py | Annualized skill growth rate |
| **Skill Gap Analysis** | Weighted coverage ratio with proficiency credits | `recommender.py`, `career_service.py` | Skill-gap score computation |
| **Priority Scoring** | Multi-factor composite (4 factors, weighted sum) | `recommender.py`, `intelligence_features.py` | Learning priority ranking |
| **Career Matching** | Jaccard similarity on occupation skill sets | `career_service.py` | Career alternatives and transition paths |
| **BFS Path Finding** | Breadth-first search over occupation skill overlap graph | routes.py (`career-transition-path`) | Multi-hop career transition paths |
| **Trend Classification** | Percentile-based threshold (p33/p67 of dataset-relative growth) | routes.py (`analytics/emerging`) | Rising / stable / declining classification |
| **Confidence Scoring** | Rule-based text analysis (occurrences, context keywords) | `resume_service.py` | Skill proficiency inference |
| **Salary Benchmarking** | City cost-of-living multipliers (lookup table) | `india_market_service.py` | INR salary adjustment by city |
| **Data Quality Index** | Composite score (4 weighted factors, 0–100 scale) | `data_quality_service.py` | Market Confidence Index |
| **Deduplication** | MD5 content hashing + exact ID matching | `etl_pipeline.py` | Duplicate job posting removal |
| **Skill Half-Life** | Exponential decay model (ln(2) / decay_rate) | `intelligence_features.py` | Skill obsolescence risk estimation |

---

## 7. NLP & Skill Extraction

### Two-Phase Extraction Algorithm

The `SkillExtractor` class implements an O(text_length) extraction algorithm — far faster than spaCy for high-volume processing:

**Phase 1: Single-word matching (O(1) per token)**
```
1. Tokenize text using regex: \b[a-zA-Z0-9#+.]+\b
2. Build token set for O(1) lookup
3. For each token: set intersection with single_word_map dict
4. If match found: record canonical skill with confidence score
```

**Phase 2: Multi-word phrase matching (inverted index)**
```
1. Build inverted index: first_word → [(phrase, canonical), ...]
2. For each token that appears as a phrase-first-word:
   a. Retrieve candidate phrases from index
   b. Check if phrase exists in full text (string.contains, O(n))
   c. Verify word boundary: regex (?<![a-zA-Z0-9])phrase(?![a-zA-Z0-9])
   d. If verified: record canonical skill
```

### Confidence Scoring Formula

```python
confidence = 0.5                           # base
if matched_phrase == canonical:            # exact match
    confidence += 0.3
else:                                      # alias match
    confidence += 0.1
if taxonomy_source in ('ESCO', 'ONET'):    # authoritative source
    confidence += 0.15
elif taxonomy_source == 'common':          # tech skills dict
    confidence += 0.05
if len(matched_phrase) <= 2:               # short token penalty
    confidence -= 0.2
confidence = clamp(confidence, 0.0, 1.0)
```

### Proficiency Inference (Résumé Parser)

The `ResumeParserService` infers proficiency level from occurrence count and contextual keywords:

| Level | Trigger Condition |
|---|---|
| `advanced` | ≥3 occurrences OR context contains: "lead", "architect", "expert", "senior", "advanced" |
| `intermediate` | ≥2 occurrences OR context contains: "developed", "built", "implemented", "engineered" |
| `beginner` | Single occurrence without senior context |

### Dictionary Sources (Skill Dictionary)

1. **ESCO v1.1.1**: 13,960 preferred labels + alternate/hidden labels loaded from CSV
2. **O\*NET 31.0**: Skills.txt, Technology Skills.txt, Essential Skills.txt, Software Skills.txt
3. **Common Tech Skills**: 85+ hand-curated entries (Python, React, AWS, Docker, etc.) with 50+ aliases

---

## 8. Knowledge Graph Analytics

### Graph Construction

```
Input: job_skills_df (job_id, canonical_skill, ...)
       occupation_skills_df (occupation_title, skill_name, importance)

Process:
1. Count skill frequencies (skill_counts dict)
2. Map job_id → set(skills) for co-occurrence
3. Add skill nodes: attribute demand_share = count / total_postings × 100
4. For each pair of skills in same job posting:
   pair_counts[(skill_A, skill_B)] += 1
5. Add edges where count >= min_cooccurrence_weight
6. Add occupation nodes + occupation→skill edges from taxonomy
7. Compute graph metrics
8. Run community detection
```

### Graph Metrics Computed

| Metric | Algorithm | Use |
|---|---|---|
| **Degree centrality** | Simple node degree | Basic connectivity measure |
| **Weighted degree** | Sum of edge weights | Skill co-occurrence strength |
| **Betweenness centrality** | Approximate BFS (k=200 sample nodes) | Bridge skill identification |
| **Community** | Greedy Modularity Communities on skill subgraph | Skill cluster labeling |

### Community Detection

```python
# Run only on skill subgraph (not occupation nodes)
skill_sub = graph.subgraph([n for n, d in graph.nodes(data=True) if d['type']=='skill'])
communities = nx.community.greedy_modularity_communities(skill_sub)
# Each community assigned an integer ID, stored as node attribute
```

### Jaccard Similarity for Career Matching

For two occupations A and B with skill sets S_A and S_B:

```
Jaccard(A, B) = |S_A ∩ S_B| / |S_A ∪ S_B|
```

Used in:
- Career alternatives ranking
- Career transition path edges (threshold ≥ 0.25 by default)
- Career bridge finder (transfer_score = Σ(w_shared) / Σ(w_target) × 100)

---

## 9. Time-Series Forecasting

### Demand Share Time Series

Monthly demand observations are computed as:

```
demand_share(skill, month) = distinct_postings_mentioning_skill_in_month
                             ─────────────────────────────────────────────
                             total_distinct_postings_in_month
```

### Model Competition Architecture

For each skill with ≥4 monthly observations, the system runs a **3-model competition**:

```
Chronological Split:
  - Train: months 1 to (n - test_size)
  - Test:  last 1-2 months (or last 25% if n > 4)

Model 1: Naive Baseline
  - Predict last training value for all test periods
  - Purpose: Benchmark for MASE calculation

Model 2: Linear Trend (OLS)
  - numpy.polyfit(x_train, y_train, degree=1)
  - Forecast = max(0, slope * x_future + intercept)

Model 3: Holt-Winters Exponential Smoothing
  - statsmodels.tsa.holtwinters.ExponentialSmoothing
  - trend='add' if n_train ≥ 4, else None
  - initialization_method='estimated'

Selection: argmin(validation_MAE) across all three candidates
```

### Evaluation Metrics

| Metric | Formula | Interpretation |
|---|---|---|
| **MAE** | mean\|y_actual - y_pred\| | Average absolute error in demand_share units |
| **RMSE** | sqrt(mean((y_actual - y_pred)²)) | Error penalizing outliers more |
| **MASE** | MAE_model / MAE_naive | <1.0 means model beats naive baseline |

### 95% Prediction Intervals

```
residual_std = max(RMSE_validation, 0.1)
lower_bound  = max(0, forecast - 1.96 × residual_std)
upper_bound  = forecast + 1.96 × residual_std
```

### Skill Half-Life Model

For skills with declining demand, an exponential decay approximation is used:

```
decay_rate = |slope| / mean_demand_share   # fractional monthly decline
t_half     = ln(2) / decay_rate            # months until demand halves
```

Trajectory classification:
- **Strongly Expanding**: slope > 0.005
- **Stable**: -0.002 ≤ slope ≤ 0.005
- **Gradually Contracting**: slope < -0.002

---

## 10. Recommendation Engine

### Weighted Skill Coverage Formula

The core formula measuring how well a student's skills match a target occupation:

```
Skill Coverage (%) = 100 × Σ(αₛ × wₛ for s ∈ Matched)
                            ─────────────────────────────
                            Σ(wₛ for s ∈ All Required)

Where:
  wₛ = O*NET importance score for skill s (range: 0.2–1.0)
  αₛ = proficiency credit factor:
       Intermediate / Advanced → αₛ = 1.0 (full credit)
       Beginner                → αₛ = 0.6 (partial credit; flagged for strengthening)
```

### Multi-Factor Composite Priority Score

For missing skills, learning priority is computed as:

```
Priority Score = 0.40 × Relevance
              + 0.35 × Demand_Frequency
              + 0.25 × Category_Weight

Skill-Gap Priority API (4-factor version):
Priority = 0.35 × Demand_Frequency
         + 0.25 × ONET_Importance
         + 0.25 × Forecast_Momentum
         + 0.15 × Graph_Connectivity

Where:
  Demand_Frequency  = job_skill_count / total_job_postings (normalized 0–1)
  ONET_Importance   = importance_score from OccupationSkill table (0–1)
  Forecast_Momentum = max(0, min(1, (annualized_growth_rate + 0.5) / 1.0))
  Graph_Connectivity = degree / max_degree in skill graph (normalized 0–1)
```

### Learning ROI Formula

```
Learning ROI = Demand_Score × Versatility_Score
               ────────────────────────────────
               Estimated_Learning_Weeks

Versatility_Score = count(occupations_requiring_skill) / 15.0 (capped at 1.0)
Factor weights:
  Role Demand:        35%
  ONET Importance:    25%
  Market Versatility: 20%
  Skill Gap:          20%
```

---

## 11. Result Verification & Model Evaluation

### NLP Skill Extraction Evaluation

Evaluation is implemented in `SkillExtractor.evaluate_extraction()`:

```python
# Grouped by job_id: compare predicted skills vs ground truth
Precision = TP / (TP + FP)
Recall    = TP / (TP + FN)
F1        = 2 × Precision × Recall / (Precision + Recall)

# Where:
TP = predicted_skills ∩ ground_truth_skills (per job_id)
FP = predicted_skills - ground_truth_skills
FN = ground_truth_skills - predicted_skills
```

**Baseline vs ESCO-enhanced**: Description-only recall improved from ~0.14 (pre-ESCO) to substantially higher after ESCO EntityRuler integration.

### Forecasting Model Validation

| Validation Approach | Implementation |
|---|---|
| Chronological holdout | Last 20–25% of periods reserved for testing |
| No data leakage | Model trained only on data before the test window |
| Minimum data gate | Skills with <4 observations return a "data_sufficient: false" flag |
| Baseline comparison | MASE < 1.0 required for model to outperform naive approach |
| Stored results | MAE, RMSE, MASE stored in `forecast_runs` table per model per skill |

### Market Confidence Index

Composite data quality score (0–100) with transparent factor breakdown:

| Factor | Max Points | Computation |
|---|---|---|
| Sample Volume | 25 | min(25, (total_postings / 1000) × 25) |
| Field Completeness | 30 | (1 - missing_field_rate) × 30 |
| NLP Extraction Coverage | 25 | (jobs_with_skills / total_jobs) × 25 |
| Data Freshness | 20 | Fixed 18 pts for recent collection window |

**Tier classification**: High Confidence (≥80), Moderate Confidence (<80).

### Automated Test Suite

**55 integration and unit tests** covering:
- API health and all major endpoints
- ETL pipeline stages
- NLP extraction accuracy
- Forecasting model evaluation
- Graph analytics correctness
- Skill gap calculation formula
- Opportunity matcher
- Résumé parser
- Market dashboard
- Data quality report

Run with: `python -m pytest -v`

---

## 12. API Design & Endpoints

The FastAPI application exposes **40+ REST endpoints** under the `/api` prefix. Full interactive docs available at `/docs` (Swagger UI) and `/redoc`.

### Endpoint Groups

#### System & Health
```
GET  /api/health                    → DB status, version, table count
GET  /api/datasets/status           → All DatasetSource records
GET  /api/pipeline/status           → Stage telemetry
POST /api/pipeline/run              → Trigger pipeline stages
```

#### Analytics & Market Data
```
GET  /api/analytics/overview        → Counts, top skills, date coverage, quality
GET  /api/analytics/skills          → Paginated skill demand (search, filter, sort)
GET  /api/analytics/trends          → Monthly time-series for a skill
GET  /api/analytics/occupations     → Occupation list with skill counts
GET  /api/analytics/emerging        → Emerging/declining skill classification
```

#### Skills & Knowledge Graph
```
GET  /api/skills/search?q=          → Autocomplete (8,800+ skills)
GET  /api/skills/{skill_id}         → Full profile + demand trend + graph neighbors
GET  /api/skills/{skill_id}/related → Direct graph neighbors (weight-sorted)
GET  /api/graph                     → Subgraph (depth, min_weight, center skill)
GET  /api/forecast/{skill_id}       → Forecast predictions from DB
GET  /api/models/evaluation         → Model benchmark history
```

#### Career Intelligence
```
GET  /api/careers/search?q=                → India-aware occupation search
GET  /api/careers/{id}/overview            → Demand status, employers, description
GET  /api/careers/{id}/skills              → Blended O*NET + extraction requirements
GET  /api/careers/{id}/trends              → Monthly posting trajectory
GET  /api/careers/{id}/forecast            → Best forecast from ForecastRun table
GET  /api/careers/{id}/alternatives        → Jaccard-similar careers (Jaccard similarity)
GET  /api/graph/career/{id}                → Career-centered knowledge graph
```

#### Student Journey
```
POST /api/student/profile                  → Create/update student profile
POST /api/student/skill-gap                → Weighted coverage gap analysis
POST /api/student/roadmap                  → 4-phase learning roadmap
POST /api/student/career-matches           → Mobility matches across all 1,016 occupations
POST /api/profiles                         → Legacy profile creation
GET  /api/profiles/{id}                    → Fetch profile with skills
POST /api/recommendations/analyze          → Ad-hoc skill gap analysis
GET  /api/recommendations/{id}             → Saved recommendations for profile
```

#### Opportunity Matcher & Résumé
```
POST /api/opportunities/match              → Real job posting matching (up to 400 jobs scanned)
POST /api/resume/parse                     → Text résumé skill extraction (in-memory)
POST /api/resume/upload                    → PDF/DOCX file upload skill extraction
```

#### Innovative Features
```
GET  /api/features/early-warning           → Demand velocity spike/decline signals
GET  /api/features/career-bridges/{id}     → Step-by-step transition bridge roles
POST /api/features/what-if                 → Skill acquisition scenario simulation
POST /api/features/transferable-skills     → Hidden skill detection from graph
POST /api/features/evidence                → Skill evidence corroboration
POST /api/features/roi-optimizer           → Multi-factor learning priority
POST /api/features/project-ideas           → Portfolio project brief generation
GET  /api/features/skill-half-life/{id}    → Obsolescence risk analysis
GET  /api/features/career-transition-path/{id} → Multi-hop BFS career paths
POST /api/features/skill-gap-priority      → 4-factor transparent priority score
```

#### India Market
```
GET  /api/india/data-coverage              → Transparent data coverage status
GET  /api/india/cities                     → Major Indian tech hub cities
GET  /api/india/market-overview            → India-specific market context
GET  /api/india/top-careers                → Top careers for Indian job seekers
GET  /api/india/salary-benchmark           → INR salary ranges by role + experience
GET  /api/india/live-jobs                  → Live Adzuna/JSearch jobs (or honest fallback)
GET  /api/india/learning-resources         → NPTEL, SWAYAM, Coursera India resources
```

#### Market Intelligence & Admin
```
GET  /api/market/dashboard                 → Macro distributions + growing/declining skills
GET  /api/data-quality/report              → Market confidence index + pipeline audit
GET  /api/providers/status                 → External API connectivity checks
GET  /api/providers/test/{key}             → Live provider test ping
```

---

## 13. Frontend Architecture

### Directory Structure
```
frontend/
├── src/
│   ├── pages/           (28 page components)
│   ├── components/      (shared UI components)
│   ├── services/
│   │   └── api.ts       (Axios API client)
│   ├── contexts/
│   │   └── StudentContext.tsx  (global state)
│   ├── types/           (TypeScript interfaces)
│   └── App.tsx          (router configuration)
├── public/
├── package.json
├── vite.config.ts
└── Dockerfile
```

### State Management

`StudentContext` (React Context + localStorage persistence) tracks:
- `targetCareer`: Selected occupation ID and title
- `skills`: Array of `{skill_id, skill_name, proficiency}` objects
- `experienceLevel`: fresher | junior | mid | senior
- `educationLevel`: diploma | bachelor | master | phd
- `roadmapTasks`: Completion status per roadmap phase item

### Key Page Components

| Page | Key Features |
|---|---|
| `Home.tsx` | Live career autocomplete, 6 question cards, data transparency notice |
| `CareerIntelligence.tsx` | Demand badges, Recharts trend/forecast chart, Recharts skill bar |
| `SkillsProfile.tsx` | Multi-select from 8,800+ skills, proficiency sliders |
| `SkillGapAnalyzer.tsx` | Radial gauge (Recharts), covered/missing skill lists, résumé modal |
| `CareerGraphPage.tsx` | React Flow radial graph with color-coded skill status nodes |
| `OpportunityMatcher.tsx` | Match tier badges, skill overlap display, salary ranges |
| `FutureSkillRadar.tsx` | Early warning signals, velocity sparklines |
| `IndiaMarketPage.tsx` | INR salary cards, city filter, company tier breakdown |

---

## 14. India Market Intelligence

### Data Sources & Transparency

The platform distinguishes three tiers of India-specific data:

| Tier | Source | Status |
|---|---|---|
| **Real taxonomy data** | O\*NET 31.0 + ESCO v1.1.1 | Always available; globally applicable |
| **Real job postings** | Adzuna India API or JSearch via RapidAPI | Available if API keys configured |
| **Survey estimates** | AmbitionBox, Glassdoor India, LinkedIn India 2024, NASSCOM | Always labeled as estimated |

### INR Salary Benchmarks

Salary data organized by role and experience level bucket:
- `fresher_0_1`: 0–1 year experience
- `junior_1_3`: 1–3 years
- `mid_3_6`: 3–6 years
- `senior_6_10`: 6–10 years
- `lead_10_plus`: 10+ years

City cost-of-living multipliers applied:

| City | Multiplier |
|---|---|
| Mumbai | 1.20× |
| Bengaluru | 1.15× |
| Delhi NCR | 1.10× |
| Hyderabad | 1.05× |
| Pune / Chennai | 1.00× |
| Tier 2 cities | 0.90× |

**Example**: Data Scientist, 1–3 years, Bengaluru → ₹8L–₹23L (median ₹15L) × 1.15 multiplier.

### India Query Alias Expansion

The career search engine maps 50+ India-specific query aliases to O\*NET titles:

```
"ml engineer"    → ["ML Engineer", "Machine Learning", "Data Scientist"]
"devops"         → ["DevOps Engineer", "Computer Systems Analyst", "Network"]
"react developer"→ ["Web Developer", "Frontend Developer", "Software Developer"]
"data science"   → ["Data Scientist", "Data Science"]
```

---

## 15. Innovative Features

### 1. Skill Demand Early-Warning System

Detects significant velocity changes in monthly demand observations:
- **Surge Alert**: relative change ≥ +40% with ≥3 recent postings
- **Decline Warning**: relative change ≤ -35% with ≥10 total postings
- **Momentum Shift**: |relative change| ≥ 20%

### 2. Career Transition Graph (Multi-Hop BFS)

BFS from source career through shared-skill edges:
- Edge threshold: configurable Jaccard overlap (default 0.25)
- Supports up to 4 hops
- Returns structured paths: `[source → hop1 → hop2]` with shared skills and estimated effort

### 3. Career What-If Simulator

Simulates adding hypothetical skills without persisting changes:
- Computes baseline coverage vs. simulated coverage
- Counts newly unlocked job postings (from active DB postings)
- Measures delta in career mobility matches across all occupations

### 4. Hidden & Transferable Skill Detection

Uses graph co-occurrence edges to find adjacent skills:
- Queries `SkillRelationship` for declared skill neighbors (both directions)
- Confidence scoring: taxonomy type → 0.70+, prerequisite → 0.85, co-occurrence weight-based → 0.50–0.80
- Returns suggestions pending user confirmation

### 5. Evidence-Based Skill Verification

Evaluates text evidence for a claimed skill:
- Checks for explicit skill name in evidence text
- Rates evidence strength: Detailed (confidence 0.88), Moderate (0.72), Initial Claim (0.50)
- Supports: github_repo, project_description, portfolio, resume_excerpt types

### 6. Learning ROI Optimizer

4-factor learning priority ranking:
- Role Demand (35%) + O\*NET Importance (25%) + Market Versatility (20%) + Skill Gap (20%)
- Estimates study hours: 25h for Technical skills, 15h for Soft skills
- Computes `estimated_duration_weeks` based on user's weekly_hours input

### 7. Portfolio Project Generator

Generates project specifications targeting multiple skill gaps simultaneously:
- **Project 1**: End-to-end analytical pipeline (Intermediate difficulty)
- **Project 2**: Benchmarking & evaluation study (Advanced difficulty)
- Each includes: milestones, deliverables, evaluation criteria, job evidence

### 8. Skill Half-Life & Obsolescence Monitor

Analyzes historical demand trend to estimate skill longevity:
- Requires ≥4 observation periods (insufficient data explicitly flagged)
- Exponential decay approximation: t_half = ln(2) / (|slope| / mean_share)
- Risk tiers: Very Low / Low / Moderate based on trajectory

---

## 16. Mathematical Formulas

### Skill Coverage (Weighted)
$$\text{Coverage (\%)} = 100 \times \frac{\sum_{s \in \text{Matched}} \alpha_s \cdot w_s}{\sum_{s \in \text{All Required}} w_s}$$

Where $\alpha_s = 1.0$ for Intermediate/Advanced, $\alpha_s = 0.6$ for Beginner.

### Composite Priority Score (3-factor)
$$P = 0.40 \times R + 0.35 \times D + 0.25 \times C$$

Where R = Relevance (O\*NET importance), D = Demand frequency, C = Category weight.

### Composite Priority Score (4-factor)
$$P = 0.35 \times D_f + 0.25 \times I_{onet} + 0.25 \times M_f + 0.15 \times G_c$$

Where $D_f$ = Demand frequency, $I_{onet}$ = O\*NET importance, $M_f$ = Forecast momentum, $G_c$ = Graph connectivity.

### Demand Share
$$\text{DemandShare}(s, t) = \frac{\text{distinct\_postings\_with\_skill}(s, t)}{\text{total\_postings}(t)}$$

### Annualized Growth Rate
$$g = \frac{\hat{\beta}_1 \times 12}{\bar{y}} \times 100\%$$

Where $\hat{\beta}_1$ is the OLS slope on monthly demand_share values.

### MASE (Mean Absolute Scaled Error)
$$\text{MASE} = \frac{\text{MAE}_{\text{model}}}{\text{MAE}_{\text{naive}}}$$

Values < 1.0 indicate the model outperforms naive baseline.

### Skill Half-Life (Exponential Decay)
$$t_{1/2} = \frac{\ln 2}{\lambda}, \quad \lambda = \frac{|\hat{\beta}_1|}{\bar{y}}$$

### Learning ROI
$$\text{ROI} = \frac{D_s \times V_s}{T_w}$$

Where $D_s$ = demand score, $V_s$ = versatility score (occupation coverage), $T_w$ = estimated learning weeks.

### Market Confidence Index
$$\text{MCI} = \underbrace{\min(25, \frac{N}{1000} \times 25)}_{\text{Volume}} + \underbrace{(1-m) \times 30}_{\text{Completeness}} + \underbrace{\frac{E}{N} \times 25}_{\text{Extraction}} + \underbrace{18}_{\text{Freshness}}$$

---

## 17. Deployment & Infrastructure

### Local Development

```bash
# Backend
python -m venv venv
.\venv\Scripts\activate          # Windows
source venv/bin/activate          # Linux/macOS
pip install -r requirements.txt
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

**URLs**: Backend API: `http://127.0.0.1:8000` | Docs: `http://127.0.0.1:8000/docs` | Frontend: `http://127.0.0.1:5173`

### Docker Deployment

```bash
docker-compose up --build
```

Starts:
- `skillgraph-backend` on port 8000 (Python 3.11-slim, shared `./data` and `./models` volumes)
- `skillgraph-frontend` on port 5173 (Nginx serving Vite build)

### Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./data/skillgraph.db` | Database connection string |
| `ENVIRONMENT` | `development` | Controls debug mode and logging |
| `ADZUNA_APP_ID` | _(empty)_ | Adzuna India API ID (optional) |
| `ADZUNA_APP_KEY` | _(empty)_ | Adzuna India API key (optional) |
| `RAPIDAPI_KEY` | _(empty)_ | JSearch RapidAPI key (optional) |
| `ONET_USERNAME` / `ONET_PASSWORD` | _(empty)_ | O\*NET Web Services (optional) |
| `INDIA_MARKET_MODE` | `true` | Enable INR display and India context |
| `SHOW_DATA_COVERAGE_BANNER` | `true` | Show banner when live APIs absent |
| `CORS_ORIGINS` | `["http://localhost:3000","http://localhost:5173"]` | Allowed CORS origins |

---

## 18. Key Numbers & Statistics

| Metric | Value |
|---|---|
| O\*NET Occupations | 1,016 |
| Canonical Skills in DB | ~8,828 |
| Occupation-Skill Mappings | 31,821 |
| ESCO Skills (taxonomy) | 13,960 |
| ESCO Occupation-Skill Relations | 126,051 |
| ESCO Skill-Skill Relations | 5,818 |
| spaCy EntityRuler Patterns | ~100,000+ |
| Ingested Job Postings | ~1,000 (cleaned) |
| India Query Aliases | 50+ mapped terms |
| DB Tables | 15 |
| API Endpoints | 40+ |
| Frontend Pages | 28 |
| Automated Tests | 55 (all passing) |
| Forecast Models per Skill | Up to 3 (Naive, Linear, HW-ETS) |
| Career Alternatives Computed | Jaccard across 1,016 occupations |
| Priority Score Factors | 4 (demand, importance, forecast, graph) |

---

## License

This project is licensed under the **MIT License**.

Labor market taxonomy data:
- **O\*NET** courtesy of the U.S. Department of Labor ([onetcenter.org](https://www.onetcenter.org/))
- **ESCO** courtesy of the European Commission ([esco.ec.europa.eu](https://esco.ec.europa.eu/))
- Indian salary benchmarks: AmbitionBox, Glassdoor India, LinkedIn India, NASSCOM (public survey data)

---

*Documentation generated for SkillGraph AI v1.0.0*
