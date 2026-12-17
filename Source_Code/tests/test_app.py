import os, sys, pytest
os.environ.update(DATABASE_URL="sqlite://", CSRF="0")
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import logic
from app import app, db

# ---- formulas, using the worked examples from the synopsis ----
def test_attendance_examples():
    assert logic.attendance_pct(30, 36) == 83.3 and logic.is_eligible(30, 36)
    assert logic.attendance_pct(24, 36) == 66.7 and not logic.is_eligible(24, 36)
    assert logic.safe_leaves(30, 36) == 4 and logic.safe_leaves(33, 36) == 8 and logic.safe_leaves(27, 33) == 3
    assert logic.classes_needed(24, 36) == 12 and logic.classes_needed(30, 36) == 0
    assert logic.is_eligible(3, 4)                                   # exactly 75% is eligible

def test_configurable_minimum():
    assert logic.classes_needed(30, 40, 80) == 10                    # (80*40-3000)/20 = 10

def test_grades_and_bands():
    assert [logic.grade(m) for m in (88, 78, 72, 66, 55, 40)] == ["A", "B+", "B", "B", "C", "F"]
    assert logic.readiness(72, 65, 58) == 65 and logic.readiness_status(65) == "Developing"
    assert logic.test_level(72) == "Good" and logic.test_level(65) == "Average" and logic.test_level(49) == "Needs practice"
    assert logic.weakest({"Aptitude": 72, "Technical": 65, "Coding": 58}) == "Coding"

# ---- end-to-end ----
@pytest.fixture
def client():
    with app.app_context():
        import seed  # noqa: F401  (seeds the in-memory DB)
        yield app.test_client()

def login(c, email, pw, url="/login"):
    return c.post(url, data=dict(email=email, password=pw), follow_redirects=True).data

def test_student_flow(client):
    r = login(client, "student@university.edu", "Student@123")
    assert b"Welcome back" in r and b"DBMS is at 66.7%" in r
    assert b"80.9%" in client.get("/dashboard").data
    assert client.get("/admin").status_code == 403                    # role separation
    r = client.post("/attendance", data=dict(subject_id=4, attended=40, total=36), follow_redirects=True)
    assert b"between 0 and total" in r.data                           # validation
    # take aptitude test: answer all correctly
    r = client.post("/test/1/submit", data={"q1": "B", "q2": "C", "q3": "B", "q4": "B", "q5": "C"}, follow_redirects=True)
    assert b"100.0%" in r.data and b"Good" in r.data
    assert b"Progress report" in client.get("/report").data

def test_admin_and_bad_login(client):
    assert b"Invalid credentials" in login(client, "student@university.edu", "wrong")
    assert b"Invalid credentials" in login(client, "student@university.edu", "Student@123", "/admin/login")
    login(client, "admin@university.edu", "Admin@123", "/admin/login")
    assert b"Students below 75% attendance" in client.get("/admin").data
    for p in ("/admin/students", "/admin/subjects", "/admin/tests", "/admin/test/1", "/admin/resources", "/admin/usage", "/admin/student/2"):
        assert client.get(p).status_code == 200, p
