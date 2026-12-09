
"""
Student Attendance Management System
Flask + SQLite Web Application

Run locally:
    python app.py

Open:
    http://127.0.0.1:5000
"""

import os
import sqlite3
import csv
import io
from datetime import date

from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, Response
)

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter


# ---------------------------------------------------------------------------
# App configuration
# ---------------------------------------------------------------------------

app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "development-secret-key"
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATABASE = os.path.join(BASE_DIR, "attendance.db")


SUBJECTS = [
    "Python",
    "DBMS",
    "Data Analytics",
    "Machine Learning",
    "Computer Networks",
]

LOW_ATTENDANCE_THRESHOLD = 75.0


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

def get_db_connection():

    conn = sqlite3.connect(DATABASE)

    conn.row_factory = sqlite3.Row

    conn.execute("PRAGMA foreign_keys = ON;")

    return conn


def create_database():

    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            roll_number TEXT NOT NULL UNIQUE,
            department TEXT NOT NULL,
            year TEXT NOT NULL,
            email TEXT
        );
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            subject TEXT NOT NULL,
            status TEXT NOT NULL,

            FOREIGN KEY (student_id)
            REFERENCES students(id)
            ON DELETE CASCADE,

            UNIQUE (student_id, date, subject)
        );
    """)

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Calculation helpers
# ---------------------------------------------------------------------------

def safe_percentage(present, total):

    if total <= 0:
        return 0.0

    return round((present / total) * 100, 2)


def get_all_students(conn):

    return conn.execute(
        """
        SELECT *
        FROM students
        ORDER BY name COLLATE NOCASE ASC
        """
    ).fetchall()


def get_student_summary(conn):

    students = get_all_students(conn)

    summary = []

    for student in students:

        rows = conn.execute(
            """
            SELECT status
            FROM attendance
            WHERE student_id = ?
            """,
            (student["id"],)
        ).fetchall()

        total = len(rows)

        present = sum(
            1 for r in rows
            if r["status"] == "Present"
        )

        absent = total - present

        percentage = safe_percentage(present, total)

        if total == 0:
            badge = "No Data"

        elif percentage >= LOW_ATTENDANCE_THRESHOLD:
            badge = "Good"

        else:
            badge = "Low"

        summary.append({

            "id": student["id"],
            "name": student["name"],
            "roll_number": student["roll_number"],
            "department": student["department"],
            "year": student["year"],
            "email": student["email"],

            "total": total,
            "present": present,
            "absent": absent,

            "percentage": percentage,
            "badge": badge

        })

    return summary


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

@app.route("/")
def index():

    conn = get_db_connection()

    total_students = conn.execute(
        "SELECT COUNT(*) AS c FROM students"
    ).fetchone()["c"]

    today_str = date.today().isoformat()

    present_today = conn.execute(
        """
        SELECT COUNT(DISTINCT student_id) AS c
        FROM attendance
        WHERE date = ?
        AND status = 'Present'
        """,
        (today_str,)
    ).fetchone()["c"]

    totals_row = conn.execute(
        """
        SELECT

        SUM(
            CASE WHEN status = 'Present'
            THEN 1 ELSE 0 END
        ) AS present_count,

        SUM(
            CASE WHEN status = 'Absent'
            THEN 1 ELSE 0 END
        ) AS absent_count,

        COUNT(*) AS total_count

        FROM attendance
        """
    ).fetchone()

    total_present = totals_row["present_count"] or 0

    total_absent = totals_row["absent_count"] or 0

    total_records = totals_row["total_count"] or 0

    average_attendance = safe_percentage(
        total_present,
        total_records
    )

    summary = get_student_summary(conn)

    low_attendance_count = sum(
        1 for s in summary
        if s["total"] > 0
        and s["percentage"] < LOW_ATTENDANCE_THRESHOLD
    )

    conn.close()

    return render_template(
        "index.html",

        active_page="dashboard",

        total_students=total_students,

        present_today=present_today,

        average_attendance=average_attendance,

        low_attendance_count=low_attendance_count,

        chart_present=total_present,

        chart_absent=total_absent
    )


# ---------------------------------------------------------------------------
# Students
# ---------------------------------------------------------------------------

@app.route("/students")
def students():

    conn = get_db_connection()

    all_students = get_all_students(conn)

    conn.close()

    return render_template(
        "students.html",

        active_page="students",

        students=all_students,

        years=[
            "1st Year",
            "2nd Year",
            "3rd Year",
            "4th Year"
        ]
    )


# ---------------------------------------------------------------------------
# Add student
# ---------------------------------------------------------------------------

@app.route("/add_student", methods=["POST"])
def add_student():

    name = request.form.get("name", "").strip()

    roll_number = request.form.get(
        "roll_number", ""
    ).strip()

    department = request.form.get(
        "department", ""
    ).strip()

    year = request.form.get("year", "").strip()

    email = request.form.get("email", "").strip()

    if not name or not roll_number or not department or not year:

        flash(
            "Please fill in all required fields.",
            "error"
        )

        return redirect(url_for("students"))

    conn = get_db_connection()

    try:

        conn.execute(
            """
            INSERT INTO students
            (name, roll_number, department, year, email)

            VALUES (?, ?, ?, ?, ?)
            """,

            (
                name,
                roll_number,
                department,
                year,
                email or None
            )
        )

        conn.commit()

        flash(
            "Student added successfully!",
            "success"
        )

    except sqlite3.IntegrityError:

        flash(
            "Roll number already exists.",
            "error"
        )

    finally:

        conn.close()

    return redirect(url_for("students"))


# ---------------------------------------------------------------------------
# Edit student
# ---------------------------------------------------------------------------

@app.route("/edit_student/<int:student_id>", methods=["GET"])
def edit_student(student_id):

    conn = get_db_connection()

    student = conn.execute(
        "SELECT * FROM students WHERE id = ?",
        (student_id,)
    ).fetchone()

    conn.close()

    if student is None:

        flash("Student not found.", "error")

        return redirect(url_for("students"))

    return render_template(
        "edit_student.html",

        active_page="students",

        student=student,

        years=[
            "1st Year",
            "2nd Year",
            "3rd Year",
            "4th Year"
        ]
    )


@app.route("/edit_student/<int:student_id>", methods=["POST"])
def update_student(student_id):

    conn = get_db_connection()

    student = conn.execute(
        "SELECT * FROM students WHERE id = ?",
        (student_id,)
    ).fetchone()

    if student is None:

        conn.close()

        flash("Student not found.", "error")

        return redirect(url_for("students"))

    name = request.form.get("name", "").strip()

    roll_number = request.form.get(
        "roll_number", ""
    ).strip()

    department = request.form.get(
        "department", ""
    ).strip()

    year = request.form.get("year", "").strip()

    email = request.form.get("email", "").strip()

    if not name or not roll_number or not department or not year:

        conn.close()

        flash(
            "Please fill in all required fields.",
            "error"
        )

        return redirect(
            url_for("edit_student", student_id=student_id)
        )

    try:

        conn.execute(
            """
            UPDATE students

            SET name = ?,
                roll_number = ?,
                department = ?,
                year = ?,
                email = ?

            WHERE id = ?
            """,

            (
                name,
                roll_number,
                department,
                year,
                email or None,
                student_id
            )
        )

        conn.commit()

        flash(
            "Student updated successfully!",
            "success"
        )

    except sqlite3.IntegrityError:

        flash(
            "Roll number already exists.",
            "error"
        )

        conn.close()

        return redirect(
            url_for("edit_student", student_id=student_id)
        )

    conn.close()

    return redirect(url_for("students"))


# ---------------------------------------------------------------------------
# Delete student
# ---------------------------------------------------------------------------

@app.route("/delete_student/<int:student_id>")
def delete_student(student_id):

    conn = get_db_connection()

    student = conn.execute(
        "SELECT * FROM students WHERE id = ?",
        (student_id,)
    ).fetchone()

    if student is None:

        conn.close()

        flash("Student not found.", "error")

        return redirect(url_for("students"))

    conn.execute(
        "DELETE FROM attendance WHERE student_id = ?",
        (student_id,)
    )

    conn.execute(
        "DELETE FROM students WHERE id = ?",
        (student_id,)
    )

    conn.commit()

    conn.close()

    flash(
        "Student deleted successfully!",
        "success"
    )

    return redirect(url_for("students"))


# ---------------------------------------------------------------------------
# Attendance
# ---------------------------------------------------------------------------

@app.route("/attendance")
def attendance():

    conn = get_db_connection()

    all_students = get_all_students(conn)

    selected_date = (
        request.args.get("date", "").strip()
        or date.today().isoformat()
    )

    selected_subject = request.args.get(
        "subject", ""
    ).strip()

    if selected_subject not in SUBJECTS:
        selected_subject = SUBJECTS[0]

    existing_rows = conn.execute(
        """
        SELECT student_id, status
        FROM attendance
        WHERE date = ?
        AND subject = ?
        """,

        (
            selected_date,
            selected_subject
        )
    ).fetchall()

    existing_status = {
        row["student_id"]: row["status"]
        for row in existing_rows
    }

    conn.close()

    return render_template(
        "attendance.html",

        active_page="attendance",

        students=all_students,

        subjects=SUBJECTS,

        selected_date=selected_date,

        selected_subject=selected_subject,

        existing_status=existing_status
    )


# ---------------------------------------------------------------------------
# Save attendance
# ---------------------------------------------------------------------------

@app.route("/save_attendance", methods=["POST"])
def save_attendance():

    selected_date = (
        request.form.get("date", "").strip()
        or date.today().isoformat()
    )

    selected_subject = request.form.get(
        "subject", ""
    ).strip()

    if selected_subject not in SUBJECTS:

        flash(
            "Invalid subject selected.",
            "error"
        )

        return redirect(url_for("attendance"))

    conn = get_db_connection()

    all_students = get_all_students(conn)

    if not all_students:

        conn.close()

        flash(
            "No students found. Please add students first.",
            "error"
        )

        return redirect(url_for("attendance"))

    for student in all_students:

        status = request.form.get(
            f"status_{student['id']}",
            "Absent"
        )

        if status not in ("Present", "Absent"):
            status = "Absent"

        existing = conn.execute(
            """
            SELECT id
            FROM attendance

            WHERE student_id = ?
            AND date = ?
            AND subject = ?
            """,

            (
                student["id"],
                selected_date,
                selected_subject
            )
        ).fetchone()

        if existing:

            conn.execute(
                """
                UPDATE attendance
                SET status = ?
                WHERE id = ?
                """,

                (
                    status,
                    existing["id"]
                )
            )

        else:

            conn.execute(
                """
                INSERT INTO attendance
                (student_id, date, subject, status)

                VALUES (?, ?, ?, ?)
                """,

                (
                    student["id"],
                    selected_date,
                    selected_subject,
                    status
                )
            )

    conn.commit()

    conn.close()

    flash(
        "Attendance saved successfully!",
        "success"
    )

    return redirect(
        url_for(
            "attendance",
            date=selected_date,
            subject=selected_subject
        )
    )


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------

@app.route("/reports")
def reports():

    conn = get_db_connection()

    selected_subject = request.args.get(
        "subject", ""
    ).strip()

    if selected_subject not in SUBJECTS:
        selected_subject = SUBJECTS[0]

    subject_rows = conn.execute(
        """
        SELECT status
        FROM attendance
        WHERE subject = ?
        """,

        (selected_subject,)
    ).fetchall()

    total_records = len(subject_rows)

    present_count = sum(
        1 for r in subject_rows
        if r["status"] == "Present"
    )

    absent_count = total_records - present_count

    subject_percentage = safe_percentage(
        present_count,
        total_records
    )

    summary = get_student_summary(conn)

    conn.close()

    return render_template(
        "reports.html",

        active_page="reports",

        subjects=SUBJECTS,

        selected_subject=selected_subject,

        total_records=total_records,

        present_count=present_count,

        absent_count=absent_count,

        subject_percentage=subject_percentage,

        summary=summary
    )


# ---------------------------------------------------------------------------
# CSV report download
# ---------------------------------------------------------------------------

@app.route("/download_report")
def download_report():

    conn = get_db_connection()

    summary = get_student_summary(conn)

    conn.close()

    output = io.StringIO()

    writer = csv.writer(output)

    writer.writerow([
        "Name",
        "Roll Number",
        "Department",
        "Year",
        "Total Classes",
        "Present",
        "Absent",
        "Attendance Percentage"
    ])

    for s in summary:

        writer.writerow([
            s["name"],
            s["roll_number"],
            s["department"],
            s["year"],
            s["total"],
            s["present"],
            s["absent"],
            f"{s['percentage']}%"
        ])

    csv_data = output.getvalue()

    output.close()

    return Response(
        csv_data,

        mimetype="text/csv",

        headers={
            "Content-Disposition":
            "attachment; filename=attendance_report.csv"
        }
    )


# ---------------------------------------------------------------------------
# Excel report download
# ---------------------------------------------------------------------------

@app.route("/download_excel")
def download_excel():

    conn = get_db_connection()

    summary = get_student_summary(conn)

    conn.close()

    wb = Workbook()

    ws = wb.active

    ws.title = "Attendance Report"

    headers = [
        "Name",
        "Roll Number",
        "Department",
        "Year",
        "Total Classes",
        "Present",
        "Absent",
        "Attendance Percentage"
    ]

    ws.merge_cells(
        start_row=1,
        start_column=1,
        end_row=1,
        end_column=len(headers)
    )

    title_cell = ws.cell(
        row=1,
        column=1,
        value="Student Attendance Report"
    )

    title_cell.font = Font(
        size=16,
        bold=True,
        color="FFFFFF"
    )

    title_cell.alignment = Alignment(
        horizontal="center",
        vertical="center"
    )

    title_cell.fill = PatternFill(
        start_color="2563EB",
        end_color="2563EB",
        fill_type="solid"
    )

    ws.row_dimensions[1].height = 28

    header_fill = PatternFill(
        start_color="E5EDFF",
        end_color="E5EDFF",
        fill_type="solid"
    )

    for col_index, header in enumerate(headers, start=1):

        cell = ws.cell(
            row=2,
            column=col_index,
            value=header
        )

        cell.font = Font(bold=True)

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center"
        )

        cell.fill = header_fill

    row_index = 3

    for s in summary:

        ws.cell(row=row_index, column=1, value=s["name"])

        ws.cell(row=row_index, column=2, value=s["roll_number"])

        ws.cell(row=row_index, column=3, value=s["department"])

        ws.cell(row=row_index, column=4, value=s["year"])

        ws.cell(row=row_index, column=5, value=s["total"])

        ws.cell(row=row_index, column=6, value=s["present"])

        ws.cell(row=row_index, column=7, value=s["absent"])

        percent_cell = ws.cell(
            row=row_index,
            column=8,
            value=s["percentage"] / 100
        )

        percent_cell.number_format = "0.00%"

        row_index += 1

    widths = [
        22, 16, 20, 12,
        14, 10, 10, 20
    ]

    for col_index, width in enumerate(widths, start=1):

        ws.column_dimensions[
            get_column_letter(col_index)
        ].width = width

    ws.freeze_panes = "A3"

    stream = io.BytesIO()

    wb.save(stream)

    stream.seek(0)

    return Response(
        stream.read(),

        mimetype=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),

        headers={
            "Content-Disposition":
            "attachment; filename=attendance_report.xlsx"
        }
    )


# ---------------------------------------------------------------------------
# Error handlers
# ---------------------------------------------------------------------------

@app.errorhandler(404)
def not_found(e):

    return (
        """
        <h2 style='font-family:sans-serif;text-align:center;margin-top:80px;'>
            Page not found.
            <a href='/'>Go to Dashboard</a>
        </h2>
        """,
        404
    )


@app.errorhandler(500)
def server_error(e):

    return (
        """
        <h2 style='font-family:sans-serif;text-align:center;margin-top:80px;'>
            Something went wrong.
            <a href='/'>Go to Dashboard</a>
        </h2>
        """,
        500
    )


# ---------------------------------------------------------------------------
# Initialize database and run application
# ---------------------------------------------------------------------------

create_database()


if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
