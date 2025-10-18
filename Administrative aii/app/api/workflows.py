"""
Workflow API endpoints for agentic administrative tasks
"""
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth import get_current_active_educator
from app.models.database import Educator, get_db
from app.workflows.agentic_workflows import (
    WorkflowManager,
    MeetingSchedulingWorkflow,
    AttendanceTrackingWorkflow,
    GradeEntryWorkflow,
    EndOfSemesterWorkflow,
    WeeklyAdministrativeWorkflow,
    WorkflowExecution,
    WorkflowStatus
)

# Import the workflow manager instance
from app.workflows.agentic_workflows import workflow_manager

router = APIRouter(prefix="/workflows", tags=["workflows"])


class MeetingSchedulingRequest(BaseModel):
    """Meeting scheduling workflow request"""
    title: str = Field(..., description="Meeting title")
    description: Optional[str] = Field(None, description="Meeting description")
    start_time: datetime = Field(..., description="Proposed start time")
    duration_minutes: int = Field(60, description="Meeting duration in minutes")
    location: Optional[str] = Field(None, description="Meeting location")
    meeting_type: str = Field(..., description="Type of meeting")
    attendees: List[str] = Field(default_factory=list, description="List of attendee emails")


class AttendanceTrackingRequest(BaseModel):
    """Attendance tracking workflow request"""
    course_code: str = Field(..., description="Course code")
    class_date: datetime = Field(..., description="Date of the class")
    attendance_records: List[Dict[str, Any]] = Field(..., description="List of attendance records")


class GradeEntryRequest(BaseModel):
    """Grade entry workflow request"""
    course_code: str = Field(..., description="Course code")
    assignment_name: str = Field(..., description="Name of the assignment")
    grade_records: List[Dict[str, Any]] = Field(..., description="List of grade records")


class EndOfSemesterRequest(BaseModel):
    """End of semester workflow request"""
    semester: str = Field(..., description="Semester identifier")
    course_code: str = Field(..., description="Course code")
    start_date: datetime = Field(..., description="Semester start date")
    end_date: datetime = Field(..., description="Semester end date")
    colleagues: List[str] = Field(default_factory=list, description="List of colleague emails")


class WeeklyAdministrativeRequest(BaseModel):
    """Weekly administrative workflow request"""
    week_start: datetime = Field(..., description="Week start date")
    week_end: datetime = Field(..., description="Week end date")
    team_members: List[str] = Field(default_factory=list, description="List of team member emails")


class WorkflowResponse(BaseModel):
    """Workflow response model"""
    workflow_id: str
    workflow_name: str
    status: WorkflowStatus
    message: str
    steps: List[Dict[str, Any]] = []


@router.post("/meeting-scheduling", response_model=WorkflowResponse)
async def start_meeting_scheduling_workflow(
    workflow_request: MeetingSchedulingRequest,
    background_tasks: BackgroundTasks,
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Start a meeting scheduling workflow with automatic follow-up"""
    try:
        # Convert request to meeting request format
        meeting_request = {
            "title": workflow_request.title,
            "description": workflow_request.description,
            "start_time": workflow_request.start_time.isoformat(),
            "duration_minutes": workflow_request.duration_minutes,
            "location": workflow_request.location,
            "meeting_type": workflow_request.meeting_type,
            "attendees": workflow_request.attendees
        }
        
        # Create workflow
        workflow = MeetingSchedulingWorkflow.create_workflow(
            educator_id=current_educator.id,
            meeting_request=meeting_request
        )
        
        # Execute workflow in background
        background_tasks.add_task(execute_workflow_background, workflow.workflow_id)
        
        return WorkflowResponse(
            workflow_id=workflow.workflow_id,
            workflow_name=workflow.workflow_name,
            status=workflow.status,
            message="Meeting scheduling workflow started",
            steps=[step.dict() for step in workflow.steps]
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start meeting scheduling workflow: {str(e)}"
        )


@router.post("/attendance-tracking", response_model=WorkflowResponse)
async def start_attendance_tracking_workflow(
    workflow_request: AttendanceTrackingRequest,
    background_tasks: BackgroundTasks,
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Start an attendance tracking workflow with automatic reporting"""
    try:
        # Convert attendance records to the expected format
        attendance_data = []
        for record in workflow_request.attendance_records:
            attendance_data.append({
                "course_code": workflow_request.course_code,
                "class_date": workflow_request.class_date.isoformat(),
                "student_id": record.get("student_id"),
                "student_name": record.get("student_name"),
                "attendance_status": record.get("attendance_status"),
                "notes": record.get("notes")
            })
        
        # Create workflow
        workflow = AttendanceTrackingWorkflow.create_workflow(
            educator_id=current_educator.id,
            attendance_data=attendance_data
        )
        
        # Execute workflow in background
        background_tasks.add_task(execute_workflow_background, workflow.workflow_id)
        
        return WorkflowResponse(
            workflow_id=workflow.workflow_id,
            workflow_name=workflow.workflow_name,
            status=workflow.status,
            message="Attendance tracking workflow started",
            steps=[step.dict() for step in workflow.steps]
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start attendance tracking workflow: {str(e)}"
        )


@router.post("/grade-entry", response_model=WorkflowResponse)
async def start_grade_entry_workflow(
    workflow_request: GradeEntryRequest,
    background_tasks: BackgroundTasks,
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Start a grade entry workflow with automatic distribution analysis"""
    try:
        # Convert grade records to the expected format
        grade_data = []
        for record in workflow_request.grade_records:
            grade_data.append({
                "course_code": workflow_request.course_code,
                "assignment_name": workflow_request.assignment_name,
                "student_id": record.get("student_id"),
                "student_name": record.get("student_name"),
                "points_earned": record.get("points_earned"),
                "points_possible": record.get("points_possible"),
                "feedback": record.get("feedback"),
                "submitted_date": record.get("submitted_date", datetime.now().isoformat())
            })
        
        # Create workflow
        workflow = GradeEntryWorkflow.create_workflow(
            educator_id=current_educator.id,
            grade_data=grade_data
        )
        
        # Execute workflow in background
        background_tasks.add_task(execute_workflow_background, workflow.workflow_id)
        
        return WorkflowResponse(
            workflow_id=workflow.workflow_id,
            workflow_name=workflow.workflow_name,
            status=workflow.status,
            message="Grade entry workflow started",
            steps=[step.dict() for step in workflow.steps]
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start grade entry workflow: {str(e)}"
        )


@router.post("/end-of-semester", response_model=WorkflowResponse)
async def start_end_of_semester_workflow(
    workflow_request: EndOfSemesterRequest,
    background_tasks: BackgroundTasks,
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Start an end-of-semester comprehensive workflow"""
    try:
        # Convert request to semester data format
        semester_data = {
            "semester": workflow_request.semester,
            "course_code": workflow_request.course_code,
            "start_date": workflow_request.start_date.isoformat(),
            "end_date": workflow_request.end_date.isoformat(),
            "colleagues": workflow_request.colleagues
        }
        
        # Create workflow
        workflow = EndOfSemesterWorkflow.create_workflow(
            educator_id=current_educator.id,
            semester_data=semester_data
        )
        
        # Execute workflow in background
        background_tasks.add_task(execute_workflow_background, workflow.workflow_id)
        
        return WorkflowResponse(
            workflow_id=workflow.workflow_id,
            workflow_name=workflow.workflow_name,
            status=workflow.status,
            message="End-of-semester workflow started",
            steps=[step.dict() for step in workflow.steps]
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start end-of-semester workflow: {str(e)}"
        )


@router.post("/weekly-administrative", response_model=WorkflowResponse)
async def start_weekly_administrative_workflow(
    workflow_request: WeeklyAdministrativeRequest,
    background_tasks: BackgroundTasks,
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Start a weekly administrative workflow"""
    try:
        # Convert request to week data format
        week_data = {
            "week_start": workflow_request.week_start.isoformat(),
            "week_end": workflow_request.week_end.isoformat(),
            "team_members": workflow_request.team_members
        }
        
        # Create workflow
        workflow = WeeklyAdministrativeWorkflow.create_workflow(
            educator_id=current_educator.id,
            week_data=week_data
        )
        
        # Execute workflow in background
        background_tasks.add_task(execute_workflow_background, workflow.workflow_id)
        
        return WorkflowResponse(
            workflow_id=workflow.workflow_id,
            workflow_name=workflow.workflow_name,
            status=workflow.status,
            message="Weekly administrative workflow started",
            steps=[step.dict() for step in workflow.steps]
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start weekly administrative workflow: {str(e)}"
        )


@router.get("/")
async def list_workflows(
    status_filter: Optional[WorkflowStatus] = None,
    current_educator: Educator = Depends(get_current_active_educator)
):
    """List educator's workflows"""
    try:
        workflows = []
        for workflow_id, workflow in workflow_manager.active_workflows.items():
            if workflow.educator_id == current_educator.id:
                if status_filter is None or workflow.status == status_filter:
                    workflows.append({
                        "workflow_id": workflow.workflow_id,
                        "workflow_name": workflow.workflow_name,
                        "status": workflow.status,
                        "created_at": workflow.created_at.isoformat(),
                        "started_at": workflow.started_at.isoformat() if workflow.started_at else None,
                        "completed_at": workflow.completed_at.isoformat() if workflow.completed_at else None,
                        "steps_count": len(workflow.steps)
                    })
        
        return {
            "workflows": workflows,
            "count": len(workflows)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list workflows: {str(e)}"
        )


@router.get("/{workflow_id}")
async def get_workflow(
    workflow_id: str,
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Get a specific workflow by ID"""
    try:
        if workflow_id not in workflow_manager.active_workflows:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Workflow not found"
            )
        
        workflow = workflow_manager.active_workflows[workflow_id]
        
        if workflow.educator_id != current_educator.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this workflow"
            )
        
        return {
            "workflow_id": workflow.workflow_id,
            "workflow_name": workflow.workflow_name,
            "status": workflow.status,
            "created_at": workflow.created_at.isoformat(),
            "started_at": workflow.started_at.isoformat() if workflow.started_at else None,
            "completed_at": workflow.completed_at.isoformat() if workflow.completed_at else None,
            "error_message": workflow.error_message,
            "steps": [step.dict() for step in workflow.steps]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get workflow: {str(e)}"
        )


@router.delete("/{workflow_id}")
async def cancel_workflow(
    workflow_id: str,
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Cancel a workflow"""
    try:
        if workflow_id not in workflow_manager.active_workflows:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Workflow not found"
            )
        
        workflow = workflow_manager.active_workflows[workflow_id]
        
        if workflow.educator_id != current_educator.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this workflow"
            )
        
        if workflow.status in [WorkflowStatus.COMPLETED, WorkflowStatus.FAILED]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot cancel completed or failed workflow"
            )
        
        workflow.status = WorkflowStatus.CANCELLED
        workflow.completed_at = datetime.utcnow()
        
        return {
            "success": True,
            "message": "Workflow cancelled successfully",
            "workflow_id": workflow_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to cancel workflow: {str(e)}"
        )


async def execute_workflow_background(workflow_id: str):
    """Execute workflow in background"""
    try:
        await workflow_manager.execute_workflow(workflow_id)
    except Exception as e:
        # Log the error but don't raise it since this is a background task
        print(f"Background workflow execution failed for {workflow_id}: {e}")
