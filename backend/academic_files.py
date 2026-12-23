import csv, io, json, re
from typing import Literal
from fastapi import Form, UploadFile, Response, HTTPException
from openpyxl import Workbook
from . import ingest
from .auth import app, USER, DB, GROUP, write, audit, digest, check, valid
from .db import Batch, Student, Subject, Biography, Mark, select
from .reports import safe
from .dashboard import sections, records, EXAMS, LABELS, section_key, term

BIO = {
    "Birth date": "birthDate",
    "Gender": "gender",
    "Email": "email",
    "Phone": "phone",
    "Address": "address",
    "Guardian": "guardian",
    "Guardian phone": "guardianPhone",
}
BASE = ["Register number", "Student name", "Section", "Subject code", "Subject"]
HEAD = (
    BASE
    + [x for label in LABELS for x in (label, label + " max")]
    + list(BIO)
    + ["Department", "Programme", "Year", "Semester"]
)
ALIASES = dict(zip(("reg", "name", "section", "code", "subject"), BASE))
ALIASES.update(
    {"dateofbirth": "Birth date", "dob": "Birth date", "phonenumber": "Phone"}
)
for i, label in enumerate(LABELS, 1):
    ALIASES["score" + str(i)] = label
    ALIASES["maximum" + str(i)] = label + " max"
    ALIASES[ingest.norm(label + " maximum")] = label + " max"


@app.get("/api/academic/file/{fmt}")
def download(
    fmt: Literal["csv", "xlsx"],
    section: str = "",
    sid: int = 0,
    template: bool = False,
    u=USER,
    db=DB,
):
    groups = sections(db, u, section)
    rows = [HEAD]
    title = "template"
    if not template:
        students = records(db, groups, [sid] if sid else None)
        check(not sid or students)
        bios = {
            b.sid: b.info
            for b in db.scalars(
                select(Biography).where(
                    Biography.cid.in_(groups),
                    Biography.sid.in_([s["id"] for s in students]),
                )
            )
        }
        title = (
            students[0]["reg"]
            if sid
            else ("section-" + section if section else "overall")
        )
        for s in students:
            g = groups[s["cid"]]
            for sub in s["subjects"] or [dict(code="", name="", marks=[None] * 3)]:
                row = [s["reg"], s["name"], g.section, sub["code"], sub["name"]]
                for m in sub["marks"]:
                    row.extend(
                        ["AB" if m["absent"] else m["score"], m["maximum"]]
                        if m
                        else ["", ""]
                    )
                row.extend(bios.get(s["id"], {}).get(k, "") for k in BIO.values())
                row.extend([g.department, g.programme, g.year, g.semester])
                rows.append([safe(x) if isinstance(x, str) else x for x in row])
    if fmt == "csv":
        out = io.StringIO()
        csv.writer(out).writerows(rows)
        data, mime = out.getvalue().encode("utf-8-sig"), "text/csv"
    else:
        book = Workbook()
        ws = book.active
        ws.title = "Academic records"
        for row in rows:
            ws.append(row)
        ws.freeze_panes = "C2"
        for cell in ws[1]:
            ws.column_dimensions[cell.column_letter].width = 22
        stream = io.BytesIO()
        book.save(stream)
        data, mime = (
            stream.getvalue(),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    title = re.sub("[^a-zA-Z0-9_-]", "_", title)[:80]
    return Response(
        data,
        media_type=mime,
        headers={
            "Content-Disposition": f'attachment; filename="EduIntel-{title}.{fmt}"'
        },
    )


def guess(h):
    n = ingest.norm(h)
    return next(
        (x for x in HEAD if ingest.norm(x) == n),
        ALIASES.get(n, ALIASES.get(ingest.suggest(h), "")),
    )


@app.post("/api/{cid}/academic-import")
def upload(
    file: UploadFile,
    mapping: str = Form("{}"),
    confirm: str = Form(""),
    g=GROUP,
    u=USER,
    db=DB,
):
    check(u.role != "Advisor")
    raw = file.file.read(5000001)
    try:
        _, headers, data = ingest.read(raw, file.filename or "")
        supplied = json.loads(mapping)
        valid(
            isinstance(supplied, dict)
            and all(isinstance(v, str) for v in supplied.values()),
            "Invalid mapping",
        )
    except ValueError as e:
        raise HTTPException(422, str(e))
    mapping = {h: supplied.get(h, guess(h)) for h in headers}
    cols = [k for k in mapping.values() if k]
    valid(all(isinstance(x, str) and x in HEAD for x in cols), "Invalid column")
    errors = []
    warnings = []
    if len(cols) != len(set(cols)):
        errors.append("Map each field only once.")
    for k in BASE[:3]:
        if k not in cols:
            errors.append("Map " + k)
    peers = [
        x.id
        for x in sections(db, u).values()
        if x.id != g.id
        and (x.department, x.programme, term(x)) == (g.department, g.programme, term(g))
    ]
    registered = set(db.scalars(select(Student.reg).where(Student.cid.in_(peers))))
    people = {s.reg: s for s in db.scalars(select(Student).where(Student.cid == g.id))}
    courses = {
        s.code: s for s in db.scalars(select(Subject).where(Subject.cid == g.id))
    }
    names = {k: s.name for k, s in people.items()}
    titles = {k: s.subject for k, s in courses.items()}
    bios = {
        b.sid: b for b in db.scalars(select(Biography).where(Biography.cid == g.id))
    }
    existing = set(
        map(
            tuple,
            db.execute(select(Mark.sid, Mark.sub, Mark.exam).where(Mark.cid == g.id)),
        )
    )
    pending = {}
    seen = set()
    marks = []
    if not errors:
        for i, row in enumerate(data, 2):
            if not any(row):
                continue

            def error(msg):
                errors.append(f"Row {i} — {msg}")

            r = dict(zip(mapping.values(), row + [""] * len(headers)))
            reg = r["Register number"].upper()
            name = r["Student name"]
            code = r.get("Subject code", "").upper()
            title = r.get("Subject", "")
            if any(
                len(x) > 200 or re.search(r"[\x00-\x08\x0b-\x1f]", x) for x in row
            ) or len(row) > len(headers):
                error("Invalid or oversized cell")
                continue
            if not re.fullmatch(r"[A-Z0-9][A-Z0-9/_.-]{0,99}", reg) or not name:
                error("Invalid register number or missing name")
                continue
            if section_key(r["Section"]) != section_key(g.section):
                error("Section must match " + g.section)
            for k in ("Department", "Year", "Programme", "Semester"):
                if r.get(k) and r[k] != getattr(g, k.lower()):
                    error(k + " does not match this class")
            if reg in registered:
                error("Register number already enrolled in another class this semester")
            if (reg, code) in seen or names.setdefault(reg, name) != name:
                error("Duplicate student/subject or inconsistent name")
            seen.add((reg, code))
            if db.info.get("demo") and (reg not in people or code not in courses):
                error("Demo accepts existing fictional students and subjects only")
            old = bios.get(people[reg].id) if reg in people else None
            info = pending.setdefault(reg, dict(old.info) if old else {})
            before = dict(info)
            for col, key in BIO.items():
                if r.get(col) and str(info.setdefault(key, r[col])) != r[col]:
                    error("Conflicting " + col)
            if before != info and db.info.get("demo"):
                error("Demo biodata is fixed")
            if (
                not code
                and not title
                and not any(r.get(x) or r.get(x + " max") for x in LABELS)
            ):
                if reg in people and info == before:
                    error("Student already exists")
                warnings.append(f"Row {i} — biodata only")
                continue
            if not code or not title or titles.setdefault(code, title) != title:
                error("Missing or conflicting subject code/name")
                continue
            start = len(marks)
            for label, exam in zip(LABELS, EXAMS):
                score, maximum = r.get(label, ""), r.get(label + " max", "")
                if not score:
                    warnings.append(f"Row {i} — {label} missing, skipped")
                    continue
                if (
                    reg in people
                    and code in courses
                    and (people[reg].id, courses[code].id, exam) in existing
                ):
                    error("Duplicate " + label + " result")
                absent = score.upper() in ("AB", "ABSENT")
                try:
                    value = ingest.Entry(
                        score=None if absent else score,
                        maximum=maximum,
                        attendance=None,
                        assignment=None,
                        practical=None,
                        gpa=None,
                    )
                    if not absent and value.score > value.maximum:
                        raise ValueError()
                except ValueError:
                    error("Invalid " + label + " score or maximum")
                    continue
                marks.append(
                    (
                        reg,
                        code,
                        dict(
                            row=i,
                            exam=exam,
                            score=value.score,
                            maximum=value.maximum,
                            absent=absent,
                        ),
                    )
                )
            if start == len(marks):
                error("No valid results")
    if not seen and not errors:
        errors.append("No data rows")
    token = digest(
        json.dumps([digest(raw.hex()), mapping, g.id, g.revision, u.id], sort_keys=True)
    )
    if not confirm:
        return dict(
            mapping=mapping,
            fields=HEAD,
            headers=headers,
            sample=data[:8],
            errors=errors[:100],
            warnings=warnings[:50],
            count=len(marks),
            students=len(pending),
            token=token,
        )
    valid(
        not errors and token == confirm, "Preview changed or invalid. Validate again."
    )
    write(u, g)
    batch = Batch(cid=g.id, uid=u.id, filename=file.filename[:180], count=len(marks))
    db.add(batch)
    for reg in pending:
        if reg not in people:
            people[reg] = Student(cid=g.id, reg=reg, name=names[reg], manual=True)
            db.add(people[reg])
    for code, title in titles.items():
        if code not in courses:
            courses[code] = Subject(cid=g.id, code=code, subject=title)
            db.add(courses[code])
    db.flush()
    for reg, info in pending.items():
        sid = people[reg].id
        if sid in bios:
            bios[sid].info = info
        elif info:
            db.add(Biography(cid=g.id, sid=sid, info=info))
    for reg, code, m in marks:
        db.add(
            Mark(
                cid=g.id, sid=people[reg].id, sub=courses[code].id, batch=batch.id, **m
            )
        )
    audit(db, u, f"Imported {len(marks)} academic results", g.id)
    db.commit()
    return {"saved": len(marks)}
