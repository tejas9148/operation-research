import sqlite3
import re
from pathlib import Path

import pandas as pd
from flask import Flask, flash, redirect, render_template, request, url_for
from ortools.linear_solver import pywraplp

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "smart_classroom.db"

app = Flask(__name__)
app.secret_key = "smart-classroom-mini-project"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS courses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_name TEXT NOT NULL,
                students INTEGER NOT NULL CHECK(students > 0),
                time_slot TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS classrooms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_name TEXT NOT NULL,
                capacity INTEGER NOT NULL CHECK(capacity > 0)
            )
            """
        )
        conn.commit()


def fetch_courses(conn):
    return conn.execute(
        "SELECT id, course_name, students, time_slot FROM courses ORDER BY time_slot, course_name"
    ).fetchall()


def fetch_classrooms(conn):
    return conn.execute(
        "SELECT id, room_name, capacity FROM classrooms ORDER BY capacity, room_name"
    ).fetchall()


def optimize_allocation(courses, classrooms):
    if not courses:
        return [], "No courses available. Add courses to generate an allocation."
    if not classrooms:
        return [], "No classrooms available. Add classrooms to generate an allocation."

    courses_df = pd.DataFrame(courses, columns=["id", "course_name", "students", "time_slot"])
    classrooms_df = pd.DataFrame(classrooms, columns=["id", "room_name", "capacity"])

    solver = pywraplp.Solver.CreateSolver("CBC")
    if solver is None:
        return [], "Optimization solver could not be initialized."

    x = {}
    for _, c in courses_df.iterrows():
        for _, r in classrooms_df.iterrows():
            if int(r["capacity"]) >= int(c["students"]):
                x[(int(c["id"]), int(r["id"]))] = solver.IntVar(0, 1, f"x_{int(c['id'])}_{int(r['id'])}")

    for _, c in courses_df.iterrows():
        course_id = int(c["id"])
        feasible_rooms = [var for (cid, _), var in x.items() if cid == course_id]
        if not feasible_rooms:
            return [], (
                "No feasible allocation: at least one course has more students than every classroom capacity."
            )
        solver.Add(sum(feasible_rooms) == 1)

    time_slots = courses_df["time_slot"].unique()
    for slot in time_slots:
        slot_course_ids = courses_df[courses_df["time_slot"] == slot]["id"].tolist()
        for room_id in classrooms_df["id"].tolist():
            vars_in_room_slot = [
                x[(int(cid), int(room_id))]
                for cid in slot_course_ids
                if (int(cid), int(room_id)) in x
            ]
            if vars_in_room_slot:
                solver.Add(sum(vars_in_room_slot) <= 1)

    objective = solver.Objective()
    for _, c in courses_df.iterrows():
        for _, r in classrooms_df.iterrows():
            key = (int(c["id"]), int(r["id"]))
            if key in x:
                # Minimize unused seat count to improve room utilization.
                waste = int(r["capacity"]) - int(c["students"])
                objective.SetCoefficient(x[key], waste)
    objective.SetMinimization()

    status = solver.Solve()
    if status not in (pywraplp.Solver.OPTIMAL, pywraplp.Solver.FEASIBLE):
        return [], "No feasible allocation found for the current data and constraints."

    room_map = {
        int(row["id"]): {
            "room_name": str(row["room_name"]),
            "capacity": int(row["capacity"]),
        }
        for _, row in classrooms_df.iterrows()
    }

    allocation = []
    for _, c in courses_df.iterrows():
        assigned_room_id = None
        for room_id in classrooms_df["id"].tolist():
            key = (int(c["id"]), int(room_id))
            if key in x and x[key].solution_value() > 0.5:
                assigned_room_id = int(room_id)
                break

        if assigned_room_id is None:
            assigned_classroom = "Unassigned"
        else:
            assigned_classroom = room_map[assigned_room_id]["room_name"]

        allocation.append(
            {
                "course_name": str(c["course_name"]),
                "students": int(c["students"]),
                "assigned_classroom": assigned_classroom,
                "time_slot": str(c["time_slot"]),
            }
        )

    allocation.sort(key=lambda row: (row["time_slot"], row["course_name"]))
    return allocation, ""


def parse_day_and_timing(time_slot):
    day_aliases = {
        "mon": "Mon",
        "monday": "Mon",
        "tue": "Tue",
        "tues": "Tue",
        "tuesday": "Tue",
        "wed": "Wed",
        "wednesday": "Wed",
        "thu": "Thu",
        "thur": "Thu",
        "thurs": "Thu",
        "thursday": "Thu",
        "fri": "Fri",
        "friday": "Fri",
        "sat": "Sat",
        "saturday": "Sat",
    }

    raw = (time_slot or "").strip()
    if not raw:
        return None, None

    first_part = raw.split(maxsplit=1)[0].lower()
    if first_part in day_aliases:
        day = day_aliases[first_part]
        timing = raw[len(raw.split(maxsplit=1)[0]):].strip()
        return day, timing if timing else "Time Not Set"

    day_pattern = re.compile(
        r"\b(mon(?:day)?|tue(?:s|sday)?|wed(?:nesday)?|thu(?:r|rs|rsday|rsday)?|fri(?:day)?|sat(?:urday)?)\b",
        re.IGNORECASE,
    )
    match = day_pattern.search(raw)
    if not match:
        return None, raw

    day = day_aliases[match.group(1).lower()]
    timing = (raw[:match.start()] + " " + raw[match.end():]).strip(" ,-|")
    return day, timing if timing else "Time Not Set"


def timing_sort_key(label):
    if label == "Time Not Set":
        return (99, 99, label)

    match = re.search(r"(\d{1,2}):(\d{2})", label)
    if not match:
        return (98, 98, label)

    return (int(match.group(1)), int(match.group(2)), label)


def build_graphical_schedule(allocation):
    day_headers = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    slot_map = {}
    timings = set()

    for row in allocation:
        day, timing = parse_day_and_timing(row["time_slot"])
        if day not in day_headers:
            continue

        timing_label = timing or "Time Not Set"
        timings.add(timing_label)
        key = (timing_label, day)
        slot_map.setdefault(key, []).append(
            {
                "course_name": row["course_name"],
                "assigned_classroom": row["assigned_classroom"],
                "students": row["students"],
            }
        )

    timetable_rows = []
    for timing in sorted(timings, key=timing_sort_key):
        timetable_rows.append(
            {
                "timing": timing,
                "cells": {day: slot_map.get((timing, day), []) for day in day_headers},
            }
        )

    return day_headers, timetable_rows


@app.route("/")
def dashboard():
    with get_connection() as conn:
        courses = fetch_courses(conn)
        classrooms = fetch_classrooms(conn)

    allocation, error = optimize_allocation(courses, classrooms)
    day_headers, timetable_rows = build_graphical_schedule(allocation)
    return render_template(
        "dashboard.html",
        allocation=allocation,
        error=error,
        day_headers=day_headers,
        timetable_rows=timetable_rows,
    )


@app.route("/courses", methods=["GET", "POST"])
def courses_page():
    with get_connection() as conn:
        if request.method == "POST":
            course_name = request.form.get("course_name", "").strip()
            students = request.form.get("students", "").strip()
            time_slot = request.form.get("time_slot", "").strip()

            if not course_name or not students or not time_slot:
                flash("All course fields are required.", "error")
            else:
                try:
                    students_int = int(students)
                    if students_int <= 0:
                        raise ValueError
                    conn.execute(
                        "INSERT INTO courses (course_name, students, time_slot) VALUES (?, ?, ?)",
                        (course_name, students_int, time_slot),
                    )
                    conn.commit()
                    flash("Course added successfully.", "success")
                    return redirect(url_for("courses_page"))
                except ValueError:
                    flash("Number of students must be a positive integer.", "error")

        courses = fetch_courses(conn)

    return render_template("courses.html", courses=courses)


@app.route("/courses/<int:course_id>/edit", methods=["POST"])
def edit_course(course_id):
    course_name = request.form.get("course_name", "").strip()
    students = request.form.get("students", "").strip()
    time_slot = request.form.get("time_slot", "").strip()

    if not course_name or not students or not time_slot:
        flash("All course fields are required.", "error")
        return redirect(url_for("courses_page"))

    try:
        students_int = int(students)
        if students_int <= 0:
            raise ValueError
    except ValueError:
        flash("Number of students must be a positive integer.", "error")
        return redirect(url_for("courses_page"))

    with get_connection() as conn:
        conn.execute(
            """
            UPDATE courses
            SET course_name = ?, students = ?, time_slot = ?
            WHERE id = ?
            """,
            (course_name, students_int, time_slot, course_id),
        )
        conn.commit()

    flash("Course updated.", "success")
    return redirect(url_for("courses_page"))


@app.route("/courses/<int:course_id>/delete", methods=["POST"])
def delete_course(course_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM courses WHERE id = ?", (course_id,))
        conn.commit()

    flash("Course deleted.", "success")
    return redirect(url_for("courses_page"))


@app.route("/classrooms", methods=["GET", "POST"])
def classrooms_page():
    with get_connection() as conn:
        if request.method == "POST":
            room_name = request.form.get("room_name", "").strip()
            capacity = request.form.get("capacity", "").strip()

            if not room_name or not capacity:
                flash("All classroom fields are required.", "error")
            else:
                try:
                    capacity_int = int(capacity)
                    if capacity_int <= 0:
                        raise ValueError
                    conn.execute(
                        "INSERT INTO classrooms (room_name, capacity) VALUES (?, ?)",
                        (room_name, capacity_int),
                    )
                    conn.commit()
                    flash("Classroom added successfully.", "success")
                    return redirect(url_for("classrooms_page"))
                except ValueError:
                    flash("Classroom capacity must be a positive integer.", "error")

        classrooms = fetch_classrooms(conn)

    return render_template("classrooms.html", classrooms=classrooms)


@app.route("/classrooms/<int:room_id>/edit", methods=["POST"])
def edit_classroom(room_id):
    room_name = request.form.get("room_name", "").strip()
    capacity = request.form.get("capacity", "").strip()

    if not room_name or not capacity:
        flash("All classroom fields are required.", "error")
        return redirect(url_for("classrooms_page"))

    try:
        capacity_int = int(capacity)
        if capacity_int <= 0:
            raise ValueError
    except ValueError:
        flash("Classroom capacity must be a positive integer.", "error")
        return redirect(url_for("classrooms_page"))

    with get_connection() as conn:
        conn.execute(
            """
            UPDATE classrooms
            SET room_name = ?, capacity = ?
            WHERE id = ?
            """,
            (room_name, capacity_int, room_id),
        )
        conn.commit()

    flash("Classroom updated.", "success")
    return redirect(url_for("classrooms_page"))


@app.route("/classrooms/<int:room_id>/delete", methods=["POST"])
def delete_classroom(room_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM classrooms WHERE id = ?", (room_id,))
        conn.commit()

    flash("Classroom deleted.", "success")
    return redirect(url_for("classrooms_page"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
