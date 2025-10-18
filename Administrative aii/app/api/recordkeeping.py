"""
Record Keeping API endpoints for administrative data management
"""
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth import get_current_active_educator
from app.models.database import Educator, get_db
from app.chains.recordkeeping_chain import (
    recordkeeping_chain,
    RecordType,
    AdministrativeTaskInput
)

router = APIRouter(prefix="/records", tags=["recordkeeping"])


class AttendanceRecordModel(BaseModel):
    """Attendance record model for API"""
    course_code: str = Field(..., description="Course code")
    class_date: datetime = Field(..., description="Date of the class")
    student_id: str = Field(..., description="Student ID")
    student_name: str = Field(..., description="Student name")
    attendance_status: str = Field(..., description="Present, Absent, Late, Excused")
    notes: Optional[str] = Field(None, description="Additional notes")


class GradeRecordModel(BaseModel):
    """Grade record model for API"""
    course_code: str = Field(..., description="Course code")
    assignment_name: str = Field(..., description="Name of the assignment")
    student_id: str = Field(..., description="Student ID")
    student_name: str = Field(..., description="Student name")
    points_earned: float = Field(..., description="Points earned")
    points_possible: float = Field(..., description="Total points possible")
    feedback: Optional[str] = Field(None, description="Feedback for student")
    submitted_date: datetime = Field(..., description="Date assignment was submitted")


class CommunicationRecordModel(BaseModel):
    """Communication record model for API"""
    communication_type: str = Field(..., description="Email, Phone, In-person, Meeting")
    recipient_type: str = Field(..., description="Student, Parent, Colleague, Administrator")
    recipient_id: Optional[str] = Field(None, description="Recipient ID")
    recipient_name: str = Field(..., description="Recipient name")
    subject: str = Field(..., description="Communication subject")
    content: str = Field(..., description="Communication content")
    date_sent: datetime = Field(..., description="Date communication was sent")
    follow_up_required: bool = Field(False, description="Whether follow-up is needed")


class RecordCreateRequest(BaseModel):
    """Record creation request model"""
    record_type: RecordType = Field(..., description="Type of record")
    title: str = Field(..., description="Record title")
    description: Optional[str] = Field(None, description="Record description")
    course_code: Optional[str] = Field(None, description="Course code")
    student_id: Optional[str] = Field(None, description="Student ID")
    record_data: Dict[str, Any] = Field(..., description="Record-specific data")


class RecordResponse(BaseModel):
    """Record response model"""
    success: bool
    record_id: Optional[int] = None
    message: str


class RecordSearchRequest(BaseModel):
    """Record search request model"""
    search_term: str = Field(..., description="Search term")
    record_types: Optional[List[str]] = Field(None, description="Filter by record types")


@router.post("/", response_model=RecordResponse)
async def create_record(
    record_request: RecordCreateRequest,
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Create a new administrative record"""
    try:
        # Create task input
        task_input = AdministrativeTaskInput(
            educator_id=current_educator.id,
            task_type="record_keeping",
            parameters=record_request.dict()
        )
        
        # Execute record keeping chain
        result = recordkeeping_chain.create_record(task_input)
        
        return RecordResponse(
            success=result.success,
            record_id=result.result.get("record_id"),
            message=result.message
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create record: {str(e)}"
        )


@router.post("/attendance", response_model=RecordResponse)
async def create_attendance_record(
    attendance_record: AttendanceRecordModel,
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Create an attendance record"""
    try:
        record_request = RecordCreateRequest(
            record_type=RecordType.ATTENDANCE,
            title=f"Attendance - {attendance_record.student_name}",
            description=f"Attendance record for {attendance_record.course_code}",
            course_code=attendance_record.course_code,
            student_id=attendance_record.student_id,
            record_data=attendance_record.dict()
        )
        
        # Create task input
        task_input = AdministrativeTaskInput(
            educator_id=current_educator.id,
            task_type="record_keeping",
            parameters=record_request.dict()
        )
        
        # Execute record keeping chain
        result = recordkeeping_chain.create_record(task_input)
        
        return RecordResponse(
            success=result.success,
            record_id=result.result.get("record_id"),
            message=result.message
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create attendance record: {str(e)}"
        )


@router.post("/grades", response_model=RecordResponse)
async def create_grade_record(
    grade_record: GradeRecordModel,
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Create a grade record"""
    try:
        record_request = RecordCreateRequest(
            record_type=RecordType.GRADE,
            title=f"Grade - {grade_record.assignment_name}",
            description=f"Grade record for {grade_record.student_name}",
            course_code=grade_record.course_code,
            student_id=grade_record.student_id,
            record_data=grade_record.dict()
        )
        
        # Create task input
        task_input = AdministrativeTaskInput(
            educator_id=current_educator.id,
            task_type="record_keeping",
            parameters=record_request.dict()
        )
        
        # Execute record keeping chain
        result = recordkeeping_chain.create_record(task_input)
        
        return RecordResponse(
            success=result.success,
            record_id=result.result.get("record_id"),
            message=result.message
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create grade record: {str(e)}"
        )


@router.post("/communications", response_model=RecordResponse)
async def create_communication_record(
    comm_record: CommunicationRecordModel,
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Create a communication record"""
    try:
        record_request = RecordCreateRequest(
            record_type=RecordType.COMMUNICATION,
            title=f"Communication - {comm_record.subject}",
            description=f"Communication with {comm_record.recipient_name}",
            student_id=comm_record.recipient_id,
            record_data=comm_record.dict()
        )
        
        # Create task input
        task_input = AdministrativeTaskInput(
            educator_id=current_educator.id,
            task_type="record_keeping",
            parameters=record_request.dict()
        )
        
        # Execute record keeping chain
        result = recordkeeping_chain.create_record(task_input)
        
        return RecordResponse(
            success=result.success,
            record_id=result.result.get("record_id"),
            message=result.message
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create communication record: {str(e)}"
        )


@router.get("/")
async def get_records(
    record_type: Optional[str] = Query(None, description="Filter by record type"),
    course_code: Optional[str] = Query(None, description="Filter by course code"),
    student_id: Optional[str] = Query(None, description="Filter by student ID"),
    limit: int = Query(50, description="Maximum number of records to return"),
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Get records based on criteria"""
    try:
        records = recordkeeping_chain.get_records(
            educator_id=current_educator.id,
            record_type=record_type,
            course_code=course_code,
            student_id=student_id,
            limit=limit
        )
        
        return {
            "records": records,
            "count": len(records),
            "filters": {
                "record_type": record_type,
                "course_code": course_code,
                "student_id": student_id
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get records: {str(e)}"
        )


@router.post("/search")
async def search_records(
    search_request: RecordSearchRequest,
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Search records by content"""
    try:
        records = recordkeeping_chain.search_records(
            educator_id=current_educator.id,
            search_term=search_request.search_term,
            record_types=search_request.record_types
        )
        
        return {
            "records": records,
            "count": len(records),
            "search_term": search_request.search_term,
            "record_types": search_request.record_types
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to search records: {str(e)}"
        )


@router.get("/summary")
async def get_records_summary(
    record_type: Optional[str] = Query(None, description="Filter by record type"),
    course_code: Optional[str] = Query(None, description="Filter by course code"),
    date_range: int = Query(30, description="Number of days to include in summary"),
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Generate summary of records"""
    try:
        summary = recordkeeping_chain.generate_summary(
            educator_id=current_educator.id,
            record_type=record_type,
            course_code=course_code,
            date_range=date_range
        )
        
        return summary
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate summary: {str(e)}"
        )


@router.get("/{record_id}")
async def get_record(
    record_id: int,
    current_educator: Educator = Depends(get_current_active_educator),
    db: Session = Depends(get_db)
):
    """Get a specific record by ID"""
    try:
        from app.models.database import AdministrativeRecord
        
        record = db.query(AdministrativeRecord).filter(
            AdministrativeRecord.id == record_id,
            AdministrativeRecord.educator_id == current_educator.id
        ).first()
        
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Record not found"
            )
        
        return {
            "id": record.id,
            "record_type": record.record_type,
            "title": record.title,
            "description": record.description,
            "data": record.data,
            "course_code": record.course_code,
            "student_id": record.student_id,
            "status": record.status,
            "created_at": record.created_at.isoformat(),
            "updated_at": record.updated_at.isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get record: {str(e)}"
        )


@router.put("/{record_id}")
async def update_record(
    record_id: int,
    record_update: RecordCreateRequest,
    current_educator: Educator = Depends(get_current_active_educator),
    db: Session = Depends(get_db)
):
    """Update an existing record"""
    try:
        from app.models.database import AdministrativeRecord
        
        record = db.query(AdministrativeRecord).filter(
            AdministrativeRecord.id == record_id,
            AdministrativeRecord.educator_id == current_educator.id
        ).first()
        
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Record not found"
            )
        
        # Update record fields
        record.title = record_update.title
        record.description = record_update.description
        record.data = record_update.record_data
        record.course_code = record_update.course_code
        record.student_id = record_update.student_id
        record.updated_at = datetime.utcnow()
        
        db.commit()
        
        return {
            "success": True,
            "message": "Record updated successfully",
            "record_id": record.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update record: {str(e)}"
        )


@router.delete("/{record_id}")
async def delete_record(
    record_id: int,
    current_educator: Educator = Depends(get_current_active_educator),
    db: Session = Depends(get_db)
):
    """Delete a record (soft delete)"""
    try:
        from app.models.database import AdministrativeRecord
        
        record = db.query(AdministrativeRecord).filter(
            AdministrativeRecord.id == record_id,
            AdministrativeRecord.educator_id == current_educator.id
        ).first()
        
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Record not found"
            )
        
        record.status = "deleted"
        record.updated_at = datetime.utcnow()
        db.commit()
        
        return {
            "success": True,
            "message": "Record deleted successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete record: {str(e)}"
        )
