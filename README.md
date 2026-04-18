# Smart Classroom Allocation System using Operations Research

A Flask web application that automatically assigns classrooms to courses using an Integer Programming model.

## Features

- Dashboard showing optimized classroom allocation
- Course Management (add, edit, delete)
- Classroom Management (add, edit, delete)
- SQLite persistence for all records
- Automatic optimization when dashboard loads

## Tech Stack

- Frontend: HTML, CSS, JavaScript
- Backend: Flask (Python)
- Database: SQLite
- Optimization: Google OR-Tools (CBC solver)
- Data handling: Pandas

## Optimization Model

The model uses binary decision variables where:

- `x[c, r] = 1` if course `c` is assigned to room `r`, else `0`

Constraints:

- Each course is assigned exactly one classroom.
- Classroom capacity must be enough for assigned course strength.
- At a given time slot, one classroom can host at most one course.

Objective:

- Minimize unused seat capacity to improve utilization.

## Setup and Run

1. Create and activate a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Start the app:

```bash
python app.py
```

4. Open in browser:

```text
http://127.0.0.1:5000
```

## Database Tables

### Courses

- `id`
- `course_name`
- `students`
- `time_slot`

### Classrooms

- `id`
- `room_name`
- `capacity`
