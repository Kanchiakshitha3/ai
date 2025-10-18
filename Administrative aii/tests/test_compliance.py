"""
Test compliance reporting endpoints
"""
import pytest
from datetime import datetime, timedelta
from fastapi.testclient import TestClient


def test_get_report_templates(client: TestClient):
    """Test getting report templates"""
    response = client.get("/compliance/templates")
    assert response.status_code == 200
    
    data = response.json()
    assert "templates" in data
    assert "attendance_summary" in data["templates"]
    assert "grade_distribution" in data["templates"]


def test_generate_attendance_summary(client: TestClient, auth_headers):
    """Test generating attendance summary report"""
    response = client.post(
        "/compliance/reports/attendance-summary",
        params={"course_code": "CS101"},
        headers=auth_headers
    )
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "report_id" in data
    assert "content" in data


def test_generate_grade_distribution(client: TestClient, auth_headers):
    """Test generating grade distribution report"""
    response = client.post(
        "/compliance/reports/grade-distribution",
        params={"course_code": "CS101"},
        headers=auth_headers
    )
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "report_id" in data
    assert "content" in data


def test_generate_department_activity(client: TestClient, auth_headers):
    """Test generating department activity report"""
    response = client.post(
        "/compliance/reports/department-activity",
        params={"days": 30},
        headers=auth_headers
    )
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "report_id" in data
    assert "content" in data


def test_generate_custom_report(client: TestClient, auth_headers):
    """Test generating a custom compliance report"""
    report_data = {
        "report_type": "attendance_summary",
        "title": "Custom Attendance Report",
        "format": "text",
        "parameters": {
            "course_code": "CS101"
        }
    }
    
    response = client.post("/compliance/reports", json=report_data, headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "report_id" in data
    assert data["title"] == report_data["title"]


def test_validate_report_data(client: TestClient, auth_headers):
    """Test validating report data"""
    validation_data = {
        "report_type": "attendance_summary",
        "parameters": {
            "course_code": "CS101"
        }
    }
    
    response = client.post(
        "/compliance/validate",
        params=validation_data,
        headers=auth_headers
    )
    assert response.status_code == 200
    
    data = response.json()
    assert "valid" in data
    assert "missing_required" in data


def test_schedule_report(client: TestClient, auth_headers):
    """Test scheduling a report"""
    schedule_data = {
        "report_type": "attendance_summary",
        "title": "Scheduled Report",
        "due_date": (datetime.now() + timedelta(days=7)).isoformat(),
        "format": "text",
        "parameters": {
            "course_code": "CS101"
        }
    }
    
    response = client.post("/compliance/schedule", json=schedule_data, headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "report_id" in data


def test_list_reports(client: TestClient, auth_headers):
    """Test listing reports"""
    response = client.get("/compliance/reports", headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert "reports" in data
    assert "count" in data


def test_get_report_by_id(client: TestClient, auth_headers, sample_report):
    """Test getting a specific report by ID"""
    response = client.get(f"/compliance/reports/{sample_report.id}", headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == sample_report.id
    assert data["title"] == sample_report.title


def test_submit_report(client: TestClient, auth_headers, sample_report):
    """Test submitting a report"""
    response = client.put(f"/compliance/reports/{sample_report.id}/submit", headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "submitted_date" in data


def test_delete_report(client: TestClient, auth_headers, sample_report):
    """Test deleting a report"""
    response = client.delete(f"/compliance/reports/{sample_report.id}", headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
