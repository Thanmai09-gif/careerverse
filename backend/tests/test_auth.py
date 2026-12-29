"""API tests for health check, authentication, RBAC, and student profiles."""

from fastapi.testclient import TestClient


def _register_sample_student(client: TestClient, email: str = "asha@example.com") -> dict:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "full_name": "Asha Rao",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_health_check_ok(client: TestClient):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"
    assert "X-Process-Time-Ms" in res.headers


def test_register_and_login_flow(client: TestClient):
    reg = _register_sample_student(client, "Asha@Example.com")
    assert reg["token_type"] == "bearer"
    assert reg["user"]["email"] == "asha@example.com"  # normalized
    assert reg["user"]["role"] == "student"
    assert "password_hash" not in reg["user"]

    # Duplicate registration must return 409 Conflict.
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "asha@example.com",
            "password": "AnotherPassword123!",
            "full_name": "Asha Clone",
        },
    )
    assert dup.status_code == 409

    # Wrong password returns 401.
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "asha@example.com", "password": "wrong"},
    )
    assert bad_login.status_code == 401

    # Valid login issues working JWT.
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "asha@example.com", "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["full_name"] == "Asha Rao"


def test_protected_routes_reject_missing_or_invalid_jwt(client: TestClient):
    assert client.get("/api/v1/auth/me").status_code == 401
    bad_headers = {"Authorization": "Bearer not-a-real-jwt"}
    assert client.get("/api/v1/auth/me", headers=bad_headers).status_code == 401


def test_student_cannot_access_admin_route(client: TestClient):
    reg = _register_sample_student(client, "student1@example.com")
    headers = {"Authorization": f"Bearer {reg['access_token']}"}
    res = client.get("/api/v1/auth/admin-check", headers=headers)
    assert res.status_code == 403


def test_cors_preflight_allows_localhost_origin(client: TestClient):
    res = client.options(
        "/api/v1/auth/register",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert res.status_code == 200
    assert res.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_student_profile_update_and_education_record(client: TestClient):
    reg = _register_sample_student(client, "profile@example.com")
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    update = client.put(
        "/api/v1/students/me/profile",
        headers=headers,
        json={
            "career_goal": "Data Scientist",
            "bio": "B.Tech CSE (Data Science) student passionate about ML.",
            "programming_languages": ["Python", "SQL", " Python "],  # deduplicated
            "preferred_industries": ["Analytics", "SaaS"],
            "preferred_locations": ["Hyderabad", "Bengaluru"],
        },
    )
    assert update.status_code == 200, update.text
    profile = update.json()
    assert profile["programming_languages"] == ["Python", "SQL"]
    assert profile["profile_completion_pct"] > 50

    edu = client.post(
        "/api/v1/students/me/education",
        headers=headers,
        json={
            "degree": "B.Tech",
            "branch": "CSE (Data Science)",
            "institution": "Sample Institute of Technology",
            "gpa_value": 8.6,
            "gpa_scale": 10.0,
            "graduation_year": 2027,
        },
    )
    assert edu.status_code == 201, edu.text

    # Invalid GPA > scale must be rejected with 422.
    bad_edu = client.post(
        "/api/v1/students/me/education",
        headers=headers,
        json={
            "degree": "B.Tech",
            "branch": "CSE",
            "institution": "Sample",
            "gpa_value": 11.0,
            "gpa_scale": 10.0,
            "graduation_year": 2027,
        },
    )
    assert bad_edu.status_code == 422

    fetched = client.get("/api/v1/students/me/profile", headers=headers)
    assert fetched.status_code == 200
    assert len(fetched.json()["education_records"]) == 1
