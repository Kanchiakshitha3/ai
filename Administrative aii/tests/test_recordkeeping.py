"""
Test record keeping endpoints
"""
import pytest
from datetime import datetime
from fastapi.testclient import TestClient


def test_create_attendance_record(client: TestClient, auth_headers):
    """Test creating an attendance record"""
    attendance_data = {
        "course_code": "CS101",
        "class_date": datetime.now().isoformat(),
        "student_id": "STU001",
        "student_name": "John Doe",
        "attendance_status": "Present",
        "notes": "On time"
    }
    
    response = client.post("/records/attendance", json=attendance_data, headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "record_id" in data


def test_create_grade_record(client: TestClient, auth_headers):
    """Test creating a grade record"""
    grade_data = {
        "course_code": "CS101",
        "assignment_name": "Midterm Exam",
        "student_id": "STU001",
        "student_name": "John Doe",
        "points_earned": 85.0,
        "points_possible": 100.0,
        "feedback": "Good work, but needs improvement on algorithm design",
        "submitted_date": datetime.now().isoformat()
    }
    
    response = client.post("/records/grades", json=grade_data, headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "record_id" in data


def test_create_communication_record(client: TestClient, auth_headers):
    """Test creating a communication record"""
    comm_data = {
        "communication_type": "Email",
        "recipient_type": "Student",
        "recipient_id": "STU001",
        "recipient_name": "John Doe",
        "subject": "Assignment Feedback",
        "content": "Your assignment was submitted on time and shows good understanding of the concepts.",
        "date_sent": datetime.now().isoformat(),
        "follow_up_required": False
    }
    
    response = client.post("/records/communications", json=comm_data, headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "record_id" in data


def test_get_records(client: TestClient, auth_headers):
    """Test getting records"""
    response = client.get("/records/", headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert "records" in data
    assert "count" in data


def test_get_records_with_filters(client: TestClient, auth_headers):
    """Test getting records with filters"""
    params = {
        "record_type": "attendance",
        "course_code": "CS101",
        "limit": 10
    }
    
    response = client.get("/records/", params=params, headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert "records" in data
    assert "filters" in data


def test_search_records(client: TestClient, auth_headers):
    """Test searching records"""
    search_data = {
        "search_term": "John Doe",
        "record_types": ["attendance", "grade"]
    }
    
    response = client.post("/records/search", json=search_data, headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert "records" in data
    assert "search_term" in data


def test_get_records_summary(client: TestClient, auth_headers):
    """Test getting records summary"""
    response = client.get("/records/summary", headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert "total_records" in data
    assert "record_types" in data


def test_get_record_by_id(client: TestClient, auth_headers, sample_record):
    """Test getting a specific record by ID"""
    response = client.get(f"/records/{sample_record.id}", headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == sample_record.id
    assert data["record_type"] == sample_record.record_type


def test_update_record(client: TestClient, auth_headers, sample_record):
    """Test updating a record"""
    update_data = {
        "record_type": "attendance",
        "title": "Updated Attendance Record",
        "description": "Updated description",
        "course_code": "CS101",
        "student_id": "STU001",
        "record_data": {
            "student_id": "STU001",
            "student_name": "John Doe",
            "attendance_status": "Late",
            "notes": "Updated notes"
        }
    }
    
    response = client.put(f"/records/{sample_record.id}", json=update_data, headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True


def test_delete_record(client: TestClient, auth_headers, sample_record):
    """Test deleting a record"""
    response = client.delete(f"/records/{sample_record.id}", headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
