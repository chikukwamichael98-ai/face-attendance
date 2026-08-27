from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.db import attendance_collection, employees_collection

from typing import Dict, Any, Optional

import io


# ============================================================
# OPTIONAL EXCEL SUPPORT
# ============================================================

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    OPENPYXL_AVAILABLE = True

except ImportError:
    OPENPYXL_AVAILABLE = False


# ============================================================
# OPTIONAL PDF SUPPORT
# ============================================================

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import (
        getSampleStyleSheet,
        ParagraphStyle,
    )
    from reportlab.lib.units import inch
    from reportlab.platypus import (
        SimpleDocTemplate,
        Table,
        TableStyle,
        Paragraph,
        Spacer,
    )
    from reportlab.lib.enums import TA_CENTER

    REPORTLAB_AVAILABLE = True

except ImportError:
    REPORTLAB_AVAILABLE = False


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/reports",
    tags=["reports"],
)


# ============================================================
# TIMEZONE
# ============================================================

ZIMBABWE_TZ = ZoneInfo("Africa/Harare")


# ============================================================
# DATETIME HELPERS
# ============================================================

def ensure_datetime(value):
    """
    Convert a MongoDB datetime/string into a datetime object.

    MongoDB/PyMongo commonly returns BSON datetimes as naive UTC
    datetimes unless tz_aware=True is configured.

    We therefore treat naive datetimes as UTC.
    """

    if value is None:
        return None

    if isinstance(value, datetime):

        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)

        return value

    if isinstance(value, str):

        try:
            parsed = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )

            if parsed.tzinfo is None:
                parsed = parsed.replace(
                    tzinfo=timezone.utc
                )

            return parsed

        except ValueError:
            return None

    return None


def to_zimbabwe_time(value):
    """
    Convert datetime to Zimbabwe local time.
    """

    dt = ensure_datetime(value)

    if dt is None:
        return None

    return dt.astimezone(ZIMBABWE_TZ)


def format_time(value):
    """
    Format a datetime as HH:MM:SS in Zimbabwe time.
    """

    local_dt = to_zimbabwe_time(value)

    if local_dt is None:
        return "N/A"

    return local_dt.strftime("%H:%M:%S")


def format_datetime(value):
    """
    Format datetime for API output.
    """

    local_dt = to_zimbabwe_time(value)

    if local_dt is None:
        return None

    return local_dt.isoformat()


def format_hours(check_in, check_out=None):
    """
    Calculate hours worked.

    Examples:

        08:00 -> 16:00
        returns "8h 0m"

        08:00 -> 17:30
        returns "9h 30m"

    If employee is still checked in, current Zimbabwe time
    is used.

    For an absent employee, returns "--".
    """

    start = ensure_datetime(check_in)

    if start is None:
        return "--"

    end = ensure_datetime(check_out)

    if end is None:
        end = datetime.now(timezone.utc)

    duration = end - start

    total_seconds = int(
        duration.total_seconds()
    )

    # Prevent negative values
    if total_seconds < 0:
        return "0h 0m"

    hours = total_seconds // 3600

    minutes = (
        total_seconds % 3600
    ) // 60

    return f"{hours}h {minutes}m"


def calculate_duration_hours(check_in, check_out=None):
    """
    Return decimal hours.

    Example:
        8 hours 30 minutes -> 8.5
    """

    start = ensure_datetime(check_in)

    if start is None:
        return 0

    end = ensure_datetime(check_out)

    if end is None:
        end = datetime.now(timezone.utc)

    seconds = (
        end - start
    ).total_seconds()

    if seconds < 0:
        return 0

    return round(
        seconds / 3600,
        2
    )


def get_day_utc_range(date_string: str):
    """
    Convert a Zimbabwe date into UTC datetime boundaries.

    Example:

        2026-08-16

    Zimbabwe:

        2026-08-16 00:00
        through
        2026-08-16 23:59:59

    becomes the appropriate UTC range.
    """

    try:
        date_obj = datetime.strptime(
            date_string,
            "%Y-%m-%d"
        ).date()

    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=(
                "Invalid date format. "
                "Use YYYY-MM-DD"
            ),
        )

    local_start = datetime(
        date_obj.year,
        date_obj.month,
        date_obj.day,
        0,
        0,
        0,
        tzinfo=ZIMBABWE_TZ,
    )

    local_end = local_start + timedelta(
        days=1
    )

    utc_start = local_start.astimezone(
        timezone.utc
    )

    utc_end = local_end.astimezone(
        timezone.utc
    )

    return (
        utc_start,
        utc_end,
        date_obj,
    )


# ============================================================
# ATTENDANCE DATA
# ============================================================

async def _get_attendance_data(
    start_date: datetime,
    end_date: datetime,
    employee_id: Optional[str] = None,
):
    """
    Fetch attendance records and employees.

    start_date/end_date should be timezone-aware UTC values.
    """

    att_col = attendance_collection()
    emp_col = employees_collection()

    # MongoDB stores BSON dates in UTC.
    # Use naive UTC values for compatibility with normal
    # PyMongo timezone handling.
    query_start = start_date.astimezone(
        timezone.utc
    ).replace(tzinfo=None)

    query_end = end_date.astimezone(
        timezone.utc
    ).replace(tzinfo=None)

    filters = {
        "check_in": {
            "$gte": query_start,
            "$lt": query_end,
        }
    }

    if employee_id:
        filters["employee_id"] = employee_id

    records = []

    cursor = (
        att_col
        .find(filters)
        .sort("check_in", 1)
    )

    async for record in cursor:
        records.append(record)

    all_employees = await emp_col.find(
        {},
        {
            "employee_id": 1,
            "name": 1,
            "department": 1,
            "role": 1,
        },
    ).to_list(None)

    return (
        records,
        all_employees,
    )


# ============================================================
# EXCEL GENERATOR
# ============================================================

def _generate_excel_buffer(
    title: str,
    headers: list,
    data: list,
) -> io.BytesIO:

    if not OPENPYXL_AVAILABLE:
        raise HTTPException(
            status_code=500,
            detail=(
                "Excel export not available. "
                "Install openpyxl."
            ),
        )

    wb = Workbook()

    ws = wb.active

    ws.title = "Report"

    # --------------------------------------------------------
    # TITLE
    # --------------------------------------------------------

    ws["A1"] = title

    ws["A1"].font = Font(
        size=14,
        bold=True,
    )

    ws.merge_cells(
        "A1:"
        + get_column_letter(
            len(headers)
        )
        + "1"
    )

    # --------------------------------------------------------
    # GENERATED TIME
    # --------------------------------------------------------

    generated_time = datetime.now(
        ZIMBABWE_TZ
    ).strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    ws["A2"] = (
        f"Generated: {generated_time}"
    )

    ws["A2"].font = Font(
        size=10,
        italic=True,
    )

    ws.merge_cells(
        "A2:"
        + get_column_letter(
            len(headers)
        )
        + "2"
    )

    # --------------------------------------------------------
    # HEADER
    # --------------------------------------------------------

    header_fill = PatternFill(
        start_color="4472C4",
        end_color="4472C4",
        fill_type="solid",
    )

    header_font = Font(
        color="FFFFFF",
        bold=True,
    )

    for col_num, header in enumerate(
        headers,
        1,
    ):

        cell = ws.cell(
            row=4,
            column=col_num,
        )

        cell.value = header

        cell.fill = header_fill

        cell.font = header_font

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
        )

    # --------------------------------------------------------
    # DATA
    # --------------------------------------------------------

    thin_border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )

    for row_num, row_data in enumerate(
        data,
        5,
    ):

        for col_num, value in enumerate(
            row_data,
            1,
        ):

            cell = ws.cell(
                row=row_num,
                column=col_num,
            )

            cell.value = value

            cell.border = thin_border

            cell.alignment = Alignment(
                horizontal="left",
                vertical="center",
            )

    # --------------------------------------------------------
    # COLUMN WIDTHS
    # --------------------------------------------------------

    widths = {
        1: 16,
        2: 22,
        3: 22,
        4: 16,
        5: 16,
        6: 16,
        7: 18,
    }

    for col_num in range(
        1,
        len(headers) + 1,
    ):

        width = widths.get(
            col_num,
            20,
        )

        ws.column_dimensions[
            get_column_letter(col_num)
        ].width = width

    # --------------------------------------------------------
    # SAVE
    # --------------------------------------------------------

    buffer = io.BytesIO()

    wb.save(buffer)

    buffer.seek(0)

    return buffer


# ============================================================
# DAILY REPORT
# ============================================================

@router.get("/daily/{date}")
async def export_daily_report(
    date: str,
    format: str = Query(
        "json",
        pattern="^(json|excel|pdf)$",
    ),
) -> Dict[str, Any]:

    """
    Daily attendance report.

    Example:

        /reports/daily/2026-08-16

    Includes:

        Employee
        Employee ID
        Department
        Check In
        Check Out
        Hours Worked
        Status
    """

    (
        utc_start,
        utc_end,
        target_date,
    ) = get_day_utc_range(date)

    records, all_employees = (
        await _get_attendance_data(
            utc_start,
            utc_end,
        )
    )

    # --------------------------------------------------------
    # Build employee map
    # --------------------------------------------------------

    employee_map = {}

    for emp in all_employees:

        emp_id = emp.get(
            "employee_id"
        )

        if emp_id:
            employee_map[
                emp_id
            ] = emp

    # --------------------------------------------------------
    # Build attendance map
    # --------------------------------------------------------

    attendance_map = {}

    for record in records:

        emp_id = record.get(
            "employee_id"
        )

        if not emp_id:
            continue

        # If multiple records exist, use latest check-in.
        existing = attendance_map.get(
            emp_id
        )

        if existing is None:
            attendance_map[
                emp_id
            ] = record

        else:

            old_check_in = ensure_datetime(
                existing.get("check_in")
            )

            new_check_in = ensure_datetime(
                record.get("check_in")
            )

            if (
                new_check_in
                and (
                    not old_check_in
                    or new_check_in
                    > old_check_in
                )
            ):
                attendance_map[
                    emp_id
                ] = record

    # --------------------------------------------------------
    # Build report
    # --------------------------------------------------------

    report_data = []

    present_employees = set()

    for emp in all_employees:

        emp_id = emp.get(
            "employee_id"
        )

        record = attendance_map.get(
            emp_id
        )

        # ----------------------------------------------------
        # PRESENT
        # ----------------------------------------------------

        if record:

            present_employees.add(
                emp_id
            )

            check_in = record.get(
                "check_in"
            )

            check_out = record.get(
                "check_out"
            )

            status = record.get(
                "status"
            )

            if status == "checked_out":
                display_status = "Checked Out"
            else:
                display_status = "Present"

            report_data.append(
                {
                    "employee_id": emp_id,
                    "name": emp.get(
                        "name",
                        "Unknown",
                    ),
                    "department": emp.get(
                        "department",
                        "N/A",
                    ),
                    "check_in_time": format_time(
                        check_in
                    ),
                    "check_out_time": format_time(
                        check_out
                    )
                    if check_out
                    else "—",
                    "hours_worked": format_hours(
                        check_in,
                        check_out,
                    ),
                    "status": display_status,
                }
            )

        # ----------------------------------------------------
        # ABSENT
        # ----------------------------------------------------

        else:

            report_data.append(
                {
                    "employee_id": emp_id,
                    "name": emp.get(
                        "name",
                        "Unknown",
                    ),
                    "department": emp.get(
                        "department",
                        "N/A",
                    ),
                    "check_in_time": "—",
                    "check_out_time": "—",
                    "hours_worked": "--",
                    "status": "Absent",
                }
            )

    # ========================================================
    # EXCEL
    # ========================================================

    if format == "excel":

        headers = [
            "Employee ID",
            "Name",
            "Department",
            "Check In",
            "Check Out",
            "Hours Worked",
            "Status",
        ]

        data = []

        for row in report_data:

            data.append(
                [
                    row["employee_id"],
                    row["name"],
                    row["department"],
                    row["check_in_time"],
                    row["check_out_time"],
                    row["hours_worked"],
                    row["status"],
                ]
            )

        buffer = _generate_excel_buffer(
            f"Daily Attendance Report - {date}",
            headers,
            data,
        )

        return StreamingResponse(
            iter([buffer.getvalue()]),
            media_type=(
                "application/"
                "vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
            headers={
                "Content-Disposition":
                    f"attachment; "
                    f"filename=daily_attendance_{date}.xlsx"
            },
        )

    # ========================================================
    # PDF
    # ========================================================

    if format == "pdf":

        if not REPORTLAB_AVAILABLE:
            raise HTTPException(
                status_code=500,
                detail=(
                    "PDF export not available. "
                    "Install reportlab."
                ),
            )

        buffer = io.BytesIO()

        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=20,
            leftMargin=20,
            topMargin=30,
            bottomMargin=30,
        )

        elements = []

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "CustomTitle",
            parent=styles["Heading1"],
            fontSize=16,
            textColor=colors.HexColor(
                "#4472C4"
            ),
            spaceAfter=12,
            alignment=TA_CENTER,
        )

        elements.append(
            Paragraph(
                f"Daily Attendance Report - {date}",
                title_style,
            )
        )

        elements.append(
            Spacer(
                1,
                0.2 * inch,
            )
        )

        table_data = [
            [
                "Employee ID",
                "Name",
                "Department",
                "Check In",
                "Check Out",
                "Hours",
                "Status",
            ]
        ]

        for row in report_data:

            table_data.append(
                [
                    row["employee_id"],
                    row["name"],
                    row["department"],
                    row["check_in_time"],
                    row["check_out_time"],
                    row["hours_worked"],
                    row["status"],
                ]
            )

        table = Table(
            table_data,
            colWidths=[
                0.85 * inch,
                1.1 * inch,
                1.2 * inch,
                0.8 * inch,
                0.8 * inch,
                0.8 * inch,
                0.9 * inch,
            ],
            repeatRows=1,
        )

        table.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, 0),
                        colors.HexColor(
                            "#4472C4"
                        ),
                    ),
                    (
                        "TEXTCOLOR",
                        (0, 0),
                        (-1, 0),
                        colors.white,
                    ),
                    (
                        "FONTNAME",
                        (0, 0),
                        (-1, 0),
                        "Helvetica-Bold",
                    ),
                    (
                        "FONTSIZE",
                        (0, 0),
                        (-1, -1),
                        7,
                    ),
                    (
                        "ALIGN",
                        (0, 0),
                        (-1, -1),
                        "CENTER",
                    ),
                    (
                        "VALIGN",
                        (0, 0),
                        (-1, -1),
                        "MIDDLE",
                    ),
                    (
                        "GRID",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        colors.grey,
                    ),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [
                            colors.white,
                            colors.HexColor(
                                "#F2F2F2"
                            ),
                        ],
                    ),
                    (
                        "TOPPADDING",
                        (0, 0),
                        (-1, -1),
                        6,
                    ),
                    (
                        "BOTTOMPADDING",
                        (0, 0),
                        (-1, -1),
                        6,
                    ),
                ]
            )
        )

        elements.append(table)

        doc.build(elements)

        buffer.seek(0)

        return StreamingResponse(
            iter([buffer.getvalue()]),
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                    f"attachment; "
                    f"filename=daily_attendance_{date}.pdf"
            },
        )

    # ========================================================
    # JSON
    # ========================================================

    return {
        "status": "success",
        "data": {
            "date": date,
            "total_employees": len(
                all_employees
            ),
            "present": len(
                present_employees
            ),
            "absent": (
                len(all_employees)
                - len(present_employees)
            ),
            "attendance_percentage": round(
                (
                    len(present_employees)
                    / len(all_employees)
                    * 100
                )
                if all_employees
                else 0,
                2,
            ),
            "records": report_data,
        },
    }


# ============================================================
# RANGE REPORT
# ============================================================

@router.get("/range")
async def export_attendance_range(
    start_date: str,
    end_date: str,
    employee_id: Optional[str] = Query(None),
    format: str = Query(
        "json",
        pattern="^(json|excel|pdf)$",
    ),
):

    """
    Attendance report for a date range.

    Shows:

        Employee
        Employee ID
        Department
        Days Present
        Days Absent
        Attendance %
    """

    try:

        start_date_obj = datetime.strptime(
            start_date,
            "%Y-%m-%d",
        ).date()

        end_date_obj = datetime.strptime(
            end_date,
            "%Y-%m-%d",
        ).date()

    except ValueError:

        raise HTTPException(
            status_code=400,
            detail=(
                "Invalid date format. "
                "Use YYYY-MM-DD"
            ),
        )

    if end_date_obj < start_date_obj:

        raise HTTPException(
            status_code=400,
            detail=(
                "end_date cannot be before "
                "start_date"
            ),
        )

    local_start = datetime(
        start_date_obj.year,
        start_date_obj.month,
        start_date_obj.day,
        tzinfo=ZIMBABWE_TZ,
    )

    local_end = datetime(
        end_date_obj.year,
        end_date_obj.month,
        end_date_obj.day,
        tzinfo=ZIMBABWE_TZ,
    ) + timedelta(days=1)

    records, all_employees = (
        await _get_attendance_data(
            local_start.astimezone(
                timezone.utc
            ),
            local_end.astimezone(
                timezone.utc
            ),
            employee_id,
        )
    )

    # --------------------------------------------------------
    # EMPLOYEE SUMMARY
    # --------------------------------------------------------

    employee_summary = {}

    employees_for_report = all_employees

    if employee_id:

        employees_for_report = [
            emp
            for emp in all_employees
            if emp.get(
                "employee_id"
            ) == employee_id
        ]

    for emp in employees_for_report:

        emp_id = emp.get(
            "employee_id"
        )

        employee_summary[
            emp_id
        ] = {
            "employee_id": emp_id,
            "name": emp.get(
                "name"
            ),
            "department": emp.get(
                "department"
            ),
            "days_present": 0,
            "days_absent": 0,
        }

    # --------------------------------------------------------
    # GROUP RECORDS BY DATE
    # --------------------------------------------------------

    records_by_date = {}

    for record in records:

        check_in = ensure_datetime(
            record.get("check_in")
        )

        if not check_in:
            continue

        local_check_in = check_in.astimezone(
            ZIMBABWE_TZ
        )

        date_key = local_check_in.date().isoformat()

        if date_key not in records_by_date:
            records_by_date[
                date_key
            ] = set()

        records_by_date[
            date_key
        ].add(
            record.get("employee_id")
        )

    # --------------------------------------------------------
    # COUNT DAYS
    # --------------------------------------------------------

    current_date = start_date_obj

    days_in_range = 0

    while current_date <= end_date_obj:

        days_in_range += 1

        date_key = current_date.isoformat()

        present_today = records_by_date.get(
            date_key,
            set(),
        )

        for emp_id in employee_summary:

            if emp_id in present_today:

                employee_summary[
                    emp_id
                ]["days_present"] += 1

            else:

                employee_summary[
                    emp_id
                ]["days_absent"] += 1

        current_date += timedelta(
            days=1
        )

    report_data = list(
        employee_summary.values()
    )

    # ========================================================
    # EXCEL
    # ========================================================

    if format == "excel":

        headers = [
            "Employee ID",
            "Name",
            "Department",
            "Days Present",
            "Days Absent",
            "Attendance %",
        ]

        data = []

        for row in report_data:

            total_days = (
                row["days_present"]
                + row["days_absent"]
            )

            percentage = (
                row["days_present"]
                / total_days
                * 100
                if total_days > 0
                else 0
            )

            data.append(
                [
                    row["employee_id"],
                    row["name"],
                    row["department"],
                    row["days_present"],
                    row["days_absent"],
                    f"{percentage:.2f}%",
                ]
            )

        buffer = _generate_excel_buffer(
            (
                f"Attendance Report "
                f"{start_date} to {end_date}"
            ),
            headers,
            data,
        )

        return StreamingResponse(
            iter([buffer.getvalue()]),
            media_type=(
                "application/"
                "vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
            headers={
                "Content-Disposition":
                    f"attachment; "
                    f"filename=attendance_report_"
                    f"{start_date}_to_{end_date}.xlsx"
            },
        )

    # ========================================================
    # PDF
    # ========================================================

    if format == "pdf":

        if not REPORTLAB_AVAILABLE:
            raise HTTPException(
                status_code=500,
                detail=(
                    "PDF export not available. "
                    "Install reportlab."
                ),
            )

        buffer = io.BytesIO()

        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
        )

        elements = []

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "RangeTitle",
            parent=styles["Heading1"],
            fontSize=14,
            textColor=colors.HexColor(
                "#4472C4"
            ),
            spaceAfter=12,
            alignment=TA_CENTER,
        )

        elements.append(
            Paragraph(
                (
                    f"Attendance Report: "
                    f"{start_date} to {end_date}"
                ),
                title_style,
            )
        )

        elements.append(
            Spacer(
                1,
                0.2 * inch,
            )
        )

        table_data = [
            [
                "Employee ID",
                "Name",
                "Department",
                "Days Present",
                "Days Absent",
                "Attendance %",
            ]
        ]

        for row in report_data:

            total_days = (
                row["days_present"]
                + row["days_absent"]
            )

            percentage = (
                row["days_present"]
                / total_days
                * 100
                if total_days > 0
                else 0
            )

            table_data.append(
                [
                    row["employee_id"],
                    row["name"],
                    row["department"],
                    str(
                        row["days_present"]
                    ),
                    str(
                        row["days_absent"]
                    ),
                    f"{percentage:.2f}%",
                ]
            )

        table = Table(
            table_data,
            colWidths=[
                1.0 * inch,
                1.2 * inch,
                1.3 * inch,
                1.0 * inch,
                1.0 * inch,
                1.0 * inch,
            ],
            repeatRows=1,
        )

        table.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, 0),
                        colors.HexColor(
                            "#4472C4"
                        ),
                    ),
                    (
                        "TEXTCOLOR",
                        (0, 0),
                        (-1, 0),
                        colors.white,
                    ),
                    (
                        "FONTNAME",
                        (0, 0),
                        (-1, 0),
                        "Helvetica-Bold",
                    ),
                    (
                        "FONTSIZE",
                        (0, 0),
                        (-1, -1),
                        9,
                    ),
                    (
                        "ALIGN",
                        (0, 0),
                        (-1, -1),
                        "CENTER",
                    ),
                    (
                        "GRID",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        colors.grey,
                    ),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [
                            colors.white,
                            colors.lightgrey,
                        ],
                    ),
                ]
            )
        )

        elements.append(table)

        doc.build(elements)

        buffer.seek(0)

        return StreamingResponse(
            iter([buffer.getvalue()]),
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                    f"attachment; "
                    f"filename=attendance_report_"
                    f"{start_date}_to_{end_date}.pdf"
            },
        )

    # ========================================================
    # JSON
    # ========================================================

    return {
        "status": "success",
        "data": {
            "period": {
                "start_date": start_date,
                "end_date": end_date,
                "days": days_in_range,
            },
            "records": report_data,
        },
    }


# ============================================================
# MONTHLY REPORT
# ============================================================

@router.get("/monthly/{year}/{month}")
async def export_monthly_report(
    year: int,
    month: int,
    format: str = Query(
        "json",
        pattern="^(json|excel|pdf)$",
    ),
):

    """
    Monthly attendance report.
    """

    if month < 1 or month > 12:

        raise HTTPException(
            status_code=400,
            detail="Month must be 1-12",
        )

    # --------------------------------------------------------
    # MONTH START
    # --------------------------------------------------------

    month_start_date = datetime(
        year,
        month,
        1,
        tzinfo=ZIMBABWE_TZ,
    )

    # --------------------------------------------------------
    # NEXT MONTH
    # --------------------------------------------------------

    if month == 12:

        next_month = datetime(
            year + 1,
            1,
            1,
            tzinfo=ZIMBABWE_TZ,
        )

    else:

        next_month = datetime(
            year,
            month + 1,
            1,
            tzinfo=ZIMBABWE_TZ,
        )

    # --------------------------------------------------------
    # ATTENDANCE DATA
    # --------------------------------------------------------

    records, all_employees = (
        await _get_attendance_data(
            month_start_date.astimezone(
                timezone.utc
            ),
            next_month.astimezone(
                timezone.utc
            ),
        )
    )

    # --------------------------------------------------------
    # EMPLOYEE SUMMARY
    # --------------------------------------------------------

    employee_summary = {}

    for emp in all_employees:

        emp_id = emp.get(
            "employee_id"
        )

        employee_summary[
            emp_id
        ] = {
            "employee_id": emp_id,
            "name": emp.get(
                "name"
            ),
            "department": emp.get(
                "department"
            ),
            "days_present": 0,
        }

    # --------------------------------------------------------
    # RECORDS BY DATE
    # --------------------------------------------------------

    records_by_date = {}

    for record in records:

        check_in = ensure_datetime(
            record.get("check_in")
        )

        if not check_in:
            continue

        local_check_in = check_in.astimezone(
            ZIMBABWE_TZ
        )

        date_key = (
            local_check_in
            .date()
            .isoformat()
        )

        if date_key not in records_by_date:

            records_by_date[
                date_key
            ] = set()

        records_by_date[
            date_key
        ].add(
            record.get(
                "employee_id"
            )
        )

    # --------------------------------------------------------
    # NUMBER OF DAYS
    # --------------------------------------------------------

    first_day = month_start_date.date()

    last_day = (
        next_month
        - timedelta(seconds=1)
    ).date()

    days_in_month = (
        last_day - first_day
    ).days + 1

    # --------------------------------------------------------
    # WORKING DAYS
    # --------------------------------------------------------

    working_days = 0

    current_date = first_day

    while current_date <= last_day:

        # Monday = 0
        # Sunday = 6

        if current_date.weekday() < 5:
            working_days += 1

        current_date += timedelta(
            days=1
        )

    # --------------------------------------------------------
    # COUNT PRESENT DAYS
    # --------------------------------------------------------

    current_date = first_day

    while current_date <= last_day:

        date_key = current_date.isoformat()

        # Only count weekdays as working days.
        if current_date.weekday() < 5:

            present_today = (
                records_by_date.get(
                    date_key,
                    set(),
                )
            )

            for emp_id in employee_summary:

                if emp_id in present_today:

                    employee_summary[
                        emp_id
                    ]["days_present"] += 1

        current_date += timedelta(
            days=1
        )

    # --------------------------------------------------------
    # REPORT DATA
    # --------------------------------------------------------

    report_data = []

    for row in employee_summary.values():

        days_present = row[
            "days_present"
        ]

        days_absent = max(
            0,
            working_days
            - days_present,
        )

        percentage = (
            days_present
            / working_days
            * 100
            if working_days > 0
            else 0
        )

        report_data.append(
            {
                "employee_id": row[
                    "employee_id"
                ],
                "name": row[
                    "name"
                ],
                "department": row[
                    "department"
                ],
                "days_present": days_present,
                "days_absent": days_absent,
                "attendance_percentage":
                    round(
                        percentage,
                        2,
                    ),
            }
        )

    # ========================================================
    # EXCEL
    # ========================================================

    if format == "excel":

        headers = [
            "Employee ID",
            "Name",
            "Department",
            "Days Present",
            "Days Absent",
            "Attendance %",
        ]

        data = []

        for row in report_data:

            data.append(
                [
                    row["employee_id"],
                    row["name"],
                    row["department"],
                    row["days_present"],
                    row["days_absent"],
                    (
                        f'{row["attendance_percentage"]:.2f}%'
                    ),
                ]
            )

        buffer = _generate_excel_buffer(
            (
                f"Monthly Report - "
                f"{year}-{month:02d}"
            ),
            headers,
            data,
        )

        return StreamingResponse(
            iter([buffer.getvalue()]),
            media_type=(
                "application/"
                "vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
            headers={
                "Content-Disposition":
                    f"attachment; "
                    f"filename=monthly_report_"
                    f"{year}_{month:02d}.xlsx"
            },
        )

    # ========================================================
    # PDF
    # ========================================================

    if format == "pdf":

        if not REPORTLAB_AVAILABLE:
            raise HTTPException(
                status_code=500,
                detail=(
                    "PDF export not available. "
                    "Install reportlab."
                ),
            )

        buffer = io.BytesIO()

        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
        )

        elements = []

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "MonthlyTitle",
            parent=styles["Heading1"],
            fontSize=14,
            textColor=colors.HexColor(
                "#4472C4"
            ),
            spaceAfter=12,
            alignment=TA_CENTER,
        )

        elements.append(
            Paragraph(
                (
                    f"Monthly Attendance Report - "
                    f"{year}-{month:02d}"
                ),
                title_style,
            )
        )

        elements.append(
            Spacer(
                1,
                0.2 * inch,
            )
        )

        table_data = [
            [
                "Employee ID",
                "Name",
                "Department",
                "Days Present",
                "Days Absent",
                "Attendance %",
            ]
        ]

        for row in report_data:

            table_data.append(
                [
                    row["employee_id"],
                    row["name"],
                    row["department"],
                    str(
                        row["days_present"]
                    ),
                    str(
                        row["days_absent"]
                    ),
                    (
                        f'{row["attendance_percentage"]:.2f}%'
                    ),
                ]
            )

        table = Table(
            table_data,
            colWidths=[
                0.9 * inch,
                1.1 * inch,
                1.2 * inch,
                1.0 * inch,
                1.0 * inch,
                1.0 * inch,
            ],
            repeatRows=1,
        )

        table.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, 0),
                        colors.HexColor(
                            "#4472C4"
                        ),
                    ),
                    (
                        "TEXTCOLOR",
                        (0, 0),
                        (-1, 0),
                        colors.white,
                    ),
                    (
                        "FONTNAME",
                        (0, 0),
                        (-1, 0),
                        "Helvetica-Bold",
                    ),
                    (
                        "FONTSIZE",
                        (0, 0),
                        (-1, -1),
                        9,
                    ),
                    (
                        "ALIGN",
                        (0, 0),
                        (-1, -1),
                        "CENTER",
                    ),
                    (
                        "GRID",
                        (0, 0),
                        (-1, -1),
                        0.5,
                        colors.grey,
                    ),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [
                            colors.white,
                            colors.lightgrey,
                        ],
                    ),
                ]
            )
        )

        elements.append(table)

        doc.build(elements)

        buffer.seek(0)

        return StreamingResponse(
            iter([buffer.getvalue()]),
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                    f"attachment; "
                    f"filename=monthly_report_"
                    f"{year}_{month:02d}.pdf"
            },
        )

    # ========================================================
    # JSON
    # ========================================================

    return {
        "status": "success",
        "data": {
            "period": (
                f"{year}-{month:02d}"
            ),
            "working_days": working_days,
            "records": report_data,
        },
    }