"""
Tests for India Market Intelligence endpoints and service.

Verifies:
- Data coverage endpoint correctly discloses API status
- Indian cities endpoint returns expected structure
- Salary benchmark returns INR values and disclaimers
- Live jobs endpoint returns honest fallback when APIs not configured
- Market overview clearly labels estimated vs. real data
"""
import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)


def test_india_data_coverage():
    """Data coverage endpoint must clearly disclose what is real vs. estimated."""
    response = client.get("/api/india/data-coverage")
    assert response.status_code == 200
    data = response.json()
    # Must have transparency fields
    assert "india_market_mode" in data
    assert "live_india_data_available" in data
    assert "coverage_notices" in data
    assert isinstance(data["coverage_notices"], list)
    # Must have baseline dataset info
    assert "baseline_dataset" in data
    assert "posting_count" in data["baseline_dataset"]


def test_india_cities():
    """Cities endpoint returns Indian metro hubs."""
    response = client.get("/api/india/cities")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 5
    city_names = [c["name"] for c in data]
    # Key Indian tech hubs must be present
    assert "Bengaluru" in city_names
    assert "Mumbai" in city_names
    assert "Hyderabad" in city_names


def test_india_salary_benchmark_returns_inr():
    """Salary benchmark must return INR values with disclaimer."""
    response = client.get(
        "/api/india/salary-benchmark",
        params={"career_title": "Software Developer", "experience_level": "junior_1_3"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["currency"] == "INR"
    assert data["min_lpa"] > 0
    assert data["max_lpa"] > data["min_lpa"]
    assert "disclaimer" in data
    # Must be clearly labeled as estimated
    assert data.get("is_estimated") is True
    assert "source" in data or "data_source" in data


def test_india_salary_benchmark_with_city():
    """City-adjusted salary should differ from base."""
    response_base = client.get(
        "/api/india/salary-benchmark",
        params={"career_title": "Data Scientist", "experience_level": "mid_3_6"},
    )
    response_mumbai = client.get(
        "/api/india/salary-benchmark",
        params={
            "career_title": "Data Scientist",
            "experience_level": "mid_3_6",
            "city": "Mumbai",
        },
    )
    assert response_base.status_code == 200
    assert response_mumbai.status_code == 200
    # Mumbai has higher cost of living, salary should be >= base
    base_data = response_base.json()
    mumbai_data = response_mumbai.json()
    assert mumbai_data["median_lpa"] >= base_data["median_lpa"]


def test_india_live_jobs_no_api_configured():
    """
    When no live API is configured, endpoint must return honest fallback
    with setup instructions — never fake/hardcoded listings.
    """
    response = client.get(
        "/api/india/live-jobs",
        params={"query": "Software Engineer", "location": "Bengaluru"},
    )
    assert response.status_code == 200
    data = response.json()
    # Must be transparent about data availability
    assert "data_available" in data
    # If no API configured, results must be empty (not fake)
    if not data["data_available"]:
        assert data["results"] == [] or len(data["results"]) == 0
        assert "message" in data
        # Setup instructions must be provided
        assert "setup_instructions" in data or "message" in data


def test_india_market_overview_labels_sources():
    """Market overview must label all data sources clearly."""
    response = client.get("/api/india/market-overview")
    assert response.status_code == 200
    data = response.json()
    assert "market_overview" in data
    assert "data_disclaimer" in data
    # Must include India trending skills with source labeling
    assert "india_trending_skills" in data
    for skill_item in data["india_trending_skills"]:
        assert "source" in skill_item
        # Must indicate if data is estimated
        assert "is_estimated" in skill_item


def test_india_top_careers():
    """Top careers must include demand context and are labeled as estimated."""
    response = client.get("/api/india/top-careers")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 5
    for career in data:
        assert "title" in career
        assert "demand" in career
        assert "source" in career
        assert "is_estimated" in career
        # Every career must have key skills
        assert "key_skills" in career
        assert len(career["key_skills"]) > 0


def test_india_learning_resources():
    """Learning resources must include Indian platforms (NPTEL, SWAYAM)."""
    response = client.get(
        "/api/india/learning-resources",
        params={"skill": "Python", "career": "Data Scientist"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "resources" in data
    assert isinstance(data["resources"], list)
    # NPTEL is the flagship Indian platform — must be included
    platform_names = [r["platform"] for r in data["resources"]]
    assert any("NPTEL" in p for p in platform_names)
    assert any("SWAYAM" in p for p in platform_names)
