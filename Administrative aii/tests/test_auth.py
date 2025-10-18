"""
Test authentication endpoints
"""
import pytest
from fastapi.testclient import TestClient


def test_register_educator(client: TestClient, db_session):
    """Test educator registration"""
    educator_data = {
        "email": "neweducator@university.edu",
        "name": "New Educator",
        "department": "Mathematics",
        "position": "Professor",
        "password": "newpassword123"
    }
    
    response = client.post("/auth/register", json=educator_data)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert data["email"] == educator_data["email"]


def test_register_duplicate_email(client: TestClient, test_educator):
    """Test registration with duplicate email"""
    educator_data = {
        "email": test_educator.email,
        "name": "Duplicate Educator",
        "department": "Physics",
        "position": "Professor",
        "password": "password123"
    }
    
    response = client.post("/auth/register", json=educator_data)
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"]


def test_login_success(client: TestClient, test_educator):
    """Test successful login"""
    login_data = {
        "username": test_educator.email,
        "password": "testpassword"
    }
    
    response = client.post("/auth/login", data=login_data)
    assert response.status_code == 200
    
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_invalid_credentials(client: TestClient, test_educator):
    """Test login with invalid credentials"""
    login_data = {
        "username": test_educator.email,
        "password": "wrongpassword"
    }
    
    response = client.post("/auth/login", data=login_data)
    assert response.status_code == 401
    assert "Incorrect email or password" in response.json()["detail"]


def test_get_current_educator(client: TestClient, auth_headers):
    """Test getting current educator info"""
    response = client.get("/auth/me", headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert "email" in data
    assert "name" in data
    assert "department" in data
    assert "position" in data


def test_get_current_educator_unauthorized(client: TestClient):
    """Test getting current educator info without authentication"""
    response = client.get("/auth/me")
    assert response.status_code == 403


def test_update_educator_info(client: TestClient, auth_headers):
    """Test updating educator information"""
    update_data = {
        "name": "Updated Name",
        "department": "Updated Department"
    }
    
    response = client.put("/auth/me", params=update_data, headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
