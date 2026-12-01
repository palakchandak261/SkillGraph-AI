"""
India Market Intelligence Service for SkillGraph AI.

Provides India-specific labor market data:
- Indian city/metro hub mapping and salary benchmarks in INR
- Indian tech company tier classifications
- India-specific career path context (IT sector, GCC, startups, PSU)
- Transparent data coverage indicators showing what is real vs. estimated
- Adzuna India API integration for live Indian job postings

All salary figures are sourced from publicly available salary surveys (Glassdoor India,
AmbitionBox, LinkedIn India Salary Insights) and O*NET equivalent Indian occupational data.
When live API data is unavailable, this is clearly disclosed to the user.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from sqlalchemy import func, or_, desc
from sqlalchemy.orm import Session

from backend.app.core.config import settings
from backend.app.db.models import JobPosting, Skill, Occupation, JobSkill, OccupationSkill

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Indian Labor Market Reference Data
# Data sources: AmbitionBox (2024), Glassdoor India (2024),
# LinkedIn Salary Insights India (2024), NASSCOM Tech Salary Report 2024
# ---------------------------------------------------------------------------

INDIA_CITIES = [
    {"name": "Bengaluru", "state": "Karnataka", "tier": 1, "tech_hub": True, "aliases": ["Bangalore", "BLR"]},
    {"name": "Mumbai", "state": "Maharashtra", "tier": 1, "tech_hub": True, "aliases": ["Bombay", "BOM"]},
    {"name": "Delhi NCR", "state": "Delhi/Haryana/UP", "tier": 1, "tech_hub": True, "aliases": ["Delhi", "Gurugram", "Gurgaon", "Noida", "New Delhi"]},
    {"name": "Hyderabad", "state": "Telangana", "tier": 1, "tech_hub": True, "aliases": ["Cyberabad", "HYD"]},
    {"name": "Pune", "state": "Maharashtra", "tier": 1, "tech_hub": True, "aliases": ["PNQ"]},
    {"name": "Chennai", "state": "Tamil Nadu", "tier": 1, "tech_hub": True, "aliases": ["Madras", "MAA"]},
    {"name": "Kolkata", "state": "West Bengal", "tier": 1, "tech_hub": False, "aliases": ["Calcutta", "CCU"]},
    {"name": "Ahmedabad", "state": "Gujarat", "tier": 2, "tech_hub": True, "aliases": ["AMD"]},
    {"name": "Jaipur", "state": "Rajasthan", "tier": 2, "tech_hub": False, "aliases": ["JAI"]},
    {"name": "Kochi", "state": "Kerala", "tier": 2, "tech_hub": True, "aliases": ["Cochin", "COK"]},
    {"name": "Coimbatore", "state": "Tamil Nadu", "tier": 2, "tech_hub": True, "aliases": ["CBE"]},
    {"name": "Indore", "state": "Madhya Pradesh", "tier": 2, "tech_hub": True, "aliases": ["IDR"]},
    {"name": "Chandigarh", "state": "Punjab/Haryana", "tier": 2, "tech_hub": False, "aliases": ["IXC"]},
    {"name": "Visakhapatnam", "state": "Andhra Pradesh", "tier": 2, "tech_hub": False, "aliases": ["Vizag", "VTZ"]},
    {"name": "Remote / Work from Home", "state": "Pan-India", "tier": 0, "tech_hub": True, "aliases": ["WFH", "Remote", "Hybrid"]},
]

# INR Salary Benchmarks by Role Category and Experience Level
# Source: AmbitionBox 2024, Glassdoor India 2024, LinkedIn Salary Insights
# These are MEDIAN figures from public surveys — not guaranteed individual offer ranges
INDIA_SALARY_BENCHMARKS = {
    "Software Developer": {
        "fresher_0_1": {"min": 300000, "max": 700000, "median": 500000},
        "junior_1_3": {"min": 600000, "max": 1500000, "median": 1000000},
        "mid_3_6": {"min": 1200000, "max": 2500000, "median": 1800000},
        "senior_6_10": {"min": 2000000, "max": 4500000, "median": 3000000},
        "lead_10_plus": {"min": 3500000, "max": 8000000, "median": 5000000},
        "source": "AmbitionBox India 2024, LinkedIn Salary Insights India",
        "last_updated": "2024-01",
    },
    "Data Scientist": {
        "fresher_0_1": {"min": 400000, "max": 900000, "median": 600000},
        "junior_1_3": {"min": 800000, "max": 2000000, "median": 1300000},
        "mid_3_6": {"min": 1500000, "max": 3500000, "median": 2300000},
        "senior_6_10": {"min": 2800000, "max": 6000000, "median": 4000000},
        "lead_10_plus": {"min": 4500000, "max": 12000000, "median": 7000000},
        "source": "Glassdoor India 2024, NASSCOM Salary Survey 2024",
        "last_updated": "2024-01",
    },
    "Machine Learning Engineer": {
        "fresher_0_1": {"min": 450000, "max": 1000000, "median": 650000},
        "junior_1_3": {"min": 900000, "max": 2200000, "median": 1500000},
        "mid_3_6": {"min": 1800000, "max": 4000000, "median": 2700000},
        "senior_6_10": {"min": 3500000, "max": 8000000, "median": 5500000},
        "lead_10_plus": {"min": 6000000, "max": 15000000, "median": 9000000},
        "source": "LinkedIn Salary Insights India 2024",
        "last_updated": "2024-01",
    },
    "DevOps Engineer": {
        "fresher_0_1": {"min": 350000, "max": 800000, "median": 550000},
        "junior_1_3": {"min": 700000, "max": 1800000, "median": 1200000},
        "mid_3_6": {"min": 1400000, "max": 3000000, "median": 2000000},
        "senior_6_10": {"min": 2500000, "max": 5500000, "median": 3800000},
        "lead_10_plus": {"min": 4000000, "max": 9000000, "median": 6000000},
        "source": "AmbitionBox India 2024",
        "last_updated": "2024-01",
    },
    "Product Manager": {
        "fresher_0_1": {"min": 500000, "max": 1200000, "median": 800000},
        "junior_1_3": {"min": 1000000, "max": 2500000, "median": 1700000},
        "mid_3_6": {"min": 2000000, "max": 5000000, "median": 3200000},
        "senior_6_10": {"min": 4000000, "max": 10000000, "median": 6500000},
        "lead_10_plus": {"min": 7000000, "max": 20000000, "median": 12000000},
        "source": "LinkedIn Salary Insights India 2024",
        "last_updated": "2024-01",
    },
    "Data Analyst": {
        "fresher_0_1": {"min": 250000, "max": 600000, "median": 400000},
        "junior_1_3": {"min": 500000, "max": 1200000, "median": 800000},
        "mid_3_6": {"min": 900000, "max": 2000000, "median": 1400000},
        "senior_6_10": {"min": 1600000, "max": 3500000, "median": 2300000},
        "lead_10_plus": {"min": 2800000, "max": 6000000, "median": 4000000},
        "source": "AmbitionBox India 2024, Glassdoor India 2024",
        "last_updated": "2024-01",
    },
    "Full Stack Developer": {
        "fresher_0_1": {"min": 300000, "max": 800000, "median": 500000},
        "junior_1_3": {"min": 700000, "max": 1700000, "median": 1100000},
        "mid_3_6": {"min": 1400000, "max": 3000000, "median": 2000000},
        "senior_6_10": {"min": 2500000, "max": 5500000, "median": 3800000},
        "lead_10_plus": {"min": 4000000, "max": 9000000, "median": 6000000},
        "source": "AmbitionBox India 2024",
        "last_updated": "2024-01",
    },
    "Cybersecurity Analyst": {
        "fresher_0_1": {"min": 300000, "max": 700000, "median": 480000},
        "junior_1_3": {"min": 600000, "max": 1500000, "median": 1000000},
        "mid_3_6": {"min": 1200000, "max": 2800000, "median": 1900000},
        "senior_6_10": {"min": 2200000, "max": 5000000, "median": 3300000},
        "lead_10_plus": {"min": 3500000, "max": 8000000, "median": 5500000},
        "source": "LinkedIn Salary Insights India 2024",
        "last_updated": "2024-01",
    },
    "Cloud Engineer": {
        "fresher_0_1": {"min": 350000, "max": 800000, "median": 550000},
        "junior_1_3": {"min": 700000, "max": 1800000, "median": 1200000},
        "mid_3_6": {"min": 1500000, "max": 3200000, "median": 2200000},
        "senior_6_10": {"min": 2800000, "max": 6000000, "median": 4200000},
        "lead_10_plus": {"min": 4500000, "max": 10000000, "median": 7000000},
        "source": "NASSCOM Salary Survey 2024",
        "last_updated": "2024-01",
    },
    "Business Analyst": {
        "fresher_0_1": {"min": 250000, "max": 600000, "median": 400000},
        "junior_1_3": {"min": 500000, "max": 1300000, "median": 850000},
        "mid_3_6": {"min": 1000000, "max": 2500000, "median": 1700000},
        "senior_6_10": {"min": 2000000, "max": 4500000, "median": 3000000},
        "lead_10_plus": {"min": 3500000, "max": 8000000, "median": 5500000},
        "source": "AmbitionBox India 2024",
        "last_updated": "2024-01",
    },
    "default": {
        "fresher_0_1": {"min": 250000, "max": 600000, "median": 400000},
        "junior_1_3": {"min": 500000, "max": 1200000, "median": 800000},
        "mid_3_6": {"min": 900000, "max": 2000000, "median": 1400000},
        "senior_6_10": {"min": 1600000, "max": 3500000, "median": 2500000},
        "lead_10_plus": {"min": 2800000, "max": 7000000, "median": 4500000},
        "source": "AmbitionBox India 2024, Glassdoor India 2024 (General IT)",
        "last_updated": "2024-01",
    },
}

# Indian IT company tiers (for context in job matching)
INDIA_TECH_COMPANIES = {
    "tier_1_mnc": [
        "Google India", "Microsoft India", "Amazon India", "Meta India", "Apple India",
        "Goldman Sachs India", "JP Morgan India", "Morgan Stanley India", "Citi India",
    ],
    "tier_1_indian_unicorn": [
        "Flipkart", "Zomato", "Swiggy", "Paytm", "PhonePe", "Razorpay", "CRED",
        "Meesho", "Zepto", "Ola", "Rapido", "Nykaa", "Groww", "Zerodha", "Upstox",
        "BrowserStack", "Freshworks", "Zoho",
    ],
    "tier_1_it_services": [
        "TCS", "Infosys", "Wipro", "HCL Technologies", "Tech Mahindra", "LTIMindtree",
        "Cognizant India", "Capgemini India", "Accenture India", "IBM India",
    ],
    "tier_2_product": [
        "PharmEasy", "Cure.fit", "Urban Company", "Lenskart", "Policy Bazaar",
        "Cars24", "OLX India", "Sharechat", "InMobi", "MakeMyTrip", "Naukri",
    ],
    "gcc_captives": [
        "Walmart Global Tech India", "Adobe India", "SAP Labs India", "Oracle India",
        "Cisco India", "Qualcomm India", "Intel India", "Samsung R&D India",
        "PayPal India", "Deutsche Bank India", "HSBC India Technology",
    ],
}

# Indian IT sector employment context
INDIA_SECTOR_CONTEXT = {
    "it_services": {
        "label": "IT Services & BPO",
        "companies": ["TCS", "Infosys", "Wipro", "HCL", "Tech Mahindra"],
        "avg_salary_lpa_fresher": 3.5,
        "growth_trend": "Stable — high volume hiring but automation pressure on entry-level",
        "work_model": "Hybrid preferred; client site rotation common",
    },
    "product_startups": {
        "label": "Product Startups & Unicorns",
        "companies": ["Flipkart", "Zomato", "Razorpay", "CRED", "Meesho"],
        "avg_salary_lpa_fresher": 7.0,
        "growth_trend": "High growth but selective — prioritize DSA + system design",
        "work_model": "In-office culture; Bengaluru / Gurugram concentrated",
    },
    "gcc": {
        "label": "GCC (Global Capability Centres)",
        "companies": ["Walmart Global Tech", "Adobe Labs", "SAP Labs", "Oracle India"],
        "avg_salary_lpa_fresher": 6.0,
        "growth_trend": "Strong growth — India is preferred GCC destination globally",
        "work_model": "Hybrid; stable work-life balance",
    },
    "fintech": {
        "label": "Fintech",
        "companies": ["Paytm", "PhonePe", "Zerodha", "Groww", "Razorpay"],
        "avg_salary_lpa_fresher": 6.5,
        "growth_trend": "High growth — UPI ecosystem expansion driving demand",
        "work_model": "In-office to hybrid; fast-paced culture",
    },
}

# Data coverage transparency config
DATA_COVERAGE_CONFIG = {
    "current_dataset": {
        "name": "LinkedIn/Kaggle Job Postings Sample",
        "geographic_focus": "Primarily US-based postings",
        "india_specific": False,
        "posting_count": 1000,
        "date_range": "Oct 2023 – Jan 2024",
        "note": "This dataset was not originally sourced from Indian job boards. Indian city filters and INR salaries are derived from public salary survey benchmarks, not live Indian job postings.",
    },
    "live_india_sources": {
        "adzuna_india": {
            "name": "Adzuna India API",
            "url": "https://developer.adzuna.com",
            "country_code": "in",
            "configured": bool(settings.ADZUNA_APP_ID and settings.ADZUNA_APP_KEY),
            "provides": "Live Indian job postings with INR salaries, company names, locations",
        },
        "jsearch": {
            "name": "JSearch (RapidAPI) — Google Jobs India",
            "url": "https://rapidapi.com/letscrape-6bfp2779k/api/jsearch",
            "configured": bool(settings.RAPIDAPI_KEY),
            "provides": "Live job aggregation from Google Jobs, LinkedIn India, Glassdoor India",
        },
    },
    "salary_benchmarks": {
        "source": "AmbitionBox India 2024, Glassdoor India 2024, LinkedIn Salary Insights India, NASSCOM Tech Report 2024",
        "methodology": "Median figures from crowdsourced salary surveys across Indian IT sector",
        "limitations": "Figures represent industry medians. Actual offers depend on company tier, location, interview performance, and negotiation.",
        "last_updated": "January 2024",
    },
}


def format_inr(amount: int) -> str:
    """Format amount in Indian number system (lakhs/crores)."""
    if amount >= 10000000:  # 1 crore
        return f"₹{amount / 10000000:.1f}Cr"
    elif amount >= 100000:  # 1 lakh
        return f"₹{amount / 100000:.1f}L"
    else:
        return f"₹{amount:,}"


def format_inr_range(min_val: int, max_val: int) -> str:
    """Format salary range in LPA (Lakhs Per Annum)."""
    min_lpa = round(min_val / 100000, 1)
    max_lpa = round(max_val / 100000, 1)
    return f"₹{min_lpa}L – ₹{max_lpa}L per annum"


class IndiaMarketService:
    """Indian labor market intelligence and context service."""

    def get_cities(self) -> List[Dict[str, Any]]:
        """Return list of major Indian tech hub cities for filtering."""
        return INDIA_CITIES

    def get_data_coverage_status(self) -> Dict[str, Any]:
        """
        Return transparent data coverage status.

        IMPORTANT: This clearly shows users what data is real vs. estimated,
        which APIs are configured vs. absent, and what limitations exist.
        """
        adzuna_configured = bool(settings.ADZUNA_APP_ID and settings.ADZUNA_APP_KEY)
        jsearch_configured = bool(settings.RAPIDAPI_KEY)
        any_live_india_api = adzuna_configured or jsearch_configured

        coverage_items = []

        if not any_live_india_api:
            coverage_items.append({
                "type": "warning",
                "title": "No Live Indian Job API Configured",
                "message": (
                    "Live Indian job postings are not available because Adzuna India "
                    "and JSearch API keys are not configured. The platform is currently "
                    "using an ingested LinkedIn/Kaggle dataset (1,000 postings, primarily "
                    "US-based, Oct 2023 – Jan 2024)."
                ),
                "action": "Configure ADZUNA_APP_ID + ADZUNA_APP_KEY in .env for real Indian jobs",
            })

        coverage_items.append({
            "type": "info",
            "title": "INR Salaries — Survey Benchmarks",
            "message": (
                "Salary ranges shown in INR are median figures from AmbitionBox India 2024, "
                "Glassdoor India 2024, and LinkedIn Salary Insights India — not from live job postings. "
                "Actual offers vary by company tier, location, and negotiation."
            ),
            "source": DATA_COVERAGE_CONFIG["salary_benchmarks"]["source"],
        })

        coverage_items.append({
            "type": "info",
            "title": "Skill & Occupation Taxonomy",
            "message": (
                "Career skills and occupational requirements are based on O*NET 31.0 (US Department of Labor) "
                "and ESCO v1.1.1 (European Commission). These are globally applicable skill frameworks — "
                "not India-specific government classifications (NCS/NSQF). Core technical skills are universal; "
                "domain-specific Indian regulatory or sector knowledge may not be captured."
            ),
        })

        return {
            "india_market_mode": settings.INDIA_MARKET_MODE,
            "live_india_data_available": any_live_india_api,
            "adzuna_india_configured": adzuna_configured,
            "jsearch_configured": jsearch_configured,
            "baseline_dataset": DATA_COVERAGE_CONFIG["current_dataset"],
            "salary_benchmark_source": DATA_COVERAGE_CONFIG["salary_benchmarks"],
            "coverage_notices": coverage_items,
            "show_banner": settings.SHOW_DATA_COVERAGE_BANNER and not any_live_india_api,
        }

    def get_salary_benchmark(
        self,
        career_title: str,
        experience_level: str = "junior_1_3",
        city: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Return INR salary benchmark for a role + experience level.

        Uses public salary survey data — clearly disclosed to user.
        Applies city cost-of-living adjustment for major metros.
        """
        # Match to known benchmark roles
        role_key = "default"
        for key in INDIA_SALARY_BENCHMARKS:
            if key == "default":
                continue
            if key.lower() in career_title.lower() or career_title.lower() in key.lower():
                role_key = key
                break

        benchmarks = INDIA_SALARY_BENCHMARKS[role_key]
        exp_data = benchmarks.get(experience_level, benchmarks.get("junior_1_3", {}))

        # City multiplier for cost-of-living/demand adjustment
        city_multipliers = {
            "Bengaluru": 1.15,
            "Mumbai": 1.20,
            "Delhi NCR": 1.10,
            "Hyderabad": 1.05,
            "Pune": 1.00,
            "Chennai": 1.00,
            "default": 0.90,
        }
        multiplier = 1.0
        if city:
            for city_name, mult in city_multipliers.items():
                if city_name.lower() in city.lower():
                    multiplier = mult
                    break
            else:
                multiplier = city_multipliers["default"]

        min_sal = int(exp_data.get("min", 300000) * multiplier)
        max_sal = int(exp_data.get("max", 800000) * multiplier)
        median_sal = int(exp_data.get("median", 500000) * multiplier)

        return {
            "career_title": career_title,
            "experience_level": experience_level,
            "city": city or "Pan-India",
            "currency": "INR",
            "min_lpa": round(min_sal / 100000, 1),
            "max_lpa": round(max_sal / 100000, 1),
            "median_lpa": round(median_sal / 100000, 1),
            "min_inr": min_sal,
            "max_inr": max_sal,
            "median_inr": median_sal,
            "formatted_range": format_inr_range(min_sal, max_sal),
            "formatted_median": format_inr(median_sal),
            "city_adjustment_applied": multiplier != 1.0,
            "data_source": benchmarks.get("source", "AmbitionBox India 2024"),
            "last_updated": benchmarks.get("last_updated", "2024-01"),
            "disclaimer": (
                "These are median figures from public salary surveys. "
                "Actual offers depend on company tier, interview performance, "
                "and individual negotiation. Not a guaranteed salary range."
            ),
            "is_estimated": True,
            "estimation_basis": "Public salary survey median — not from live job postings",
        }

    def get_india_market_overview(self, db: Session) -> Dict[str, Any]:
        """
        Return India-specific market overview with transparent data sourcing.

        Combines O*NET taxonomy data (which is real) with survey-based
        Indian context. Clearly labels what is from which source.
        """
        # Real data from DB
        total_skills = db.query(Skill).count()
        total_occupations = db.query(Occupation).count()
        total_postings = db.query(JobPosting).count()

        # Top skills from actual DB
        top_skills_query = (
            db.query(
                Skill.canonical_name,
                Skill.category,
                func.count(JobSkill.id).label("cnt"),
            )
            .join(JobSkill, Skill.id == JobSkill.skill_id)
            .group_by(Skill.id)
            .order_by(desc("cnt"))
            .limit(10)
            .all()
        )

        top_skills = [
            {
                "skill_name": row[0],
                "category": row[1] or "Technical",
                "posting_count": row[2],
                "data_source": "O*NET Taxonomy + Ingested Postings",
            }
            for row in top_skills_query
        ]

        # India-specific context (survey-based, clearly labeled)
        india_trending_skills = [
            {"skill": "Generative AI / LLMs", "trend": "🚀 Surging", "source": "NASSCOM AI Report 2024", "is_estimated": True},
            {"skill": "React.js / Next.js", "trend": "📈 High Demand", "source": "Naukri.com Skills Report 2024", "is_estimated": True},
            {"skill": "Python", "trend": "📈 High Demand", "source": "NASSCOM Tech Survey 2024", "is_estimated": True},
            {"skill": "AWS / Azure", "trend": "📈 High Demand", "source": "LinkedIn India Skills 2024", "is_estimated": True},
            {"skill": "Data Engineering", "trend": "🚀 Surging", "source": "Analytics India Mag 2024", "is_estimated": True},
            {"skill": "DevOps / Kubernetes", "trend": "📈 High Demand", "source": "NASSCOM Tech Survey 2024", "is_estimated": True},
            {"skill": "Flutter / Dart", "trend": "📊 Growing", "source": "Stack Overflow Survey India 2024", "is_estimated": True},
            {"skill": "Rust", "trend": "📊 Emerging", "source": "JetBrains Developer Survey 2024", "is_estimated": True},
        ]

        # Indian tech sector employment context
        sector_snapshot = {
            "total_it_employees_india": "5.4 million",
            "source": "NASSCOM Annual Report 2024",
            "is_estimated": True,
            "note": "NASSCOM reports approximate figure — not independently verified by this platform",
            "top_hiring_cities": ["Bengaluru", "Hyderabad", "Pune", "Delhi NCR", "Chennai"],
            "fastest_growing_roles": [
                {"role": "AI/ML Engineer", "growth": "+35%", "source": "LinkedIn India 2024"},
                {"role": "Data Engineer", "growth": "+28%", "source": "NASSCOM 2024"},
                {"role": "Cloud Architect", "growth": "+24%", "source": "LinkedIn India 2024"},
                {"role": "Full Stack Developer", "growth": "+18%", "source": "Naukri.com 2024"},
                {"role": "DevOps Engineer", "growth": "+22%", "source": "NASSCOM 2024"},
            ],
        }

        coverage_status = self.get_data_coverage_status()

        return {
            "market_overview": {
                "total_skills_in_taxonomy": total_skills,
                "total_occupations": total_occupations,
                "ingested_postings": total_postings,
                "postings_data_source": DATA_COVERAGE_CONFIG["current_dataset"]["name"],
                "postings_geographic_focus": DATA_COVERAGE_CONFIG["current_dataset"]["geographic_focus"],
                "postings_india_specific": DATA_COVERAGE_CONFIG["current_dataset"]["india_specific"],
            },
            "top_skills_from_postings": top_skills,
            "india_trending_skills": india_trending_skills,
            "sector_snapshot": sector_snapshot,
            "salary_benchmark_note": DATA_COVERAGE_CONFIG["salary_benchmarks"]["source"],
            "coverage_status": coverage_status,
            "data_disclaimer": (
                "India-specific market statistics (trending skills, sector employment figures, "
                "INR salary ranges) are sourced from publicly available industry reports "
                "(NASSCOM, Glassdoor India, AmbitionBox, LinkedIn India). They represent "
                "industry estimates and are clearly labeled as such. Skill-to-occupation "
                "mappings use O*NET 31.0, an authoritative global standard."
            ),
        }

    def search_live_india_jobs(
        self,
        query: str,
        location: str = "",
        experience_level: str = "",
        limit: int = 10,
    ) -> Dict[str, Any]:
        """
        Attempt to fetch live Indian job postings from configured APIs.

        Returns real data if API keys are configured.
        Returns honest fallback message if not configured.
        Never returns fake/hardcoded job listings.
        """
        adzuna_configured = bool(settings.ADZUNA_APP_ID and settings.ADZUNA_APP_KEY)
        jsearch_configured = bool(settings.RAPIDAPI_KEY)

        if adzuna_configured:
            return self._fetch_adzuna_india_jobs(query, location, limit)
        elif jsearch_configured:
            return self._fetch_jsearch_india_jobs(query, location, limit)
        else:
            return {
                "results": [],
                "total": 0,
                "source": "No Live API",
                "data_available": False,
                "message": (
                    "Live Indian job postings require Adzuna India API keys "
                    "(ADZUNA_APP_ID + ADZUNA_APP_KEY) or JSearch RapidAPI key (RAPIDAPI_KEY). "
                    "Neither is currently configured. Please add API keys to your .env file "
                    "to enable real Indian job listings. See .env.example for setup instructions."
                ),
                "setup_instructions": {
                    "adzuna": "Register free at https://developer.adzuna.com — provides Indian job postings with INR salaries",
                    "jsearch": "Subscribe at https://rapidapi.com/letscrape-6bfp2779k/api/jsearch — aggregates Google Jobs India",
                },
            }

    def _fetch_adzuna_india_jobs(self, query: str, location: str, limit: int) -> Dict[str, Any]:
        """Fetch real Indian jobs from Adzuna India API."""
        import requests
        try:
            params = {
                "app_id": settings.ADZUNA_APP_ID,
                "app_key": settings.ADZUNA_APP_KEY,
                "results_per_page": min(limit, 50),
                "what": query,
                "content-type": "application/json",
            }
            if location:
                params["where"] = location

            resp = requests.get(
                "https://api.adzuna.com/v1/api/jobs/in/search/1",
                params=params,
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()

            jobs = []
            for item in data.get("results", []):
                sal_min = item.get("salary_min")
                sal_max = item.get("salary_max")
                # Adzuna India reports salaries in INR annually
                salary_str = None
                if sal_min and sal_max:
                    salary_str = format_inr_range(int(sal_min), int(sal_max))
                elif sal_min:
                    salary_str = f"From {format_inr(int(sal_min))}"

                jobs.append({
                    "id": str(item.get("id", "")),
                    "title": item.get("title", ""),
                    "company": item.get("company", {}).get("display_name", ""),
                    "location": item.get("location", {}).get("display_name", ""),
                    "description": (item.get("description", "") or "")[:300],
                    "salary_inr": salary_str,
                    "salary_min_inr": sal_min,
                    "salary_max_inr": sal_max,
                    "posted_date": item.get("created", ""),
                    "url": item.get("redirect_url", ""),
                    "source": "Adzuna India (Live)",
                    "is_live_data": True,
                })

            return {
                "results": jobs,
                "total": data.get("count", len(jobs)),
                "source": "Adzuna India API (Live Data)",
                "data_available": True,
                "fetched_at": datetime.utcnow().isoformat(),
            }
        except Exception as e:
            logger.error(f"Adzuna India fetch failed: {e}")
            return {
                "results": [],
                "total": 0,
                "source": "Adzuna India API (Error)",
                "data_available": False,
                "error": str(e),
                "message": f"Adzuna India API request failed: {e}. Check your API keys.",
            }

    def _fetch_jsearch_india_jobs(self, query: str, location: str, limit: int) -> Dict[str, Any]:
        """Fetch real Indian jobs from JSearch RapidAPI."""
        import requests
        try:
            search_query = f"{query} in India"
            if location:
                search_query = f"{query} in {location}, India"

            headers = {
                "X-RapidAPI-Key": settings.RAPIDAPI_KEY,
                "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
            }
            params = {
                "query": search_query,
                "num_pages": "1",
                "page": "1",
            }
            resp = requests.get(
                "https://jsearch.p.rapidapi.com/search",
                headers=headers,
                params=params,
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()

            jobs = []
            for item in (data.get("data", []))[:limit]:
                sal_min = item.get("job_min_salary")
                sal_max = item.get("job_max_salary")
                salary_str = None
                if sal_min and sal_max:
                    salary_str = format_inr_range(int(sal_min), int(sal_max))

                jobs.append({
                    "id": item.get("job_id", ""),
                    "title": item.get("job_title", ""),
                    "company": item.get("employer_name", ""),
                    "location": f"{item.get('job_city', '')}, {item.get('job_state', '')}, India".strip(", "),
                    "description": (item.get("job_description", "") or "")[:300],
                    "salary_inr": salary_str,
                    "salary_min_inr": sal_min,
                    "salary_max_inr": sal_max,
                    "posted_date": item.get("job_posted_at_datetime_utc", ""),
                    "url": item.get("job_apply_link", ""),
                    "source": "JSearch / Google Jobs India (Live)",
                    "is_live_data": True,
                })

            return {
                "results": jobs,
                "total": len(jobs),
                "source": "JSearch via RapidAPI (Live Data)",
                "data_available": True,
                "fetched_at": datetime.utcnow().isoformat(),
            }
        except Exception as e:
            logger.error(f"JSearch fetch failed: {e}")
            return {
                "results": [],
                "total": 0,
                "source": "JSearch API (Error)",
                "data_available": False,
                "error": str(e),
                "message": f"JSearch API request failed: {e}. Check your RAPIDAPI_KEY.",
            }

    def get_top_india_careers(self) -> List[Dict[str, Any]]:
        """
        Return top career paths relevant to Indian job seekers.
        Source: NASSCOM, LinkedIn India, Naukri.com reports 2024.
        Clearly labeled as survey-based estimates.
        """
        return [
            {
                "title": "Software Developer / Engineer",
                "demand": "Very High",
                "avg_package_lpa": "6–25 LPA",
                "top_companies": ["TCS", "Infosys", "Flipkart", "Amazon India", "Google India"],
                "key_skills": ["Python", "Java", "JavaScript", "React", "SQL"],
                "source": "NASSCOM Tech Report 2024",
                "is_estimated": True,
            },
            {
                "title": "Data Scientist / ML Engineer",
                "demand": "High",
                "avg_package_lpa": "8–35 LPA",
                "top_companies": ["Flipkart", "Walmart Global Tech", "Amazon India", "Microsoft India", "Mu Sigma"],
                "key_skills": ["Python", "Machine Learning", "SQL", "TensorFlow", "Statistics"],
                "source": "Analytics India Magazine 2024",
                "is_estimated": True,
            },
            {
                "title": "Full Stack Developer",
                "demand": "Very High",
                "avg_package_lpa": "5–20 LPA",
                "top_companies": ["Zomato", "CRED", "Razorpay", "PhonePe", "Urban Company"],
                "key_skills": ["React.js", "Node.js", "MongoDB", "PostgreSQL", "AWS"],
                "source": "Naukri.com Skills Report 2024",
                "is_estimated": True,
            },
            {
                "title": "DevOps / Cloud Engineer",
                "demand": "High",
                "avg_package_lpa": "7–28 LPA",
                "top_companies": ["Infosys", "HCL", "Accenture India", "Wipro", "SAP Labs India"],
                "key_skills": ["AWS", "Docker", "Kubernetes", "Terraform", "CI/CD"],
                "source": "LinkedIn India Skills Insights 2024",
                "is_estimated": True,
            },
            {
                "title": "Product Manager",
                "demand": "Moderate-High",
                "avg_package_lpa": "12–50 LPA",
                "top_companies": ["Flipkart", "Zomato", "Paytm", "Swiggy", "Ola"],
                "key_skills": ["Product Strategy", "Agile", "Data Analysis", "SQL", "User Research"],
                "source": "LinkedIn India 2024",
                "is_estimated": True,
            },
            {
                "title": "Cybersecurity Analyst",
                "demand": "Growing",
                "avg_package_lpa": "5–22 LPA",
                "top_companies": ["IBM India", "Wipro", "HCL", "TCS Cyber", "KPMG India"],
                "key_skills": ["Network Security", "SIEM", "Ethical Hacking", "VAPT", "ISO 27001"],
                "source": "NASSCOM Cybersecurity Report 2024",
                "is_estimated": True,
            },
            {
                "title": "Data / Business Analyst",
                "demand": "High",
                "avg_package_lpa": "4–18 LPA",
                "top_companies": ["Deloitte India", "EY India", "Capgemini India", "Accenture India", "Amazon India"],
                "key_skills": ["SQL", "Excel", "Power BI", "Tableau", "Python"],
                "source": "AmbitionBox India 2024",
                "is_estimated": True,
            },
            {
                "title": "AI / Generative AI Engineer",
                "demand": "Surging",
                "avg_package_lpa": "12–45 LPA",
                "top_companies": ["Microsoft India", "Google India", "Amazon India", "Adobe India", "Infosys AI Labs"],
                "key_skills": ["Python", "LangChain", "OpenAI API", "PyTorch", "RAG / Vector DBs"],
                "source": "NASSCOM AI Jobs India 2024",
                "is_estimated": True,
            },
        ]

    def get_india_learning_resources(self, skill_name: str, career_title: str = "") -> Dict[str, Any]:
        """
        Return relevant Indian learning resources for a skill.
        Sources: NPTEL, SWAYAM, Coursera India, edX, official documentation.
        These are real, publicly available platforms.
        """
        # Base resources available to all Indian learners
        base_resources = [
            {
                "platform": "NPTEL (IITs / IISc)",
                "url": "https://nptel.ac.in",
                "type": "Free University Courses",
                "india_specific": True,
                "note": "Free courses by IIT/IISc professors with certificate exams; widely recognized in Indian industry",
            },
            {
                "platform": "SWAYAM",
                "url": "https://swayam.gov.in",
                "type": "Free Government Platform",
                "india_specific": True,
                "note": "Government of India's national e-learning platform; free courses with university credit transfer",
            },
            {
                "platform": "Coursera",
                "url": "https://www.coursera.org",
                "type": "MOOCs (Paid/Audit Free)",
                "india_specific": False,
                "note": "Financial aid available for Indian students; audit option free",
            },
        ]

        # Skill-specific resource hints
        skill_lower = skill_name.lower()
        specific_resources = []

        if any(kw in skill_lower for kw in ["python", "data science", "machine learning", "ai"]):
            specific_resources.append({
                "platform": "Great Learning / Intellipaat",
                "url": "https://www.greatlearning.in",
                "type": "Indian EdTech (Paid)",
                "india_specific": True,
                "note": "Popular Indian EdTech with placement assistance",
            })

        if any(kw in skill_lower for kw in ["react", "javascript", "node", "web", "frontend", "backend"]):
            specific_resources.append({
                "platform": "FreeCodeCamp / The Odin Project",
                "url": "https://www.freecodecamp.org",
                "type": "Free Coding Platform",
                "india_specific": False,
                "note": "Best free resource for web development; community on Discord/Reddit",
            })

        if any(kw in skill_lower for kw in ["aws", "azure", "cloud", "devops", "kubernetes"]):
            specific_resources.append({
                "platform": "AWS Training India / Microsoft Learn",
                "url": "https://aws.amazon.com/training/",
                "type": "Official Vendor Training (Free)",
                "india_specific": False,
                "note": "Official certifications from AWS/Azure are highly valued in Indian IT market",
            })

        if any(kw in skill_lower for kw in ["data analyst", "power bi", "tableau", "excel", "sql"]):
            specific_resources.append({
                "platform": "Analytics Vidhya",
                "url": "https://www.analyticsvidhya.com",
                "type": "Indian Data Science Community",
                "india_specific": True,
                "note": "India's largest data science community; free and paid courses with India-specific datasets",
            })

        return {
            "skill": skill_name,
            "career_context": career_title,
            "resources": base_resources + specific_resources,
            "note": "Resource links are to public platforms. SkillGraph AI is not affiliated with or sponsored by any platform listed.",
        }


india_market_service = IndiaMarketService()
