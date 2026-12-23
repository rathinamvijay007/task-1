from .views import *


@app.get("/api/{cid}/roster")
def roster(g=GROUP, db=DB):
    bios = {x.sid: x.info for x in scoped(db, Biography, g)}
    return [
        dict(**fields(s, "id name reg cid"), bio=bios.get(s.id, {}))
        for s in scoped(db, Student, g)
    ]


def history(db, g, sid):
    student = owned(db, Student, sid, g)
    rows = []
    for x, y in db.execute(
        select(Mark, Subject)
        .join(Subject, Mark.sub == Subject.id)
        .where(Mark.cid == g.id, Mark.sid == sid, Subject.cid == g.id)
        .order_by(Mark.exam, Mark.sub)
    ):
        value = pct(x.score, x.maximum)
        rows.append(
            dict(
                **fields(
                    x, "id sid sub batch row exam score maximum date attendance absent"
                ),
                code=y.code,
                subject=y.subject,
                assessment=assessment(x.exam),
                percent=value,
                outcome=(
                    "Absent"
                    if x.absent
                    else (
                        "Missing"
                        if value is None
                        else "Pass" if value >= g.policy["passing"] else "Fail"
                    )
                ),
            )
        )
    return student, rows


@app.get("/api/{cid}/students/{sid}/history")
def choices(sid: int, g=GROUP, db=DB):
    _, rows = history(db, g, sid)
    return dict(
        exams=stats(rows, g.policy)["exams"],
        subjects=[fields(s, "id code subject") for s in scoped(db, Subject, g)],
    )


class Selection(Payload):
    exams: list[int] = Field(min_length=1, max_length=51)


def summarize(student, rows, p):
    valid(
        any(r["percent"] is not None for r in rows),
        "No graded marks in the selected exams.",
    )
    forecasts = {}
    for sub, items in groups(rows, "sub").items():
        fx = estimate(items, p)
        if fx:
            forecasts[student.id, sub] = dict(**fx, generated=stamp())
    s = dashboard([fields(student, "id reg name")], rows, p, forecasts, {})["students"][
        0
    ]
    graded = [r for r in rows if r["percent"] is not None]
    maximum = sum(r["maximum"] for r in graded)

    def band(x):
        return "High" if x == "Critical" else x

    for d in s["details"]:
        d["risk"] = band(d["risk"])
        d["marks"] = {r["exam"]: r["percent"] for r in rows if r["sub"] == d["sub"]}
        d.pop("gap", None)
        for r in d["recommendations"]:
            r["priority"] = d["risk"]
    ranked = sorted(
        [d for d in s["details"] if d["average"] is not None],
        key=lambda d: d["average"],
    )
    passed = sum(d["average"] >= p["passing"] for d in ranked)
    s.update(
        maximum=maximum,
        overall=pct(s["total"], maximum),
        meanMarks=avg(x["score"] for x in graded),
        highestMarks=max(x["score"] for x in graded),
        lowestMarks=min(x["score"] for x in graded),
        best=ranked[-1]["subject"],
        weakest=ranked[0]["subject"],
        passSubjects=passed,
        failSubjects=len(ranked) - passed,
        risk=band(s["risk"]),
        threshold=p["passing"],
        priority=[
            d["subject"]
            for d in ranked
            if d["average"] < p["passing"] or d["risk"] in ("Moderate", "High")
        ],
    )
    s.pop("percentile", None)
    s.pop("timeline", None)
    return s


def selected(db, g, sid, exams):
    student, rows = history(db, g, sid)
    valid(
        set(exams) <= {r["exam"] for r in rows}, "Choose stored exams for this student"
    )
    return student, [r for r in rows if r["exam"] in exams]


@app.post("/api/{cid}/students/{sid}/analysis")
def analyze(sid: int, data: Selection, g=GROUP, u=USER, db=DB):
    student, rows = selected(db, g, sid, data.exams)
    result = summarize(student, rows, g.policy)
    result["context"] = jwt.encode(
        dict(
            sub=str(u.id),
            sid=sid,
            cid=g.id,
            revision=g.revision,
            demo=bool(db.info.get("demo")),
            exams=data.exams,
            exp=int(time.time() + ttl),
            iss="analysis",
        ),
        secret,
        algorithm="HS256",
    )
    return result


class ScenarioInput(Selection):
    sub: int
    maximum: float = Field(gt=0, le=100000)
    score: ingest.Number
    target: Percent
    replace: int | None = None


@app.post("/api/{cid}/students/{sid}/what-if")
def whatif(sid: int, data: ScenarioInput, g=GROUP, db=DB):
    student, rows = selected(db, g, sid, data.exams)
    before = summarize(student, rows, g.policy)
    items = [x for x in rows if x["sub"] == data.sub]
    valid(items and data.score <= data.maximum, "Select a subject and valid marks")
    exam = max(x["exam"] for x in items) + 1
    base = list(rows)
    source = items[-1]
    if data.replace is not None:
        source = next((x for x in items if x["id"] == data.replace), None)
        valid(source, "Choose a result for this subject")
        base.remove(source)
        exam = source["exam"]
    hypothetical = dict(
        source,
        exam=exam,
        score=data.score,
        maximum=data.maximum,
        percent=pct(data.score, data.maximum),
        absent=False,
    )
    after = summarize(student, base + [hypothetical], g.policy)
    needed = max(
        0,
        (sum(x["maximum"] for x in base if x["score"] is not None) + data.maximum)
        * data.target
        / 100
        - sum(x["score"] for x in base if x["score"] is not None),
    )

    def values(s):
        return dict(
            overall=s["overall"],
            subject=next(d["average"] for d in s["details"] if d["sub"] == data.sub),
            risk=s["risk"],
        )

    return dict(
        original=values(before),
        simulated=values(after),
        change=after["overall"] - before["overall"],
        required=needed,
        achievable=needed <= data.maximum,
    )


@app.get("/api/{cid}/students/{sid}/sample/{fmt}")
def sample(sid: int, fmt: Literal["csv", "xlsx"], g=GROUP, db=DB):
    import csv, io
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    check(db.info.get("demo"))
    student, rows = history(db, g, sid)
    exam = max((r["exam"] for r in rows), default=0) + 1
    valid(exam <= 50, "No further internal exams supported")
    # Illustrative inputs only. No marks are written by downloading a sample.
    values = [
        [
            "Register_Number",
            "Student_Name",
            "Examination",
            "DS",
            "OOP",
            "DBMS",
            "DM",
            "DLC",
        ],
        [student.reg, student.name, f"Internal {exam}", 88, 91, 86, 84, 90],
    ]
    filename = f"{student.reg}-demo-internal-{exam}.{fmt}"
    if fmt == "csv":
        buf = io.StringIO()
        csv.writer(buf).writerows(values)
        body = buf.getvalue().encode("utf-8-sig")
        mime = "text/csv"
    else:
        book = Workbook()
        sheet = book.active
        sheet.title = "Demo marks"
        for row in values:
            sheet.append(row)
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="3730A3")
            sheet.column_dimensions[cell.column_letter].width = max(
                12, len(cell.value) + 6
            )
        out = io.BytesIO()
        book.save(out)
        body = out.getvalue()
        mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return Response(
        body,
        media_type=mime,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
