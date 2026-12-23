import os, time
from sqlalchemy import (
    create_engine,
    event,
    Column,
    Integer,
    String,
    Float,
    Boolean,
    JSON,
    ForeignKey,
    UniqueConstraint,
    select,
    delete,
    inspect,
)
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.exc import IntegrityError

from dotenv import load_dotenv

if os.getenv("APP_ENV") != "test":
    load_dotenv(".env")
    load_dotenv("backend/.env")
engine = create_engine(
    os.getenv("DATABASE_URL") or "sqlite:///eduintel.db", hide_parameters=True
)
if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def setup(c, _):
        c.execute("PRAGMA foreign_keys=ON")
        c.execute("PRAGMA busy_timeout=10000")


Session = sessionmaker(engine, expire_on_commit=False)
Base = declarative_base()


def fk(table, nullable=False):
    return Column(Integer, ForeignKey(table + ".id"), nullable=nullable, index=True)


def text():
    return Column(String(200), nullable=False)


class Record(Base):
    __abstract__ = True
    id = Column(Integer, primary_key=True)
    created = Column(Float, default=time.time, nullable=False)
    updated = Column(Float, default=time.time, onupdate=time.time)


class User(Record):
    __tablename__ = "users"
    email = Column(String(254), unique=True, nullable=False)
    password = text()
    role = text()
    active = Column(Boolean, default=True)


class Token(Record):
    __tablename__ = "tokens"
    uid = fk("users")
    digest = Column(String(64), unique=True)
    kind = text()
    expires = Column(Float)


class Audit(Record):
    __tablename__ = "audit"
    uid = fk("users", True)
    action = text()
    cid = Column(Integer, index=True)


class Group(Record):
    __tablename__ = "classes"
    year = text()
    department = text()
    programme = text()
    semester = text()
    label = text()
    section = text()
    policy = Column(JSON, nullable=False)
    revision = Column(Integer, default=1, nullable=False)
    __mapper_args__ = {"version_id_col": revision}
    __table_args__ = (
        UniqueConstraint(
            "year", "department", "programme", "semester", "label", "section"
        ),
    )


class Scoped(Record):
    __abstract__ = True
    cid = fk("classes")


class Grant(Scoped):
    __tablename__ = "assignments"
    uid = fk("users")
    __table_args__ = (UniqueConstraint("uid", "cid"),)


class Student(Scoped):
    __tablename__ = "students"
    reg = text()
    name = text()
    manual = Column(Boolean, default=False)
    __table_args__ = (UniqueConstraint("cid", "reg"),)


class Subject(Scoped):
    __tablename__ = "subjects"
    code = text()
    subject = text()
    manual = Column(Boolean, default=False)
    __table_args__ = (UniqueConstraint("cid", "code"),)


class Batch(Scoped):
    __tablename__ = "imports"
    uid = fk("users")
    filename = text()
    count = Column(Integer)
    reversed = Column(Boolean, default=False)


class Mark(Scoped):
    __tablename__ = "results"
    batch = fk("imports")
    sid = fk("students")
    sub = fk("subjects")
    exam = Column(Integer, nullable=False)
    score = Column(Float)
    maximum = Column(Float, nullable=False)
    absent = Column(Boolean)
    date = Column(String)
    attendance = Column(Float)
    extras = Column(JSON)
    row = Column(Integer)
    __table_args__ = (UniqueConstraint("sid", "sub", "exam"),)


class Model(Scoped):
    __tablename__ = "models"
    info = Column(JSON)
    active = Column(Boolean, default=False)


class Forecast(Scoped):
    __tablename__ = "predictions"
    sid = fk("students")
    sub = fk("subjects")
    exam = Column(Integer)
    info = Column(JSON)
    actual = Column(Float)
    error = Column(Float)
    valid = Column(Boolean, default=True)


class Plan(Scoped):
    __tablename__ = "interventions"
    sid = fk("students")
    sub = fk("subjects")
    owner = fk("users")
    goal = text()
    due = text()
    status = text()
    history = Column(JSON)
    before = Column(Float)
    through = Column(Integer)


class Notice(Scoped):
    __tablename__ = "notifications"
    uid = fk("users")
    key = text()
    state = text()
    __table_args__ = (UniqueConstraint("cid", "uid", "key"),)


class StudentLogin(Record):
    __tablename__ = "student_logins"
    uid = fk("users")
    sid = fk("students")
    __table_args__ = (UniqueConstraint("uid"), UniqueConstraint("sid"))


ARJUN_EMAIL = "arjun@eduintel.demo"
DEMO_EMAIL = "teacher@eduintel.demo"
DEMO_MODE = (
    os.getenv(
        "DEMO_MODE", "true" if engine.url.database == "eduintel.db" else "false"
    ).lower()
    == "true"
    and os.getenv("APP_ENV", "development").lower() not in ("prod", "production")
    and os.getenv("SECURE_COOKIE", "0") != "1"
    and engine.dialect.name == "sqlite"
)
DemoSession = None
if DEMO_MODE:
    demo_engine = create_engine(
        engine.url.set(database=engine.url.database + ".demo.db"), hide_parameters=True
    )
    event.listen(demo_engine, "connect", setup)
    DemoSession = sessionmaker(demo_engine, expire_on_commit=False, info={"demo": True})


class Biography(Scoped):
    __tablename__ = "biographies"
    sid = fk("students")
    info = Column(JSON, nullable=False)
    __table_args__ = (UniqueConstraint("sid"),)


class History(Scoped):
    __tablename__ = "workspace_history"
    uid = fk("users")
    kind = text()
    info = Column(JSON, nullable=False)


def migrate(target=engine):
    with target.begin() as conn:
        conn.exec_driver_sql(
            "CREATE TABLE IF NOT EXISTS schema_versions (version INTEGER PRIMARY KEY)"
        )
        version = conn.exec_driver_sql(
            "SELECT max(version) FROM schema_versions"
        ).scalar()
        if version is None:
            Base.metadata.create_all(conn)
            conn.exec_driver_sql("INSERT INTO schema_versions VALUES (1)")
        if version in (None, 1):
            Base.metadata.create_all(conn)
            conn.exec_driver_sql("INSERT INTO schema_versions VALUES (2)")
        elif version == 2:
            StudentLogin.__table__.create(conn, checkfirst=True)
        elif version != 2:
            raise RuntimeError("Unsupported schema")


if __name__ == "__main__":
    migrate()
