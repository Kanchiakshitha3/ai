"""
Test scheduling endpoints
"""
import pytest
from datetime import datetime, timedelta
from fastapi.testclient import TestClient


def test_schedule_meeting_success(client: TestClient, auth_headers):
    """Test successful meeting scheduling"""
    meeting_data = {
        "title": "Test Meeting",
        "description": "A test meeting",
        "start_time": (datetime.now() + timedelta(hours=1)).isoformat(),
        "duration_minutes": 60,
        "location": "Conference Room A",
        "meeting_type": "department_meeting",
        "attendees": ["colleague@university.edu"]
    }
    
    response = client.post("/scheduling/meetings", json=meeting_data, headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "meeting_id" in data


def test_schedule_meeting_conflict(client: TestClient, auth_headers):
    """Test meeting scheduling with conflict"""
    start_time = datetime.now() + timedelta(hours=1)
    
    # Schedule first meeting
    meeting_data = {
        "title": "First Meeting",
        "start_time": start_time.isoformat(),
        "duration_minutes": 60,
        "meeting_type": "department_meeting"
    }
    
    response1 = client.post("/scheduling/meetings", json=meeting_data, headers=auth_headers)
    assert response1.status_code == 200
    
    # Try to schedule conflicting meeting
    meeting_data2 = {
        "title": "Conflicting Meeting",
        "start_time": start_time.isoformat(),
        "duration_minutes": 30,
        "meeting_type": "department_meeting"
    }
    
    response2 = client.post("/scheduling/meetings", json=meeting_data2, headers=auth_headers)
    assert response2.status_code == 200
    
    data = response2.json()
    assert data["success"] is False
    assert len(data["conflicts"]) > 0
    assert len(data["suggested_times"]) > 0


def test_check_conflicts(client: TestClient, auth_headers):
    """Test conflict checking"""
    start_time = datetime.now() + timedelta(hours=2)
    end_time = start_time + timedelta(hours=1)
    
    conflict_data = {
        "start_time": start_time.isoformat(),
        "end_time": end_time.isoformat()
    }
    
    response = client.post("/scheduling/conflicts/check", json=conflict_data, headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert "conflicts" in data
    assert "has_conflicts" in data


def test_suggest_times(client: TestClient, auth_headers):
    """Test time suggestions"""
    suggestion_data = {
        "duration_minutes": 60
    }
    
    response = client.post("/scheduling/times/suggest", json=suggestion_data, headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert "suggested_times" in data
    assert "count" in data
    assert data["count"] > 0


def test_list_meetings(client: TestClient, auth_headers):
    """Test listing meetings"""
    response = client.get("/scheduling/meetings", headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert "meetings" in data
    assert "count" in data


def test_get_meeting(client: TestClient, auth_headers, sample_meeting):
    """Test getting a specific meeting"""
    response = client.get(f"/scheduling/meetings/{sample_meeting.id}", headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == sample_meeting.id
    assert data["title"] == sample_meeting.title


def test_update_meeting(client: TestClient, auth_headers, sample_meeting):
    """Test updating a meeting"""
    update_data = {
        "title": "Updated Meeting Title",
        "description": "Updated description",
        "start_time": (datetime.now() + timedelta(hours=2)).isoformat(),
        "duration_minutes": 90,
        "location": "Updated Location",
        "meeting_type": "department_meeting",
        "attendees": []
    }
    
    response = client.put(f"/scheduling/meetings/{sample_meeting.id}", json=update_data, headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True


def test_cancel_meeting(client: TestClient, auth_headers, sample_meeting):
    """Test cancelling a meeting"""
    response = client.delete(f"/scheduling/meetings/{sample_meeting.id}", headers=auth_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
