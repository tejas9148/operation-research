# Smart Classroom Allocation System using Operations Research

## 1. Project Overview

The Smart Classroom Allocation System is a web-based university mini project that demonstrates how Operations Research can be applied to solve real resource allocation problems.

The system automatically assigns classrooms to courses by considering:

- number of students in each course
- available classroom capacities
- course time slots

Instead of uploading data each time, administrators manage data directly inside the application using dedicated Course and Classroom management modules.

## 2. Problem Statement

Manual classroom allocation is error-prone and time-consuming, especially when:

- course strengths vary
- rooms have different capacities
- multiple classes run at the same time

This project models the scheduling task as an Integer Programming optimization problem and generates an allocation that satisfies all constraints.

## 3. Main Features

- Dashboard with auto-generated optimized allocation
- Normal View table:
	- Course Name
	- Number of Students
	- Assigned Classroom
	- Time Slot
- Graphical View timetable (Mon-Sat vs timings)
- Course Management:
	- Add, edit, delete course records
- Classroom Management:
	- Add, edit, delete classroom records
- Persistent storage using SQLite
- Automatic re-optimization whenever dashboard loads or data changes

## 4. Technology Stack

- Frontend: HTML, CSS, JavaScript
- Backend: Python Flask
- Database: SQLite
- Optimization Engine: Google OR-Tools (CBC solver)
- Data Handling: Pandas

## 5. System Architecture

The application follows a simple MVC-like flow:

1. Admin updates courses and classrooms from management pages.
2. Data is stored in SQLite tables.
3. Dashboard request triggers optimization model execution.
4. Solver computes best feasible room assignment.
5. Results are shown in Normal View and Graphical View.

## 6. Database Design

### Courses Table

- id (INTEGER PRIMARY KEY AUTOINCREMENT)
- course_name (TEXT)
- students (INTEGER, > 0)
- time_slot (TEXT)

### Classrooms Table

- id (INTEGER PRIMARY KEY AUTOINCREMENT)
- room_name (TEXT)
- capacity (INTEGER, > 0)

## 7. Optimization Model (Operations Research)

### Decision Variable

- x[c, r] = 1 if course c is assigned to classroom r, otherwise 0

### Constraints

1. Each course must be assigned exactly one classroom.
2. A classroom can only be assigned to courses it can hold:
	 - capacity(r) >= students(c)
3. A classroom cannot host more than one course in the same time slot.

### Objective Function

Minimize total unused seats:

- minimize sum(capacity(r) - students(c)) * x[c, r]

This improves room utilization while satisfying all constraints.

## 8. Input Format Notes

For best results in Graphical View, enter time slots in this pattern:

- Mon 10:00-11:00
- Tue 11:00-12:00
- Fri 14:00-15:00

Supported day labels include Mon, Tue, Wed, Thu, Fri, Sat (including common variants like Monday, Tuesday, etc.).

## 9. Project Structure

```
or  minor project/
|-- app.py
|-- requirements.txt
|-- smart_classroom.db (auto-created)
|-- templates/
|   |-- base.html
|   |-- dashboard.html
|   |-- courses.html
|   |-- classrooms.html
|-- static/
|   |-- css/style.css
|   |-- js/main.js
|-- README.md
```

## 10. Setup Instructions (Windows PowerShell)

1. Move to project directory:

```powershell
Set-Location "C:\Users\tejas\Documents\or  minor project"
```

2. Create virtual environment (first time only):

```powershell
python -m venv .venv
```

3. Activate virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

4. Install dependencies:

```powershell
pip install -r requirements.txt
```

5. Run the application:

```powershell
python app.py
```

6. Open in browser:

```text
http://127.0.0.1:5000
```

## 11. Alternative Run Command (without activation)

If activation is not working, run directly with venv Python:

```powershell
& "C:\Users\tejas\Documents\or  minor project\.venv\Scripts\python.exe" app.py
```

## 12. Common Issues and Fixes

### Error: ModuleNotFoundError: No module named 'ortools'

Cause:
- `python` command is using system Python, not the project virtual environment.

Fix:
1. Activate `.venv`, then run `python app.py`
2. Or use direct venv Python command shown above

### Error: PowerShell script execution is disabled

Run once:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Then reopen PowerShell and activate the virtual environment.

## 13. Educational Value

This mini project demonstrates:

- practical use of Integer Programming in scheduling
- integration of OR techniques with a full-stack web application
- persistent data management with SQLite
- transformation of optimization output into both tabular and timetable visual formats

## 14. Future Enhancements

- faculty assignment and conflict constraints
- lab/theory room type compatibility
- section-wise allocation
- export timetable to CSV/PDF
- authentication for admin users
