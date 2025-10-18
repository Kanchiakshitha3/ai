"""
Scheduling API endpoints for meeting management
"""
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth import get_current_active_educator
from app.models.database import Educator, get_db
from app.chains.scheduling_chain import (
    scheduling_chain, 
    MeetingRequest, 
    SchedulingConflict,
    AdministrativeTaskInput
)

router = APIRouter(prefix="/scheduling", tags=["scheduling"])


class MeetingRequestModel(BaseModel):
    """Meeting request model for API"""
    title: str = Field(..., description="Meeting title")
    description: Optional[str] = Field(None, description="Meeting description")
    start_time: datetime = Field(..., description="Proposed start time")
    duration_minutes: int = Field(60, description="Meeting duration in minutes")
    location: Optional[str] = Field(None, description="Meeting location")
    meeting_type: str = Field(..., description="Type of meeting")
    attendees: List[str] = Field(default_factory=list, description="List of attendee emails")


class MeetingResponse(BaseModel):
    """Meeting response model"""
    success: bool
    meeting_id: Optional[int] = None
    conflicts: List[SchedulingConflict] = []
    suggested_times: List[datetime] = []
    message: str


class ConflictCheckRequest(BaseModel):
    """Conflict check request model"""
    start_time: datetime
    end_time: datetime


class TimeSuggestionRequest(BaseModel):
    """Time suggestion request model"""
    duration_minutes: int
    preferred_times: Optional[List[datetime]] = None


@router.post("/meetings", response_model=MeetingResponse)
async def schedule_meeting(
    meeting_request: MeetingRequestModel,
    current_educator: Educator = Depends(get_current_active_educator),
    db: Session = Depends(get_db)
):
    """Schedule a new meeting"""
    try:
        # Convert API model to internal model
        internal_request = MeetingRequest(
            title=meeting_request.title,
            description=meeting_request.description,
            start_time=meeting_request.start_time,
            duration_minutes=meeting_request.duration_minutes,
            location=meeting_request.location,
            meeting_type=meeting_request.meeting_type,
            attendees=meeting_request.attendees,
            educator_id=current_educator.id
        )
        
        # Create task input
        task_input = AdministrativeTaskInput(
            educator_id=current_educator.id,
            task_type="scheduling",
            parameters=internal_request.dict()
        )
        
        # Execute scheduling chain
        result = scheduling_chain.schedule_meeting(task_input)
        
        return MeetingResponse(
            success=result.success,
            meeting_id=result.result.get("meeting_id"),
            conflicts=result.result.get("conflicts", []),
            suggested_times=result.result.get("suggested_times", []),
            message=result.message
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to schedule meeting: {str(e)}"
        )


@router.post("/conflicts/check")
async def check_conflicts(
    conflict_request: ConflictCheckRequest,
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Check for scheduling conflicts"""
    try:
        conflicts = scheduling_chain.check_conflicts(
            educator_id=current_educator.id,
            start_time=conflict_request.start_time,
            end_time=conflict_request.end_time
        )
        
        return {
            "conflicts": [conflict.dict() for conflict in conflicts],
            "has_conflicts": len(conflicts) > 0
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to check conflicts: {str(e)}"
        )


@router.post("/times/suggest")
async def suggest_times(
    suggestion_request: TimeSuggestionRequest,
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Suggest alternative meeting times"""
    try:
        suggested_times = scheduling_chain.suggest_times(
            educator_id=current_educator.id,
            duration_minutes=suggestion_request.duration_minutes,
            preferred_times=suggestion_request.preferred_times
        )
        
        return {
            "suggested_times": [time.isoformat() for time in suggested_times],
            "count": len(suggested_times)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to suggest times: {str(e)}"
        )


@router.get("/meetings")
async def list_meetings(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    current_educator: Educator = Depends(get_current_active_educator)
):
    """List educator's meetings"""
    try:
        if not start_date:
            start_date = datetime.now()
        if not end_date:
            end_date = start_date + timedelta(days=30)
        
        meetings = scheduling_chain.list_meetings(
            educator_id=current_educator.id,
            start_date=start_date,
            end_date=end_date
        )
        
        return {
            "meetings": meetings,
            "count": len(meetings),
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat()
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list meetings: {str(e)}"
        )


@router.get("/meetings/{meeting_id}")
async def get_meeting(
    meeting_id: int,
    current_educator: Educator = Depends(get_current_active_educator),
    db: Session = Depends(get_db)
):
    """Get a specific meeting by ID"""
    try:
        from app.models.database import Meeting
        
        meeting = db.query(Meeting).filter(
            Meeting.id == meeting_id,
            Meeting.educator_id == current_educator.id
        ).first()
        
        if not meeting:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Meeting not found"
            )
        
        return {
            "id": meeting.id,
            "title": meeting.title,
            "description": meeting.description,
            "start_time": meeting.start_time.isoformat(),
            "end_time": meeting.end_time.isoformat(),
            "location": meeting.location,
            "meeting_type": meeting.meeting_type,
            "attendees": meeting.attendees,
            "status": meeting.status,
            "created_at": meeting.created_at.isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get meeting: {str(e)}"
        )


@router.put("/meetings/{meeting_id}")
async def update_meeting(
    meeting_id: int,
    meeting_update: MeetingRequestModel,
    current_educator: Educator = Depends(get_current_active_educator),
    db: Session = Depends(get_db)
):
    """Update an existing meeting"""
    try:
        from app.models.database import Meeting
        
        meeting = db.query(Meeting).filter(
            Meeting.id == meeting_id,
            Meeting.educator_id == current_educator.id
        ).first()
        
        if not meeting:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Meeting not found"
            )
        
        # Update meeting fields
        meeting.title = meeting_update.title
        meeting.description = meeting_update.description
        meeting.start_time = meeting_update.start_time
        meeting.end_time = meeting_update.start_time + timedelta(minutes=meeting_update.duration_minutes)
        meeting.location = meeting_update.location
        meeting.meeting_type = meeting_update.meeting_type
        meeting.attendees = meeting_update.attendees
        meeting.updated_at = datetime.utcnow()
        
        db.commit()
        
        return {
            "success": True,
            "message": "Meeting updated successfully",
            "meeting_id": meeting.id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update meeting: {str(e)}"
        )


@router.delete("/meetings/{meeting_id}")
async def cancel_meeting(
    meeting_id: int,
    current_educator: Educator = Depends(get_current_active_educator),
    db: Session = Depends(get_db)
):
    """Cancel a meeting"""
    try:
        from app.models.database import Meeting
        
        meeting = db.query(Meeting).filter(
            Meeting.id == meeting_id,
            Meeting.educator_id == current_educator.id
        ).first()
        
        if not meeting:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Meeting not found"
            )
        
        meeting.status = "cancelled"
        meeting.updated_at = datetime.utcnow()
        db.commit()
        
        return {
            "success": True,
            "message": "Meeting cancelled successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cancel meeting: {str(e)}"
        )
