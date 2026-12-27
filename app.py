
import os
import csv
import io
import sqlite3

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    make_response
)

from recommender import (
    recommend_career,
    analyze_skill_gap,
    career_data
)

app = Flask(__name__)

# Database path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "students.db")


# Database connection
def get_db_connection():
    conn = sqlite3.connect(DATABASE, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


# Create database tables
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


# Ensure tables exist
create_table()


# Home page
@app.route("/")
def home():
    return render_template("index.html")


# Student registration
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        department = request.form.get("department", "").strip()
        year = request.form.get("year", "").strip()
        skills = request.form.get("skills", "").strip()
        interests = request.form.get("interests", "").strip()

        if not all([name, email, department, year, skills, interests]):
            return "Please fill in all fields.", 400

        conn = get_db_connection()

        conn.execute("""
            INSERT INTO students
            (name, email, department, year, skills, interests)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, email, department, year, skills, interests))

        conn.commit()
        conn.close()

        return redirect(url_for("dashboard"))

    return render_template("register.html")


# Dashboard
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


# Academic performance
@app.route("/academic", methods=["GET", "POST"])
def academic():

    conn = get_db_connection()

    if request.method == "POST":

        student_id = request.form.get("student_id")
        semester = request.form.get("semester")
        cgpa = request.form.get("cgpa")
        percentage = request.form.get("percentage")
        backlogs = request.form.get("backlogs")

        if not all([
            student_id,
            semester,
            cgpa,
            percentage,
            backlogs
        ]):
            conn.close()
            return "Please fill in all fields.", 400

        try:

            cgpa = float(cgpa)
            percentage = float(percentage)
            backlogs = int(backlogs)
            student_id = int(student_id)

            if not 0 <= cgpa <= 10:
                raise ValueError("CGPA must be between 0 and 10.")

            if not 0 <= percentage <= 100:
                raise ValueError("Percentage must be between 0 and 100.")

            if backlogs < 0:
                raise ValueError("Backlogs cannot be negative.")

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

            return redirect(url_for("dashboard"))

        except (ValueError, sqlite3.Error) as error:

            conn.close()

            return f"Error saving academic details: {error}", 400

    students = conn.execute("""
        SELECT * FROM students ORDER BY name
    """).fetchall()

    conn.close()

    return render_template(
        "academic.html",
        students=students
    )


# Career recommendation
@app.route("/recommend", methods=["GET", "POST"])
def recommend():

    conn = get_db_connection()

    students = conn.execute("""
        SELECT * FROM students ORDER BY name
    """).fetchall()

    conn.close()

    recommendations = None
    selected_student = None

    if request.method == "POST":

        student_id = request.form.get("student_id")

        conn = get_db_connection()

        selected_student = conn.execute("""
            SELECT * FROM students WHERE id = ?
        """, (student_id,)).fetchone()

        conn.close()

        if selected_student is None:
            return "Student not found.", 404

        recommendations = recommend_career(
            selected_student["skills"],
            selected_student["interests"]
        )

    return render_template(
        "recommend.html",
        students=students,
        recommendations=recommendations,
        selected_student=selected_student
    )


# Skill gap analysis
@app.route("/skill-gap", methods=["GET", "POST"])
def skill_gap():

    conn = get_db_connection()

    students = conn.execute("""
        SELECT * FROM students ORDER BY name
    """).fetchall()

    conn.close()

    careers = career_data["career"].tolist()

    result = None
    selected_student = None
    selected_career = None

    if request.method == "POST":

        student_id = request.form.get("student_id")
        selected_career = request.form.get("career")

        conn = get_db_connection()

        selected_student = conn.execute("""
            SELECT * FROM students WHERE id = ?
        """, (student_id,)).fetchone()

        conn.close()

        if selected_student is None:
            return "Student not found.", 404

        result = analyze_skill_gap(
            selected_student["skills"],
            selected_career
        )

    return render_template(
        "skill_gap.html",
        students=students,
        careers=careers,
        result=result,
        selected_student=selected_student,
        selected_career=selected_career
    )


# Learning resources
@app.route("/learning")
def learning():
    return render_template("learning.html")


# Placement eligibility prediction
@app.route("/placement", methods=["GET", "POST"])
def placement():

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
        ORDER BY students.name
    """).fetchall()

    conn.close()

    result = None
    selected_student = None

    if request.method == "POST":

        student_id = request.form.get("student_id")

        conn = get_db_connection()

        selected_student = conn.execute("""
            SELECT
                students.*,
                academic_performance.semester,
                academic_performance.cgpa,
                academic_performance.percentage,
                academic_performance.backlogs
            FROM students
            LEFT JOIN academic_performance
            ON students.id = academic_performance.student_id
            WHERE students.id = ?
        """, (student_id,)).fetchone()

        conn.close()

        if selected_student is None:
            return "Student not found.", 404

        if selected_student["cgpa"] is None:
            return "Please add academic details first.", 400

        eligible = (
            selected_student["cgpa"] >= 6.0
            and selected_student["backlogs"] == 0
        )

        result = {
            "cgpa": selected_student["cgpa"],
            "percentage": selected_student["percentage"],
            "backlogs": selected_student["backlogs"],
            "message": (
                "Eligible for Placement"
                if eligible
                else "Needs Improvement"
            )
        }

    return render_template(
        "placement.html",
        students=students,
        result=result,
        selected_student=selected_student
    )


# Placement report
@app.route("/placement-report")
def placement_report():

    conn = get_db_connection()

    report = conn.execute("""
        SELECT
            students.id,
            students.name,
            students.email,
            students.department,
            students.year,
            students.skills,
            students.interests,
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
        "placement_report.html",
        report=report
    )


# Download placement report as CSV
@app.route("/download-placement-report")
def download_placement_report():

    conn = get_db_connection()

    report = conn.execute("""
        SELECT
            students.id,
            students.name,
            students.email,
            students.department,
            students.year,
            students.skills,
            students.interests,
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

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Student ID",
        "Name",
        "Email",
        "Department",
        "Year",
        "Skills",
        "Interests",
        "Semester",
        "CGPA",
        "Percentage",
        "Backlogs"
    ])

    for row in report:

        writer.writerow([
            row["id"],
            row["name"],
            row["email"],
            row["department"],
            row["year"],
            row["skills"],
            row["interests"],
            row["semester"],
            row["cgpa"],
            row["percentage"],
            row["backlogs"]
        ])

    response = make_response(output.getvalue())

    response.headers["Content-Disposition"] = (
        "attachment; filename=placement_report.csv"
    )

    response.headers["Content-Type"] = "text/csv"

    return response


if __name__ == "__main__":
    app.run(debug=True)