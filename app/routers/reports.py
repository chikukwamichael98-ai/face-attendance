from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse
from datetime import datetime, timedelta
from app.db import attendance_collection, employees_collection
from typing import Dict, Any, Optional
import io
import json
from datetime import datetime as dt

# Import Excel and PDF libraries
try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
    from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

router = APIRouter(prefix="/reports", tags=["reports"])


async def _get_attendance_data(start_date: datetime, end_date: datetime, employee_id: Optional[str] = None):
    """Helper function to fetch attendance data"""
    att_col = attendance_collection()
    emp_col = employees_collection()
    
    filters = {
        "timestamp": {"$gte": start_date, "$lte": end_date},
        "status": "check-in"
    }
    
    if employee_id:
        filters["employee_id"] = employee_id
    
    # Get all attendance records
    records = []
    cursor = att_col.find(filters).sort("timestamp", 1)
    async for record in cursor:
        records.append(record)
    
    # Get all employees for reference
    all_employees = await emp_col.find({}, {"employee_id": 1, "name": 1, "department": 1, "role": 1}).to_list(None)
    
    return records, all_employees


def _generate_excel_buffer(title: str, headers: list, data: list) -> io.BytesIO:
    """Generate Excel file in memory"""
    if not OPENPYXL_AVAILABLE:
        raise HTTPException(status_code=500, detail="Excel export not available. Install openpyxl.")
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Report"
    
    # Add title
    ws['A1'] = title
    ws['A1'].font = Font(size=14, bold=True)
    ws.merge_cells('A1:' + get_column_letter(len(headers)) + '1')
    
    # Add timestamp
    ws['A2'] = f"Generated: {datetime.utcnow().isoformat()}"
    ws['A2'].font = Font(size=10, italic=True)
    ws.merge_cells('A2:' + get_column_letter(len(headers)) + '2')
    
    # Add headers
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=4, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
    
    # Add data
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    for row_num, row_data in enumerate(data, 5):
        for col_num, value in enumerate(row_data, 1):
            cell = ws.cell(row=row_num, column=col_num)
            cell.value = value
            cell.border = thin_border
            cell.alignment = Alignment(horizontal="left", vertical="center")
    
    # Adjust column widths
    for col_num in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(col_num)].width = 20
    
    # Save to buffer
    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer


@router.get("/daily/{date}")
async def export_daily_report(
    date: str,
    format: str = Query("json", regex="^(json|excel|pdf)$")
) -> Dict[str, Any]:
    """
    Export daily attendance report.
    
    Parameters:
    - date: Date in ISO format (2024-01-15)
    - format: Export format (json, excel, pdf)
    """
    try:
        target_date = datetime.fromisoformat(date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format")
    
    day_start = datetime(target_date.year, target_date.month, target_date.day, 0, 0, 0)
    day_end = datetime(target_date.year, target_date.month, target_date.day, 23, 59, 59)
    
    records, all_employees = await _get_attendance_data(day_start, day_end)
    emp_col = employees_collection()
    
    # Build report data
    report_data = []
    present_employees = set()
    
    for record in records:
        emp_id = record.get("employee_id")
        present_employees.add(emp_id)
        
        emp = await emp_col.find_one({"employee_id": emp_id})
        timestamp = record.get("timestamp")
        time_str = timestamp.strftime("%H:%M:%S") if hasattr(timestamp, "strftime") else str(timestamp)
        
        report_data.append({
            "employee_id": emp_id,
            "name": emp.get("name") if emp else "Unknown",
            "department": emp.get("department") if emp else "N/A",
            "check_in_time": time_str,
            "status": "Present"
        })
    
    # Add absent employees
    for emp in all_employees:
        emp_id = emp.get("employee_id")
        if emp_id not in present_employees:
            report_data.append({
                "employee_id": emp_id,
                "name": emp.get("name"),
                "department": emp.get("department"),
                "check_in_time": "N/A",
                "status": "Absent"
            })
    
    if format == "excel":
        headers = ["Employee ID", "Name", "Department", "Check-in Time", "Status"]
        data = [[r["employee_id"], r["name"], r["department"], r["check_in_time"], r["status"]] for r in report_data]
        
        buffer = _generate_excel_buffer(f"Daily Attendance Report - {date}", headers, data)
        return StreamingResponse(
            iter([buffer.getvalue()]),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=daily_attendance_{date}.xlsx"}
        )
    
    elif format == "pdf":
        if not REPORTLAB_AVAILABLE:
            raise HTTPException(status_code=500, detail="PDF export not available. Install reportlab.")
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        elements = []
        
        # Title
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            textColor=colors.HexColor('#4472C4'),
            spaceAfter=12,
            alignment=TA_CENTER
        )
        elements.append(Paragraph(f"Daily Attendance Report - {date}", title_style))
        elements.append(Spacer(1, 0.3*inch))
        
        # Table
        table_data = [["Employee ID", "Name", "Department", "Check-in Time", "Status"]]
        for r in report_data:
            table_data.append([r["employee_id"], r["name"], r["department"], r["check_in_time"], r["status"]])
        
        table = Table(table_data, colWidths=[1.2*inch, 1.5*inch, 1.5*inch, 1.3*inch, 1*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4472C4')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
        ]))
        elements.append(table)
        
        doc.build(elements)
        buffer.seek(0)
        
        return StreamingResponse(
            iter([buffer.getvalue()]),
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=daily_attendance_{date}.pdf"}
        )
    
    else:  # json
        return {
            "status": "success",
            "data": {
                "date": date,
                "total_employees": len(all_employees),
                "present": len(present_employees),
                "absent": len(all_employees) - len(present_employees),
                "attendance_percentage": round((len(present_employees) / len(all_employees) * 100) if len(all_employees) > 0 else 0, 2),
                "records": report_data
            }
        }


@router.get("/range")
async def export_attendance_range(
    start_date: str,
    end_date: str,
    employee_id: Optional[str] = Query(None),
    format: str = Query("json", regex="^(json|excel|pdf)$")
) -> Dict[str, Any]:
    """
    Export attendance report for a date range.
    """
    try:
        start = datetime.fromisoformat(start_date.replace("Z", "+00:00"))
        end = datetime.fromisoformat(end_date.replace("Z", "+00:00"))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format")
    
    if "T" not in end_date:
        end = end.replace(hour=23, minute=59, second=59)
    
    records, all_employees = await _get_attendance_data(start, end, employee_id)
    emp_col = employees_collection()
    
    # Build summary by employee
    employee_summary = {}
    for emp in all_employees:
        emp_id = emp.get("employee_id")
        employee_summary[emp_id] = {
            "employee_id": emp_id,
            "name": emp.get("name"),
            "department": emp.get("department"),
            "days_present": 0,
            "days_absent": 0
        }
    
    # Count presence by day
    days_in_range = (end - start).days + 1
    for day_offset in range(days_in_range):
        current_date = start + timedelta(days=day_offset)
        day_start = datetime(current_date.year, current_date.month, current_date.day, 0, 0, 0)
        day_end = datetime(current_date.year, current_date.month, current_date.day, 23, 59, 59)
        
        present_today = set()
        att_col = attendance_collection()
        day_cursor = att_col.find({
            "timestamp": {"$gte": day_start, "$lte": day_end},
            "status": "check-in"
        })
        async for record in day_cursor:
            present_today.add(record.get("employee_id"))
        
        for emp_id in employee_summary:
            if emp_id in present_today:
                employee_summary[emp_id]["days_present"] += 1
            else:
                employee_summary[emp_id]["days_absent"] += 1
    
    # Prepare report data
    report_data = list(employee_summary.values())
    
    if format == "excel":
        headers = ["Employee ID", "Name", "Department", "Days Present", "Days Absent", "Attendance %"]
        data = []
        for r in report_data:
            total = r["days_present"] + r["days_absent"]
            percentage = (r["days_present"] / total * 100) if total > 0 else 0
            data.append([
                r["employee_id"],
                r["name"],
                r["department"],
                r["days_present"],
                r["days_absent"],
                f"{round(percentage, 2)}%"
            ])
        
        buffer = _generate_excel_buffer(f"Attendance Report {start_date} to {end_date}", headers, data)
        return StreamingResponse(
            iter([buffer.getvalue()]),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=attendance_report_{start_date}_to_{end_date}.xlsx"}
        )
    
    elif format == "pdf":
        if not REPORTLAB_AVAILABLE:
            raise HTTPException(status_code=500, detail="PDF export not available. Install reportlab.")
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        elements = []
        
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=14,
            textColor=colors.HexColor('#4472C4'),
            spaceAfter=12,
            alignment=TA_CENTER
        )
        elements.append(Paragraph(f"Attendance Report: {start_date} to {end_date}", title_style))
        elements.append(Spacer(1, 0.2*inch))
        
        # Table
        table_data = [["Employee ID", "Name", "Department", "Days Present", "Days Absent", "Attendance %"]]
        for r in report_data:
            total = r["days_present"] + r["days_absent"]
            percentage = round((r["days_present"] / total * 100) if total > 0 else 0, 2)
            table_data.append([
                r["employee_id"],
                r["name"],
                r["department"],
                str(r["days_present"]),
                str(r["days_absent"]),
                f"{percentage}%"
            ])
        
        table = Table(table_data, colWidths=[1*inch, 1.2*inch, 1.2*inch, 1*inch, 1*inch, 1*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4472C4')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
        ]))
        elements.append(table)
        
        doc.build(elements)
        buffer.seek(0)
        
        return StreamingResponse(
            iter([buffer.getvalue()]),
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=attendance_report_{start_date}_to_{end_date}.pdf"}
        )
    
    else:  # json
        return {
            "status": "success",
            "data": {
                "period": {
                    "start_date": start_date,
                    "end_date": end_date,
                    "days": days_in_range
                },
                "records": report_data
            }
        }


@router.get("/monthly/{year}/{month}")
async def export_monthly_report(
    year: int,
    month: int,
    format: str = Query("json", regex="^(json|excel|pdf)$")
) -> Dict[str, Any]:
    """
    Export monthly attendance report.
    """
    if month < 1 or month > 12:
        raise HTTPException(status_code=400, detail="Month must be 1-12")
    
    month_start = datetime(year, month, 1, 0, 0, 0)
    if month == 12:
        month_end = datetime(year + 1, 1, 1, 0, 0, 0) - timedelta(seconds=1)
    else:
        month_end = datetime(year, month + 1, 1, 0, 0, 0) - timedelta(seconds=1)
    
    records, all_employees = await _get_attendance_data(month_start, month_end)
    
    # Build summary
    employee_summary = {}
    for emp in all_employees:
        emp_id = emp.get("employee_id")
        employee_summary[emp_id] = {
            "employee_id": emp_id,
            "name": emp.get("name"),
            "department": emp.get("department"),
            "days_present": 0
        }
    
    # Count days
    days_in_month = (month_end - month_start).days + 1
    working_days = sum(1 for d in range(1, days_in_month + 1) if datetime(year, month, d).weekday() < 5)
    
    for day_offset in range(days_in_month):
        current_date = month_start + timedelta(days=day_offset)
        day_start = datetime(current_date.year, current_date.month, current_date.day, 0, 0, 0)
        day_end = datetime(current_date.year, current_date.month, current_date.day, 23, 59, 59)
        
        present_today = set()
        att_col = attendance_collection()
        day_cursor = att_col.find({
            "timestamp": {"$gte": day_start, "$lte": day_end},
            "status": "check-in"
        })
        async for record in day_cursor:
            present_today.add(record.get("employee_id"))
        
        for emp_id in employee_summary:
            if emp_id in present_today:
                employee_summary[emp_id]["days_present"] += 1
    
    report_data = list(employee_summary.values())
    
    if format == "excel":
        headers = ["Employee ID", "Name", "Department", "Days Present", "Days Absent", "Attendance %"]
        data = []
        for r in report_data:
            absent = working_days - r["days_present"]
            percentage = (r["days_present"] / working_days * 100) if working_days > 0 else 0
            data.append([
                r["employee_id"],
                r["name"],
                r["department"],
                r["days_present"],
                absent,
                f"{round(percentage, 2)}%"
            ])
        
        buffer = _generate_excel_buffer(f"Monthly Report - {year}-{month:02d}", headers, data)
        return StreamingResponse(
            iter([buffer.getvalue()]),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=monthly_report_{year}_{month:02d}.xlsx"}
        )
    
    elif format == "pdf":
        if not REPORTLAB_AVAILABLE:
            raise HTTPException(status_code=500, detail="PDF export not available. Install reportlab.")
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        elements = []
        
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=14,
            textColor=colors.HexColor('#4472C4'),
            spaceAfter=12,
            alignment=TA_CENTER
        )
        elements.append(Paragraph(f"Monthly Attendance Report - {year}-{month:02d}", title_style))
        elements.append(Spacer(1, 0.2*inch))
        
        # Table
        table_data = [["Employee ID", "Name", "Department", "Days Present", "Days Absent", "Attendance %"]]
        for r in report_data:
            absent = working_days - r["days_present"]
            percentage = round((r["days_present"] / working_days * 100) if working_days > 0 else 0, 2)
            table_data.append([
                r["employee_id"],
                r["name"],
                r["department"],
                str(r["days_present"]),
                str(absent),
                f"{percentage}%"
            ])
        
        table = Table(table_data, colWidths=[0.9*inch, 1.1*inch, 1.1*inch, 0.9*inch, 0.9*inch, 0.9*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4472C4')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
        ]))
        elements.append(table)
        
        doc.build(elements)
        buffer.seek(0)
        
        return StreamingResponse(
            iter([buffer.getvalue()]),
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=monthly_report_{year}_{month:02d}.pdf"}
        )
    
    else:  # json
        return {
            "status": "success",
            "data": {
                "period": f"{year}-{month:02d}",
                "working_days": working_days,
                "records": report_data
            }
        }
