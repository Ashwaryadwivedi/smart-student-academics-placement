from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash

import logic
from config import Config
from models import (now, db, User, Subject, Attendance, Performance, MockTest, Question,
                    TestResult, PlacementProgress, Resource, ActivityLog)

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)
CSRFProtect(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
CATEGORIES = ["aptitude", "technical", "coding"]


@login_manager.user_loader
def load_user(uid):
    return db.session.get(User, int(uid))


def role_required(role):
    def deco(f):
        @wraps(f)
        def wrapper(*a, **kw):
            if not current_user.is_authenticated:
                login_endpoint = {
                    "admin": "admin_login",
                    "teacher": "teacher_login",
                    "student": "login",
                }[role]
                return redirect(url_for(login_endpoint))
            if current_user.role != role:
                abort(403)
            return f(*a, **kw)
        return wrapper
    return deco


def log(action, user=None):
    u = user or current_user
    db.session.add(ActivityLog(user_id=u.id, action=action))
    db.session.commit()


def minimum():
    return app.config["MIN_ATTENDANCE"]


# ---------------------------------------------------------------- shared helpers
def save_attendance(student_id, subject_id, attended, total):
    if total <= 0 or attended < 0 or attended > total:
        raise ValueError("Attended classes must be between 0 and total classes (total > 0).")
    row = Attendance.query.filter_by(student_id=student_id, subject_id=subject_id).first()
    if not row:
        row = Attendance(student_id=student_id, subject_id=subject_id)
        db.session.add(row)
    row.attended_classes, row.total_classes = attended, total
    db.session.commit()


def save_marks(student_id, subject_id, marks):
    if not 0 <= marks <= 100:
        raise ValueError("Marks must be between 0 and 100.")
    subj = db.session.get(Subject, subject_id)
    row = Performance.query.filter_by(student_id=student_id, subject_id=subject_id).first()
    if not row:
        row = Performance(student_id=student_id, subject_id=subject_id)
        db.session.add(row)
    row.marks, row.grade, row.semester = marks, logic.grade(marks), subj.semester
    db.session.commit()


def snapshot(uid):
    """Everything the dashboard and report need for one student."""
    mn = minimum()
    rows = [logic.attendance_summary(a.subject.subject_name, a.attended_classes, a.total_classes, mn)
            for a in Attendance.query.filter_by(student_id=uid)]
    att, tot = sum(r["attended"] for r in rows), sum(r["total"] for r in rows)
    perf = Performance.query.filter_by(student_id=uid).all()
    prog = PlacementProgress.query.filter_by(student_id=uid).first()
    scores = {"Aptitude": prog.aptitude_score if prog else 0,
              "Technical": prog.technical_score if prog else 0,
              "Coding": prog.coding_score if prog else 0}
    ready = logic.readiness(*scores.values())
    alerts = [f"Low attendance: {r['subject']} is at {r['pct']}% (minimum {mn}%). "
              f"Attend the next {r['needed']} classes to become eligible."
              for r in rows if not r["eligible"]]
    return dict(rows=rows, att=att, tot=tot, overall=logic.attendance_pct(att, tot),
                short=len(alerts), perf=perf,
                avg=round(sum(p.marks for p in perf) / len(perf), 1) if perf else 0,
                scores=scores, ready=ready, status=logic.readiness_status(ready),
                weakest=logic.weakest(scores), alerts=alerts, minimum=mn)


# ---------------------------------------------------------------- public + auth
@app.route("/")
def home():
    return render_template("home.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        if len(request.form["password"]) < 6:
            flash("Password must be at least 6 characters.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("That email is already registered.", "danger")
        else:
            u = User(name=request.form["name"].strip(), email=email, role="student",
                     course=request.form.get("course", "B.Tech CSE"),
                     semester=int(request.form.get("semester") or 1),
                     password_hash=generate_password_hash(request.form["password"]))
            db.session.add(u)
            db.session.commit()
            db.session.add(PlacementProgress(student_id=u.id))
            db.session.commit()
            flash("Account created. Please sign in.", "success")
            return redirect(url_for("login"))
    return render_template("register.html")


def do_login(expected_role, template):
    if request.method == "POST":
        u = User.query.filter_by(email=request.form["email"].strip().lower()).first()
        if u and u.role == expected_role and check_password_hash(u.password_hash, request.form["password"]):
            login_user(u)
            u.login_count = (u.login_count or 0) + 1
            u.last_login = now()
            db.session.commit()
            log("login", u)
            destination = {
                "admin": "admin_dashboard",
                "teacher": "teacher_dashboard",
                "student": "dashboard",
            }[u.role]
            return redirect(url_for(destination))
        flash("Invalid credentials. Please try again.", "danger")
    return render_template(template)


@app.route("/login", methods=["GET", "POST"])
def login():
    return do_login("student", "login.html")


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    return do_login("admin", "admin/login.html")


@app.route("/teacher/login", methods=["GET", "POST"])
def teacher_login():
    return do_login("teacher", "teacher/login.html")


@app.route("/logout")
@login_required
def logout():
    log("logout")
    logout_user()
    return redirect(url_for("home"))


# ---------------------------------------------------------------- student
@app.route("/dashboard")
@role_required("student")
def dashboard():
    return render_template("dashboard.html", s=snapshot(current_user.id))


@app.route("/teacher/dashboard")
@role_required("teacher")
def teacher_dashboard():
    attendance_rows = Attendance.query.all()
    low_attendance = sum(
        not logic.is_eligible(row.attended_classes, row.total_classes, minimum())
        for row in attendance_rows
    )
    return render_template(
        "teacher/dashboard.html",
        n_students=User.query.filter_by(role="student").count(),
        n_subjects=Subject.query.count(),
        low_attendance=low_attendance,
    )


@app.route("/attendance", methods=["GET", "POST"])
@role_required("student")
def attendance():
    if request.method == "POST":
        try:
            save_attendance(current_user.id, int(request.form["subject_id"]),
                            int(request.form["attended"]), int(request.form["total"]))
            flash("Attendance saved.", "success")
        except ValueError as e:
            flash(str(e), "danger")
        return redirect(url_for("attendance"))
    return render_template("attendance.html", s=snapshot(current_user.id),
                           subjects=Subject.query.order_by(Subject.subject_name).all())


@app.route("/marks", methods=["GET", "POST"])
@role_required("student")
def marks():
    if request.method == "POST":
        try:
            save_marks(current_user.id, int(request.form["subject_id"]), float(request.form["marks"]))
            flash("Marks saved.", "success")
        except ValueError as e:
            flash(str(e), "danger")
        return redirect(url_for("marks"))
    return render_template("marks.html", s=snapshot(current_user.id),
                           subjects=Subject.query.order_by(Subject.subject_name).all())


@app.route("/practice")
@role_required("student")
def practice():
    last = {r.test_id: r for r in TestResult.query.filter_by(student_id=current_user.id)
            .order_by(TestResult.date).all()}
    return render_template("practice.html", tests=MockTest.query.order_by(MockTest.category).all(), last=last)


@app.route("/test/<int:test_id>")
@role_required("student")
def take_test(test_id):
    test = db.get_or_404(MockTest, test_id)
    if not test.questions:
        flash("This test has no questions yet.", "warning")
        return redirect(url_for("practice"))
    qs = [dict(id=q.id, text=q.text, options=dict(A=q.option_a, B=q.option_b, C=q.option_c, D=q.option_d))
          for q in test.questions]          # correct answers are never sent to the browser
    return render_template("test.html", test=test, questions=qs)


@app.route("/test/<int:test_id>/submit", methods=["POST"])
@role_required("student")
def submit_test(test_id):
    test = db.get_or_404(MockTest, test_id)
    score = sum(q.marks for q in test.questions if request.form.get(f"q{q.id}") == q.correct)
    total = test.total_marks
    pct = round(score * 100 / total, 1) if total else 0
    res = TestResult(student_id=current_user.id, test_id=test.id, score=score, total=total,
                     percentage=pct, performance_level=logic.test_level(pct))
    db.session.add(res)
    prog = PlacementProgress.query.filter_by(student_id=current_user.id).first()
    if not prog:
        prog = PlacementProgress(student_id=current_user.id)
        db.session.add(prog)
    setattr(prog, f"{test.category}_score", pct)       # one score per category (latest attempt)
    prog.readiness_status = logic.readiness_status(
        logic.readiness(prog.aptitude_score or 0, prog.technical_score or 0, prog.coding_score or 0))
    db.session.commit()
    log(f"test:{test.title}")
    return redirect(url_for("test_result", result_id=res.id))


@app.route("/result/<int:result_id>")
@role_required("student")
def test_result(result_id):
    res = db.get_or_404(TestResult, result_id)
    if res.student_id != current_user.id:
        abort(403)
    return render_template("result.html", r=res, s=snapshot(current_user.id))


@app.route("/resources")
@login_required
def resources():
    return render_template("resources.html", items=Resource.query.order_by(Resource.category).all())


@app.route("/report")
@role_required("student")
def report():
    history = (TestResult.query.filter_by(student_id=current_user.id)
               .order_by(TestResult.date.desc()).limit(10).all())
    return render_template("report.html", s=snapshot(current_user.id), history=history)


# ---------------------------------------------------------------- admin
@app.route("/admin")
@role_required("admin")
def admin_dashboard():
    mn = minimum()
    low = [dict(roll=a.student.roll, name=a.student.name, subject=a.subject.subject_name,
                pct=logic.attendance_pct(a.attended_classes, a.total_classes))
           for a in Attendance.query.all()
           if not logic.is_eligible(a.attended_classes, a.total_classes, mn)]
    return render_template("admin/dashboard.html", low=low, minimum=mn,
                           n_students=User.query.filter_by(role="student").count(),
                           n_subjects=Subject.query.count(), n_tests=MockTest.query.count())


@app.route("/admin/students", methods=["GET", "POST"])
@role_required("admin")
def admin_students():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        if User.query.filter_by(email=email).first():
            flash("Email already exists.", "danger")
        else:
            u = User(name=request.form["name"], email=email, role="student",
                     course=request.form.get("course"), semester=int(request.form.get("semester") or 1),
                     password_hash=generate_password_hash(request.form["password"]))
            db.session.add(u)
            db.session.commit()
            db.session.add(PlacementProgress(student_id=u.id))
            db.session.commit()
            flash("Student added.", "success")
        return redirect(url_for("admin_students"))
    return render_template("admin/students.html", students=User.query.filter_by(role="student").all())


@app.route("/admin/teachers", methods=["GET", "POST"])
@role_required("admin")
def admin_teachers():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email:
            flash("Name and email are required.", "danger")
        elif len(name) > 100 or len(email) > 120:
            flash("Name or email is too long.", "danger")
        elif len(password) < 6:
            flash("Password must be at least 6 characters.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("That email is already registered.", "danger")
        else:
            teacher = User(
                name=name,
                email=email,
                role="teacher",
                password_hash=generate_password_hash(password),
            )
            db.session.add(teacher)
            db.session.commit()
            flash("Teacher account created.", "success")
        return redirect(url_for("admin_teachers"))
    teachers = User.query.filter_by(role="teacher").order_by(User.name).all()
    return render_template("admin/teachers.html", teachers=teachers)


@app.route("/admin/student/<int:sid>")
@role_required("admin")
def admin_student(sid):
    st = db.get_or_404(User, sid)
    return render_template("admin/student.html", st=st, s=snapshot(sid),
                           subjects=Subject.query.order_by(Subject.subject_name).all())


@app.route("/admin/student/<int:sid>/attendance", methods=["POST"])
@role_required("admin")
def admin_set_attendance(sid):
    try:
        save_attendance(sid, int(request.form["subject_id"]), int(request.form["attended"]), int(request.form["total"]))
        flash("Attendance updated.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    return redirect(url_for("admin_student", sid=sid))


@app.route("/admin/student/<int:sid>/marks", methods=["POST"])
@role_required("admin")
def admin_set_marks(sid):
    try:
        save_marks(sid, int(request.form["subject_id"]), float(request.form["marks"]))
        flash("Marks updated.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    return redirect(url_for("admin_student", sid=sid))


@app.route("/admin/student/<int:sid>/delete", methods=["POST"])
@role_required("admin")
def admin_delete_student(sid):
    st = db.get_or_404(User, sid)
    if st.role == "student":
        for m in (Attendance, Performance, TestResult, PlacementProgress, ActivityLog):
            m.query.filter_by(**{"user_id" if m is ActivityLog else "student_id": sid}).delete()
        db.session.delete(st)
        db.session.commit()
        flash("Student deleted.", "info")
    return redirect(url_for("admin_students"))


@app.route("/admin/subjects", methods=["GET", "POST"])
@role_required("admin")
def admin_subjects():
    if request.method == "POST":
        db.session.add(Subject(subject_name=request.form["name"], semester=int(request.form["semester"]),
                               credits=int(request.form["credits"])))
        db.session.commit()
        flash("Subject added.", "success")
        return redirect(url_for("admin_subjects"))
    return render_template("admin/subjects.html", subjects=Subject.query.all())


@app.route("/admin/subject/<int:sub_id>/delete", methods=["POST"])
@role_required("admin")
def admin_delete_subject(sub_id):
    Attendance.query.filter_by(subject_id=sub_id).delete()
    Performance.query.filter_by(subject_id=sub_id).delete()
    db.session.delete(db.get_or_404(Subject, sub_id))
    db.session.commit()
    return redirect(url_for("admin_subjects"))


@app.route("/admin/tests", methods=["GET", "POST"])
@role_required("admin")
def admin_tests():
    if request.method == "POST":
        db.session.add(MockTest(title=request.form["title"], category=request.form["category"],
                                duration=int(request.form["duration"])))
        db.session.commit()
        flash("Test created. Now add questions.", "success")
        return redirect(url_for("admin_tests"))
    return render_template("admin/tests.html", tests=MockTest.query.all(), categories=CATEGORIES)


@app.route("/admin/test/<int:test_id>", methods=["GET", "POST"])
@role_required("admin")
def admin_test(test_id):
    test = db.get_or_404(MockTest, test_id)
    if request.method == "POST":
        f = request.form
        db.session.add(Question(test_id=test.id, text=f["text"], option_a=f["a"], option_b=f["b"],
                                option_c=f["c"], option_d=f["d"], correct=f["correct"],
                                marks=int(f.get("marks") or 1)))
        db.session.commit()
        flash("Question added.", "success")
        return redirect(url_for("admin_test", test_id=test_id))
    return render_template("admin/test.html", test=test)


@app.route("/admin/test/<int:test_id>/delete", methods=["POST"])
@role_required("admin")
def admin_delete_test(test_id):
    TestResult.query.filter_by(test_id=test_id).delete()
    db.session.delete(db.get_or_404(MockTest, test_id))
    db.session.commit()
    return redirect(url_for("admin_tests"))


@app.route("/admin/resources", methods=["GET", "POST"])
@role_required("admin")
def admin_resources():
    if request.method == "POST":
        db.session.add(Resource(title=request.form["title"], category=request.form["category"],
                                url=request.form["url"]))
        db.session.commit()
        flash("Resource added.", "success")
        return redirect(url_for("admin_resources"))
    return render_template("admin/resources.html", items=Resource.query.all(), categories=CATEGORIES)


@app.route("/admin/resource/<int:rid>/delete", methods=["POST"])
@role_required("admin")
def admin_delete_resource(rid):
    db.session.delete(db.get_or_404(Resource, rid))
    db.session.commit()
    return redirect(url_for("admin_resources"))


@app.route("/admin/usage")
@role_required("admin")
def admin_usage():
    return render_template("admin/usage.html",
                           students=User.query.filter_by(role="student").order_by(User.login_count.desc()).all(),
                           logs=ActivityLog.query.order_by(ActivityLog.timestamp.desc()).limit(30).all(),
                           attempts=TestResult.query.count())


@app.errorhandler(403)
def forbidden(_):
    return render_template("error.html", code=403, msg="You do not have access to this page."), 403


@app.errorhandler(404)
def not_found(_):
    return render_template("error.html", code=404, msg="Page not found."), 404


@app.cli.command("init-db")
def init_db():
    """Create all tables:  flask --app app init-db"""
    db.create_all()
    print("Tables created.")


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
