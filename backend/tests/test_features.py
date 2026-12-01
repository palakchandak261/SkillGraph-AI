"""
Tests for innovative intelligence features — uses in-memory DB from conftest.py.
"""
import pytest
from fastapi.testclient import TestClient


def test_providers_status(client):
    resp = client.get("/api/providers/status")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 3


def test_providers_test_endpoint(client):
    resp = client.get("/api/providers/test/onet")
    assert resp.status_code == 200
    data = resp.json()
    assert "provider_key" in data
    assert data["provider_key"] == "onet"


def test_early_warning_signals(client):
    resp = client.get("/api/features/early-warning?min_postings=1")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)


def test_career_bridges_not_found(client):
    resp = client.get("/api/features/career-bridges/99999?limit=4")
    assert resp.status_code == 404


def test_simulate_what_if_not_found(client):
    payload = {
        "current_skills": ["Python"],
        "simulated_skills": ["Docker"],
        "target_career_id": 99999,
    }
    resp = client.post("/api/features/what-if", json=payload)
    assert resp.status_code == 404


def test_detect_transferable_skills_empty(client):
    resp = client.post("/api/features/transferable-skills", json=[])
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_evaluate_skill_evidence(client):
    payload = {
        "skill_name": "Python",
        "evidence_type": "github_repo",
        "evidence_text": "Built a scalable FastAPI pipeline in Python with unit tests.",
    }
    resp = client.post("/api/features/evidence", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["skill_name"] == "Python"
    assert data["is_corroborated"] is True
    assert "confidence_score" in data


def test_learning_roi_optimizer_not_found(client):
    payload = {"candidate_skills": ["Python"], "target_career_id": 99999, "weekly_hours": 10}
    resp = client.post("/api/features/roi-optimizer", json=payload)
    assert resp.status_code == 404


def test_project_ideas_generator(client):
    payload = {
        "target_career_title": "Data Scientist",
        "target_skills": ["Python", "Machine Learning", "SQL"],
        "experience_level": "student",
    }
    resp = client.post("/api/features/project-ideas", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 2
    assert "title" in data[0]
    assert "milestones" in data[0]


def test_skill_half_life_not_found(client):
    resp = client.get("/api/features/skill-half-life/99999")
    assert resp.status_code == 404


def test_opportunity_matcher_empty(client):
    payload = {"candidate_skills": [], "min_match_score": 10.0, "limit": 5}
    resp = client.post("/api/opportunities/match", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "total_matched" in data
    assert "matches" in data


def test_resume_parser(client):
    payload = {
        "resume_text": "Engineer with Python, Docker, SQL, Git, and FastAPI experience.",
        "experience_level_hint": "mid_level",
    }
    resp = client.post("/api/resume/parse", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "extracted_skills" in data
    assert "privacy_notice" in data


def test_resume_upload_file(client):
    content = b"Data Scientist with Python, SQL, Machine Learning skills."
    files = {"file": ("resume.txt", content, "text/plain")}
    resp = client.post("/api/resume/upload", files=files)
    assert resp.status_code == 200
    data = resp.json()
    assert "extracted_skills" in data


def test_market_dashboard(client):
    resp = client.get("/api/market/dashboard")
    assert resp.status_code == 200
    data = resp.json()
    assert "total_job_postings" in data
    assert "top_in_demand_skills" in data


def test_data_quality_report(client):
    resp = client.get("/api/data-quality/report")
    assert resp.status_code == 200
    data = resp.json()
    assert "market_confidence_index" in data
    assert "records_audit" in data
