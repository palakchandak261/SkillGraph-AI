# SkillGraph AI — Indian Career Intelligence & Skill-Gap Platform

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/Frontend-React_19-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/Language-TypeScript-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Tests](https://img.shields.io/badge/Tests-55%20Passed-brightgreen)](./backend/tests/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![spaCy](https://img.shields.io/badge/NLP-spaCy-09A3D5?logo=spacy&logoColor=white)](https://spacy.io/)
[![NetworkX](https://img.shields.io/badge/Graph-NetworkX-blue)](https://networkx.org/)

> **"Discover your dream career, understand its market demand, identify your skill gaps, and build a data-backed roadmap to get there."**

SkillGraph AI is a **production-grade, full-stack AI platform** that transforms raw labor-market data from **O\*NET 31.0** (1,016 occupations, 31,821 mappings), **ESCO v1.1.1** (13,960 skills, 126,051 relations), and real job postings into personalized, evidence-backed career guidance for Indian students and job-seekers.

---

## 📋 Table of Contents

- [What It Does](#-what-it-does)
- [Live Demo Architecture](#-live-demo-architecture)
- [Key Features](#-key-features)
- [Technology Stack](#-technology-stack)
- [Data Science & ML Techniques](#-data-science--ml-techniques)
- [System Architecture](#-system-architecture)
- [Quick Start](#-quick-start)
- [API Documentation](#-api-documentation)
- [Platform Pages](#-platform-pages)
- [Database Design](#-database-design)
- [Mathematical Formulas](#-mathematical-formulas)
- [Automated Testing](#-automated-testing)
- [Project Documentation](#-project-documentation)
- [License](#-license)

---

## 🎯 What It Does

SkillGraph AI answers the **six core career questions** every student faces:

| # | Question | How |
|---|---|---|
| 1 | Is my dream job in demand? | Empirical posting counts + demand status badges from real job data |
| 2 | How is demand trending? | Monthly time-series from real postings + Holt-Winters forecasting |
| 3 | What skills do employers require? | Blended O\*NET importance scores + extraction frequency from job postings |
| 4 | Which of those skills do I have? | Weighted skill coverage formula with proficiency credits |
| 5 | What should I learn first? | 4-factor composite priority score (demand, importance, forecast, graph connectivity) |
| 6 | What other careers can my skills unlock? | Jaccard-similarity career mobility matching across 1,016 occupations |

---

## 🏗️ Live Demo Architecture

```
Student Browser → React 19 Frontend (Vite + Tailwind)
                        ↓ Axios REST calls
                FastAPI Backend (Python 3.11+)
                        ↓
        ┌───────────────┼───────────────┐
     NLP Module    Graph Module    Forecast Module
     (spaCy +      (NetworkX +     (Holt-Winters +
      Taxonomy)     Community       Linear Trend +
                    Detection)      Naive Baseline)
                        ↓
              SQLAlchemy ORM (SQLite / PostgreSQL)
                        ↓
     O*NET 31.0 · ESCO v1.1.1 · LinkedIn/Kaggle Postings
```

---

## 🚀 Key Features

### 🔮 1. Intelligent Career Search
- Autocomplete across 1,016 occupations with **50+ India-specific query aliases** (e.g., "ml engineer" → ["Machine Learning", "Data Scientist"])
- Real-time demand badges: *High Observed Demand*, *Moderate*, *Emerging*, *Insufficient Data*

### 📊 2. Demand Forecasting with Confidence Intervals
- Monthly demand time-series from real job postings
- **Holt-Winters Exponential Smoothing** with additive trend for future projections
- **95% prediction intervals** (±1.96 × RMSE)
- Minimum data sufficiency gating: skills with <4 observations return an explicit insufficient-data notice

### 🧮 3. Weighted Skill-Gap Analysis
- Coverage formula: `Σ(importance_weight × proficiency_credit) / Σ(all_weights) × 100`
- Proficiency credits: Intermediate/Advanced = 1.0, Beginner = 0.6
- Transparent breakdown: Covered / To Strengthen / High-Priority Missing / Optional Missing

### 📚 4. 4-Phase Personalized Learning Roadmap
- Phase 1: Foundations — core prerequisites and beginner skills to deepen
- Phase 2: Core Target-Role Skills — high-importance occupational requirements
- Phase 3: Advanced & Complementary — differentiating technical tooling
- Phase 4: Applied Projects — portfolio briefs with milestones and deliverables

### 🏢 5. Real-Time Opportunity Matcher
- Scans up to 400 active job postings, computes exact skill overlap percentages
- Match tiers: Excellent (≥70%), Strong (≥45%), Moderate (≥25%), Development Opportunity
- Returns matched skills, missing skills, salary ranges, and direct application links

### 🔍 6. Privacy-Preserving Résumé Parser
- Zero data retention: parsing is entirely in-memory
- Supports **PDF** (pypdf), **DOCX** (python-docx), **DOC**, and plain text
- Extracts 8,800+ canonical skills with context snippets and proficiency inference in <50ms

### 🕸️ 7. Interactive Knowledge Graph
- NetworkX skill-skill co-occurrence graph with community detection
- React Flow (v12) radial visualization: target career (blue) + student-owned skills (green) + gaps (rose)
- Betweenness centrality, weighted degree, and Greedy Modularity community clustering

### ⚡ 8. Career What-If Simulator
- Simulate acquiring hypothetical skills and see coverage delta instantly
- Counts newly unlocked job postings in the actual DB
- Measures change in career mobility matches across all 1,016 occupations

### 🌏 9. India Market Intelligence
- INR salary benchmarks (AmbitionBox, Glassdoor India, LinkedIn India — clearly labeled as estimates)
- City cost-of-living adjustments for 15 Indian metros
- Live Adzuna India / JSearch job fetching (when API keys configured)
- Full transparency: clearly shows what is real data vs. survey estimate

---

## 🛠️ Technology Stack

### Backend
| Library | Version | Role |
|---|---|---|
| Python | 3.11+ | Runtime |
| FastAPI | ≥0.110.0 | REST API framework |
| SQLAlchemy | ≥2.0.28 | ORM + schema management |
| Pydantic v2 | ≥2.6.4 | Validation and serialization |
| pandas | ≥2.2.1 | Data processing |
| NumPy | ≥1.26.4 | Numerical computing |
| scikit-learn | ≥1.4.1 | ML utilities |
| statsmodels | ≥0.14.1 | Holt-Winters ETS, ARIMA |
| NetworkX | ≥3.2.1 | Knowledge graph analytics |
| spaCy | ≥3.7.4 | NLP + EntityRuler |
| pypdf | ≥4.0.0 | PDF parsing |
| python-docx | ≥1.0.0 | Word document parsing |

### Frontend
| Library | Version | Role |
|---|---|---|
| React | 19.x | UI framework |
| TypeScript | ~6.0 | Type safety |
| Vite | 8.x | Build tool |
| Tailwind CSS | 4.x | Styling |
| Recharts | 3.x | Charts and visualizations |
| @xyflow/react | 12.x | Knowledge graph canvas |
| React Router DOM | 7.x | Client-side routing |
| Axios | 1.x | HTTP client |

---

## 🔬 Data Science & ML Techniques

| Technique | Implementation | Module |
|---|---|---|
| NLP Skill Extraction | Taxonomy dictionary matching + inverted index O(n) algorithm | `skill_extractor.py` |
| NER (Named Entity Recognition) | spaCy EntityRuler with 100,000+ ESCO patterns | `esco_integrate.py` |
| Graph Construction | Co-occurrence graph (job-posting observational unit) | `skill_graph.py` |
| Graph Centrality | Degree, weighted degree, approximate betweenness (k=200) | `skill_graph.py` |
| Community Detection | Greedy Modularity Communities (networkx) | `skill_graph.py` |
| Time-Series Forecasting | Holt-Winters ETS + Linear Trend + Naive Baseline competition | `forecaster.py` |
| Model Selection | Minimum-MAE model competition (3 candidates per skill) | `forecaster.py` |
| Trend Classification | Dataset-relative percentile thresholds (p33/p67) | `routes.py` |
| Skill Gap Scoring | Weighted importance ratio with proficiency credits | `recommender.py` |
| Priority Ranking | 4-factor composite (demand, importance, forecast, graph) | `intelligence_features.py` |
| Career Matching | Jaccard similarity on occupation skill sets | `career_service.py` |
| BFS Path Finding | Multi-hop career transition graph (up to 4 hops) | `routes.py` |
| Growth Rate | OLS linear regression slope, annualized | `analytics_service.py` |
| Data Deduplication | MD5 content hashing + exact ID matching | `etl_pipeline.py` |
| Skill Half-Life | Exponential decay model (ln(2) / decay_rate) | `intelligence_features.py` |
| Market Confidence Index | Composite 4-factor score (0–100 scale) | `data_quality_service.py` |

### Model Evaluation Methods

| Model Type | Evaluation Approach | Metrics |
|---|---|---|
| Skill Extraction NLP | Precision / Recall / F1 vs. annotated ground truth | P, R, F1 per job posting |
| Demand Forecasting | Chronological holdout (last 25% of periods) | MAE, RMSE, MASE |
| Skill-Gap Coverage | Mathematical formula verification | Weighted coverage % |
| Data Quality | Composite Market Confidence Index | 0–100 score |

---

## 🏛️ System Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│  React 19 Frontend (TypeScript + Vite + Tailwind)                       │
│  28 Pages · React Flow Graph · Recharts · React Router DOM v7           │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   │ HTTP REST (JSON)
┌──────────────────────────────────▼──────────────────────────────────────┐
│  FastAPI + Uvicorn (Port 8000)                                          │
│  40+ Endpoints · Pydantic v2 Schemas · CORS Middleware                  │
├──────────────────────────────────────────────────────────────────────────┤
│  Service Layer                                                           │
│  career_service · intelligence_features · opportunity_service           │
│  resume_service · india_market_service · data_quality_service           │
│  etl_pipeline · data_providers                                          │
├──────────────────────────────────────────────────────────────────────────┤
│  ML/Analytics Layer                                                     │
│  NLP (skill_extractor + spaCy) · Graph (NetworkX + Modularity)          │
│  Forecasting (statsmodels HW-ETS + Linear OLS + Naive)                 │
│  Recommender (weighted coverage + composite priority)                   │
├──────────────────────────────────────────────────────────────────────────┤
│  Data Layer: SQLAlchemy ORM + SQLite (15 tables)                        │
│  Switchable to PostgreSQL via DATABASE_URL                              │
└──────────────────────────────────┬──────────────────────────────────────┘
                                   │
              O*NET 31.0 · ESCO v1.1.1 · LinkedIn Postings
              Adzuna India API (live) · JSearch RapidAPI (live)
```

---

## ⚡ Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+ and npm

### 1. Clone the Repository
```bash
git clone https://github.com/palakchandak261/SkillGraph-AI.git
cd SkillGraph-AI
```

### 2. Configure Environment
```bash
cp .env.example .env
# Edit .env to add optional API keys (Adzuna, JSearch, O*NET)
```

### 3. Backend Setup
```bash
# Create virtual environment
python -m venv venv

# Activate (Windows)
.\venv\Scripts\activate

# Activate (Linux/macOS)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start backend server
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

Backend available at: `http://127.0.0.1:8000`  
Interactive API docs: `http://127.0.0.1:8000/docs`

### 4. Frontend Setup
```bash
# In a new terminal
cd frontend
npm install
npm run dev
```

Frontend available at: `http://127.0.0.1:5173`

### 5. Docker Deployment (Optional)
```bash
docker-compose up --build
```

---

## 📡 API Documentation

Full interactive Swagger UI available at `/docs` after starting the backend.

### Core Endpoint Groups

| Group | Base Path | Endpoints |
|---|---|---|
| System | `/api/health`, `/api/datasets/status` | 2 |
| Analytics | `/api/analytics/*` | 5 |
| Skills | `/api/skills/*` | 4 |
| Knowledge Graph | `/api/graph` | 2 |
| Forecasting | `/api/forecast/{skill_id}` | 1 |
| Careers | `/api/careers/*` | 6 |
| Student Journey | `/api/student/*` | 5 |
| Opportunity Matcher | `/api/opportunities/match` | 1 |
| Résumé Parser | `/api/resume/*` | 2 |
| Innovative Features | `/api/features/*` | 8 |
| India Market | `/api/india/*` | 7 |
| Market Intelligence | `/api/market/*`, `/api/data-quality/*` | 3 |

---

## 🖥️ Platform Pages

### Student Career Journey (12 pages)

| Page | Route | Description |
|---|---|---|
| Home | `/` | Career search + live autocomplete across 1,016 occupations |
| Dream Career | `/careers/:careerId` | Demand badge, trend chart, Holt-Winters forecast, skill requirements |
| My Skills Profile | `/profile` | Skill builder with Beginner/Intermediate/Advanced proficiency toggles |
| Skill Gap Analyzer | `/gap-analysis` | Coverage donut gauge, priority missing skills, résumé import |
| Learning Roadmap | `/roadmap` | 4-phase interactive roadmap with progress tracking |
| Career Alternatives | `/alternatives` | Jaccard-similarity career mobility with shared/missing skills |
| Career Graph | `/graph` | React Flow radial knowledge graph |
| Opportunity Matcher | `/opportunities` | Live job matching against 1,000+ postings with match % |
| Future Skill Radar | `/future-radar` | Demand velocity early-warning signals |
| Career Simulator | `/simulator` | What-if scenario + stepping-stone career bridges |
| Transferable Skills | `/transferable` | Hidden skill detection + evidence verification |
| Portfolio Projects | `/projects` | AI-generated portfolio project briefs |

### Labor Market & System (8 pages)

| Page | Route | Description |
|---|---|---|
| India Market | `/india` | INR salaries, top Indian careers, city insights |
| Market Dashboard | `/dashboard` | Macro distributions, top skills, growing/declining |
| Skill Intelligence | `/skills` | Paginated skill demand table |
| Emerging Skills | `/emerging` | Skill trend classification |
| Data Explorer | `/system/data` | Dataset provenance and checksums |
| Pipeline Status | `/system/pipeline` | ETL pipeline stage telemetry |
| Model Evaluation | `/system/evaluation` | ML benchmark history |
| Data Quality Admin | `/system/admin` | Market Confidence Index and hygiene metrics |

---

## 🗄️ Database Design

**15 SQLAlchemy ORM tables** in SQLite (swappable to PostgreSQL):

```
skills                   → 8,828+ canonical skill entities (ESCO + O*NET)
occupations              → 1,016 canonical occupations (O*NET + ESCO)
job_postings             → ~1,000 cleaned real job postings
job_skills               → Job↔Skill extraction links with confidence scores
occupation_skills        → O*NET/ESCO occupation↔skill importance mappings
skill_relationships      → Knowledge graph edges (co-occurrence, prerequisite, taxonomy)
skill_demand_observations→ Monthly time-series demand aggregates
forecast_runs            → Model evaluation metadata (MAE, RMSE, MASE per skill)
forecast_results         → Individual forecast points with confidence intervals
student_profiles         → User profiles (target career, experience level)
student_skills           → Skills linked to student profiles with proficiency
skill_recommendations    → Personalized priority-ranked recommendations
model_evaluation_runs    → Benchmark history across model types
pipeline_runs            → ETL/ML pipeline execution telemetry
dataset_sources          → Dataset provenance (SHA-256, row counts, coverage)
```

---

## 📐 Mathematical Formulas

### Weighted Skill Coverage
$$\text{Coverage} = 100 \times \frac{\sum_{s \in \text{Matched}} \alpha_s w_s}{\sum_{s \in \text{Required}} w_s}$$

$\alpha_s = 1.0$ (Intermediate/Advanced), $\alpha_s = 0.6$ (Beginner)

### 4-Factor Priority Score
$$P = 0.35 D_f + 0.25 I_{onet} + 0.25 M_f + 0.15 G_c$$

### Demand Share
$$\text{DemandShare}(s, t) = \frac{\text{skill\_postings}(s, t)}{\text{total\_postings}(t)}$$

### Annualized Growth Rate
$$g = \frac{\hat{\beta}_1 \times 12}{\bar{y}} \times 100\%$$

### MASE (Model vs Naive Benchmark)
$$\text{MASE} = \frac{\text{MAE}_\text{model}}{\text{MAE}_\text{naive}}$$

Values < 1.0 mean the model outperforms naive (last-value) baseline.

---

## 🧪 Automated Testing

55 integration and unit tests covering all major components:

```bash
python -m pytest -v
```

```
backend/tests/test_api.py          → API health, datasets, pipeline
backend/tests/test_analytics.py    → Analytics overview, skills, trends
backend/tests/test_careers.py      → Career search, overview, skills, forecast
backend/tests/test_features.py     → Opportunity matcher, résumé parser,
                                     what-if simulator, early warning
backend/tests/test_etl.py          → ETL pipeline stages
backend/tests/test_forecasting.py  → Model evaluation, MASE, RMSE
backend/tests/test_graph.py        → NetworkX graph construction, centrality
backend/tests/test_nlp.py          → Skill extraction precision/recall

55 passed in ~16 seconds
```

---

## 📚 Project Documentation

Comprehensive documentation is available in the following files:

| Document | Description |
|---|---|
| **[PROJECT_DETAILS.md](./PROJECT_DETAILS.md)** | Complete technical documentation: system architecture, all DS techniques, database schema, API design, model evaluation methodology, mathematical formulas |
| **[.env.example](./.env.example)** | Full configuration reference with all supported environment variables |
| **[requirements.txt](./requirements.txt)** | Python dependency manifest with pinned version ranges |
| **[docker-compose.yml](./docker-compose.yml)** | Container orchestration for backend and frontend |

### Key Statistics

| Metric | Value |
|---|---|
| O\*NET Occupations | 1,016 |
| Canonical Skills | ~8,828 |
| Occupation-Skill Mappings | 31,821 |
| ESCO Skills | 13,960 |
| ESCO Relations | 126,051 |
| spaCy Entity Patterns | ~100,000+ |
| Ingested Job Postings | ~1,000 |
| DB Tables | 15 |
| API Endpoints | 40+ |
| Frontend Pages | 28 |
| Automated Tests | 55 |

---

## 🗺️ The Student Journey Flow

```mermaid
flowchart LR
    A[1. Career Search<br/>1,016 occupations] --> B[2. Market Demand<br/>Holt-Winters Forecast]
    B --> C[3. Profile Setup<br/>or Résumé Import]
    C --> D[4. Skill-Gap Analysis<br/>Weighted Formula]
    D --> E[5. Learning Roadmap<br/>4 Phases]
    D --> F[6. Career Alternatives<br/>Jaccard Matching]
    D --> G[7. Job Opportunities<br/>1,000 Postings]
    D --> H[8. Portfolio Projects<br/>AI-Generated Briefs]
```

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/my-feature`)
3. Run the test suite (`python -m pytest -v`)
4. Commit changes (`git commit -m 'feat: add my feature'`)
5. Push and open a Pull Request

---

## 📄 License

This project is licensed under the **[MIT License](./LICENSE)**.

Labor market taxonomy data:
- **O\*NET** courtesy of the [U.S. Department of Labor](https://www.onetcenter.org/)
- **ESCO** courtesy of the [European Commission](https://esco.ec.europa.eu/)
- Indian salary benchmarks from AmbitionBox, Glassdoor India, LinkedIn India 2024 (public survey data, clearly labeled as estimates)

---

<div align="center">
  <strong>SkillGraph AI</strong> — Data-driven career intelligence for India's next generation of tech professionals.
  <br><br>
  Built with ❤️ using FastAPI · React · NetworkX · spaCy · statsmodels
</div>
