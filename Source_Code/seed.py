"""Load demo data:  python seed.py"""
from werkzeug.security import generate_password_hash
from app import app, db
from models import *

QUESTIONS = {
 ("Aptitude Test 1", "aptitude", 15): [
  ("A train travels 120 km in 2 hours. What is its average speed?", "40 km/h", "60 km/h", "80 km/h", "90 km/h", "B"),
  ("What is 15% of 200?", "20", "25", "30", "35", "C"),
  ("Next number: 2, 6, 12, 20, ?", "28", "30", "32", "36", "B"),
  ("If A is twice as fast as B and B takes 12 days, A takes?", "4", "6", "8", "24", "B"),
  ("Simple interest on 1000 at 10% for 2 years?", "100", "150", "200", "210", "C")],
 ("Technical Basics 1", "technical", 15): [
  ("Which data structure uses FIFO?", "Stack", "Queue", "Tree", "Graph", "B"),
  ("Which SQL clause filters grouped rows?", "WHERE", "HAVING", "ORDER BY", "LIMIT", "B"),
  ("Which scheduling algorithm is non-preemptive?", "Round Robin", "SRTF", "FCFS", "Priority (preemptive)", "C"),
  ("A primary key can contain NULL?", "Yes", "No", "Only one NULL", "Depends on DB engine always", "B"),
  ("Time complexity of binary search?", "O(n)", "O(log n)", "O(n log n)", "O(1)", "B")],
 ("Coding Fundamentals 1", "coding", 15): [
  ("Output of print(2 ** 3) in Python?", "6", "8", "9", "23", "B"),
  ("Which keyword defines a function in Python?", "func", "define", "def", "function", "C"),
  ("Index of first element in a Python list?", "0", "1", "-1", "Depends", "A"),
  ("Which is mutable in Python?", "tuple", "str", "list", "int", "C"),
  ("len('placement') returns?", "8", "9", "10", "7", "B")],
}

with app.app_context():
    db.drop_all(); db.create_all()
    db.session.add(User(name="Administrator", email="admin@university.edu", role="admin",
                        password_hash=generate_password_hash("Admin@123")))
    db.session.add(User(name="Demo Teacher", email="teacher@university.edu", role="teacher",
                        password_hash=generate_password_hash("Teacher@123")))
    stu = User(name="Ashwary Dwivedi", email="student@university.edu", role="student", semester=3,
               password_hash=generate_password_hash("Student@123"))
    db.session.add(stu); db.session.commit()
    subs = {n: Subject(subject_name=n, semester=3, credits=4)
            for n in ["Data Structures", "Mathematics", "Operating Systems", "DBMS"]}
    db.session.add_all(subs.values()); db.session.commit()
    for n, a, t, m in [("Data Structures", 33, 36, 88), ("Mathematics", 30, 36, 78),
                       ("Operating Systems", 27, 33, 72), ("DBMS", 24, 36, 66)]:
        db.session.add(Attendance(student_id=stu.id, subject_id=subs[n].id, attended_classes=a, total_classes=t))
        db.session.add(Performance(student_id=stu.id, subject_id=subs[n].id, marks=m,
                                   grade=__import__("logic").grade(m), semester=3))
    db.session.add(PlacementProgress(student_id=stu.id, aptitude_score=72, technical_score=65,
                                     coding_score=58, readiness_status="Developing"))
    for (title, cat, dur), qs in QUESTIONS.items():
        t = MockTest(title=title, category=cat, duration=dur); db.session.add(t); db.session.commit()
        for q in qs:
            db.session.add(Question(test_id=t.id, text=q[0], option_a=q[1], option_b=q[2],
                                    option_c=q[3], option_d=q[4], correct=q[5], marks=1))
    for title, cat, url in [("Aptitude formulas cheat-sheet", "aptitude", "https://www.indiabix.com/aptitude/questions-and-answers/"),
                            ("CS core subjects revision", "technical", "https://www.geeksforgeeks.org/computer-science-fundamentals/"),
                            ("Practice coding problems", "coding", "https://leetcode.com/problemset/")]:
        db.session.add(Resource(title=title, category=cat, url=url))
    db.session.commit()
    print("Seeded.\n Admin:   admin@university.edu / Admin@123\n Student: student@university.edu / Student@123")
