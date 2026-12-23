"""Teacher views. Exam 51 is reserved for SEM, outside legacy internal IDs."""

from collections import defaultdict, Counter
from sqlalchemy import case, func, or_
import re
from .auth import app, USER, DB, check, valid
from .db import Group, Grant, Student, Subject, Mark, Biography, select
from .analytics import avg, weighted, pct
from .prediction import metrics, estimate

EXAMS = (1, 2, 51)
LABELS = ("CIA 1", "CIA 2", "SEM")


def section_key(name):
    return re.sub(r"^section\s+", "", name.strip(), flags=re.I).upper()


def sections(db, user, section=""):
    q = select(Group)
    if user.role != "Administrator":
        q = q.join(Grant).where(Grant.uid == user.id)
    groups = {
        g.id: g
        for g in db.scalars(q)
        if not section or section_key(g.section) == section_key(section)
    }
    return groups


def term(g):
    return tuple(map(int, re.findall(r"\d+", g.semester))) or (0,)


def identity(g, reg):
    return g.department, g.programme, reg.upper()


def records(db, groups, ids=None):
    people = select(Student).where(Student.cid.in_(groups))
    marks = (
        select(Mark, Subject)
        .join(Subject, Subject.id == Mark.sub)
        .where(Mark.cid.in_(groups), Subject.cid == Mark.cid, Mark.exam.in_(EXAMS))
    )
    if ids is not None:
        people = people.where(Student.id.in_(ids))
        marks = marks.where(Mark.sid.in_(ids))
    students = {}
    for s in db.scalars(people.order_by(Student.reg, Student.id)):
        g = groups[s.cid]
        students[s.id] = dict(
            id=s.id,
            reg=s.reg,
            name=s.name,
            cid=s.cid,
            section=g.section,
            semester=g.semester,
            subjects={},
            passing=g.policy.get("passing"),
        )
    for m, sub in db.execute(marks.order_by(Subject.code)):
        s = students.get(m.sid)
        if s and s["cid"] == m.cid:
            row = s["subjects"].setdefault(
                sub.code, dict(code=sub.code, name=sub.subject, marks=[None] * 3)
            )
            row["marks"][EXAMS.index(m.exam)] = dict(
                score=m.score,
                maximum=m.maximum,
                absent=m.absent,
                percent=None if m.absent else pct(m.score, m.maximum),
                date=m.date,
            )
    for s in students.values():
        policy = groups[s["cid"]].policy
        subjects = list(s["subjects"].values())
        s["subjects"] = subjects
        for sub in subjects:
            sub["values"] = [m and m["percent"] for m in sub["marks"]]
            sub["overall"] = combined(sub["values"], policy)
        s["values"] = averages(subjects)
        s["overall"] = combined(s["values"], policy)
    return list(students.values())


def combined(values, policy):
    return weighted([dict(exam=i + 1, percent=v) for i, v in enumerate(values)], policy)


def averages(rows):
    return [avg(r["values"][i] for r in rows) for i in range(3)]


def latest(rows, groups):
    result = {}
    for s in sorted(rows, key=lambda s: (term(groups[s["cid"]]), s["cid"], s["id"])):
        result[identity(groups[s["cid"]], s["reg"])] = s
    return sorted(result.values(), key=lambda s: s["reg"])


def brief(s):
    return {k: s[k] for k in ("id", "name", "reg", "section")}


def summary(rows, *, viewer=None):
    subjects = defaultdict(list)
    required = defaultdict(set)
    for s in rows:
        for r in s["subjects"]:
            subjects[r["code"], r["name"]].append(r)
            for i, v in enumerate(r["values"]):
                if v is not None:
                    required[s["cid"], i].add(r["code"])
    active = [i for i in range(3) if any(s["values"][i] is not None for s in rows)]

    def complete(s, i):
        return s["values"][i] is not None and required[s["cid"], i] <= {
            r["code"] for r in s["subjects"] if r["values"][i] is not None
        }

    eligible = [s for s in rows if active and all(complete(s, i) for i in active)]
    eligible.sort(key=lambda s: (-s["overall"], s["reg"]))
    if viewer is not None:
        rank = next((i for i, s in enumerate(eligible, 1) if s["id"] == viewer), None)
        return dict(
            ranked=len(eligible),
            leaderboard=[
                dict(rank=i, mine=s["id"] == viewer, name=s["name"], overall=s["overall"])
                for i, s in enumerate(eligible, 1)
                if i <= 3 or (rank and i in (rank - 1, rank))
            ],
        )
    distribution = Counter(
        sum(s["overall"] < x for x in (90, 80, 70, 60)) for s in eligible
    )
    outcomes = Counter(
        s["overall"] >= s["passing"] for s in eligible if s["passing"] is not None
    )
    sem = [s for s in rows if complete(s, 2) and s["passing"] is not None]
    return dict(
        count=len(rows),
        values=averages(rows),
        ranked=len(eligible),
        top=[dict(**brief(s), overall=s["overall"]) for s in eligible[:3]],
        subjects=[
            dict(
                code=c, name=n, values=averages(v), overall=avg(r["overall"] for r in v)
            )
            for (c, n), v in subjects.items()
        ],
        distribution=[distribution[i] for i in range(5)],
        outcomes=[outcomes[True], outcomes[False]],
        semFailures=sum(s["values"][2] < s["passing"] for s in sem) if sem else None,
    )


@app.get("/api/academic")
def dashboard(section: str = "", u=USER, db=DB):
    groups = sections(db, u, section)
    return summary(latest(records(db, groups), groups))


@app.get("/api/academic/class-list")
def roster(section: str = "", search: str = "", page: int = 1, u=USER, db=DB):
    groups = sections(db, u, section)
    valid(1 <= page <= 1000000, "Invalid page")
    if not groups:
        return dict(total=0, count=0, rows=[])
    # Restrict to the latest enrollment before searching or paginating.
    priority = {g.id: i for i, g in enumerate(sorted(groups.values(), key=term))}
    ranked = (
        select(
            Student.id,
            Student.reg,
            Student.name,
            Group.section,
            func.row_number()
            .over(
                partition_by=(Group.department, Group.programme, Student.reg),
                order_by=(case(priority, value=Student.cid).desc(), Student.id.desc()),
            )
            .label("position"),
        )
        .join(Group, Group.id == Student.cid)
        .where(Student.cid.in_(groups))
        .subquery()
    )
    c = ranked.c
    query = select(c.id, c.reg, c.name, c.section).where(c.position == 1)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    count = total
    search = search.strip().lower()
    if search:
        query = query.where(
            or_(
                func.lower(c.reg).contains(search, autoescape=True),
                func.lower(c.name).contains(search, autoescape=True),
            )
        )
        count = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.execute(
        query.order_by(c.reg, c.id).offset((page - 1) * 20).limit(20)
    ).mappings()
    return dict(total=total, count=count, rows=[dict(r) for r in rows])


def history(db, groups, sid):
    student = db.scalar(
        select(Student).where(Student.cid.in_(groups), Student.id == sid)
    )
    check(student)
    g = groups[student.cid]
    ids = [
        x.id
        for x in db.scalars(
            select(Student).where(Student.cid.in_(groups), Student.reg == student.reg)
        )
        if identity(groups[x.cid], x.reg) == identity(g, student.reg)
    ]
    return sorted(records(db, groups, ids), key=lambda s: term(groups[s["cid"]]))


def predict(history, current, groups):
    """Walk forward by term. Only score candidate models against earlier actuals."""
    g = groups[current["cid"]]
    if any(term(groups[r["cid"]]) > term(g) for r in history):
        return None
    policy = g.policy
    active = [
        i for i in range(3) if any(sub["marks"][i] for sub in current["subjects"])
    ]
    target = max(active, default=-1) + 1
    if target >= 3:
        return None
    past = defaultdict(list)
    errors = defaultdict(list)
    truth = []

    def candidates(a, b):
        trend = estimate([dict(exam=1, percent=a), dict(exam=2, percent=b)], policy)
        return {
            "Damped trend": trend["percentage"],
            "Weighted average": (a + 2 * b) / 3,
            "Last score": b,
        }

    for row in history:
        if row is not current and term(groups[row["cid"]]) >= term(g):
            continue
        for sub in row["subjects"]:
            dates = [m["date"] for m in sub["marks"] if m and m["date"]]
            if any(a >= b for a, b in zip(dates, dates[1:])):
                past.pop(sub["code"], None)
                continue
            values = past[sub["code"]]
            for value in sub["values"][: target if row is current else 3]:
                if value is None:
                    continue
                if len(values) >= 2:
                    truth.append(value)
                    for name, pred in candidates(*values[-2:]).items():
                        errors[name].append(pred)
                values.append(value)
    scores = {name: metrics(truth, preds) for name, preds in errors.items()}
    method = (
        min(scores, key=lambda name: scores[name]["mae"])
        if len(truth) >= 5
        else "Damped trend"
    )
    maxima = policy.get("maxima", [])
    maximum = maxima[target] if len(maxima) > target else None
    predictions = []
    for sub in current["subjects"]:
        values = past[sub["code"]]
        if len(values) >= 2 and not sub["marks"][target]:
            value = candidates(*values[-2:])[method]
            predictions.append(
                dict(
                    name=sub["name"],
                    percent=value,
                    marks=value * maximum / 100 if maximum else None,
                )
            )
    if not predictions:
        return None
    predictions.sort(key=lambda p: p["percent"])
    value = avg(p["percent"] for p in predictions)
    return dict(
        exam=LABELS[target],
        index=target,
        method=method,
        validation=scores,
        maximum=maximum,
        marks=value * maximum / 100 if maximum else None,
        percent=value,
        subjects=predictions,
    )


@app.get("/api/academic/profile/{sid}")
def profile(sid: int, u=USER, db=DB):
    groups = sections(db, u)
    rows = history(db, groups, sid)
    current = next(s for s in rows if s["id"] == sid)
    g = groups[current["cid"]]
    bio = db.scalar(
        select(Biography).where(Biography.cid == g.id, Biography.sid == sid)
    )
    info = dict(bio.info) if bio else {}
    info.update(
        department=g.department,
        programme=g.programme,
        year=g.year,
        section=g.section,
        semester=g.semester,
    )
    return dict(
        **current,
        bio=info,
        terms=[dict(id=s["id"], semester=s["semester"]) for s in rows],
        prediction=predict(rows, current, groups),
    )


def student_view(db, user):
    """Only the session-bound enrollment can be returned to a student."""
    from .db import StudentLogin

    student = db.scalar(select(Student).join(StudentLogin, StudentLogin.sid == Student.id)
                        .where(StudentLogin.uid == user.id))
    check(student)
    groups = {student.cid: db.get(Group, student.cid)}
    rows = records(db, groups)
    own = next(s for s in rows if s["id"] == student.id)
    return dict(**own, prediction=predict([own], own, groups),
                **summary(rows, viewer=student.id))
