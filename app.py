
from flask import Flask, render_template, request, redirect, url_for, make_response
import csv
import io
import sqlite3

from recommender import (
    recommend_career,
    analyze_skill_gap,
    career_data
)

app = Flask(__name__)


# Database Connection
def get_db_connection():
    conn = sqlite3.connect("students.db")
    conn.row_factory = sqlite3.Row
    return conn


# Create Database Tables
def create_table():

    conn = get_db_connection()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            department TEXT NOT NULL,
            year TEXT NOT NULL,
            skills TEXT NOT NULL,
            interests TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS academic_performance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER UNIQUE,
            semester TEXT NOT NULL,
            cgpa REAL NOT NULL,
            percentage REAL NOT NULL,
            backlogs INTEGER NOT NULL,
            FOREIGN KEY (student_id) REFERENCES students(id)
        )
    """)

    conn.commit()
    conn.close()


# Home Page
@app.route("/")
def home():

    return render_template("index.html")


# Student Registration
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"].strip()
        email = request.form["email"].strip()
        department = request.form["department"].strip()
        year = request.form["year"]
        skills = request.form["skills"].strip()
        interests = request.form["interests"].strip()

        conn = get_db_connection()

        conn.execute("""
            INSERT INTO students
            (name, email, department, year, skills, interests)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, email, department, year, skills, interests))

        conn.commit()
        conn.close()

        return render_template(
            "register.html",
            success="Student Registered Successfully!"
        )

    return render_template("register.html")


# Student Dashboard
@app.route("/dashboard")
def dashboard():

    conn = get_db_connection()

    students = conn.execute("""
        SELECT
            students.*,
            academic_performance.semester,
            academic_performance.cgpa,
            academic_performance.percentage,
            academic_performance.backlogs

        FROM students

        LEFT JOIN academic_performance
        ON students.id = academic_performance.student_id

        ORDER BY students.id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        students=students
    )


# Academic Performance
@app.route("/academic", methods=["GET", "POST"])
def academic():

    conn = get_db_connection()

    if request.method == "POST":

        try:
            student_id = int(request.form["student_id"])
            semester = request.form["semester"]
            cgpa = float(request.form["cgpa"])
            percentage = float(request.form["percentage"])
            backlogs = int(request.form["backlogs"])

        except (ValueError, TypeError):

            students = conn.execute(
                "SELECT * FROM students"
            ).fetchall()

            conn.close()

            return render_template(
                "academic.html",
                students=students,
                error="Please enter valid academic details."
            )

        if not (
            0 <= cgpa <= 10
            and 0 <= percentage <= 100
            and backlogs >= 0
        ):

            students = conn.execute(
                "SELECT * FROM students"
            ).fetchall()

            conn.close()

            return render_template(
                "academic.html",
                students=students,
                error="Enter valid academic details."
            )

        student = conn.execute(
            "SELECT id FROM students WHERE id = ?",
            (student_id,)
        ).fetchone()

        if student is None:

            students = conn.execute(
                "SELECT * FROM students"
            ).fetchall()

            conn.close()

            return render_template(
                "academic.html",
                students=students,
                error="Please select a valid student."
            )

        conn.execute("""
            INSERT INTO academic_performance
            (student_id, semester, cgpa, percentage, backlogs)

            VALUES (?, ?, ?, ?, ?)

            ON CONFLICT(student_id) DO UPDATE SET
                semester = excluded.semester,
                cgpa = excluded.cgpa,
                percentage = excluded.percentage,
                backlogs = excluded.backlogs

        """, (
            student_id,
            semester,
            cgpa,
            percentage,
            backlogs
        ))

        conn.commit()
        conn.close()

        return redirect(url_for("academic", success="saved"))

    students = conn.execute(
        "SELECT * FROM students ORDER BY name"
    ).fetchall()

    conn.close()

    success = request.args.get("success")

    return render_template(
        "academic.html",
        students=students,
        success=(
            "Academic Details Saved Successfully!"
            if success == "saved" else None
        )
    )


# AI Career Recommendation
@app.route("/recommend", methods=["GET", "POST"])
def recommend():

    conn = get_db_connection()

    students = conn.execute(
        "SELECT * FROM students ORDER BY name"
    ).fetchall()

    recommendations = []
    selected_student = None

    if request.method == "POST":

        student_id = request.form["student_id"]

        selected_student = conn.execute(
            "SELECT * FROM students WHERE id = ?",
            (student_id,)
        ).fetchone()

        if selected_student:

            recommendations = recommend_career(
                selected_student["skills"],
                selected_student["interests"]
            )

    conn.close()

    return render_template(
        "recommend.html",
        students=students,
        recommendations=recommendations,
        selected_student=selected_student
    )


# Skill Gap Analysis
@app.route("/skill-gap", methods=["GET", "POST"])
def skill_gap():

    conn = get_db_connection()

    students = conn.execute(
        "SELECT * FROM students ORDER BY name"
    ).fetchall()

    analysis = None
    selected_student = None
    selected_career = None

    if request.method == "POST":

        student_id = request.form["student_id"]
        career_name = request.form["career"]

        selected_student = conn.execute(
            "SELECT * FROM students WHERE id = ?",
            (student_id,)
        ).fetchone()

        if selected_student:

            selected_career = career_name

            analysis = analyze_skill_gap(
                selected_student["skills"],
                career_name
            )

    conn.close()

    return render_template(
        "skill_gap.html",
        students=students,
        analysis=analysis,
        selected_student=selected_student,
        selected_career=selected_career,
        careers=career_data["career"].tolist()
    )

# Skill Development and Learning Resources
@app.route("/learning")
def learning():

    return render_template("learning.html")

# Placement Eligibility Prediction
@app.route("/placement", methods=["GET", "POST"])
def placement():

    conn = get_db_connection()

    students = conn.execute(
        "SELECT * FROM students ORDER BY name"
    ).fetchall()

    result = None
    selected_student = None

    if request.method == "POST":

        student_id = request.form["student_id"]

        selected_student = conn.execute(
            "SELECT * FROM students WHERE id = ?",
            (student_id,)
        ).fetchone()

        academic = conn.execute(
            """SELECT * FROM academic_performance
               WHERE student_id = ?
               ORDER BY id DESC LIMIT 1""",
            (student_id,)
        ).fetchone()

        if academic:

            cgpa = float(academic["cgpa"])
            percentage = float(academic["percentage"])
            backlogs = int(academic["backlogs"])

            if cgpa >= 6.0 and percentage >= 60 and backlogs == 0:
                message = "Eligible for Placement"
            else:
                message = "Not Eligible for Placement"

            result = {
                "cgpa": cgpa,
                "percentage": percentage,
                "backlogs": backlogs,
                "message": message
            }

        else:
            result = {
                "message": "Academic details not available."
            }

    conn.close()

    return render_template(
        "placement.html",
        students=students,
        result=result,
        selected_student=selected_student
    )

# Placement Dashboard and Reports
@app.route("/placement-report")
def placement_report():

    conn = get_db_connection()

    students = conn.execute("""
        SELECT
            s.name,
            a.cgpa,
            a.percentage,
            a.backlogs
        FROM students s
        LEFT JOIN academic_performance a
        ON a.id = (
            SELECT id
            FROM academic_performance
            WHERE student_id = s.id
            ORDER BY id DESC
            LIMIT 1
        )
        ORDER BY s.name
    """).fetchall()

    reports = []

    for student in students:

        if student["cgpa"] is not None:

            cgpa = float(student["cgpa"])
            percentage = float(student["percentage"])
            backlogs = int(student["backlogs"])

            eligible = (
                cgpa >= 6.0
                and percentage >= 60
                and backlogs == 0
            )

        else:
            cgpa = "Not Added"
            percentage = "Not Added"
            backlogs = "Not Added"
            eligible = False

        reports.append({
            "name": student["name"],
            "cgpa": cgpa,
            "percentage": percentage,
            "backlogs": backlogs,
            "eligible": eligible
        })

    conn.close()

    return render_template(
        "placement_report.html",
        reports=reports
    )

# Download Placement Report as CSV
@app.route("/download-placement-report")
def download_placement_report():

    conn = get_db_connection()

    students = conn.execute("""
        SELECT
            s.name,
            a.cgpa,
            a.percentage,
            a.backlogs
        FROM students s
        LEFT JOIN academic_performance a
        ON a.student_id = s.id
        ORDER BY s.name
    """).fetchall()

    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Student Name",
        "CGPA",
        "Percentage",
        "Backlogs",
        "Eligibility"
    ])

    for student in students:

        if student["cgpa"] is not None:

            cgpa = float(student["cgpa"])
            percentage = float(student["percentage"])
            backlogs = int(student["backlogs"])

            if cgpa >= 6.0 and percentage >= 60 and backlogs == 0:
                eligibility = "Eligible"
            else:
                eligibility = "Not Eligible"

        else:
            cgpa = "Not Added"
            percentage = "Not Added"
            backlogs = "Not Added"
            eligibility = "Not Eligible"

        writer.writerow([
            student["name"],
            cgpa,
            percentage,
            backlogs,
            eligibility
        ])

    response = make_response("\ufeff" + output.getvalue())

    response.headers["Content-Disposition"] = (
        "attachment; filename=placement_report.csv"
    )

    response.headers["Content-Type"] = "text/csv; charset=utf-8"

    return response

# Run Application
if __name__ == "__main__":

    create_table()

    app.run(debug=True)