"""
Tests for India Market Intelligence endpoints — uses in-memory DB from conftest.py.
"""
import pytest
from fastapi.testclient import TestClient


def test_india_data_coverage(client):
    response = client.get("/api/india/data-coverage")
    assert response.status_code == 200
    data = response.json()
    assert "india_market_mode" in data
    assert "live_india_data_available" in data
    assert "coverage_notices" in data
    assert isinstance(data["coverage_notices"], list)


def test_india_cities(client):
    response = client.get("/api/india/cities")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 5
    city_names = [c["name"] for c in data]
    assert "Bengaluru" in city_names
    assert "Mumbai" in city_names
    assert "Hyderabad" in city_names


def test_india_salary_benchmark(client):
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
    assert data.get("is_estimated") is True


def test_india_salary_benchmark_city_adjustment(client):
    base = client.get(
        "/api/india/salary-benchmark",
        params={"career_title": "Data Scientist", "experience_level": "mid_3_6"},
    ).json()
    mumbai = client.get(
        "/api/india/salary-benchmark",
        params={"career_title": "Data Scientist", "experience_level": "mid_3_6", "city": "Mumbai"},
    ).json()
    assert mumbai["median_lpa"] >= base["median_lpa"]


def test_india_live_jobs_no_api(client):
    response = client.get(
        "/api/india/live-jobs",
        params={"query": "Software Engineer", "location": "Bengaluru"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "data_available" in data
    if not data["data_available"]:
        assert len(data.get("results", [])) == 0
        assert "message" in data


def test_india_market_overview(client):
    response = client.get("/api/india/market-overview")
    assert response.status_code == 200
    data = response.json()
    assert "market_overview" in data
    assert "data_disclaimer" in data
    assert "india_trending_skills" in data


def test_india_top_careers(client):
    response = client.get("/api/india/top-careers")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 5
    for career in data:
        assert "title" in career
        assert "demand" in career


def test_india_learning_resources(client):
    response = client.get(
        "/api/india/learning-resources",
        params={"skill": "Python", "career": "Data Scientist"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "resources" in data
    platform_names = [r["platform"] for r in data["resources"]]
    assert any("NPTEL" in p for p in platform_names)
