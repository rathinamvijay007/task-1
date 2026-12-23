from .manage import *
from .prediction import *
from . import ingest
from fastapi import UploadFile, Form
import datetime as dt


def load(db, g):
    students = {x.id: x for x in scoped(db, Student, g)}
    subjects = {x.id: x for x in scoped(db, Subject, g)}
    rows = [
        dict(
            **fields(
                x,
                "id sid sub batch row exam score maximum absent date attendance extras",
            ),
            assessment=assessment(x.exam),
            outcome=(
                "Absent"
                if x.absent
                else (
                    "Missing"
                    if x.score is None
                    else (
                        "Pass"
                        if pct(x.score, x.maximum) >= g.policy["passing"]
                        else "Fail"
                    )
                )
            ),
            reg=students[x.sid].reg,
            code=subjects[x.sub].code,
            subject=subjects[x.sub].subject,
            percent=pct(x.score, x.maximum),
        )
        for x in scoped(db, Mark, g)
    ]
    return students, subjects, rows


def indexed(rows):
    result = defaultdict(list)
    for r in rows:
        result[r["sid"], r["sub"]].append(r)
    return result


def refresh(db, g, rows, removed=None, retrain=False):
    series = indexed(rows)
    forecasts = scoped(db, Forecast, g)
    model = (
        None
        if db.info.get("demo")
        else db.scalar(select(Model).where(Model.cid == g.id, Model.active))
    )
    pending = set()
    for f in forecasts:
        if not f.valid:
            continue
        key = (f.sid, f.sub)
        if removed and (
            f.info.get("version")
            or any((*key, i) in removed for i in range(f.exam - 2, f.exam + 1))
        ):
            f.valid = False
            continue
        if f.actual is not None:
            continue
        result = next((x for x in series[key] if x["exam"] == f.exam), None)
        if result:
            if result["percent"] is None or (
                result["date"] and result["date"] <= stamp(f.created)[:10]
            ):
                f.valid = False
            else:
                f.actual = result["percent"]
                f.error = f.actual - f.info["percentage"]
        elif retrain:
            f.valid = False
        else:
            pending.add((*key, f.exam))
    for key, v in series.items():
        info = estimate(v, g.policy, model)
        if info and (*key, info["exam"]) not in pending:
            db.add(
                Forecast(cid=g.id, sid=key[0], sub=key[1], exam=info["exam"], info=info)
            )


@app.get("/api/template/{kind}")
def template(kind: str, u=USER):
    return Response(
        ingest.template(kind == "wide"),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="EduIntel-{"wide" if kind=="wide" else "long"}.xlsx"'
        },
    )


@app.post("/api/{cid}/imports")
def upload(
    file: UploadFile,
    sheet: str = Form(""),
    mapping: str = Form("{}"),
    header: int = Form(1, ge=1, le=5000),
    confirm: str = Form(""),
    student_id: int = Form(0, ge=0),
    observation: str = Form("", max_length=500),
    g=GROUP,
    u=USER,
    db=DB,
):
    check(u.role != "Advisor")
    raw = file.file.read(5000001)
    try:
        sheets, headers, data = ingest.read(raw, file.filename or "", sheet, header)
        mappings = json.loads(mapping)
        valid(
            isinstance(mappings, dict)
            and all(isinstance(v, str) for v in mappings.values()),
            "Invalid mapping",
        )
    except ValueError as e:
        if (
            not sheet
            and not confirm
            and (file.filename or "").lower().endswith(".xlsx")
        ):
            sheets = ingest.sheet_names(raw)
            if sheets:
                return dict(
                    headers=[],
                    sheets=sheets,
                    mapping={},
                    sample=[],
                    records=[],
                    errors=[
                        str(e)
                        + " Select the worksheet and header row, then validate again."
                    ],
                    warnings=[],
                    token="inspect",
                    count=0,
                )
        raise HTTPException(422, str(e))
    students, subjects, rows = load(db, g)
    people = {x.reg: x for x in students.values()}
    courses = {x.code: x for x in subjects.values()}
    records, errors, warnings = ingest.validate(
        headers,
        data,
        mappings,
        {x.reg: x.name for x in people.values()},
        {x.code: x.subject for x in courses.values()},
        {(x["reg"], x["code"], x["exam"]) for x in rows},
        fields(g, "department semester year section"),
        header,
    )
    if student_id:
        target = owned(db, Student, student_id, g)
        if any(r["reg"] != target.reg for r in records):
            errors.append("This profile accepts only " + target.reg)
    if db.info.get("demo"):
        if any(r["reg"] not in people or r["code"] not in courses for r in records):
            errors.append(
                "Use only the ten fictional registers and five configured subject codes in this demo"
            )
    for record in records:
        if observation:
            record["extras"]["observation"] = observation
    dates = {(r["reg"], r["code"], r["exam"]): r["date"] for r in rows if r["date"]}
    for r in records:
        if r["date"]:
            dates[r["reg"], r["code"], r["exam"]] = r["date"]
    for r in records:
        if r["date"] and any(
            (e < r["exam"] and d > r["date"]) or (e > r["exam"] and d < r["date"])
            for e in range(51)
            if (d := dates.get((r["reg"], r["code"], e)))
        ):
            errors.append(
                f"Row {r['row']} · Assessment dates conflict with examination order"
            )
    if errors and not confirm:
        summary = dict(
            filename=file.filename[:150],
            valid=len(records),
            invalid=len(errors),
            errors=errors[:10],
        )
        last = db.scalar(
            select(History)
            .where(
                History.cid == g.id, History.uid == u.id, History.kind == "validation"
            )
            .order_by(History.id.desc())
        )
        if not last or last.info != summary:
            db.add(History(cid=g.id, uid=u.id, kind="validation", info=summary))
            db.commit()
    token = digest(
        json.dumps(
            [g.id, g.revision, u.id, student_id, records, headers, sheet, header]
        )
    )
    if not confirm:
        return dict(
            headers=headers,
            sheets=sheets,
            mapping={h: mappings.get(h, ingest.suggest(h)) for h in headers},
            sample=data[:5],
            records=records,
            errors=errors,
            warnings=warnings,
            token=token,
            count=len(records),
        )
    valid(
        not errors and confirm == token,
        "Preview has changed or contains errors. Review again.",
    )
    write(u, g)
    batch = Batch(cid=g.id, uid=u.id, filename=file.filename[:180], count=len(records))
    db.add(batch)
    for r in records:
        if r["reg"] not in people:
            people[r["reg"]] = Student(cid=g.id, reg=r["reg"], name=r["name"])
            db.add(people[r["reg"]])
        if r["code"] not in courses:
            courses[r["code"]] = Subject(cid=g.id, code=r["code"], subject=r["subject"])
            db.add(courses[r["code"]])
    db.flush()
    db.add_all(
        [
            Mark(
                cid=g.id,
                batch=batch.id,
                sid=people[r["reg"]].id,
                sub=courses[r["code"]].id,
                **{
                    k: r[k]
                    for k in "row exam score maximum absent date attendance extras".split()
                },
            )
            for r in records
        ]
    )
    db.flush()
    refresh(db, g, load(db, g)[2])
    audit(db, u, f"Imported {batch.id} ({len(records)} results)", g.id)
    db.commit()
    return dict(count=len(records), batch=batch.id)


class ManualMark(Payload):
    sub: int
    maximum: str = Field(max_length=16)
    score: str = Field(max_length=16)


class ManualEntry(Payload):
    exam: int = Field(ge=1, le=50)
    date: dt.date
    attendance: str = Field(default="", max_length=16)
    observation: str = Field(default="", max_length=500)
    marks: list[ManualMark] = Field(min_length=1, max_length=100)
    confirm: str = ""


@app.post("/api/{cid}/students/{sid}/manual")
def manual(sid: int, data: ManualEntry, g=GROUP, u=USER, db=DB):
    import io, csv

    student = owned(db, Student, sid, g)
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow("reg name code subject exam date maximum score attendance".split())
    for mark in data.marks:
        subject = owned(db, Subject, mark.sub, g)
        writer.writerow(
            [
                student.reg,
                student.name,
                subject.code,
                subject.subject,
                data.exam,
                data.date,
                mark.maximum,
                mark.score,
                data.attendance,
            ]
        )
    file = UploadFile(
        filename=f"Manual-entry-{sid}-{data.exam}.csv",
        file=io.BytesIO(out.getvalue().encode()),
    )
    return upload(
        file=file,
        sheet="",
        mapping="{}",
        header=1,
        confirm=data.confirm,
        student_id=sid,
        observation=data.observation,
        u=u,
        g=g,
        db=db,
    )


@app.get("/api/{cid}/workbooks/{kind}")
def workbook(
    kind: Literal[
        "blank_marks_template",
        "demo_internal_1",
        "demo_internal_2",
        "demo_academic_history",
    ],
    g=GROUP,
    u=USER,
    db=DB,
):
    from fastapi.responses import FileResponse

    check(db.info.get("demo") or kind == "blank_marks_template")
    return FileResponse(f"datasets/demo/{kind}.xlsx", filename=kind + ".xlsx")


@app.post("/api/{cid}/reverse/{id}")
def reverse(id: int, g=GROUP, u=USER, db=DB):
    write(u, g)
    b = owned(db, Batch, id, g)
    check(u.role == "Administrator" or b.uid == u.id)
    check(
        not (db.info.get("demo") and b.id == 1),
        "The original fictional history is protected",
    )
    valid(not b.reversed, "Already reversed")
    b.reversed = True
    removed = {
        (m.sid, m.sub, m.exam) for m in db.scalars(select(Mark).where(Mark.batch == id))
    }
    db.execute(delete(Mark).where(Mark.batch == id))
    for m in scoped(db, Model, g):
        m.active = False
    for plan in scoped(db, Plan, g):
        if any(
            s == plan.sid and sub == plan.sub and exam <= plan.through
            for s, sub, exam in removed
        ):
            plan.before = None
    db.flush()
    refresh(db, g, load(db, g)[2], removed, True)
    db.flush()
    for table, col in [(Student, "sid"), (Subject, "sub")]:
        db.execute(
            delete(table).where(
                table.cid == g.id,
                ~table.manual,
                *[
                    ~table.id.in_(select(getattr(t, col)))
                    for t in (Mark, Forecast, Plan)
                ],
            )
        )
    audit(db, u, f"Reversed import {id}", g.id)
    db.commit()
    return True


@app.post("/api/{cid}/train")
def training(g=GROUP, u=ADMIN, db=DB):
    write(u, g)
    incumbent = db.scalar(select(Model).where(Model.cid == g.id, Model.active))
    rows = load(db, g)[2]
    try:
        info = train(rows, incumbent.info if incumbent else None)
    except ValueError as e:
        raise HTTPException(422, str(e))
    if info["promoted"] and incumbent:
        incumbent.active = False
    db.add(Model(cid=g.id, info=info, active=info["promoted"]))
    db.flush()
    if info["promoted"]:
        refresh(db, g, rows, retrain=True)
    audit(db, u, "Evaluated model", g.id)
    db.commit()
    return info["promoted"]


class Scenario(Payload):
    sid: int
    sub: int
    score: ingest.Number
    maximum: float = Field(gt=0, le=100000)
    target: Percent
    weight: float = Field(gt=0, le=1000)


@app.post("/api/{cid}/simulate")
def scenario(data: Scenario, g=GROUP, u=USER, db=DB):
    rows = indexed(load(db, g)[2])[data.sid, data.sub]
    valid(rows and data.score <= data.maximum, "Check subject and marks")
    return simulate(rows, g.policy, data.score, data.maximum, data.target, data.weight)


def faculty(db, g):
    return {
        x.id: x.email
        for x in db.scalars(
            select(User).where(
                User.active,
                (User.role == "Administrator")
                | User.id.in_(select(Grant.uid).where(Grant.cid == g.id)),
            )
        )
    }


class Action(Payload):
    sid: int
    sub: int
    owner: int
    goal: Name
    target: Percent | None = None
    activity: str = Field(default="", max_length=100)
    due: dt.date
    note: str = Field(max_length=500)
    status: Literal["Pending", "In Progress", "Follow-up Required", "Completed"]


@app.post("/api/{cid}/plans")
def intervention(data: Action, id: int = 0, g=GROUP, u=USER, db=DB):
    rows = indexed(load(db, g)[2])[data.sid, data.sub]
    valid(rows and data.owner in faculty(db, g), "Check subject or faculty assignment")
    g.updated = time.time()
    x = (
        owned(db, Plan, id, g)
        if id
        else Plan(
            cid=g.id,
            sid=data.sid,
            sub=data.sub,
            history=[],
            before=avg(r["percent"] for r in rows),
            through=max(r["exam"] for r in rows),
        )
    )
    valid(
        (x.sid, x.sub) == (data.sid, data.sub),
        "Cannot reassign a plan to a different student or subject",
    )
    x.owner, x.due, x.goal, x.status = (
        data.owner,
        data.due.isoformat(),
        data.goal,
        data.status,
    )
    x.history = [
        *x.history,
        dict(
            time=stamp(),
            uid=u.id,
            note=data.note,
            target=data.target,
            activity=data.activity,
            status=x.status,
            due=x.due,
            owner=x.owner,
            goal=x.goal,
        ),
    ]
    db.add(x)
    audit(db, u, "Saved intervention", g.id)
    db.commit()
    return True
