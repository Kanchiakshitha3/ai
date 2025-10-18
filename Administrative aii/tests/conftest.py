"""
Test configuration and fixtures
"""
import pytest
import asyncio
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from datetime import datetime

from app.main import app
from app.models.database import Base, get_db
from app.models.database import Educator, Meeting, AdministrativeRecord, ComplianceReport
from app.auth import get_password_hash


# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_admin_assistant.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """Override database dependency for testing"""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh database session for each test"""
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    yield session
    session.close()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db_session):
    """Create a test client"""
    return TestClient(app)


@pytest.fixture(scope="function")
def test_educator(db_session):
    """Create a test educator"""
    educator = Educator(
        email="test@university.edu",
        name="Test Educator",
        department="Computer Science",
        position="Assistant Professor",
        password_hash=get_password_hash("testpassword"),
        is_active=True
    )
    db_session.add(educator)
    db_session.commit()
    db_session.refresh(educator)
    return educator


@pytest.fixture(scope="function")
def auth_headers(client, test_educator):
    """Get authentication headers for test educator"""
    login_data = {
        "username": test_educator.email,
        "password": "testpassword"
    }
    response = client.post("/auth/login", data=login_data)
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="function")
def sample_meeting(db_session, test_educator):
    """Create a sample meeting"""
    meeting = Meeting(
        title="Test Meeting",
        description="A test meeting",
        start_time=datetime.now(),
        end_time=datetime.now(),
        location="Test Room",
        meeting_type="department_meeting",
        attendees='["test@university.edu"]',
        educator_id=test_educator.id
    )
    db_session.add(meeting)
    db_session.commit()
    db_session.refresh(meeting)
    return meeting


@pytest.fixture(scope="function")
def sample_record(db_session, test_educator):
    """Create a sample administrative record"""
    record = AdministrativeRecord(
        record_type="attendance",
        title="Test Attendance Record",
        description="A test attendance record",
        data='{"student_id": "STU001", "student_name": "Test Student", "attendance_status": "Present"}',
        course_code="CS101",
        student_id="STU001",
        educator_id=test_educator.id
    )
    db_session.add(record)
    db_session.commit()
    db_session.refresh(record)
    return record


@pytest.fixture(scope="function")
def sample_report(db_session, test_educator):
    """Create a sample compliance report"""
    report = ComplianceReport(
        report_type="attendance_summary",
        title="Test Attendance Summary",
        content="This is a test attendance summary report.",
        format="text",
        educator_id=test_educator.id
    )
    db_session.add(report)
    db_session.commit()
    db_session.refresh(report)
    return report
