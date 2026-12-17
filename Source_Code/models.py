from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()

def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)

class User(UserMixin, db.Model):
    """Students, teachers, and admins share one table; `role` separates them."""
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(10), nullable=False, default="student")
    course = db.Column(db.String(100), default="B.Tech CSE")
    semester = db.Column(db.Integer, default=1)
    login_count = db.Column(db.Integer, default=0)
    last_login = db.Column(db.DateTime)

    @property
    def roll(self):
        return f"ST-{1000 + self.id}"

class Subject(db.Model):
    __tablename__ = "subjects"
    id = db.Column(db.Integer, primary_key=True)
    subject_name = db.Column(db.String(100), nullable=False)
    semester = db.Column(db.Integer, default=1)
    credits = db.Column(db.Integer, default=4)

class Attendance(db.Model):
    __tablename__ = "attendance"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    attended_classes = db.Column(db.Integer, nullable=False)
    total_classes = db.Column(db.Integer, nullable=False)
    student = db.relationship("User")
    subject = db.relationship("Subject")
    __table_args__ = (db.UniqueConstraint("student_id", "subject_id"),)

class Performance(db.Model):
    __tablename__ = "academic_performance"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    marks = db.Column(db.Float, nullable=False)
    grade = db.Column(db.String(3))
    semester = db.Column(db.Integer)
    student = db.relationship("User")
    subject = db.relationship("Subject")
    __table_args__ = (db.UniqueConstraint("student_id", "subject_id"),)

class MockTest(db.Model):
    __tablename__ = "mock_tests"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(20), nullable=False)   # aptitude | technical | coding
    duration = db.Column(db.Integer, default=20)          # minutes
    questions = db.relationship("Question", backref="test", cascade="all, delete-orphan")

    @property
    def total_marks(self):
        return sum(q.marks for q in self.questions)

class Question(db.Model):
    __tablename__ = "questions"
    id = db.Column(db.Integer, primary_key=True)
    test_id = db.Column(db.Integer, db.ForeignKey("mock_tests.id"), nullable=False)
    text = db.Column(db.Text, nullable=False)
    option_a = db.Column(db.String(255), nullable=False)
    option_b = db.Column(db.String(255), nullable=False)
    option_c = db.Column(db.String(255), nullable=False)
    option_d = db.Column(db.String(255), nullable=False)
    correct = db.Column(db.String(1), nullable=False)     # A/B/C/D
    marks = db.Column(db.Integer, default=1)

class TestResult(db.Model):
    __tablename__ = "test_results"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    test_id = db.Column(db.Integer, db.ForeignKey("mock_tests.id"), nullable=False)
    score = db.Column(db.Integer, nullable=False)
    total = db.Column(db.Integer, nullable=False)
    percentage = db.Column(db.Float, nullable=False)
    date = db.Column(db.DateTime, default=now)
    performance_level = db.Column(db.String(20))
    test = db.relationship("MockTest")

class PlacementProgress(db.Model):
    __tablename__ = "placement_progress"
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), unique=True, nullable=False)
    aptitude_score = db.Column(db.Float, default=0)
    technical_score = db.Column(db.Float, default=0)
    coding_score = db.Column(db.Float, default=0)
    readiness_status = db.Column(db.String(20), default="Needs practice")

class Resource(db.Model):
    __tablename__ = "resources"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(20), nullable=False)
    url = db.Column(db.String(300), nullable=False)

class ActivityLog(db.Model):
    __tablename__ = "activity_log"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    action = db.Column(db.String(150))
    timestamp = db.Column(db.DateTime, default=now)
    user = db.relationship("User")
