"""
Database models for the Educator Administrative Assistant
"""
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
from typing import Optional

from app.config import settings

# Database setup
engine = create_engine(settings.database_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Educator(Base):
    """Educator user model"""
    __tablename__ = "educators"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    department = Column(String, nullable=False)
    position = Column(String, nullable=False)
    password_hash = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    meetings = relationship("Meeting", back_populates="educator")
    records = relationship("AdministrativeRecord", back_populates="educator")
    reports = relationship("ComplianceReport", back_populates="educator")


class Meeting(Base):
    """Meeting scheduling model"""
    __tablename__ = "meetings"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(Text)
    start_time = Column(DateTime, nullable=False)
    end_time = Column(DateTime, nullable=False)
    location = Column(String)
    meeting_type = Column(String, nullable=False)  # 'office_hours', 'department_meeting', 'student_conference', etc.
    status = Column(String, default="scheduled")  # 'scheduled', 'completed', 'cancelled'
    attendees = Column(Text)  # JSON string of attendee emails
    calendar_event_id = Column(String)  # External calendar system ID
    educator_id = Column(Integer, ForeignKey("educators.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    educator = relationship("Educator", back_populates="meetings")


class AdministrativeRecord(Base):
    """General administrative record keeping"""
    __tablename__ = "administrative_records"
    
    id = Column(Integer, primary_key=True, index=True)
    record_type = Column(String, nullable=False)  # 'attendance', 'grade', 'communication', 'policy_update', etc.
    title = Column(String, nullable=False)
    description = Column(Text)
    data = Column(Text)  # JSON string of structured data
    course_code = Column(String)  # Optional course association
    student_id = Column(String)  # Optional student association
    status = Column(String, default="active")  # 'active', 'archived', 'deleted'
    educator_id = Column(Integer, ForeignKey("educators.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    educator = relationship("Educator", back_populates="records")


class ComplianceReport(Base):
    """Compliance reporting model"""
    __tablename__ = "compliance_reports"
    
    id = Column(Integer, primary_key=True, index=True)
    report_type = Column(String, nullable=False)  # 'attendance_summary', 'grade_distribution', 'department_activity', etc.
    title = Column(String, nullable=False)
    content = Column(Text, nullable=False)  # Generated report content
    format = Column(String, default="text")  # 'text', 'html', 'pdf'
    status = Column(String, default="draft")  # 'draft', 'finalized', 'submitted'
    due_date = Column(DateTime)  # When report is due
    submitted_date = Column(DateTime)  # When report was submitted
    educator_id = Column(Integer, ForeignKey("educators.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    educator = relationship("Educator", back_populates="reports")


class TaskExecution(Base):
    """Track AI task executions"""
    __tablename__ = "task_executions"
    
    id = Column(Integer, primary_key=True, index=True)
    task_type = Column(String, nullable=False)  # 'scheduling', 'record_keeping', 'compliance_reporting'
    task_name = Column(String, nullable=False)
    input_data = Column(Text)  # JSON string of input
    output_data = Column(Text)  # JSON string of output
    status = Column(String, nullable=False)  # 'running', 'completed', 'failed'
    error_message = Column(Text)
    educator_id = Column(Integer, ForeignKey("educators.id"), nullable=False)
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime)


# Dependency to get database session
def get_db():
    """Get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
