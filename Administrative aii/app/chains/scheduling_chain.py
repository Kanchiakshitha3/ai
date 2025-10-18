"""
Scheduling Chain for Meeting Management
Handles scheduling meetings, office hours, and other calendar-related tasks
"""
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from langchain.schema import BaseOutputParser
from langchain.tools import BaseTool
from pydantic import BaseModel, Field

from app.langchain_config import AdministrativeTool, AdministrativeTaskInput, AdministrativeTaskOutput
from app.models.database import Meeting, Educator, get_db


class MeetingRequest(BaseModel):
    """Model for meeting scheduling requests"""
    title: str = Field(description="Meeting title")
    description: Optional[str] = Field(default=None, description="Meeting description")
    start_time: datetime = Field(description="Proposed start time")
    duration_minutes: int = Field(default=60, description="Meeting duration in minutes")
    location: Optional[str] = Field(default=None, description="Meeting location")
    meeting_type: str = Field(description="Type of meeting (office_hours, department_meeting, student_conference, etc.)")
    attendees: List[str] = Field(default_factory=list, description="List of attendee emails")
    educator_id: int = Field(description="ID of the educator scheduling the meeting")


class SchedulingConflict(BaseModel):
    """Model for scheduling conflicts"""
    conflicting_meeting_id: int
    conflicting_title: str
    conflicting_start: datetime
    conflicting_end: datetime
    overlap_minutes: int


class SchedulingResult(BaseModel):
    """Model for scheduling results"""
    meeting_id: Optional[int] = None
    success: bool
    conflicts: List[SchedulingConflict] = []
    suggested_times: List[datetime] = []
    message: str


class CalendarTool(AdministrativeTool):
    """Tool for calendar operations"""
    
    name: str = "calendar_manager"
    description: str = "Manages calendar operations including scheduling, conflict checking, and meeting management"
    
    def _run(self, query: str) -> str:
        """Execute calendar operation"""
        try:
            # Parse the query to extract operation type and parameters
            query_data = json.loads(query)
            operation = query_data.get("operation")
            
            if operation == "schedule_meeting":
                return self._schedule_meeting(query_data)
            elif operation == "check_conflicts":
                return self._check_conflicts(query_data)
            elif operation == "suggest_times":
                return self._suggest_times(query_data)
            elif operation == "list_meetings":
                return self._list_meetings(query_data)
            else:
                return json.dumps({"error": f"Unknown operation: {operation}"})
                
        except Exception as e:
            return json.dumps({"error": f"Calendar operation failed: {str(e)}"})
    
    async def _arun(self, query: str) -> str:
        """Async execution of calendar operation"""
        return self._run(query)
    
    def _schedule_meeting(self, data: Dict[str, Any]) -> str:
        """Schedule a new meeting"""
        try:
            meeting_request = MeetingRequest(**data["meeting_request"])
            
            # Check for conflicts
            conflicts = self._check_meeting_conflicts(meeting_request)
            
            if conflicts:
                suggested_times = self._generate_suggested_times(meeting_request)
                result = SchedulingResult(
                    success=False,
                    conflicts=conflicts,
                    suggested_times=suggested_times,
                    message=f"Meeting conflicts with {len(conflicts)} existing meetings. Suggested alternative times provided."
                )
            else:
                # Create the meeting
                db = next(get_db())
                meeting = Meeting(
                    title=meeting_request.title,
                    description=meeting_request.description,
                    start_time=meeting_request.start_time,
                    end_time=meeting_request.start_time + timedelta(minutes=meeting_request.duration_minutes),
                    location=meeting_request.location,
                    meeting_type=meeting_request.meeting_type,
                    attendees=json.dumps(meeting_request.attendees),
                    educator_id=meeting_request.educator_id
                )
                db.add(meeting)
                db.commit()
                db.refresh(meeting)
                
                result = SchedulingResult(
                    meeting_id=meeting.id,
                    success=True,
                    message="Meeting scheduled successfully."
                )
            
            return json.dumps(result.dict())
            
        except Exception as e:
            return json.dumps({"error": f"Failed to schedule meeting: {str(e)}"})
    
    def _check_conflicts(self, data: Dict[str, Any]) -> str:
        """Check for scheduling conflicts"""
        try:
            start_time = datetime.fromisoformat(data["start_time"])
            end_time = datetime.fromisoformat(data["end_time"])
            educator_id = data["educator_id"]
            
            conflicts = self._find_conflicts(start_time, end_time, educator_id)
            return json.dumps([conflict.dict() for conflict in conflicts])
            
        except Exception as e:
            return json.dumps({"error": f"Failed to check conflicts: {str(e)}"})
    
    def _suggest_times(self, data: Dict[str, Any]) -> str:
        """Suggest alternative meeting times"""
        try:
            meeting_request = MeetingRequest(**data["meeting_request"])
            suggested_times = self._generate_suggested_times(meeting_request)
            return json.dumps([time.isoformat() for time in suggested_times])
            
        except Exception as e:
            return json.dumps({"error": f"Failed to suggest times: {str(e)}"})
    
    def _list_meetings(self, data: Dict[str, Any]) -> str:
        """List educator's meetings"""
        try:
            educator_id = data["educator_id"]
            start_date = datetime.fromisoformat(data.get("start_date", datetime.now().isoformat()))
            end_date = datetime.fromisoformat(data.get("end_date", (datetime.now() + timedelta(days=30)).isoformat()))
            
            db = next(get_db())
            meetings = db.query(Meeting).filter(
                Meeting.educator_id == educator_id,
                Meeting.start_time >= start_date,
                Meeting.start_time <= end_date
            ).all()
            
            meetings_data = []
            for meeting in meetings:
                meetings_data.append({
                    "id": meeting.id,
                    "title": meeting.title,
                    "start_time": meeting.start_time.isoformat(),
                    "end_time": meeting.end_time.isoformat(),
                    "location": meeting.location,
                    "meeting_type": meeting.meeting_type,
                    "status": meeting.status
                })
            
            return json.dumps(meetings_data)
            
        except Exception as e:
            return json.dumps({"error": f"Failed to list meetings: {str(e)}"})
    
    def _check_meeting_conflicts(self, meeting_request: MeetingRequest) -> List[SchedulingConflict]:
        """Check if a meeting request conflicts with existing meetings"""
        start_time = meeting_request.start_time
        end_time = start_time + timedelta(minutes=meeting_request.duration_minutes)
        
        db = next(get_db())
        conflicting_meetings = db.query(Meeting).filter(
            Meeting.educator_id == meeting_request.educator_id,
            Meeting.status == "scheduled",
            Meeting.start_time < end_time,
            Meeting.end_time > start_time
        ).all()
        
        conflicts = []
        for meeting in conflicting_meetings:
            overlap_start = max(start_time, meeting.start_time)
            overlap_end = min(end_time, meeting.end_time)
            overlap_minutes = int((overlap_end - overlap_start).total_seconds() / 60)
            
            conflicts.append(SchedulingConflict(
                conflicting_meeting_id=meeting.id,
                conflicting_title=meeting.title,
                conflicting_start=meeting.start_time,
                conflicting_end=meeting.end_time,
                overlap_minutes=overlap_minutes
            ))
        
        return conflicts
    
    def _generate_suggested_times(self, meeting_request: MeetingRequest) -> List[datetime]:
        """Generate suggested alternative meeting times"""
        duration = timedelta(minutes=meeting_request.duration_minutes)
        suggested_times = []
        
        # Get educator's existing meetings for the next week
        start_date = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0)
        end_date = start_date + timedelta(days=7)
        
        db = next(get_db())
        existing_meetings = db.query(Meeting).filter(
            Meeting.educator_id == meeting_request.educator_id,
            Meeting.status == "scheduled",
            Meeting.start_time >= start_date,
            Meeting.start_time <= end_date
        ).order_by(Meeting.start_time).all()
        
        # Generate suggestions during business hours (9 AM - 5 PM)
        current_time = start_date
        while current_time.date() <= end_date.date():
            if current_time.weekday() < 5:  # Weekdays only
                day_end = current_time.replace(hour=17, minute=0)
                
                # Find gaps between existing meetings
                for meeting in existing_meetings:
                    if meeting.start_time.date() == current_time.date():
                        # Check if there's a gap before this meeting
                        if current_time + duration <= meeting.start_time:
                            suggested_times.append(current_time)
                        
                        # Move current time to after this meeting
                        current_time = meeting.end_time
                
                # Check if there's time at the end of the day
                if current_time + duration <= day_end:
                    suggested_times.append(current_time)
            
            # Move to next day
            current_time = (current_time + timedelta(days=1)).replace(hour=9, minute=0)
        
        # Return up to 5 suggestions
        return suggested_times[:5]
    
    def _find_conflicts(self, start_time: datetime, end_time: datetime, educator_id: int) -> List[SchedulingConflict]:
        """Find conflicts for a given time range"""
        db = next(get_db())
        conflicting_meetings = db.query(Meeting).filter(
            Meeting.educator_id == educator_id,
            Meeting.status == "scheduled",
            Meeting.start_time < end_time,
            Meeting.end_time > start_time
        ).all()
        
        conflicts = []
        for meeting in conflicting_meetings:
            overlap_start = max(start_time, meeting.start_time)
            overlap_end = min(end_time, meeting.end_time)
            overlap_minutes = int((overlap_end - overlap_start).total_seconds() / 60)
            
            conflicts.append(SchedulingConflict(
                conflicting_meeting_id=meeting.id,
                conflicting_title=meeting.title,
                conflicting_start=meeting.start_time,
                conflicting_end=meeting.end_time,
                overlap_minutes=overlap_minutes
            ))
        
        return conflicts


class SchedulingChain:
    """Main scheduling chain that orchestrates meeting management"""
    
    def __init__(self):
        self.calendar_tool = CalendarTool()
    
    def schedule_meeting(self, input_data: AdministrativeTaskInput) -> AdministrativeTaskOutput:
        """Schedule a new meeting"""
        try:
            meeting_request_data = input_data.parameters
            meeting_request = MeetingRequest(**meeting_request_data)
            
            # Use the calendar tool to schedule the meeting
            query = json.dumps({
                "operation": "schedule_meeting",
                "meeting_request": meeting_request.dict()
            })
            
            result = self.calendar_tool._run(query)
            result_data = json.loads(result)
            
            if "error" in result_data:
                return AdministrativeTaskOutput(
                    success=False,
                    result={},
                    message=f"Failed to schedule meeting: {result_data['error']}"
                )
            
            scheduling_result = SchedulingResult(**result_data)
            
            return AdministrativeTaskOutput(
                success=scheduling_result.success,
                result=scheduling_result.dict(),
                message=scheduling_result.message
            )
            
        except Exception as e:
            return AdministrativeTaskOutput(
                success=False,
                result={},
                message=f"Scheduling failed: {str(e)}"
            )
    
    def check_conflicts(self, educator_id: int, start_time: datetime, end_time: datetime) -> List[SchedulingConflict]:
        """Check for scheduling conflicts"""
        query = json.dumps({
            "operation": "check_conflicts",
            "educator_id": educator_id,
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat()
        })
        
        result = self.calendar_tool._run(query)
        result_data = json.loads(result)
        
        if "error" in result_data:
            raise Exception(f"Failed to check conflicts: {result_data['error']}")
        
        return [SchedulingConflict(**conflict) for conflict in result_data]
    
    def suggest_times(self, educator_id: int, duration_minutes: int, preferred_times: List[datetime] = None) -> List[datetime]:
        """Suggest alternative meeting times"""
        meeting_request_data = {
            "title": "Suggested Meeting",
            "start_time": datetime.now().isoformat(),
            "duration_minutes": duration_minutes,
            "meeting_type": "suggestion",
            "educator_id": educator_id
        }
        
        query = json.dumps({
            "operation": "suggest_times",
            "meeting_request": meeting_request_data
        })
        
        result = self.calendar_tool._run(query)
        result_data = json.loads(result)
        
        if "error" in result_data:
            raise Exception(f"Failed to suggest times: {result_data['error']}")
        
        return [datetime.fromisoformat(time_str) for time_str in result_data]
    
    def list_meetings(self, educator_id: int, start_date: datetime = None, end_date: datetime = None) -> List[Dict[str, Any]]:
        """List educator's meetings"""
        if not start_date:
            start_date = datetime.now()
        if not end_date:
            end_date = start_date + timedelta(days=30)
        
        query = json.dumps({
            "operation": "list_meetings",
            "educator_id": educator_id,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat()
        })
        
        result = self.calendar_tool._run(query)
        result_data = json.loads(result)
        
        if "error" in result_data:
            raise Exception(f"Failed to list meetings: {result_data['error']}")
        
        return result_data


# Global scheduling chain instance
scheduling_chain = SchedulingChain()
