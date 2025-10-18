"""
Test workflow endpoints
"""
import pytest
from datetime import datetime, timedelta
from fastapi.testclient import TestClient


def test_meeting_scheduling_workflow(client: TestClient, auth_headers):
    """Test meeting scheduling workflow"""
    workflow_data = {
        "title": "Team Meeting",
        "description": "Weekly team sync meeting",
        "start_time": (datetime.now() + timedelta(hours=1)).isoformat(),
        "duration_minutes": 60,
        "location": "Conference Room A",
        "meeting_type": "department_meeting",
        "attendees": ["colleague1@university.edu", "colleague2@university.edu"]
    }
    
    response = client.post("/workflows/meeting-scheduling", json=workflow_data, headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "workflow_id" in data
    assert data["workflow_name"] == "meeting_scheduling"


def test_attendance_tracking_workflow(client: TestClient, auth_headers):
    """Test attendance tracking workflow"""
    workflow_data = {
        "course_code": "CS101",
        "class_date": datetime.now().isoformat(),
        "attendance_records": [
            {
                "student_id": "STU001",
                "student_name": "John Doe",
                "attendance_status": "Present"
            },
            {
                "student_id": "STU002",
                "student_name": "Jane Smith",
                "attendance_status": "Absent"
            }
        ]
    }
    
    response = client.post("/workflows/attendance-tracking", json=workflow_data, headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "workflow_id" in data
    assert data["workflow_name"] == "attendance_tracking"


def test_grade_entry_workflow(client: TestClient, auth_headers):
    """Test grade entry workflow"""
    workflow_data = {
        "course_code": "CS101",
        "assignment_name": "Midterm Exam",
        "grade_records": [
            {
                "student_id": "STU001",
                "student_name": "John Doe",
                "points_earned": 85.0,
                "points_possible": 100.0,
                "feedback": "Good work"
            },
            {
                "student_id": "STU002",
                "student_name": "Jane Smith",
                "points_earned": 92.0,
                "points_possible": 100.0,
                "feedback": "Excellent work"
            }
        ]
    }
    
    response = client.post("/workflows/grade-entry", json=workflow_data, headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "workflow_id" in data
    assert data["workflow_name"] == "grade_entry"


def test_end_of_semester_workflow(client: TestClient, auth_headers):
    """Test end of semester workflow"""
    workflow_data = {
        "semester": "Fall 2024",
        "course_code": "CS101",
        "start_date": datetime.now() - timedelta(days=120).isoformat(),
        "end_date": datetime.now().isoformat(),
        "colleagues": ["colleague1@university.edu", "colleague2@university.edu"]
    }
    
    response = client.post("/workflows/end-of-semester", json=workflow_data, headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "workflow_id" in data
    assert data["workflow_name"] == "end_of_semester"


def test_weekly_administrative_workflow(client: TestClient, auth_headers):
    """Test weekly administrative workflow"""
    workflow_data = {
        "week_start": (datetime.now() - timedelta(days=7)).isoformat(),
        "week_end": datetime.now().isoformat(),
        "team_members": ["member1@university.edu", "member2@university.edu"]
    }
    
    response = client.post("/workflows/weekly-administrative", json=workflow_data, headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "workflow_id" in data
    assert data["workflow_name"] == "weekly_administrative"


def test_list_workflows(client: TestClient, auth_headers):
    """Test listing workflows"""
    response = client.get("/workflows/", headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert "workflows" in data
    assert "count" in data


def test_list_workflows_with_status_filter(client: TestClient, auth_headers):
    """Test listing workflows with status filter"""
    response = client.get("/workflows/", params={"status_filter": "completed"}, headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert "workflows" in data
    assert "count" in data


def test_get_workflow_by_id(client: TestClient, auth_headers):
    """Test getting a specific workflow by ID"""
    # First create a workflow
    workflow_data = {
        "title": "Test Meeting",
        "start_time": (datetime.now() + timedelta(hours=1)).isoformat(),
        "duration_minutes": 30,
        "meeting_type": "department_meeting",
        "attendees": []
    }
    
    create_response = client.post("/workflows/meeting-scheduling", json=workflow_data, headers=auth_headers)
    workflow_id = create_response.json()["workflow_id"]
    
    # Then get the workflow
    response = client.get(f"/workflows/{workflow_id}", headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["workflow_id"] == workflow_id
    assert "steps" in data


def test_cancel_workflow(client: TestClient, auth_headers):
    """Test cancelling a workflow"""
    # First create a workflow
    workflow_data = {
        "title": "Test Meeting",
        "start_time": (datetime.now() + timedelta(hours=1)).isoformat(),
        "duration_minutes": 30,
        "meeting_type": "department_meeting",
        "attendees": []
    }
    
    create_response = client.post("/workflows/meeting-scheduling", json=workflow_data, headers=auth_headers)
    workflow_id = create_response.json()["workflow_id"]
    
    # Then cancel the workflow
    response = client.delete(f"/workflows/{workflow_id}", headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
