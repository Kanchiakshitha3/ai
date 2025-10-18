"""
Record Keeping Chain for Administrative Data Management
Handles attendance, grades, communications, and other administrative records
"""
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Union
from enum import Enum
from langchain.tools import BaseTool
from pydantic import BaseModel, Field

from app.langchain_config import AdministrativeTool, AdministrativeTaskInput, AdministrativeTaskOutput
from app.models.database import AdministrativeRecord, Educator, get_db


class RecordType(str, Enum):
    """Types of administrative records"""
    ATTENDANCE = "attendance"
    GRADE = "grade"
    COMMUNICATION = "communication"
    POLICY_UPDATE = "policy_update"
    DISCIPLINARY = "disciplinary"
    ACADEMIC_ADVICE = "academic_advice"
    RESEARCH_NOTE = "research_note"
    DEPARTMENT_MEETING = "department_meeting"


class AttendanceRecord(BaseModel):
    """Model for attendance records"""
    course_code: str = Field(description="Course code")
    class_date: datetime = Field(description="Date of the class")
    student_id: str = Field(description="Student ID")
    student_name: str = Field(description="Student name")
    attendance_status: str = Field(description="Present, Absent, Late, Excused")
    notes: Optional[str] = Field(default=None, description="Additional notes")


class GradeRecord(BaseModel):
    """Model for grade records"""
    course_code: str = Field(description="Course code")
    assignment_name: str = Field(description="Name of the assignment")
    student_id: str = Field(description="Student ID")
    student_name: str = Field(description="Student name")
    points_earned: float = Field(description="Points earned")
    points_possible: float = Field(description="Total points possible")
    percentage: float = Field(description="Grade percentage")
    feedback: Optional[str] = Field(default=None, description="Feedback for student")
    submitted_date: datetime = Field(description="Date assignment was submitted")


class CommunicationRecord(BaseModel):
    """Model for communication records"""
    communication_type: str = Field(description="Email, Phone, In-person, Meeting")
    recipient_type: str = Field(description="Student, Parent, Colleague, Administrator")
    recipient_id: Optional[str] = Field(default=None, description="Recipient ID")
    recipient_name: str = Field(description="Recipient name")
    subject: str = Field(description="Communication subject")
    content: str = Field(description="Communication content")
    date_sent: datetime = Field(description="Date communication was sent")
    follow_up_required: bool = Field(default=False, description="Whether follow-up is needed")


class RecordKeepingTool(AdministrativeTool):
    """Tool for record keeping operations"""
    
    name: str = "record_keeper"
    description: str = "Manages administrative records including attendance, grades, communications, and other educational data"
    
    def _run(self, query: str) -> str:
        """Execute record keeping operation"""
        try:
            query_data = json.loads(query)
            operation = query_data.get("operation")
            
            if operation == "create_record":
                return self._create_record(query_data)
            elif operation == "update_record":
                return self._update_record(query_data)
            elif operation == "get_records":
                return self._get_records(query_data)
            elif operation == "delete_record":
                return self._delete_record(query_data)
            elif operation == "search_records":
                return self._search_records(query_data)
            elif operation == "generate_summary":
                return self._generate_summary(query_data)
            else:
                return json.dumps({"error": f"Unknown operation: {operation}"})
                
        except Exception as e:
            return json.dumps({"error": f"Record keeping operation failed: {str(e)}"})
    
    async def _arun(self, query: str) -> str:
        """Async execution of record keeping operation"""
        return self._run(query)
    
    def _create_record(self, data: Dict[str, Any]) -> str:
        """Create a new administrative record"""
        try:
            record_type = data["record_type"]
            educator_id = data["educator_id"]
            
            db = next(get_db())
            
            # Validate record type and create appropriate record
            if record_type == RecordType.ATTENDANCE.value:
                attendance_data = AttendanceRecord(**data["record_data"])
                record_data = attendance_data.dict()
            elif record_type == RecordType.GRADE.value:
                grade_data = GradeRecord(**data["record_data"])
                record_data = grade_data.dict()
            elif record_type == RecordType.COMMUNICATION.value:
                comm_data = CommunicationRecord(**data["record_data"])
                record_data = comm_data.dict()
            else:
                record_data = data["record_data"]
            
            # Create the record
            record = AdministrativeRecord(
                record_type=record_type,
                title=data["title"],
                description=data.get("description", ""),
                data=json.dumps(record_data),
                course_code=data.get("course_code"),
                student_id=data.get("student_id"),
                educator_id=educator_id
            )
            
            db.add(record)
            db.commit()
            db.refresh(record)
            
            return json.dumps({
                "success": True,
                "record_id": record.id,
                "message": f"{record_type} record created successfully"
            })
            
        except Exception as e:
            return json.dumps({"error": f"Failed to create record: {str(e)}"})
    
    def _update_record(self, data: Dict[str, Any]) -> str:
        """Update an existing record"""
        try:
            record_id = data["record_id"]
            educator_id = data["educator_id"]
            
            db = next(get_db())
            record = db.query(AdministrativeRecord).filter(
                AdministrativeRecord.id == record_id,
                AdministrativeRecord.educator_id == educator_id
            ).first()
            
            if not record:
                return json.dumps({"error": "Record not found or access denied"})
            
            # Update record fields
            if "title" in data:
                record.title = data["title"]
            if "description" in data:
                record.description = data["description"]
            if "data" in data:
                record.data = json.dumps(data["data"])
            if "status" in data:
                record.status = data["status"]
            
            record.updated_at = datetime.utcnow()
            db.commit()
            
            return json.dumps({
                "success": True,
                "message": "Record updated successfully"
            })
            
        except Exception as e:
            return json.dumps({"error": f"Failed to update record: {str(e)}"})
    
    def _get_records(self, data: Dict[str, Any]) -> str:
        """Get records based on criteria"""
        try:
            educator_id = data["educator_id"]
            record_type = data.get("record_type")
            course_code = data.get("course_code")
            student_id = data.get("student_id")
            limit = data.get("limit", 50)
            offset = data.get("offset", 0)
            
            db = next(get_db())
            query = db.query(AdministrativeRecord).filter(
                AdministrativeRecord.educator_id == educator_id
            )
            
            if record_type:
                query = query.filter(AdministrativeRecord.record_type == record_type)
            if course_code:
                query = query.filter(AdministrativeRecord.course_code == course_code)
            if student_id:
                query = query.filter(AdministrativeRecord.student_id == student_id)
            
            records = query.offset(offset).limit(limit).all()
            
            records_data = []
            for record in records:
                records_data.append({
                    "id": record.id,
                    "record_type": record.record_type,
                    "title": record.title,
                    "description": record.description,
                    "data": json.loads(record.data) if record.data else {},
                    "course_code": record.course_code,
                    "student_id": record.student_id,
                    "status": record.status,
                    "created_at": record.created_at.isoformat(),
                    "updated_at": record.updated_at.isoformat()
                })
            
            return json.dumps({
                "records": records_data,
                "total": len(records_data)
            })
            
        except Exception as e:
            return json.dumps({"error": f"Failed to get records: {str(e)}"})
    
    def _delete_record(self, data: Dict[str, Any]) -> str:
        """Delete a record (soft delete by changing status)"""
        try:
            record_id = data["record_id"]
            educator_id = data["educator_id"]
            
            db = next(get_db())
            record = db.query(AdministrativeRecord).filter(
                AdministrativeRecord.id == record_id,
                AdministrativeRecord.educator_id == educator_id
            ).first()
            
            if not record:
                return json.dumps({"error": "Record not found or access denied"})
            
            record.status = "deleted"
            record.updated_at = datetime.utcnow()
            db.commit()
            
            return json.dumps({
                "success": True,
                "message": "Record deleted successfully"
            })
            
        except Exception as e:
            return json.dumps({"error": f"Failed to delete record: {str(e)}"})
    
    def _search_records(self, data: Dict[str, Any]) -> str:
        """Search records by content"""
        try:
            educator_id = data["educator_id"]
            search_term = data["search_term"]
            record_types = data.get("record_types", [])
            
            db = next(get_db())
            query = db.query(AdministrativeRecord).filter(
                AdministrativeRecord.educator_id == educator_id,
                AdministrativeRecord.status == "active"
            )
            
            if record_types:
                query = query.filter(AdministrativeRecord.record_type.in_(record_types))
            
            # Search in title, description, and data fields
            search_filter = (
                AdministrativeRecord.title.contains(search_term) |
                AdministrativeRecord.description.contains(search_term) |
                AdministrativeRecord.data.contains(search_term)
            )
            query = query.filter(search_filter)
            
            records = query.all()
            
            records_data = []
            for record in records:
                records_data.append({
                    "id": record.id,
                    "record_type": record.record_type,
                    "title": record.title,
                    "description": record.description,
                    "data": json.loads(record.data) if record.data else {},
                    "course_code": record.course_code,
                    "student_id": record.student_id,
                    "created_at": record.created_at.isoformat()
                })
            
            return json.dumps({
                "records": records_data,
                "total": len(records_data),
                "search_term": search_term
            })
            
        except Exception as e:
            return json.dumps({"error": f"Failed to search records: {str(e)}"})
    
    def _generate_summary(self, data: Dict[str, Any]) -> str:
        """Generate summary of records"""
        try:
            educator_id = data["educator_id"]
            record_type = data.get("record_type")
            course_code = data.get("course_code")
            date_range = data.get("date_range", 30)  # days
            
            start_date = datetime.now() - timedelta(days=date_range)
            
            db = next(get_db())
            query = db.query(AdministrativeRecord).filter(
                AdministrativeRecord.educator_id == educator_id,
                AdministrativeRecord.created_at >= start_date,
                AdministrativeRecord.status == "active"
            )
            
            if record_type:
                query = query.filter(AdministrativeRecord.record_type == record_type)
            if course_code:
                query = query.filter(AdministrativeRecord.course_code == course_code)
            
            records = query.all()
            
            # Generate summary statistics
            summary = {
                "total_records": len(records),
                "record_types": {},
                "courses": {},
                "date_range": f"Last {date_range} days",
                "recent_activity": []
            }
            
            for record in records:
                # Count by record type
                if record.record_type not in summary["record_types"]:
                    summary["record_types"][record.record_type] = 0
                summary["record_types"][record.record_type] += 1
                
                # Count by course
                if record.course_code:
                    if record.course_code not in summary["courses"]:
                        summary["courses"][record.course_code] = 0
                    summary["courses"][record.course_code] += 1
                
                # Recent activity (last 10 records)
                if len(summary["recent_activity"]) < 10:
                    summary["recent_activity"].append({
                        "id": record.id,
                        "type": record.record_type,
                        "title": record.title,
                        "date": record.created_at.isoformat()
                    })
            
            return json.dumps(summary)
            
        except Exception as e:
            return json.dumps({"error": f"Failed to generate summary: {str(e)}"})
    
    def _validate_attendance_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and clean attendance data"""
        # Ensure required fields are present
        required_fields = ["course_code", "class_date", "student_id", "student_name", "attendance_status"]
        for field in required_fields:
            if field not in data:
                raise ValueError(f"Missing required field: {field}")
        
        # Validate attendance status
        valid_statuses = ["Present", "Absent", "Late", "Excused"]
        if data["attendance_status"] not in valid_statuses:
            raise ValueError(f"Invalid attendance status. Must be one of: {valid_statuses}")
        
        return data
    
    def _validate_grade_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate and clean grade data"""
        # Ensure required fields are present
        required_fields = ["course_code", "assignment_name", "student_id", "student_name", "points_earned", "points_possible"]
        for field in required_fields:
            if field not in data:
                raise ValueError(f"Missing required field: {field}")
        
        # Validate numeric fields
        try:
            points_earned = float(data["points_earned"])
            points_possible = float(data["points_possible"])
        except (ValueError, TypeError):
            raise ValueError("Points earned and points possible must be numeric")
        
        if points_possible <= 0:
            raise ValueError("Points possible must be greater than 0")
        
        if points_earned < 0:
            raise ValueError("Points earned cannot be negative")
        
        if points_earned > points_possible:
            raise ValueError("Points earned cannot exceed points possible")
        
        # Calculate percentage
        percentage = (points_earned / points_possible) * 100
        data["percentage"] = round(percentage, 2)
        
        return data


class RecordKeepingChain:
    """Main record keeping chain that orchestrates administrative data management"""
    
    def __init__(self):
        self.record_tool = RecordKeepingTool()
    
    def create_record(self, input_data: AdministrativeTaskInput) -> AdministrativeTaskOutput:
        """Create a new administrative record"""
        try:
            record_type = input_data.parameters.get("record_type")
            record_data = input_data.parameters.get("record_data", {})
            educator_id = input_data.educator_id
            
            # Validate record data based on type
            if record_type == RecordType.ATTENDANCE.value:
                record_data = self.record_tool._validate_attendance_data(record_data)
            elif record_type == RecordType.GRADE.value:
                record_data = self.record_tool._validate_grade_data(record_data)
            
            query = json.dumps({
                "operation": "create_record",
                "record_type": record_type,
                "title": input_data.parameters.get("title", f"{record_type.title()} Record"),
                "description": input_data.parameters.get("description", ""),
                "record_data": record_data,
                "course_code": input_data.parameters.get("course_code"),
                "student_id": input_data.parameters.get("student_id"),
                "educator_id": educator_id
            })
            
            result = self.record_tool._run(query)
            result_data = json.loads(result)
            
            if "error" in result_data:
                return AdministrativeTaskOutput(
                    success=False,
                    result={},
                    message=f"Failed to create record: {result_data['error']}"
                )
            
            return AdministrativeTaskOutput(
                success=result_data["success"],
                result=result_data,
                message=result_data["message"]
            )
            
        except Exception as e:
            return AdministrativeTaskOutput(
                success=False,
                result={},
                message=f"Record creation failed: {str(e)}"
            )
    
    def get_records(self, educator_id: int, record_type: str = None, course_code: str = None, 
                   student_id: str = None, limit: int = 50) -> List[Dict[str, Any]]:
        """Get records based on criteria"""
        query = json.dumps({
            "operation": "get_records",
            "educator_id": educator_id,
            "record_type": record_type,
            "course_code": course_code,
            "student_id": student_id,
            "limit": limit
        })
        
        result = self.record_tool._run(query)
        result_data = json.loads(result)
        
        if "error" in result_data:
            raise Exception(f"Failed to get records: {result_data['error']}")
        
        return result_data["records"]
    
    def search_records(self, educator_id: int, search_term: str, record_types: List[str] = None) -> List[Dict[str, Any]]:
        """Search records by content"""
        query = json.dumps({
            "operation": "search_records",
            "educator_id": educator_id,
            "search_term": search_term,
            "record_types": record_types or []
        })
        
        result = self.record_tool._run(query)
        result_data = json.loads(result)
        
        if "error" in result_data:
            raise Exception(f"Failed to search records: {result_data['error']}")
        
        return result_data["records"]
    
    def generate_summary(self, educator_id: int, record_type: str = None, course_code: str = None, 
                        date_range: int = 30) -> Dict[str, Any]:
        """Generate summary of records"""
        query = json.dumps({
            "operation": "generate_summary",
            "educator_id": educator_id,
            "record_type": record_type,
            "course_code": course_code,
            "date_range": date_range
        })
        
        result = self.record_tool._run(query)
        result_data = json.loads(result)
        
        if "error" in result_data:
            raise Exception(f"Failed to generate summary: {result_data['error']}")
        
        return result_data


# Global record keeping chain instance
recordkeeping_chain = RecordKeepingChain()
