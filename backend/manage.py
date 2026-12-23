from .auth import *
from typing import Literal, Annotated

Name = Annotated[str, Field(min_length=1, max_length=100, pattern=r"\S")]
Percent = Annotated[float, Field(ge=0, le=100)]
from pydantic import model_validator


class Policy(Payload):
    moderate: int = Field(10, ge=1, le=100)
    high: int = Field(40, ge=1, le=100)
    critical: int = Field(65, ge=1, le=100)

    @model_validator(mode="after")
    def ordered(self):
        if not self.moderate < self.high < self.critical:
            raise ValueError("Risk thresholds must increase")
        if abs(sum(self.factors) - 100) > 0.0001 or self.factors[0] <= 0:
            raise ValueError("Risk weights must total 100 and latest must be positive")
        return self

    passing: Percent = 40
    decline: Percent = 10
    attendance: Percent = 75
    damping: float = Field(0.5, ge=0, le=1)
    factors: list[Annotated[float, Field(ge=0, le=100)]] = Field(
        default=[35, 25, 20, 10, 10], min_length=5, max_length=5
    )
    weights: list[Annotated[float, Field(gt=0, le=1000)]] = Field(
        default=[1, 1, 1], min_length=1, max_length=50
    )
    maxima: list[Annotated[float, Field(gt=0, le=100000)]] = Field(
        default=[], max_length=50
    )


class ClassData(Payload):
    year: Name
    department: Name
    programme: Name
    semester: Name
    label: Name
    section: Name


class Account(Login):
    role: Literal["Teacher", "Advisor"]
    classes: list[int]
    active: bool


class Person(Payload):
    reg: Name
    name: Name


class Course(Payload):
    code: Name
    subject: Name


def fields(obj, names):
    return {k: getattr(obj, k) for k in names.split()}


class Preferences(Payload):
    displayName: str = Field(max_length=70)
    chat: bool = True


def preferences(db, u, g):
    item = db.scalar(
        select(History)
        .where(History.uid == u.id, History.cid == g.id, History.kind == "preferences")
        .order_by(History.id.desc())
    )
    return item.info if item else {"displayName": "", "chat": True}


@app.post("/api/{cid}/preferences")
def save_preferences(data: Preferences, g=GROUP, u=USER, db=DB):
    valid(
        not db.info.get("demo") or not data.displayName,
        "Personal names are disabled for the shared demo",
    )
    db.add(History(uid=u.id, cid=g.id, kind="preferences", info=data.model_dump()))
    audit(db, u, "Updated workspace preferences", g.id)
    db.commit()
    return True


@app.get("/api/me")
def me(u=SIGNED_IN, db=DB):
    if u.role == "Student":
        from .dashboard import student_view
        return dict(email=u.email, role=u.role, demo=bool(db.info.get("demo")),
                    classes=[], student=student_view(db, u))
    q = select(Group)
    if u.role != "Administrator":
        q = q.join(Grant).where(Grant.uid == u.id)
    return dict(
        email=u.email,
        demo=bool(db.info.get("demo")),
        role=u.role,
        classes=[
            dict(
                **fields(
                    g, "id year department programme semester label section revision"
                ),
                policy=Policy(**g.policy).model_dump(),
                preferences=preferences(db, u, g),
            )
            for g in db.scalars(q.order_by(Group.id))
        ],
    )


@app.get("/api/admin")
def management(u=ADMIN, db=DB):
    return dict(
        users=[
            dict(
                **fields(x, "id email role active"),
                classes=list(db.scalars(select(Grant.cid).where(Grant.uid == x.id))),
            )
            for x in db.scalars(select(User))
        ],
        audit=[
            dict(time=stamp(x.created), **fields(x, "uid action cid"))
            for x in db.scalars(select(Audit).order_by(Audit.id.desc()).limit(250))
        ],
    )


@app.post("/api/accounts")
def account(data: Account, u=ADMIN, db=DB):
    valid(data.email.lower().strip() not in (DEMO_EMAIL, ARJUN_EMAIL), "Reserved demo account")
    x = db.scalar(select(User).where(User.email == data.email.lower().strip()))
    if not x:
        x = create_user(db, data.email, data.password, data.role)
    else:
        check(x.role not in ("Administrator", "Student"))
        valid(not data.password, "Use recovery to change a password")
        db.execute(delete(Token).where(Token.uid == x.id))
        db.execute(delete(Grant).where(Grant.uid == x.id))
    x.role = data.role
    x.active = data.active
    for i in set(data.classes):
        db.add(Grant(uid=x.id, cid=i))
    audit(db, u, f"Account {x.id} active={x.active} classes={data.classes}"[:200])
    db.commit()
    return x.id


@app.post("/api/classes")
def classes(data: ClassData, id: int = 0, u=ADMIN, db=DB):
    g = db.get(Group, id) if id else Group(policy=Policy().model_dump())
    valid(g is not None, "Unknown class")
    for k, v in data.model_dump().items():
        setattr(g, k, v.strip())
    db.add(g)
    db.flush()
    audit(db, u, "Saved class", g.id)
    db.commit()
    return g.id


@app.post("/api/{cid}/policy")
def policy(data: Policy, g=GROUP, u=USER, db=DB):
    check(u.role == "Administrator" or db.info.get("demo"))
    db.add(
        History(
            cid=g.id,
            uid=u.id,
            kind="policy",
            info=dict(previous=g.policy, policy=data.model_dump(), revision=g.revision),
        )
    )
    g.policy = data.model_dump()
    from .services import refresh, load

    refresh(db, g, load(db, g)[2], retrain=True)
    audit(db, u, "Changed policy", g.id)
    db.commit()
    return True


def save(db, u, g, t, data, id):
    check(not db.info.get("demo"), "The demo roster is fixed")
    write(u, g)
    x = owned(db, t, id, g) if id else t(cid=g.id)
    for k, v in data.model_dump().items():
        setattr(x, k, v.strip().upper() if k in ("reg", "code") else v.strip())
    x.manual = True
    db.add(x)
    db.flush()
    audit(db, u, f"Saved {t.__tablename__} {x.id}", g.id)
    db.commit()
    return x.id


@app.post("/api/{cid}/students")
def student(data: Person, id: int = 0, g=GROUP, u=USER, db=DB):
    return save(db, u, g, Student, data, id)


@app.post("/api/{cid}/subjects")
def subject(data: Course, id: int = 0, g=GROUP, u=ADMIN, db=DB):
    return save(db, u, g, Subject, data, id)
