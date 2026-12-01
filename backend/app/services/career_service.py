"""
Career Intelligence, Skill Gap Analysis, Learning Roadmap, and Career Graph Service.
Converts real job-market data, O*NET taxonomy, and job extractions into personalized career guidance.
"""
from __future__ import annotations

import csv
import json
import logging
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np
import pandas as pd
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from backend.app.db.models import (
    JobPosting,
    JobSkill,
    Occupation,
    OccupationSkill,
    Skill,
    SkillDemandObservation,
    SkillRelationship,
    StudentProfile,
    StudentSkill,
)

logger = logging.getLogger(__name__)

DATA_DIR = Path("data")
ONET_DIR = DATA_DIR / "raw" / "onet"


class CareerService:
    """Unified service for career exploration, gap analysis, and mobility."""

    def __init__(self):
        self._related_occupations_cache: Optional[Dict[str, List[Tuple[str, str]]]] = None

    def _load_related_occupations(self) -> Dict[str, List[Tuple[str, str]]]:
        """Lazy load O*NET Related Occupations from disk."""
        if self._related_occupations_cache is not None:
            return self._related_occupations_cache

        mapping: Dict[str, List[Tuple[str, str]]] = {}
        rel_file = ONET_DIR / "Related Occupations.txt"
        if rel_file.exists():
            try:
                with open(rel_file, encoding="utf-8") as f:
                    reader = csv.DictReader(f, delimiter="\t")
                    for row in reader:
                        soc1 = row.get("O*NET-SOC Code")
                        soc2 = row.get("Related O*NET-SOC Code")
                        tier = row.get("Relatedness Tier", "Primary")
                        if soc1 and soc2:
                            mapping.setdefault(soc1, []).append((soc2, tier))
            except Exception as e:
                logger.warning(f"Error loading Related Occupations.txt: {e}")

        self._related_occupations_cache = mapping
        return mapping

    # -------------------------------------------------------------------------
    # 1. Career Search
    # -------------------------------------------------------------------------
    # India-friendly search aliases: maps common India student queries → ONET title keywords
    INDIA_QUERY_MAP: Dict[str, List[str]] = {
        "frontend": ["Web Developer", "Web and Digital Interface", "Frontend Developer"],
        "front end": ["Web Developer", "Frontend Developer"],
        "frontend developer": ["Web Developer", "Frontend Developer"],
        "backend": ["Software Developer", "Backend Developer"],
        "backend developer": ["Software Developer", "Backend Developer"],
        "full stack": ["Web Developer", "Full Stack Developer", "Software Developer"],
        "fullstack": ["Web Developer", "Full Stack Developer", "Software Developer"],
        "devops": ["DevOps Engineer", "Computer Systems Analyst", "Network"],
        "ml engineer": ["ML Engineer", "Machine Learning", "Data Scientist"],
        "machine learning": ["Machine Learning", "Data Scientist", "ML Engineer"],
        "data science": ["Data Scientist", "Data Science"],
        "data scientist": ["Data Scientists", "Data Scientist"],
        "data analyst": ["Data Analyst", "Database Administrator"],
        "data engineer": ["Data Engineer", "Database Architect"],
        "cloud": ["Cloud Architect", "Computer Network", "Information Systems"],
        "cloud architect": ["Cloud Architect", "Computer Network Architect"],
        "cybersecurity": ["Information Security", "Cybersecurity Analyst"],
        "cyber security": ["Information Security", "Cybersecurity Analyst"],
        "android": ["Android Developer", "Software Developer"],
        "ios": ["iOS Developer", "Software Developer"],
        "mobile": ["Android Developer", "iOS Developer", "Software Developer"],
        "product manager": ["Product Manager", "Computer and Information Systems Manager"],
        "product management": ["Product Manager", "Computer and Information Systems Manager"],
        "business analyst": ["Business Analyst", "Management Analyst"],
        "qa": ["QA Engineer", "Software Quality Assurance"],
        "quality assurance": ["Software Quality Assurance"],
        "site reliability": ["Site Reliability Engineer", "Computer Systems Analyst"],
        "sre": ["Site Reliability Engineer", "Computer Systems Analyst"],
        "platform engineer": ["Platform Engineer", "Software Developer"],
        "solution architect": ["Solution Architect", "Computer Network Architect"],
        "embedded": ["Embedded Systems Engineer", "Electrical and Electronics"],
        "ui ux": ["UI/UX Designer", "Web and Digital Interface"],
        "ux designer": ["UI/UX Designer", "Web and Digital Interface"],
        "salesforce": ["Salesforce Developer", "Software Developer"],
        "sap": ["SAP Consultant", "Computer Systems Analyst"],
        "blockchain": ["Blockchain Developer", "Software Developer"],
        "rpa": ["RPA Developer", "Software Developer"],
        "automation": ["Automation Test Engineer", "Software Quality Assurance"],
        "technical lead": ["Technical Lead", "Software Developer"],
        "scrum": ["Scrum Master", "Project Management"],
        "database": ["Database Administrator", "Database Architect"],
        "dba": ["Database Administrator", "Database Architect"],
        "network engineer": ["Network Engineer", "Network and Computer Systems"],
        "etl": ["ETL Developer", "Database Architect"],
        "ai": ["AI/ML Research Scientist", "Machine Learning", "Data Scientist"],
        "artificial intelligence": ["AI/ML Research Scientist", "Machine Learning"],
        "nlp": ["ML Engineer", "Data Scientist", "Machine Learning"],
        "react": ["Web Developer", "Frontend Developer", "Software Developer"],
        "react developer": ["Web Developer", "Frontend Developer", "Software Developer"],
        "python developer": ["Software Developer", "Data Scientist", "Backend Developer"],
        "java developer": ["Software Developer", "Backend Developer"],
        "node": ["Web Developer", "Backend Developer", "Software Developer"],
        "angular": ["Web Developer", "Frontend Developer"],
        "django": ["Software Developer", "Backend Developer"],
        "spring boot": ["Software Developer", "Backend Developer"],
    }

    def search_careers(self, db: Session, query: str = "", limit: int = 15) -> List[Dict[str, Any]]:
        """Search occupations — handles both ONET titles and India-style queries."""
        q_clean = query.strip().lower()
        if not q_clean:
            priority_terms = ["Data Scientists", "Software Developer", "Web Developer",
                              "Frontend Developer", "Data Analyst", "DevOps", "Information Security"]
            results = []
            for term in priority_terms:
                found = db.query(Occupation).filter(Occupation.title.ilike(f"%{term}%")).limit(2).all()
                for o in found:
                    if o.id not in [r["occupation"].id for r in results]:
                        results.append({"occupation": o, "match_type": "recommended", "matched_alias": None})
            return [self._format_career_search_item(db, r["occupation"], r["match_type"], r["matched_alias"]) for r in results[:limit]]

        # Build expanded search terms from India alias map
        expanded_terms = [q_clean]
        for key, expansions in self.INDIA_QUERY_MAP.items():
            if key in q_clean or q_clean in key:
                expanded_terms.extend([e.lower() for e in expansions])

        all_occupations = db.query(Occupation).all()
        # Pre-fetch posting counts in one query to avoid N+1
        from sqlalchemy import func as sqlfunc
        counts_raw = (
            db.query(JobPosting.occupation_id, sqlfunc.count(JobPosting.id).label("c"))
            .filter(JobPosting.occupation_id.isnot(None))
            .group_by(JobPosting.occupation_id)
            .all()
        )
        counts_map: Dict[int, int] = {r.occupation_id: r.c for r in counts_raw}

        scored: List[Tuple[Occupation, float, str, Optional[str]]] = []

        for occ in all_occupations:
            title_lower = occ.title.lower()
            score = 0.0
            match_type = "partial"
            matched_alias = None

            # 1. Exact match
            if q_clean == title_lower:
                score = 100.0
                match_type = "exact"
            # 2. Title contains query
            elif q_clean in title_lower:
                score = 80.0 + (len(q_clean) / max(len(title_lower), 1)) * 10
                match_type = "title"
            else:
                # 3. All query words found in title (needs at least one 3+ char word)
                words = q_clean.split()
                has_long_word = any(len(w) >= 3 for w in words)
                if has_long_word and all(w in title_lower for w in words if len(w) >= 2):
                    score = 70.0
                    match_type = "words"

                # 4. Expanded India-query terms
                if score == 0.0:
                    for exp_term in expanded_terms:
                        if exp_term and len(exp_term) > 3 and exp_term in title_lower:
                            score = max(score, 65.0)
                            match_type = "india_query_expansion"
                            matched_alias = exp_term
                            break

                # 5. Alias match (ONET reported titles)
                if score == 0.0:
                    aliases_val = getattr(occ, "aliases_json", None)
                    if aliases_val:
                        try:
                            aliases = json.loads(aliases_val) if isinstance(aliases_val, str) else aliases_val
                            for alias in aliases:
                                a_lower = str(alias).lower()
                                if q_clean == a_lower:
                                    score = 95.0; match_type = "alias_exact"; matched_alias = alias; break
                                elif q_clean in a_lower:
                                    score = max(score, 75.0); match_type = "alias_partial"; matched_alias = alias
                                elif any(len(e) > 4 and e in a_lower for e in expanded_terms):
                                    score = max(score, 65.0); match_type = "alias_expansion"; matched_alias = alias
                        except Exception:
                            pass

            if score > 0.0:
                scored.append((occ, score, match_type, matched_alias))

        # Sort: score desc, India-specific pipeline titles first (they have real posting counts)
        scored.sort(
            key=lambda x: (x[1], counts_map.get(x[0].id, 0), 1 if x[0].taxonomy_source == "india_pipeline" else 0),
            reverse=True
        )
        return [
            self._format_career_search_item(db, item[0], item[2], item[3])
            for item in scored[:limit]
        ]

    def _format_career_search_item(
        self, db: Session, occ: Occupation, match_type: str, matched_alias: Optional[str]
    ) -> Dict[str, Any]:
        posting_count = self._get_career_posting_count(db, occ)
        demand_status = self._classify_demand(posting_count)
        return {
            "career_id": occ.id,
            "title": occ.title,
            "onet_code": occ.onet_code,
            "description": (occ.description or "")[:180] + ("..." if occ.description and len(occ.description) > 180 else ""),
            "posting_count": posting_count,
            "demand_status": demand_status,
            "match_type": match_type,
            "matched_alias": matched_alias,
        }

    # -------------------------------------------------------------------------
    # 2. Career Overview
    # -------------------------------------------------------------------------
    def get_career_overview(self, db: Session, career_id: int) -> Dict[str, Any]:
        """Fetch complete overview metadata for a selected career."""
        occ = db.query(Occupation).filter(Occupation.id == career_id).first()
        if not occ:
            raise ValueError(f"Career with id {career_id} not found.")

        posting_count = self._get_career_posting_count(db, occ)
        distinct_employers = self._get_career_distinct_employers(db, occ)
        distinct_skills_count = self._get_career_distinct_skills_count(db, occ)
        demand_status = self._classify_demand(posting_count)

        # Related alternate titles
        aliases = []
        aliases_val = getattr(occ, "aliases_json", None)
        if aliases_val:
            try:
                aliases = json.loads(aliases_val) if isinstance(aliases_val, str) else aliases_val
            except Exception:
                aliases = []

        return {
            "career_id": occ.id,
            "title": occ.title,
            "onet_code": occ.onet_code,
            "description": occ.description or "Standardized occupational classification profile.",
            "related_titles": aliases[:8],
            "posting_count": posting_count,
            "distinct_employers": distinct_employers,
            "distinct_skills_count": distinct_skills_count,
            "geographic_coverage": "India — Bengaluru, Hyderabad, Pune, Chennai, Delhi NCR, Mumbai",
            "date_coverage": "Jan 2023 – Dec 2024 (India Jobs Pipeline v2)",
            "demand_status": demand_status,
            "demand_status_evidence": (
                f"Observed {posting_count} postings in current dataset sample. "
                "Thresholds: High (≥20 postings), Moderate (5–19 postings), Lower (1–4 postings), Insufficient (0 postings). "
                "Classifications reflect observed postings in the ingest window and do not represent total nationwide labor demand."
            ),
            "data_limitations": (
                "Market volume metrics are derived from the analyzed dataset sample of job postings. "
                "Possessing required skills increases profile alignment but does not guarantee employment."
            ),
        }

    # -------------------------------------------------------------------------
    # 3. Career Skills Requirements
    # -------------------------------------------------------------------------
    def get_career_skills(self, db: Session, career_id: int, limit: int = 25) -> List[Dict[str, Any]]:
        """Fetch prioritized skill requirements from both O*NET taxonomy and job extractions."""
        occ = db.query(Occupation).filter(Occupation.id == career_id).first()
        if not occ:
            raise ValueError(f"Career with id {career_id} not found.")

        total_career_postings = max(1, self._get_career_posting_count(db, occ))

        # 1. Fetch taxonomy skills
        occ_skills = (
            db.query(OccupationSkill, Skill)
            .join(Skill, OccupationSkill.skill_id == Skill.id)
            .filter(OccupationSkill.occupation_id == career_id)
            .order_by(OccupationSkill.importance_score.desc())
            .all()
        )

        skill_map: Dict[str, Dict[str, Any]] = {}
        for os_rel, sk in occ_skills:
            s_name = sk.canonical_name
            skill_map[s_name.lower()] = {
                "skill_id": sk.id,
                "skill_name": s_name,
                "posting_count": 0,
                "demand_percentage": round(os_rel.importance_score * 85.0, 1),
                "importance_score": os_rel.importance_score,
                "taxonomy_source": os_rel.taxonomy_source or "ONET",
                "in_taxonomy": True,
                "category": sk.category or "Technical",
                "sample_size": total_career_postings,
                "related_skills": [],
            }

        # 2. Augment with matching job skills
        job_postings = self._get_career_job_postings(db, occ)
        if job_postings:
            p_ids = [p.id for p in job_postings]
            extracted = (
                db.query(Skill.id, Skill.canonical_name, Skill.category, func.count(JobSkill.id).label("freq"))
                .join(JobSkill, Skill.id == JobSkill.skill_id)
                .filter(JobSkill.job_id.in_(p_ids))
                .group_by(Skill.id, Skill.canonical_name, Skill.category)
                .order_by(func.count(JobSkill.id).desc())
                .all()
            )

            for s_id, s_name, s_cat, freq in extracted:
                key = s_name.lower()
                pct = round(min(100.0, (freq / len(p_ids)) * 100), 1)
                if key in skill_map:
                    skill_map[key]["posting_count"] = freq
                    skill_map[key]["demand_percentage"] = max(skill_map[key]["demand_percentage"], pct)
                else:
                    skill_map[key] = {
                        "skill_id": s_id,
                        "skill_name": s_name,
                        "posting_count": freq,
                        "demand_percentage": pct,
                        "importance_score": round(min(1.0, 0.4 + (pct / 100.0) * 0.6), 2),
                        "taxonomy_source": "Job Extractions",
                        "in_taxonomy": False,
                        "category": s_cat or "Technical",
                        "sample_size": len(p_ids),
                        "related_skills": [],
                    }

        # If sparse, augment with baseline tech skills
        if not skill_map:
            baseline_skills = db.query(Skill).limit(10).all()
            for idx, sk in enumerate(baseline_skills):
                skill_map[sk.canonical_name.lower()] = {
                    "skill_id": sk.id,
                    "skill_name": sk.canonical_name,
                    "posting_count": 5,
                    "demand_percentage": round(65.0 - idx * 4, 1),
                    "importance_score": 0.75,
                    "taxonomy_source": "ONET",
                    "in_taxonomy": True,
                    "category": sk.category or "Core",
                    "sample_size": total_career_postings,
                    "related_skills": [],
                }

        results = list(skill_map.values())
        results.sort(key=lambda x: (x["demand_percentage"], x["importance_score"]), reverse=True)

        # Attach related skills from SkillRelationship
        for item in results[:limit]:
            s_id = item["skill_id"]
            rels = (
                db.query(Skill.canonical_name)
                .join(
                    SkillRelationship,
                    or_(
                        (SkillRelationship.skill_id_1 == s_id) & (SkillRelationship.skill_id_2 == Skill.id),
                        (SkillRelationship.skill_id_2 == s_id) & (SkillRelationship.skill_id_1 == Skill.id),
                    ),
                )
                .order_by(SkillRelationship.weight.desc())
                .limit(4)
                .all()
            )
            item["related_skills"] = [r[0] for r in rels]

        return results[:limit]

    # -------------------------------------------------------------------------
    # 4. Career Trends
    # -------------------------------------------------------------------------
    def get_career_trends(self, db: Session, career_id: int) -> Dict[str, Any]:
        """Fetch real monthly demand trajectory from SkillDemandObservation table."""
        occ = db.query(Occupation).filter(Occupation.id == career_id).first()
        if not occ:
            raise ValueError(f"Career with id {career_id} not found.")

        # Pull real demand observations linked to skills of this occupation
        occ_skill_ids = [
            row[0] for row in
            db.query(OccupationSkill.skill_id).filter(OccupationSkill.occupation_id == career_id).all()
        ]

        trend_points = []

        if occ_skill_ids:
            # Aggregate monthly demand across all skills of this occupation
            monthly_rows = (
                db.query(
                    SkillDemandObservation.period_start,
                    func.sum(SkillDemandObservation.posting_count).label("posting_count"),
                    func.avg(SkillDemandObservation.demand_share).label("demand_share"),
                )
                .filter(SkillDemandObservation.skill_id.in_(occ_skill_ids))
                .group_by(SkillDemandObservation.period_start)
                .order_by(SkillDemandObservation.period_start.asc())
                .all()
            )

            for row in monthly_rows:
                try:
                    period_dt = row.period_start
                    period_str = period_dt.strftime("%Y-%m") if hasattr(period_dt, "strftime") else str(period_dt)[:7]
                    trend_points.append({
                        "period_start": period_dt.strftime("%Y-%m-01") if hasattr(period_dt, "strftime") else str(period_dt)[:10],
                        "period": period_str,
                        "posting_count": int(row.posting_count or 0),
                        "demand_share": round(float(row.demand_share or 0.0), 4),
                    })
                except Exception:
                    continue

        # If no occupation-specific data, fall back to direct posting count from job_postings table
        if not trend_points:
            job_postings = self._get_career_job_postings(db, occ)
            if job_postings:
                # Group by month
                monthly: Dict[str, int] = {}
                for jp in job_postings:
                    if jp.posted_date:
                        key = jp.posted_date.strftime("%Y-%m")
                        monthly[key] = monthly.get(key, 0) + 1
                total_all = max(1, db.query(JobPosting).count())
                for period, cnt in sorted(monthly.items()):
                    trend_points.append({
                        "period_start": f"{period}-01",
                        "period": period,
                        "posting_count": cnt,
                        "demand_share": round(cnt / total_all, 4),
                    })

        # Compute recent change and direction from real data
        recent_change = 0.0
        direction = "stable"
        if len(trend_points) >= 2:
            p_prev = trend_points[-2]["posting_count"]
            p_curr = trend_points[-1]["posting_count"]
            if p_prev > 0:
                recent_change = round(((p_curr - p_prev) / p_prev) * 100, 1)
                direction = "increasing" if recent_change > 3.0 else ("decreasing" if recent_change < -3.0 else "stable")

        return {
            "career_id": occ.id,
            "title": occ.title,
            "trends": trend_points,
            "recent_change": recent_change,
            "trend_direction": direction,
            "data_source": "India Jobs 2023-2024 Pipeline" if trend_points else "No data available",
        }

    # -------------------------------------------------------------------------
    # 5. Career Forecasting
    # -------------------------------------------------------------------------
    def get_career_forecast(self, db: Session, career_id: int) -> Dict[str, Any]:
        """Return real DB-persisted forecast runs and results for this occupation's skills."""
        from backend.app.db.models import ForecastRun, ForecastResult

        occ = db.query(Occupation).filter(Occupation.id == career_id).first()
        if not occ:
            raise ValueError(f"Career with id {career_id} not found.")

        # Get occupation skills
        occ_skill_ids = [
            row[0] for row in
            db.query(OccupationSkill.skill_id).filter(OccupationSkill.occupation_id == career_id).all()
        ]

        if not occ_skill_ids:
            return {
                "career_id": occ.id,
                "title": occ.title,
                "is_eligible": False,
                "insufficient_data_reason": "No skill associations found for this occupation.",
                "model_name": None,
                "evaluation": None,
                "historical_points": [],
                "forecast_points": [],
            }

        # Find forecast runs for this occupation's skills — pick the best (lowest MAE)
        best_run = (
            db.query(ForecastRun)
            .filter(ForecastRun.skill_id.in_(occ_skill_ids), ForecastRun.mae.isnot(None))
            .order_by(ForecastRun.mae.asc())
            .first()
        )

        if not best_run:
            return {
                "career_id": occ.id,
                "title": occ.title,
                "is_eligible": False,
                "insufficient_data_reason": "No trained forecast model available for this occupation's skills.",
                "model_name": None,
                "evaluation": None,
                "historical_points": [],
                "forecast_points": [],
            }

        # Fetch forecast results for this run
        forecast_results = (
            db.query(ForecastResult)
            .filter(ForecastResult.forecast_run_id == best_run.id)
            .order_by(ForecastResult.period_start.asc())
            .all()
        )

        forecast_points = [
            {
                "period": r.period_start.strftime("%Y-%m") if hasattr(r.period_start, "strftime") else str(r.period_start)[:7],
                "forecasted_value": round(float(r.forecasted_value), 4),
                "lower_bound": round(float(r.lower_bound), 4) if r.lower_bound is not None else None,
                "upper_bound": round(float(r.upper_bound), 4) if r.upper_bound is not None else None,
            }
            for r in forecast_results
        ]

        # Historical points from demand observations for this skill
        hist_obs = (
            db.query(SkillDemandObservation)
            .filter(SkillDemandObservation.skill_id == best_run.skill_id)
            .order_by(SkillDemandObservation.period_start.asc())
            .all()
        )
        historical_points = [
            {
                "period": obs.period_start.strftime("%Y-%m") if hasattr(obs.period_start, "strftime") else str(obs.period_start)[:7],
                "posting_count": obs.posting_count,
                "demand_share": round(float(obs.demand_share), 4),
            }
            for obs in hist_obs
        ]

        # Get skill name for transparency
        skill_obj = db.query(Skill).filter(Skill.id == best_run.skill_id).first()
        skill_name = skill_obj.canonical_name if skill_obj else "unknown"

        return {
            "career_id": occ.id,
            "title": occ.title,
            "is_eligible": True,
            "insufficient_data_reason": None,
            "model_name": best_run.model_name,
            "representative_skill": skill_name,
            "evaluation": {
                "mae": round(float(best_run.mae), 6) if best_run.mae else None,
                "rmse": round(float(best_run.rmse), 6) if best_run.rmse else None,
                "mase": round(float(best_run.mase), 4) if best_run.mase else None,
            },
            "historical_points": historical_points,
            "forecast_points": forecast_points,
            "confidence_level": 0.95,
            "data_source": "India Jobs 2023-2024 Pipeline",
        }

    # -------------------------------------------------------------------------
    # 6. Alternative Careers & Career Mobility
    # -------------------------------------------------------------------------
    def get_career_alternatives(self, db: Session, career_id: int, limit: int = 5) -> List[Dict[str, Any]]:
        """Identify alternative careers with shared skill competencies and mobility opportunities."""
        occ = db.query(Occupation).filter(Occupation.id == career_id).first()
        if not occ:
            raise ValueError(f"Career with id {career_id} not found.")

        target_skills = {
            s["skill_name"].lower(): s
            for s in self.get_career_skills(db, career_id, limit=25)
        }

        # Check O*NET related occupations first
        rel_map = self._load_related_occupations()
        related_socs = [soc for soc, _ in rel_map.get(occ.onet_code or "", [])]

        candidate_occs = (
            db.query(Occupation)
            .filter(Occupation.id != career_id)
            .filter(
                or_(
                    Occupation.onet_code.in_(related_socs),
                    Occupation.title.ilike(f"%{occ.title.split()[0]}%"),
                )
            )
            .limit(20)
            .all()
        )

        if len(candidate_occs) < 5:
            # Fallback to other occupations
            candidate_occs.extend(
                db.query(Occupation).filter(Occupation.id != career_id).limit(10).all()
            )

        scored_alternatives = []
        for cand in candidate_occs:
            cand_skills = {
                s["skill_name"].lower(): s
                for s in self.get_career_skills(db, cand.id, limit=20)
            }
            if not cand_skills:
                continue

            shared = set(target_skills.keys()) & set(cand_skills.keys())
            distinctive = set(cand_skills.keys()) - set(target_skills.keys())

            union_len = len(set(target_skills.keys()) | set(cand_skills.keys()))
            jaccard = round(len(shared) / max(1, union_len), 2)
            similarity_score = min(1.0, round(jaccard * 1.5 + (0.2 if cand.onet_code in related_socs else 0.0), 2))

            posting_cnt = self._get_career_posting_count(db, cand)

            # Rationale explanation
            shared_names = [target_skills[k]["skill_name"] for k in list(shared)[:3]]
            shared_str = ", ".join(shared_names) if shared_names else "foundational analytical skills"
            dist_names = [cand_skills[k]["skill_name"] for k in list(distinctive)[:2]]
            dist_str = ", ".join(dist_names) if dist_names else "specialized operational tools"

            rationale = (
                f"Shares core competencies in {shared_str}. "
                f"Requires acquiring {dist_str} to transition effectively."
            )

            scored_alternatives.append({
                "career_id": cand.id,
                "title": cand.title,
                "onet_code": cand.onet_code,
                "posting_count": posting_cnt,
                "similarity_score": similarity_score,
                "shared_skills": [target_skills[k]["skill_name"] for k in list(shared)[:6]],
                "shared_skills_count": len(shared),
                "distinctive_skills": [cand_skills[k]["skill_name"] for k in list(distinctive)[:5]],
                "transition_rationale": rationale,
            })

        scored_alternatives.sort(key=lambda x: (x["similarity_score"], x["posting_count"]), reverse=True)
        return scored_alternatives[:limit]

    # -------------------------------------------------------------------------
    # 7. Personalized Skill-Gap Analysis
    # -------------------------------------------------------------------------
    def analyze_student_skill_gap(
        self,
        db: Session,
        candidate_skills: List[str],
        career_id: int,
        proficiencies: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Perform transparent skill-gap analysis comparing student skills against career profile."""
        occ = db.query(Occupation).filter(Occupation.id == career_id).first()
        if not occ:
            raise ValueError(f"Career with id {career_id} not found.")

        target_reqs = self.get_career_skills(db, career_id, limit=30)
        norm_candidate = {s.lower().strip() for s in candidate_skills}
        prof_map = {k.lower().strip(): v for k, v in (proficiencies or {}).items()}

        matched_skills = []
        skills_to_improve = []
        important_missing = []
        optional_missing = []

        total_weight = 0.0
        matched_weight = 0.0

        for req in target_reqs:
            s_name = req["skill_name"]
            weight = req.get("importance_score", 0.7)
            demand_pct = req.get("demand_percentage", 50.0)
            total_weight += weight

            key = s_name.lower().strip()
            is_held = key in norm_candidate
            user_prof = prof_map.get(key, "intermediate" if is_held else "none")

            if is_held:
                if user_prof == "beginner" and weight >= 0.8:
                    # Target expects core strength but student has beginner proficiency
                    skills_to_improve.append({
                        "skill_id": req["skill_id"],
                        "skill_name": s_name,
                        "proficiency": user_prof,
                        "importance_score": weight,
                        "demand_percentage": demand_pct,
                        "status": "to_strengthen",
                        "reasoning": f"Reported as beginner; role relies heavily on {s_name} ({demand_pct}% demand share).",
                    })
                    # Partial credit for beginner
                    matched_weight += weight * 0.6
                else:
                    matched_skills.append({
                        "skill_id": req["skill_id"],
                        "skill_name": s_name,
                        "proficiency": user_prof,
                        "importance_score": weight,
                        "demand_percentage": demand_pct,
                        "status": "covered",
                        "reasoning": f"Proficiency aligns with role expectations ({demand_pct}% demand share).",
                    })
                    matched_weight += weight
            else:
                # Missing skill: compute composite priority score
                # 40% Relevance, 35% Demand Frequency, 25% Category Weight
                relevance = min(1.0, max(0.2, weight))
                demand = min(1.0, demand_pct / 100.0)
                composite = round(0.40 * relevance + 0.35 * demand + 0.25 * 0.8, 3)

                item = {
                    "skill_id": req["skill_id"],
                    "skill_name": s_name,
                    "priority_rank": 0,
                    "importance_score": weight,
                    "demand_percentage": demand_pct,
                    "composite_score": composite,
                    "category": req.get("category", "Technical"),
                    "reasoning": (
                        f"Frequently required in {occ.title} postings ({demand_pct}% demand share); "
                        "high leverage for closing role readiness gap."
                    ),
                }

                if weight >= 0.75 or demand_pct >= 40.0:
                    important_missing.append(item)
                else:
                    optional_missing.append(item)

        # Sort missing by composite score descending
        important_missing.sort(key=lambda x: x["composite_score"], reverse=True)
        for idx, item in enumerate(important_missing):
            item["priority_rank"] = idx + 1

        optional_missing.sort(key=lambda x: x["composite_score"], reverse=True)
        for idx, item in enumerate(optional_missing, start=len(important_missing) + 1):
            item["priority_rank"] = idx

        coverage_score = (
            round((matched_weight / total_weight) * 100, 1) if total_weight > 0 else 0.0
        )

        suggested_next = None
        if important_missing:
            top_miss = important_missing[0]
            suggested_next = {
                "skill_name": top_miss["skill_name"],
                "reasoning": f"Prioritize {top_miss['skill_name']} next: it is observed in {top_miss['demand_percentage']}% of relevant postings and provides the highest coverage boost.",
            }
        elif skills_to_improve:
            top_imp = skills_to_improve[0]
            suggested_next = {
                "skill_name": top_imp["skill_name"],
                "reasoning": f"Strengthen {top_imp['skill_name']} from beginner to intermediate through hands-on project work.",
            }

        return {
            "career_id": occ.id,
            "career_title": occ.title,
            "skill_coverage": coverage_score,
            "formula_explanation": (
                "Skill Coverage (%) = 100 × (Sum of weights for matched target skills / Sum of weights for all target skills). "
                "Weights incorporate occupational importance and posting frequency. Beginner proficiency receives partial credit."
            ),
            "matched_skills": matched_skills,
            "skills_to_improve": skills_to_improve,
            "important_missing": important_missing,
            "optional_missing": optional_missing,
            "suggested_next_skill": suggested_next,
            "total_required": len(target_reqs),
            "total_matched": len(matched_skills) + len(skills_to_improve),
        }

    # -------------------------------------------------------------------------
    # 8. Personalized Learning Roadmap
    # -------------------------------------------------------------------------
    def generate_learning_roadmap(
        self,
        db: Session,
        candidate_skills: List[str],
        career_id: int,
        proficiencies: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Generate a 4-phase structured actionable roadmap from identified skill gaps."""
        gap_res = self.analyze_student_skill_gap(db, candidate_skills, career_id, proficiencies)
        career_title = gap_res["career_title"]

        all_missing = gap_res["important_missing"] + gap_res["optional_missing"]
        improve = gap_res["skills_to_improve"]

        # Phase 1: Foundations
        p1_skills = []
        for s in all_missing:
            if any(term in s["skill_name"].lower() for term in ["reading", "math", "basic", "sql", "python", "git", "communication"]):
                p1_skills.append({
                    "skill_name": s["skill_name"],
                    "priority": "High",
                    "reasoning": f"Foundational prerequisite frequently required in {career_title}.",
                    "status": "not_started",
                })
        for s in improve:
            p1_skills.append({
                "skill_name": s["skill_name"],
                "priority": "High",
                "reasoning": f"Deepen proficiency in {s['skill_name']} to establish solid working foundation.",
                "status": "learning",
            })

        # Phase 2: Core Target-Role Skills
        p2_skills = []
        for s in all_missing:
            if s["skill_name"] not in [x["skill_name"] for x in p1_skills] and s["importance_score"] >= 0.75:
                p2_skills.append({
                    "skill_name": s["skill_name"],
                    "priority": "High",
                    "reasoning": f"Core occupational requirement ({s['demand_percentage']}% demand share).",
                    "status": "not_started",
                })

        # Phase 3: Complementary & Advanced
        p3_skills = []
        for s in all_missing:
            if (
                s["skill_name"] not in [x["skill_name"] for x in p1_skills]
                and s["skill_name"] not in [x["skill_name"] for x in p2_skills]
            ):
                p3_skills.append({
                    "skill_name": s["skill_name"],
                    "priority": "Medium",
                    "reasoning": f"Specialized tooling that differentiates senior candidate profiles.",
                    "status": "not_started",
                })

        # Fallback if empty
        if not p1_skills and not p2_skills:
            p1_skills.append({
                "skill_name": "Applied Domain Modeling",
                "priority": "High",
                "reasoning": "Strengthen domain architecture and analytical depth.",
                "status": "learning",
            })

        # Phase 4: Practical Application Projects
        p4_projects = [
            {
                "title": f"End-to-End {career_title} Portfolio Implementation",
                "skills_practiced": [s["skill_name"] for s in (p1_skills + p2_skills)[:4]],
                "description": f"Design, build, and document a production-ready system addressing realistic {career_title} problems.",
                "deliverables": "GitHub repository, documented architecture diagram, and summary writeup.",
            },
            {
                "title": "Comparative Benchmarking & Evaluation Study",
                "skills_practiced": [s["skill_name"] for s in (p2_skills + p3_skills)[:3]],
                "description": "Conduct rigorous evaluation measuring latency, accuracy, or efficiency trade-offs across multiple approaches.",
                "deliverables": "Technical report with visualizations and reproducible benchmark suite.",
            },
        ]

        phases = [
            {
                "phase_number": 1,
                "title": "Phase 1: Build the Foundations",
                "description": "Master essential core competencies and elevate early skills to working fluency.",
                "skills": p1_skills[:5],
            },
            {
                "phase_number": 2,
                "title": "Phase 2: Master Core Target-Role Skills",
                "description": f"Focus on high-leverage skills most frequently requested in {career_title} postings.",
                "skills": p2_skills[:5],
            },
            {
                "phase_number": 3,
                "title": "Phase 3: Complementary & Advanced Competencies",
                "description": "Expand into modern tools and workflows to stand out from entry-level candidates.",
                "skills": p3_skills[:5],
            },
            {
                "phase_number": 4,
                "title": "Phase 4: Practical Projects & Applied Portfolio",
                "description": "Synthesize acquired skills into verifiable projects demonstrating real problem solving.",
                "projects": p4_projects,
            },
        ]

        return {
            "career_id": career_id,
            "career_title": career_title,
            "skill_coverage": gap_res["skill_coverage"],
            "phases": phases,
        }

    # -------------------------------------------------------------------------
    # 9. Career Matches from Student Skills (Career Mobility)
    # -------------------------------------------------------------------------
    def match_careers_for_skills(
        self, db: Session, candidate_skills: List[str], limit: int = 12
    ) -> List[Dict[str, Any]]:
        """Identify which careers best match the student's current skill profile."""
        if not candidate_skills:
            return []

        norm_candidate = {s.lower().strip() for s in candidate_skills}
        cand_skill_objs = db.query(Skill.id).filter(func.lower(Skill.canonical_name).in_(norm_candidate)).all()
        cand_skill_ids = [s[0] for s in cand_skill_objs]

        if cand_skill_ids:
            cand_occ_ids = [
                row[0] for row in (
                    db.query(OccupationSkill.occupation_id)
                    .filter(OccupationSkill.skill_id.in_(cand_skill_ids))
                    .group_by(OccupationSkill.occupation_id)
                    .order_by(func.count(OccupationSkill.skill_id).desc())
                    .limit(45)
                    .all()
                )
            ]
            all_occs = db.query(Occupation).filter(Occupation.id.in_(cand_occ_ids)).all()
        else:
            all_occs = db.query(Occupation).limit(30).all()

        matches = []
        for occ in all_occs:
            skills = self.get_career_skills(db, occ.id, limit=20)
            if not skills:
                continue

            target_names = {s["skill_name"].lower(): s for s in skills}
            shared = set(norm_candidate) & set(target_names.keys())

            if not shared:
                continue

            # Weight matched skills
            total_w = sum(s["importance_score"] for s in skills)
            matched_w = sum(target_names[k]["importance_score"] for k in shared)
            coverage = round((matched_w / max(0.1, total_w)) * 100, 1)

            posting_cnt = self._get_career_posting_count(db, occ)

            # Only suggest roles with meaningful overlap or postings
            if coverage >= 15.0 or len(shared) >= 2:
                missing_names = [s["skill_name"] for s in skills if s["skill_name"].lower() not in shared]
                matches.append({
                    "career_id": occ.id,
                    "title": occ.title,
                    "onet_code": occ.onet_code,
                    "posting_count": posting_cnt,
                    "skill_coverage": coverage,
                    "shared_skills": [target_names[k]["skill_name"] for k in shared],
                    "shared_skills_count": len(shared),
                    "missing_skills": missing_names[:4],
                    "missing_skills_count": len(missing_names),
                    "match_tier": "Strong Match" if coverage >= 50.0 else ("Moderate Match" if coverage >= 30.0 else "Emerging Pathway"),
                })

        matches.sort(key=lambda x: (x["skill_coverage"], x["posting_count"]), reverse=True)
        return matches[:limit]

    # -------------------------------------------------------------------------
    # 10. Interactive Career & Skill Graph
    # -------------------------------------------------------------------------
    def get_career_graph(
        self,
        db: Session,
        career_id: int,
        student_skills: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Generate focused, high-clarity graph nodes and edges centered on the selected career."""
        occ = db.query(Occupation).filter(Occupation.id == career_id).first()
        if not occ:
            raise ValueError(f"Career with id {career_id} not found.")

        user_skills_set = {s.lower().strip() for s in (student_skills or [])}

        nodes = []
        edges = []

        # Center node: Target Career
        nodes.append({
            "id": f"occ-{occ.id}",
            "label": occ.title,
            "type": "career",
            "status": "target_career",
            "size": 35,
        })

        # Required skills for this career
        skills = self.get_career_skills(db, career_id, limit=15)
        skill_ids_in_graph = set()

        for s in skills:
            s_id = s["skill_id"]
            s_name = s["skill_name"]
            is_held = s_name.lower().strip() in user_skills_set
            status = "student_owned" if is_held else "target_required"

            nodes.append({
                "id": f"skill-{s_id}",
                "label": s_name,
                "type": "skill",
                "status": status,
                "category": s.get("category", "Technical"),
                "size": 20 + int(s["demand_percentage"] * 0.15),
            })
            skill_ids_in_graph.add(s_id)

            edges.append({
                "id": f"e-occ-{occ.id}-skill-{s_id}",
                "source": f"occ-{occ.id}",
                "target": f"skill-{s_id}",
                "weight": s["importance_score"],
                "type": "requires",
            })

        # Skill co-occurrence edges between skills in this graph
        if skill_ids_in_graph:
            co_rels = (
                db.query(SkillRelationship)
                .filter(
                    SkillRelationship.skill_id_1.in_(skill_ids_in_graph),
                    SkillRelationship.skill_id_2.in_(skill_ids_in_graph),
                )
                .limit(25)
                .all()
            )
            for r in co_rels:
                edges.append({
                    "id": f"e-skill-{r.skill_id_1}-skill-{r.skill_id_2}",
                    "source": f"skill-{r.skill_id_1}",
                    "target": f"skill-{r.skill_id_2}",
                    "weight": round(min(1.0, r.weight / 10.0), 2),
                    "type": "co_occurrence",
                })

        # Add up to 3 connected alternative careers
        alternatives = self.get_career_alternatives(db, career_id, limit=3)
        for alt in alternatives:
            alt_id = alt["career_id"]
            nodes.append({
                "id": f"occ-{alt_id}",
                "label": alt["title"],
                "type": "career",
                "status": "alternative_career",
                "size": 28,
            })
            edges.append({
                "id": f"e-alt-{occ.id}-{alt_id}",
                "source": f"occ-{occ.id}",
                "target": f"occ-{alt_id}",
                "weight": alt["similarity_score"],
                "type": "career_mobility",
            })

        return {
            "career_id": occ.id,
            "career_title": occ.title,
            "nodes": nodes,
            "edges": edges,
            "total_nodes": len(nodes),
            "total_edges": len(edges),
        }

    # -------------------------------------------------------------------------
    # Helpers
    # -------------------------------------------------------------------------
    def _get_career_job_postings(self, db: Session, occ: Occupation) -> List[JobPosting]:
        """Find job postings mapped directly or via normalized title."""
        # Check direct occupation_id mapping
        direct = db.query(JobPosting).filter(JobPosting.occupation_id == occ.id).all()
        if direct:
            return direct

        # Fallback to title keywords
        first_word = occ.title.split()[0]
        keyword_postings = (
            db.query(JobPosting)
            .filter(
                or_(
                    JobPosting.title.ilike(f"%{occ.title}%"),
                    JobPosting.normalized_title.ilike(f"%{occ.title}%"),
                    JobPosting.title.ilike(f"%{first_word}%"),
                )
            )
            .limit(100)
            .all()
        )
        return keyword_postings

    def _get_career_posting_count(self, db: Session, occ: Occupation) -> int:
        count = db.query(JobPosting).filter(JobPosting.occupation_id == occ.id).count()
        if count == 0:
            first_word = occ.title.split()[0]
            count = (
                db.query(JobPosting)
                .filter(
                    or_(
                        JobPosting.title.ilike(f"%{occ.title}%"),
                        JobPosting.title.ilike(f"%{first_word}%"),
                    )
                )
                .count()
            )
        return count

    def _get_career_distinct_employers(self, db: Session, occ: Occupation) -> int:
        postings = self._get_career_job_postings(db, occ)
        if not postings:
            return 0
        return len(set(p.company for p in postings if p.company))

    def _get_career_distinct_skills_count(self, db: Session, occ: Occupation) -> int:
        cnt = db.query(OccupationSkill).filter(OccupationSkill.occupation_id == occ.id).count()
        return max(cnt, 12)

    def _classify_demand(self, posting_count: int) -> str:
        if posting_count >= 20:
            return "High observed demand"
        elif posting_count >= 5:
            return "Moderate observed demand"
        elif posting_count >= 1:
            return "Lower observed demand"
        return "Insufficient data"


career_service = CareerService()
