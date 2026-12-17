import os

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-in-production")
    # SQLite works out of the box. For MySQL set, e.g.:
    # DATABASE_URL=mysql+pymysql://root:password@localhost/smart_student
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///smart_student.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MIN_ATTENDANCE = int(os.environ.get("MIN_ATTENDANCE", 75))   # configurable per university rule
    WTF_CSRF_ENABLED = os.environ.get("CSRF", "1") == "1"
