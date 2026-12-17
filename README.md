# Smart Student Academics & Placement Management System

BCA Major Project, 5th semester (Jul–Dec 2026)
Jagran School of Computer Applications, Jagran Lakecity University, Bhopal

Ashwary Dwivedi, Roll No. 2024BCA004, JLU ID JLU09670
Guide: Mr. Rahul Khajuria, Assistant Professor, FAST, JLU

## About

A Flask web portal that keeps attendance, marks and placement preparation in one place for three roles:
administrator, teacher and student.

- Attendance percentage, eligibility against the 75% rule, safe leaves and classes needed to recover
- Marks entry with automatic grades and average
- Timed aptitude, technical and coding mock tests with automatic scoring
- Placement readiness score with a suggested next action
- Low-attendance alerts, dashboards and a printable progress report
- Role-based login (admin, teacher, student), hashed passwords and CSRF protection

## Repository

| Folder | Contents |
|---|---|
| `Documentation/` | Project report (Word) |
| `Presentation/` | Project presentation |
| `Source_Code/` | Flask application: routes, models, formulas, templates, static files, tests |
| `Program/` | Scripts that set up and start the portal (Windows and Linux/Mac) |
| `Support/` | `schema.sql` (MySQL table definitions) |
| `Help/` | How to run and use the portal |

## Run

Requires Python 3.

```bash
cd Source_Code
python -m venv venv
source venv/bin/activate            # Windows: venv\Scripts\activate
pip install -r requirements.txt
python seed.py                      # creates tables and demo data
python app.py                       # open http://127.0.0.1:5000
```

Or run `Program/run_windows.bat` (Windows) or `Program/run.sh` (Linux/Mac).

SQLite is used by default. To use MySQL, run `Support/schema.sql` and set `DATABASE_URL`
(see `Source_Code/.env.example`).

Demo logins: student `student@university.edu` / `Student@123`; teacher `teacher@university.edu` / `Teacher@123`
(`/teacher/login`); admin `admin@university.edu` / `Admin@123` (`/admin/login`). These are demo accounts only.

## Tests

```bash
cd Source_Code
python -m pytest -q
```

More details in [Help/User_Guide.md](Help/User_Guide.md).
