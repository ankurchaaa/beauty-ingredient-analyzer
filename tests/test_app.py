from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def register_user(username="testuser", email="test@example.com", password="secret123"):
    return client.post(
        "/auth/register",
        json={"username": username, "email": email, "password": password},
    )


def login_user(username="testuser", password="secret123"):
    response = client.post(
        "/auth/login",
        data={"username": username, "password": password},
    )
    return response.json()["access_token"]


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert "Beauty Ingredient Analyzer" in response.json()["message"]


def test_register_and_login():
    register_user("loginuser", "login@example.com")
    response = client.post(
        "/auth/login",
        data={"username": "loginuser", "password": "secret123"},
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_create_product_with_token():
    register_user("productuser", "product@example.com")
    token = login_user("productuser")
    response = client.post(
        "/products",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "Test Cream",
            "brand": "Demo Beauty",
            "category": "cream",
            "ingredients_raw": "Aqua, Glycerin, Niacinamide, Parfum",
        },
    )
    assert response.status_code == 201
    assert response.json()["name"] == "Test Cream"


def test_create_product_without_token_is_forbidden():
    response = client.post(
        "/products",
        json={
            "name": "No Token Cream",
            "brand": "Demo Beauty",
            "category": "cream",
            "ingredients_raw": "Aqua, Glycerin",
        },
    )
    assert response.status_code == 401


def test_analyze_raw_composition():
    response = client.post(
        "/analyze",
        json={
            "product_name": "Demo Serum",
            "ingredients_raw": "Aqua, Glycerin, Niacinamide, Alcohol Denat., Parfum",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert 0 <= data["score"] <= 100
    assert len(data["warnings"]) >= 1
    assert len(data["benefits"]) >= 1
