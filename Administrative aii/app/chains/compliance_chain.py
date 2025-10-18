"""
Compliance Reporting Chain for Administrative Reporting
Handles generation of compliance reports, summaries, and regulatory documentation
"""
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from enum import Enum
from langchain.tools import BaseTool
from pydantic import BaseModel, Field

from app.langchain_config import AdministrativeTool, AdministrativeTaskInput, AdministrativeTaskOutput
from app.models.database import ComplianceReport, AdministrativeRecord, Educator, Meeting, get_db


class ReportType(str, Enum):
    """Types of compliance reports"""
    ATTENDANCE_SUMMARY = "attendance_summary"
    GRADE_DISTRIBUTION = "grade_distribution"
    DEPARTMENT_ACTIVITY = "department_activity"
    STUDENT_PROGRESS = "student_progress"
    FACULTY_LOAD = "faculty_load"
    COURSE_EVALUATION = "course_evaluation"
    BUDGET_SUMMARY = "budget_summary"
    ANNUAL_REVIEW = "annual_review"


class ReportFormat(str, Enum):
    """Report output formats"""
    TEXT = "text"
    HTML = "html"
    PDF = "pdf"
    JSON = "json"
    CSV = "csv"


class ComplianceReportRequest(BaseModel):
    """Model for compliance report requests"""
    report_type: ReportType = Field(description="Type of compliance report")
    title: str = Field(description="Report title")
    format: ReportFormat = Field(default=ReportFormat.TEXT, description="Output format")
    due_date: Optional[datetime] = Field(default=None, description="Report due date")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Report-specific parameters")
    educator_id: int = Field(description="ID of the educator generating the report")


class ReportSection(BaseModel):
    """Model for report sections"""
    title: str = Field(description="Section title")
    content: str = Field(description="Section content")
    data: Optional[Dict[str, Any]] = Field(default=None, description="Structured data for the section")


class ComplianceReportResult(BaseModel):
    """Model for compliance report results"""
    report_id: Optional[int] = None
    title: str
    content: str
    format: str
    sections: List[ReportSection] = []
    metadata: Dict[str, Any] = {}
    success: bool
    message: str


class ComplianceReportingTool(AdministrativeTool):
    """Tool for compliance reporting operations"""
    
    name: str = "compliance_reporter"
    description: str = "Generates compliance reports, summaries, and regulatory documentation for educational institutions"
    
    def _run(self, query: str) -> str:
        """Execute compliance reporting operation"""
        try:
            query_data = json.loads(query)
            operation = query_data.get("operation")
            
            if operation == "generate_report":
                return self._generate_report(query_data)
            elif operation == "get_report_templates":
                return self._get_report_templates(query_data)
            elif operation == "validate_report_data":
                return self._validate_report_data(query_data)
            elif operation == "format_report":
                return self._format_report(query_data)
            elif operation == "schedule_report":
                return self._schedule_report(query_data)
            else:
                return json.dumps({"error": f"Unknown operation: {operation}"})
                
        except Exception as e:
            return json.dumps({"error": f"Compliance reporting operation failed: {str(e)}"})
    
    async def _arun(self, query: str) -> str:
        """Async execution of compliance reporting operation"""
        return self._run(query)
    
    def _generate_report(self, data: Dict[str, Any]) -> str:
        """Generate a compliance report"""
        try:
            report_request = ComplianceReportRequest(**data["report_request"])
            educator_id = report_request.educator_id
            
            # Get educator information
            db = next(get_db())
            educator = db.query(Educator).filter(Educator.id == educator_id).first()
            if not educator:
                return json.dumps({"error": "Educator not found"})
            
            # Generate report content based on type
            if report_request.report_type == ReportType.ATTENDANCE_SUMMARY.value:
                report_content = self._generate_attendance_summary(educator_id, report_request.parameters)
            elif report_request.report_type == ReportType.GRADE_DISTRIBUTION.value:
                report_content = self._generate_grade_distribution(educator_id, report_request.parameters)
            elif report_request.report_type == ReportType.DEPARTMENT_ACTIVITY.value:
                report_content = self._generate_department_activity(educator_id, report_request.parameters)
            elif report_request.report_type == ReportType.STUDENT_PROGRESS.value:
                report_content = self._generate_student_progress(educator_id, report_request.parameters)
            elif report_request.report_type == ReportType.FACULTY_LOAD.value:
                report_content = self._generate_faculty_load(educator_id, report_request.parameters)
            else:
                return json.dumps({"error": f"Unsupported report type: {report_request.report_type}"})
            
            # Create report record in database
            report = ComplianceReport(
                report_type=report_request.report_type,
                title=report_request.title,
                content=report_content["content"],
                format=report_request.format.value,
                due_date=report_request.due_date,
                educator_id=educator_id
            )
            
            db.add(report)
            db.commit()
            db.refresh(report)
            
            result = ComplianceReportResult(
                report_id=report.id,
                title=report_request.title,
                content=report_content["content"],
                format=report_request.format.value,
                sections=report_content.get("sections", []),
                metadata=report_content.get("metadata", {}),
                success=True,
                message="Report generated successfully"
            )
            
            return json.dumps(result.dict())
            
        except Exception as e:
            return json.dumps({"error": f"Failed to generate report: {str(e)}"})
    
    def _generate_attendance_summary(self, educator_id: int, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Generate attendance summary report"""
        course_code = parameters.get("course_code")
        start_date = parameters.get("start_date")
        end_date = parameters.get("end_date")
        
        db = next(get_db())
        
        # Get attendance records
        query = db.query(AdministrativeRecord).filter(
            AdministrativeRecord.educator_id == educator_id,
            AdministrativeRecord.record_type == "attendance",
            AdministrativeRecord.status == "active"
        )
        
        if course_code:
            query = query.filter(AdministrativeRecord.course_code == course_code)
        
        records = query.all()
        
        # Process attendance data
        attendance_data = {}
        total_classes = 0
        
        for record in records:
            try:
                data = json.loads(record.data)
                student_id = data.get("student_id")
                student_name = data.get("student_name")
                status = data.get("attendance_status")
                class_date = data.get("class_date")
                
                if student_id not in attendance_data:
                    attendance_data[student_id] = {
                        "student_name": student_name,
                        "present": 0,
                        "absent": 0,
                        "late": 0,
                        "excused": 0,
                        "total": 0
                    }
                
                attendance_data[student_id][status.lower()] += 1
                attendance_data[student_id]["total"] += 1
                total_classes = max(total_classes, attendance_data[student_id]["total"])
                
            except (json.JSONDecodeError, KeyError):
                continue
        
        # Generate report content
        content = f"ATTENDANCE SUMMARY REPORT\n"
        content += f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        content += f"Course: {course_code or 'All Courses'}\n"
        content += f"Total Classes: {total_classes}\n\n"
        
        content += "STUDENT ATTENDANCE RECORDS:\n"
        content += "-" * 80 + "\n"
        
        sections = []
        for student_id, data in attendance_data.items():
            attendance_rate = (data["present"] / data["total"] * 100) if data["total"] > 0 else 0
            content += f"Student: {data['student_name']} ({student_id})\n"
            content += f"  Present: {data['present']} ({data['present']/data['total']*100:.1f}%)\n"
            content += f"  Absent: {data['absent']} ({data['absent']/data['total']*100:.1f}%)\n"
            content += f"  Late: {data['late']} ({data['late']/data['total']*100:.1f}%)\n"
            content += f"  Excused: {data['excused']} ({data['excused']/data['total']*100:.1f}%)\n"
            content += f"  Overall Attendance Rate: {attendance_rate:.1f}%\n\n"
            
            sections.append(ReportSection(
                title=f"Student: {data['student_name']}",
                content=f"Attendance Rate: {attendance_rate:.1f}%",
                data=data
            ))
        
        return {
            "content": content,
            "sections": [section.dict() for section in sections],
            "metadata": {
                "total_students": len(attendance_data),
                "total_classes": total_classes,
                "report_type": "attendance_summary"
            }
        }
    
    def _generate_grade_distribution(self, educator_id: int, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Generate grade distribution report"""
        course_code = parameters.get("course_code")
        
        db = next(get_db())
        
        # Get grade records
        query = db.query(AdministrativeRecord).filter(
            AdministrativeRecord.educator_id == educator_id,
            AdministrativeRecord.record_type == "grade",
            AdministrativeRecord.status == "active"
        )
        
        if course_code:
            query = query.filter(AdministrativeRecord.course_code == course_code)
        
        records = query.all()
        
        # Process grade data
        grades = []
        grade_distribution = {"A": 0, "B": 0, "C": 0, "D": 0, "F": 0}
        
        for record in records:
            try:
                data = json.loads(record.data)
                percentage = data.get("percentage", 0)
                grades.append(percentage)
                
                # Categorize grade
                if percentage >= 90:
                    grade_distribution["A"] += 1
                elif percentage >= 80:
                    grade_distribution["B"] += 1
                elif percentage >= 70:
                    grade_distribution["C"] += 1
                elif percentage >= 60:
                    grade_distribution["D"] += 1
                else:
                    grade_distribution["F"] += 1
                    
            except (json.JSONDecodeError, KeyError):
                continue
        
        # Calculate statistics
        total_grades = len(grades)
        average_grade = sum(grades) / total_grades if total_grades > 0 else 0
        
        # Generate report content
        content = f"GRADE DISTRIBUTION REPORT\n"
        content += f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        content += f"Course: {course_code or 'All Courses'}\n"
        content += f"Total Grades Recorded: {total_grades}\n"
        content += f"Average Grade: {average_grade:.1f}%\n\n"
        
        content += "GRADE DISTRIBUTION:\n"
        content += "-" * 40 + "\n"
        
        sections = []
        for letter_grade, count in grade_distribution.items():
            percentage = (count / total_grades * 100) if total_grades > 0 else 0
            content += f"Grade {letter_grade}: {count} students ({percentage:.1f}%)\n"
            
            sections.append(ReportSection(
                title=f"Grade {letter_grade}",
                content=f"{count} students ({percentage:.1f}%)",
                data={"count": count, "percentage": percentage}
            ))
        
        return {
            "content": content,
            "sections": [section.dict() for section in sections],
            "metadata": {
                "total_grades": total_grades,
                "average_grade": average_grade,
                "grade_distribution": grade_distribution,
                "report_type": "grade_distribution"
            }
        }
    
    def _generate_department_activity(self, educator_id: int, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Generate department activity report"""
        start_date = parameters.get("start_date", datetime.now() - timedelta(days=30))
        end_date = parameters.get("end_date", datetime.now())
        
        db = next(get_db())
        
        # Get educator information
        educator = db.query(Educator).filter(Educator.id == educator_id).first()
        
        # Get meetings
        meetings = db.query(Meeting).filter(
            Meeting.educator_id == educator_id,
            Meeting.start_time >= start_date,
            Meeting.start_time <= end_date
        ).all()
        
        # Get administrative records
        records = db.query(AdministrativeRecord).filter(
            AdministrativeRecord.educator_id == educator_id,
            AdministrativeRecord.created_at >= start_date,
            AdministrativeRecord.created_at <= end_date,
            AdministrativeRecord.status == "active"
        ).all()
        
        # Process data
        meeting_types = {}
        record_types = {}
        
        for meeting in meetings:
            meeting_type = meeting.meeting_type
            meeting_types[meeting_type] = meeting_types.get(meeting_type, 0) + 1
        
        for record in records:
            record_type = record.record_type
            record_types[record_type] = record_types.get(record_type, 0) + 1
        
        # Generate report content
        content = f"DEPARTMENT ACTIVITY REPORT\n"
        content += f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        content += f"Educator: {educator.name} ({educator.department})\n"
        content += f"Period: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}\n\n"
        
        content += "ACTIVITY SUMMARY:\n"
        content += "-" * 50 + "\n"
        content += f"Total Meetings: {len(meetings)}\n"
        content += f"Total Administrative Records: {len(records)}\n\n"
        
        content += "MEETING BREAKDOWN:\n"
        content += "-" * 30 + "\n"
        sections = []
        for meeting_type, count in meeting_types.items():
            content += f"{meeting_type.replace('_', ' ').title()}: {count}\n"
            sections.append(ReportSection(
                title=meeting_type.replace('_', ' ').title(),
                content=f"{count} meetings",
                data={"count": count}
            ))
        
        content += "\nADMINISTRATIVE RECORDS BREAKDOWN:\n"
        content += "-" * 40 + "\n"
        for record_type, count in record_types.items():
            content += f"{record_type.replace('_', ' ').title()}: {count}\n"
            sections.append(ReportSection(
                title=record_type.replace('_', ' ').title(),
                content=f"{count} records",
                data={"count": count}
            ))
        
        return {
            "content": content,
            "sections": [section.dict() for section in sections],
            "metadata": {
                "educator_name": educator.name,
                "department": educator.department,
                "total_meetings": len(meetings),
                "total_records": len(records),
                "meeting_types": meeting_types,
                "record_types": record_types,
                "report_type": "department_activity"
            }
        }
    
    def _generate_student_progress(self, educator_id: int, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Generate student progress report"""
        course_code = parameters.get("course_code")
        student_id = parameters.get("student_id")
        
        db = next(get_db())
        
        # Get records for specific student or course
        query = db.query(AdministrativeRecord).filter(
            AdministrativeRecord.educator_id == educator_id,
            AdministrativeRecord.status == "active"
        )
        
        if course_code:
            query = query.filter(AdministrativeRecord.course_code == course_code)
        if student_id:
            query = query.filter(AdministrativeRecord.student_id == student_id)
        
        records = query.all()
        
        # Process student data
        student_data = {}
        
        for record in records:
            try:
                data = json.loads(record.data)
                student_id_key = data.get("student_id")
                student_name = data.get("student_name")
                
                if student_id_key not in student_data:
                    student_data[student_id_key] = {
                        "student_name": student_name,
                        "grades": [],
                        "attendance": {"present": 0, "absent": 0, "late": 0, "excused": 0},
                        "communications": 0
                    }
                
                if record.record_type == "grade":
                    percentage = data.get("percentage", 0)
                    student_data[student_id_key]["grades"].append(percentage)
                elif record.record_type == "attendance":
                    status = data.get("attendance_status", "").lower()
                    if status in student_data[student_id_key]["attendance"]:
                        student_data[student_id_key]["attendance"][status] += 1
                elif record.record_type == "communication":
                    student_data[student_id_key]["communications"] += 1
                    
            except (json.JSONDecodeError, KeyError):
                continue
        
        # Generate report content
        content = f"STUDENT PROGRESS REPORT\n"
        content += f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        content += f"Course: {course_code or 'All Courses'}\n"
        content += f"Students: {len(student_data)}\n\n"
        
        content += "STUDENT PROGRESS SUMMARY:\n"
        content += "-" * 60 + "\n"
        
        sections = []
        for student_id_key, data in student_data.items():
            avg_grade = sum(data["grades"]) / len(data["grades"]) if data["grades"] else 0
            total_attendance = sum(data["attendance"].values())
            attendance_rate = (data["attendance"]["present"] / total_attendance * 100) if total_attendance > 0 else 0
            
            content += f"Student: {data['student_name']} ({student_id_key})\n"
            content += f"  Average Grade: {avg_grade:.1f}%\n"
            content += f"  Attendance Rate: {attendance_rate:.1f}%\n"
            content += f"  Communications: {data['communications']}\n"
            content += f"  Total Assignments: {len(data['grades'])}\n\n"
            
            sections.append(ReportSection(
                title=f"Student: {data['student_name']}",
                content=f"Avg Grade: {avg_grade:.1f}%, Attendance: {attendance_rate:.1f}%",
                data={
                    "student_id": student_id_key,
                    "average_grade": avg_grade,
                    "attendance_rate": attendance_rate,
                    "communications": data["communications"],
                    "total_assignments": len(data["grades"])
                }
            ))
        
        return {
            "content": content,
            "sections": [section.dict() for section in sections],
            "metadata": {
                "total_students": len(student_data),
                "course_code": course_code,
                "report_type": "student_progress"
            }
        }
    
    def _generate_faculty_load(self, educator_id: int, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Generate faculty workload report"""
        start_date = parameters.get("start_date", datetime.now() - timedelta(days=30))
        end_date = parameters.get("end_date", datetime.now())
        
        db = next(get_db())
        
        # Get educator information
        educator = db.query(Educator).filter(Educator.id == educator_id).first()
        
        # Get meetings and records
        meetings = db.query(Meeting).filter(
            Meeting.educator_id == educator_id,
            Meeting.start_time >= start_date,
            Meeting.start_time <= end_date
        ).all()
        
        records = db.query(AdministrativeRecord).filter(
            AdministrativeRecord.educator_id == educator_id,
            AdministrativeRecord.created_at >= start_date,
            AdministrativeRecord.created_at <= end_date,
            AdministrativeRecord.status == "active"
        ).all()
        
        # Calculate workload metrics
        total_meeting_hours = sum([
            (meeting.end_time - meeting.start_time).total_seconds() / 3600
            for meeting in meetings
        ])
        
        unique_courses = set(record.course_code for record in records if record.course_code)
        unique_students = set(record.student_id for record in records if record.student_id)
        
        # Generate report content
        content = f"FACULTY WORKLOAD REPORT\n"
        content += f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        content += f"Educator: {educator.name} ({educator.department})\n"
        content += f"Position: {educator.position}\n"
        content += f"Period: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}\n\n"
        
        content += "WORKLOAD SUMMARY:\n"
        content += "-" * 40 + "\n"
        content += f"Total Meetings: {len(meetings)}\n"
        content += f"Total Meeting Hours: {total_meeting_hours:.1f}\n"
        content += f"Total Administrative Records: {len(records)}\n"
        content += f"Unique Courses: {len(unique_courses)}\n"
        content += f"Unique Students: {len(unique_students)}\n\n"
        
        # Activity breakdown by day of week
        daily_activity = {"Monday": 0, "Tuesday": 0, "Wednesday": 0, "Thursday": 0, "Friday": 0, "Saturday": 0, "Sunday": 0}
        
        for meeting in meetings:
            day = meeting.start_time.strftime("%A")
            daily_activity[day] += 1
        
        content += "MEETING ACTIVITY BY DAY:\n"
        content += "-" * 30 + "\n"
        sections = []
        for day, count in daily_activity.items():
            content += f"{day}: {count} meetings\n"
            sections.append(ReportSection(
                title=day,
                content=f"{count} meetings",
                data={"count": count}
            ))
        
        return {
            "content": content,
            "sections": [section.dict() for section in sections],
            "metadata": {
                "educator_name": educator.name,
                "department": educator.department,
                "position": educator.position,
                "total_meetings": len(meetings),
                "total_meeting_hours": total_meeting_hours,
                "total_records": len(records),
                "unique_courses": len(unique_courses),
                "unique_students": len(unique_students),
                "daily_activity": daily_activity,
                "report_type": "faculty_load"
            }
        }
    
    def _get_report_templates(self, data: Dict[str, Any]) -> str:
        """Get available report templates"""
        templates = {
            "attendance_summary": {
                "description": "Summary of student attendance records",
                "required_parameters": ["course_code"],
                "optional_parameters": ["start_date", "end_date"]
            },
            "grade_distribution": {
                "description": "Distribution of grades across assignments",
                "required_parameters": ["course_code"],
                "optional_parameters": []
            },
            "department_activity": {
                "description": "Overview of departmental activities and meetings",
                "required_parameters": [],
                "optional_parameters": ["start_date", "end_date"]
            },
            "student_progress": {
                "description": "Individual student progress tracking",
                "required_parameters": ["course_code"],
                "optional_parameters": ["student_id"]
            },
            "faculty_load": {
                "description": "Faculty workload and activity analysis",
                "required_parameters": [],
                "optional_parameters": ["start_date", "end_date"]
            }
        }
        
        return json.dumps({"templates": templates})
    
    def _validate_report_data(self, data: Dict[str, Any]) -> str:
        """Validate report data completeness"""
        report_type = data.get("report_type")
        parameters = data.get("parameters", {})
        
        # Get template requirements
        templates_result = self._get_report_templates({})
        templates = json.loads(templates_result)["templates"]
        
        if report_type not in templates:
            return json.dumps({"error": f"Unknown report type: {report_type}"})
        
        template = templates[report_type]
        missing_required = []
        
        for param in template["required_parameters"]:
            if param not in parameters:
                missing_required.append(param)
        
        return json.dumps({
            "valid": len(missing_required) == 0,
            "missing_required": missing_required,
            "message": "Data validation completed"
        })
    
    def _format_report(self, data: Dict[str, Any]) -> str:
        """Format report for different output types"""
        content = data.get("content", "")
        format_type = data.get("format", "text")
        
        if format_type == "html":
            # Convert to HTML format
            html_content = content.replace("\n", "<br>")
            html_content = f"<html><body><pre>{html_content}</pre></body></html>"
            return json.dumps({"formatted_content": html_content})
        
        elif format_type == "json":
            # Convert to structured JSON
            return json.dumps({"formatted_content": content})
        
        else:
            # Return as plain text
            return json.dumps({"formatted_content": content})
    
    def _schedule_report(self, data: Dict[str, Any]) -> str:
        """Schedule a report for future generation"""
        try:
            report_request = ComplianceReportRequest(**data["report_request"])
            
            db = next(get_db())
            report = ComplianceReport(
                report_type=report_request.report_type,
                title=report_request.title,
                content="",  # Will be generated when due
                format=report_request.format.value,
                due_date=report_request.due_date,
                status="scheduled",
                educator_id=report_request.educator_id
            )
            
            db.add(report)
            db.commit()
            db.refresh(report)
            
            return json.dumps({
                "success": True,
                "report_id": report.id,
                "message": "Report scheduled successfully"
            })
            
        except Exception as e:
            return json.dumps({"error": f"Failed to schedule report: {str(e)}"})


class ComplianceReportingChain:
    """Main compliance reporting chain that orchestrates report generation"""
    
    def __init__(self):
        self.reporting_tool = ComplianceReportingTool()
    
    def generate_report(self, input_data: AdministrativeTaskInput) -> AdministrativeTaskOutput:
        """Generate a compliance report"""
        try:
            report_request_data = {
                "report_type": input_data.parameters.get("report_type"),
                "title": input_data.parameters.get("title", "Compliance Report"),
                "format": input_data.parameters.get("format", "text"),
                "due_date": input_data.parameters.get("due_date"),
                "parameters": input_data.parameters.get("parameters", {}),
                "educator_id": input_data.educator_id
            }
            
            query = json.dumps({
                "operation": "generate_report",
                "report_request": report_request_data
            })
            
            result = self.reporting_tool._run(query)
            result_data = json.loads(result)
            
            if "error" in result_data:
                return AdministrativeTaskOutput(
                    success=False,
                    result={},
                    message=f"Failed to generate report: {result_data['error']}"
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
                message=f"Report generation failed: {str(e)}"
            )
    
    def get_report_templates(self) -> Dict[str, Any]:
        """Get available report templates"""
        query = json.dumps({"operation": "get_report_templates"})
        result = self.reporting_tool._run(query)
        return json.loads(result)
    
    def validate_report_data(self, report_type: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Validate report data"""
        query = json.dumps({
            "operation": "validate_report_data",
            "report_type": report_type,
            "parameters": parameters
        })
        result = self.reporting_tool._run(query)
        return json.loads(result)
    
    def schedule_report(self, educator_id: int, report_type: str, title: str, 
                       due_date: datetime, format: str = "text", parameters: Dict[str, Any] = None) -> Dict[str, Any]:
        """Schedule a report for future generation"""
        report_request_data = {
            "report_type": report_type,
            "title": title,
            "format": format,
            "due_date": due_date.isoformat() if due_date else None,
            "parameters": parameters or {},
            "educator_id": educator_id
        }
        
        query = json.dumps({
            "operation": "schedule_report",
            "report_request": report_request_data
        })
        
        result = self.reporting_tool._run(query)
        return json.loads(result)


# Global compliance reporting chain instance
compliance_reporting_chain = ComplianceReportingChain()
