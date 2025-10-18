"""
Compliance Reporting API endpoints for report generation
"""
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth import get_current_active_educator
from app.models.database import Educator, get_db
from app.chains.compliance_chain import (
    compliance_reporting_chain,
    ReportType,
    ReportFormat,
    AdministrativeTaskInput
)

router = APIRouter(prefix="/compliance", tags=["compliance"])


class ReportGenerationRequest(BaseModel):
    """Report generation request model"""
    report_type: ReportType = Field(..., description="Type of compliance report")
    title: str = Field(..., description="Report title")
    format: ReportFormat = Field(ReportFormat.TEXT, description="Output format")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Report-specific parameters")


class ReportResponse(BaseModel):
    """Report response model"""
    success: bool
    report_id: Optional[int] = None
    title: str
    content: str
    format: str
    sections: List[Dict[str, Any]] = []
    metadata: Dict[str, Any] = {}
    message: str


class ReportScheduleRequest(BaseModel):
    """Report scheduling request model"""
    report_type: ReportType = Field(..., description="Type of compliance report")
    title: str = Field(..., description="Report title")
    due_date: datetime = Field(..., description="When the report is due")
    format: ReportFormat = Field(ReportFormat.TEXT, description="Output format")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Report-specific parameters")


@router.post("/reports", response_model=ReportResponse)
async def generate_report(
    report_request: ReportGenerationRequest,
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Generate a compliance report"""
    try:
        # Create task input
        task_input = AdministrativeTaskInput(
            educator_id=current_educator.id,
            task_type="compliance_reporting",
            parameters={
                "report_type": report_request.report_type.value,
                "title": report_request.title,
                "format": report_request.format.value,
                "parameters": report_request.parameters
            }
        )
        
        # Execute compliance reporting chain
        result = compliance_reporting_chain.generate_report(task_input)
        
        if not result.success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.message
            )
        
        return ReportResponse(
            success=result.success,
            report_id=result.result.get("report_id"),
            title=result.result.get("title"),
            content=result.result.get("content"),
            format=result.result.get("format"),
            sections=result.result.get("sections", []),
            metadata=result.result.get("metadata", {}),
            message=result.message
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate report: {str(e)}"
        )


@router.get("/templates")
async def get_report_templates():
    """Get available report templates"""
    try:
        templates = compliance_reporting_chain.get_report_templates()
        return templates
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get report templates: {str(e)}"
        )


@router.post("/validate")
async def validate_report_data(
    report_type: ReportType,
    parameters: Dict[str, Any],
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Validate report data before generation"""
    try:
        validation_result = compliance_reporting_chain.validate_report_data(
            report_type=report_type.value,
            parameters=parameters
        )
        
        return validation_result
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to validate report data: {str(e)}"
        )


@router.post("/schedule")
async def schedule_report(
    schedule_request: ReportScheduleRequest,
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Schedule a report for future generation"""
    try:
        result = compliance_reporting_chain.schedule_report(
            educator_id=current_educator.id,
            report_type=schedule_request.report_type.value,
            title=schedule_request.title,
            due_date=schedule_request.due_date,
            format=schedule_request.format.value,
            parameters=schedule_request.parameters
        )
        
        if not result.get("success"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result.get("error", "Failed to schedule report")
            )
        
        return {
            "success": True,
            "report_id": result.get("report_id"),
            "message": result.get("message")
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to schedule report: {str(e)}"
        )


@router.get("/reports")
async def list_reports(
    report_type: Optional[str] = Query(None, description="Filter by report type"),
    status: Optional[str] = Query(None, description="Filter by report status"),
    current_educator: Educator = Depends(get_current_active_educator),
    db: Session = Depends(get_db)
):
    """List educator's reports"""
    try:
        from app.models.database import ComplianceReport
        
        query = db.query(ComplianceReport).filter(
            ComplianceReport.educator_id == current_educator.id
        )
        
        if report_type:
            query = query.filter(ComplianceReport.report_type == report_type)
        if status:
            query = query.filter(ComplianceReport.status == status)
        
        reports = query.order_by(ComplianceReport.created_at.desc()).all()
        
        reports_data = []
        for report in reports:
            reports_data.append({
                "id": report.id,
                "report_type": report.report_type,
                "title": report.title,
                "format": report.format,
                "status": report.status,
                "due_date": report.due_date.isoformat() if report.due_date else None,
                "submitted_date": report.submitted_date.isoformat() if report.submitted_date else None,
                "created_at": report.created_at.isoformat(),
                "updated_at": report.updated_at.isoformat()
            })
        
        return {
            "reports": reports_data,
            "count": len(reports_data)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list reports: {str(e)}"
        )


@router.get("/reports/{report_id}")
async def get_report(
    report_id: int,
    current_educator: Educator = Depends(get_current_active_educator),
    db: Session = Depends(get_db)
):
    """Get a specific report by ID"""
    try:
        from app.models.database import ComplianceReport
        
        report = db.query(ComplianceReport).filter(
            ComplianceReport.id == report_id,
            ComplianceReport.educator_id == current_educator.id
        ).first()
        
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report not found"
            )
        
        return {
            "id": report.id,
            "report_type": report.report_type,
            "title": report.title,
            "content": report.content,
            "format": report.format,
            "status": report.status,
            "due_date": report.due_date.isoformat() if report.due_date else None,
            "submitted_date": report.submitted_date.isoformat() if report.submitted_date else None,
            "created_at": report.created_at.isoformat(),
            "updated_at": report.updated_at.isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get report: {str(e)}"
        )


@router.put("/reports/{report_id}/submit")
async def submit_report(
    report_id: int,
    current_educator: Educator = Depends(get_current_active_educator),
    db: Session = Depends(get_db)
):
    """Submit a report (mark as submitted)"""
    try:
        from app.models.database import ComplianceReport
        
        report = db.query(ComplianceReport).filter(
            ComplianceReport.id == report_id,
            ComplianceReport.educator_id == current_educator.id
        ).first()
        
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report not found"
            )
        
        if report.status == "submitted":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Report already submitted"
            )
        
        report.status = "submitted"
        report.submitted_date = datetime.utcnow()
        report.updated_at = datetime.utcnow()
        db.commit()
        
        return {
            "success": True,
            "message": "Report submitted successfully",
            "report_id": report.id,
            "submitted_date": report.submitted_date.isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to submit report: {str(e)}"
        )


@router.delete("/reports/{report_id}")
async def delete_report(
    report_id: int,
    current_educator: Educator = Depends(get_current_active_educator),
    db: Session = Depends(get_db)
):
    """Delete a report"""
    try:
        from app.models.database import ComplianceReport
        
        report = db.query(ComplianceReport).filter(
            ComplianceReport.id == report_id,
            ComplianceReport.educator_id == current_educator.id
        ).first()
        
        if not report:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report not found"
            )
        
        if report.status == "submitted":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete submitted report"
            )
        
        db.delete(report)
        db.commit()
        
        return {
            "success": True,
            "message": "Report deleted successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete report: {str(e)}"
        )


# Quick report generation endpoints for common report types
@router.post("/reports/attendance-summary")
async def generate_attendance_summary(
    course_code: str,
    title: Optional[str] = None,
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Generate attendance summary report"""
    try:
        report_request = ReportGenerationRequest(
            report_type=ReportType.ATTENDANCE_SUMMARY,
            title=title or f"Attendance Summary - {course_code}",
            parameters={"course_code": course_code}
        )
        
        return await generate_report(report_request, current_educator)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate attendance summary: {str(e)}"
        )


@router.post("/reports/grade-distribution")
async def generate_grade_distribution(
    course_code: str,
    title: Optional[str] = None,
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Generate grade distribution report"""
    try:
        report_request = ReportGenerationRequest(
            report_type=ReportType.GRADE_DISTRIBUTION,
            title=title or f"Grade Distribution - {course_code}",
            parameters={"course_code": course_code}
        )
        
        return await generate_report(report_request, current_educator)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate grade distribution: {str(e)}"
        )


@router.post("/reports/department-activity")
async def generate_department_activity(
    days: int = 30,
    title: Optional[str] = None,
    current_educator: Educator = Depends(get_current_active_educator)
):
    """Generate department activity report"""
    try:
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        report_request = ReportGenerationRequest(
            report_type=ReportType.DEPARTMENT_ACTIVITY,
            title=title or f"Department Activity - Last {days} Days",
            parameters={
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat()
            }
        )
        
        return await generate_report(report_request, current_educator)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate department activity report: {str(e)}"
        )
