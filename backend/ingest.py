import csv, io, re, math, zipfile, datetime as dt
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from pydantic import BaseModel, Field
from typing import Annotated

aliases = dict(
    reg="register number|register no|reg no|roll no|student id|registration number|roll number|reg number",
    name="student name|full name",
    code="subject code|course code",
    subject="subject name|course name",
    exam="examination|exam id|examination identifier|internal",
    score="marks obtained|marks|obtained",
    maximum="max marks|maximum marks|max|out of",
    attendance="attendance percentage|attendance percent",
    date="exam date|examination date",
    assignment="assignment marks",
    practical="practical marks",
    gpa="previous semester gpa",
    department="dept",
    semester="sem",
    section="",
    year="academic year",
    absent="absence",
)


def norm(s):
    return re.sub("[^a-z0-9]", "", s.lower())


def suggest(h):
    n = norm(h)
    if n in ("ds", "oop", "dbms", "dm", "dlc"):
        return n.upper()
    for k, a in aliases.items():
        if n and n in [k, *map(norm, a.split("|"))]:
            return k
    m = re.fullmatch(
        r"(max(?:imum)?(?:marks)?)?(?:internal|ia|exam|test|i)([1-9]\d?|ii|i)(max(?:imum)?(?:marks)?|marks|date|score)?",
        n,
    )
    if m:
        a, b, c = m.groups()
        return (
            "maximum"
            if a or (c or "").startswith("max")
            else "date" if c == "date" else "score"
        ) + {"i": "1", "ii": "2"}.get(b, b)
    return ""


def template(wide=False):
    wb = Workbook()
    sheet = wb.active
    sheet.title = "Marks"
    headers = (
        ["Register number", "Student name", "Subject code", "Subject name"]
        + (
            [
                "Internal 1",
                "Max Internal 1",
                "Internal 1 date",
                "Internal 2",
                "Max Internal 2",
                "Internal 2 date",
            ]
            if wide
            else ["Examination", "Marks obtained", "Maximum marks", "Exam date"]
        )
        + [
            "Attendance",
            "Assignment",
            "Practical",
            "GPA",
            "Department",
            "Semester",
            "Section",
            "Academic year",
        ]
    )
    sheet.append(headers)
    sheet.freeze_panes = "E2"
    for c in sheet[1]:
        sheet.column_dimensions[c.column_letter].width = 24
        c.font = Font(color="FFFFFF", bold=True)
        c.fill = PatternFill("solid", fgColor="293687")
    for col in ["A", "C"]:
        sheet.column_dimensions[col].number_format = "@"
    info = wb.create_sheet("Instructions")
    info.column_dimensions["A"].width = 115
    for s in [
        "Enter one student and subject per row. Keep identifiers as text.",
        "Use positive exam numbers in chronological order. Include a maximum for each score.",
        "Use AB for absent. Blank scores remain missing. Use ISO dates YYYY-MM-DD.",
        "Dates and fields from Attendance onward are optional. Attendance uses 0 to 100.",
        "Wide sheets can add Internal 3, Max Internal 3 and further numbered exams through 50.",
    ]:
        info.append([s])
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def read(raw, filename, sheet="", header=1):
    if len(raw) > 5000000:
        raise ValueError("Maximum file size is 5 MB")

    def clean(v):
        if isinstance(v, dt.datetime):
            v = v.date()
        return "" if v is None else str(v).strip()

    try:
        if filename.lower().endswith(".csv"):
            names = ["CSV"]
            rows = csv.reader(io.StringIO(raw.decode("utf-8-sig")), strict=True)
        elif filename.lower().endswith(".xlsx"):
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                if (
                    len(z.infolist()) > 400
                    or sum(x.file_size for x in z.infolist()) > 25000000
                ):
                    raise ValueError()
            book = load_workbook(io.BytesIO(raw), read_only=True, keep_links=False)
            names = book.sheetnames
            ws = book[sheet or names[0]]
            ws.reset_dimensions()
            rows = ws.iter_rows(values_only=True)
        else:
            raise TypeError()
        data = []
        for i, row in enumerate(rows, 1):
            if i > 5001 or len(row) > 100:
                raise OverflowError()
            if i >= header:
                data.append(list(map(clean, row)))
    except OverflowError:
        raise ValueError("Limit 5,001 rows and 100 columns")
    except Exception:
        raise ValueError(
            "Cannot read sheet. Supply a valid UTF-8 CSV or unencrypted XLSX within archive limits."
        )
    if not data:
        raise ValueError("No header row found")
    headers = data.pop(0)
    while headers and not headers[-1]:
        headers.pop()
    if not headers or "" in headers or len(set(headers)) != len(headers):
        raise ValueError("Use unique nonempty column headers")
    return names, headers, data


Number = Annotated[float, Field(ge=0, le=100000, allow_inf_nan=False)]


class Entry(BaseModel):
    score: Number | None
    maximum: Annotated[Number, Field(gt=0)]
    attendance: Annotated[Number, Field(le=100)] | None
    assignment: Number | None
    practical: Number | None
    gpa: Number | None


def validate(headers, data, mapping, students, subjects, existing, context, header=1):
    keys = [mapping.get(h, suggest(h)) for h in headers]
    errors, warnings, records = [], [], []
    mapped = [k for k in keys if k]
    if any(k in ("DS", "OOP", "DBMS", "DM", "DLC") for k in keys):
        from .demo import SUBJECTS
        import pandas as pd

        columns = {k: (code, subject) for k, code, subject in SUBJECTS}
        if (
            len(set(mapped)) != len(mapped)
            or not {"reg", "name", "exam", *columns} <= set(mapped)
            or any(k in mapped for k in ("score", "code", "subject"))
        ):
            return (
                [],
                [
                    "Map register, name, examination, DS, OOP, DBMS, DM and DLC exactly once"
                ],
                [],
            )
        if len(data) > 2000:
            return [], ["Limit 2,000 five-subject rows"], []
        if any(any(row[len(keys) :]) for row in data):
            return [], ["Unexpected data beyond last column"], []
        frame = (
            pd.DataFrame([dict(zip(keys, r)) for r in data])
            .reindex(columns=mapped)
            .fillna("")
        )
        for i, values in enumerate(frame.to_dict("records"), header + 1):
            if not any(values.values()):
                warnings.append(f"Row {i} is empty")
                continue
            for k, (code, subject) in columns.items():
                record = {key: v for key, v in values.items() if key not in columns}
                record.update(
                    code=code,
                    subject=subject,
                    score=values[k],
                    maximum=values.get("maximum", "100"),
                )
                part, errs, warns = validate(
                    list(record),
                    [list(record.values())],
                    {},
                    students,
                    subjects,
                    existing,
                    context,
                    i - 1,
                )
                records.extend(part)
                errors.extend(f"{k} · {e}" for e in errs)
                warnings.extend(f"{k} · {w}" for w in warns)
        if not records:
            errors.append("No valid rows")
        return records, errors, warnings
    if len(set(mapped)) != len(mapped):
        errors.append("Map each field once")
    for k in ("reg", "name", "code", "subject"):
        if k not in keys:
            errors.append("Missing mapping for " + k)
    wide = [k[5:] for k in keys if re.fullmatch(r"score[1-9]\d?", k)]
    if not wide and not {"exam", "score"} <= set(keys):
        errors.append("Map exam and score or numbered score columns")
    if wide and ("score" in keys or "exam" in keys):
        errors.append("Choose either long or wide format")
    if errors:
        return records, errors, warnings
    for row, values in enumerate(data, header + 1):
        if not any(values):
            warnings.append(f"Row {row} is empty")
            continue
        try:
            if any(values[len(keys) :]):
                raise ValueError("Values beyond last header")
            d = dict(zip(keys, values))
            reg, name, code, subject = [
                d.get(k, "") for k in ("reg", "name", "code", "subject")
            ]
            reg, code = reg.upper(), code.upper()
            if any(
                not v or len(v) > 100 or v.startswith("=") or "\x00" in v
                for v in [reg, name, code, subject]
            ):
                raise ValueError(
                    "Check register number, name, subject code and subject name"
                )
            for k, v in context.items():
                if d.get(k) and d[k].casefold() != v.casefold():
                    raise ValueError(k + " conflicts with selected class")
            if students.setdefault(reg, name) != name:
                raise ValueError("Inconsistent student name")
            if subjects.setdefault(code, subject) != subject:
                raise ValueError("Inconsistent subject name")
            for suffix in wide or [""]:
                label = suffix or d.get("exam", "")
                n = re.sub(
                    r"^(internal|exam|ia|test)\s*",
                    "",
                    label.lower().replace("internal examination", "internal"),
                )
                n = {"i": "1", "ii": "2", "iii": "3"}.get(n, n)
                if n in ("foundation assessment", "foundation"):
                    n = "0"
                if (
                    not n.isascii()
                    or not n.isdigit()
                    or len(n) > 2
                    or not 0 <= int(n) <= 50
                ):
                    raise ValueError("Exam number must be 1–50")
                exam = int(n)
                key = (reg, code, exam)
                if key in existing:
                    raise ValueError(
                        f"Duplicate or existing exam {exam} for {reg} / {code}"
                    )
                existing.add(key)
                score = d.get("score" + suffix, "")
                flag = d.get("absent", "").lower()
                if flag not in ("", "yes", "1", "true", "absent", "no", "0", "false"):
                    raise ValueError("Invalid absence flag")
                absent = score.lower() in ("ab", "absent") or flag in (
                    "yes",
                    "1",
                    "true",
                    "absent",
                )
                if absent and score.lower() not in ("", "ab", "absent"):
                    raise ValueError("Absent with numeric marks")
                try:
                    entry = Entry(
                        score=None if absent else score or None,
                        maximum=d.get("maximum" + suffix) or d.get("maximum", ""),
                        **{
                            k: d.get(k) or None
                            for k in ("attendance", "assignment", "practical", "gpa")
                        },
                    )
                except ValueError as e:
                    raise ValueError(
                        "Invalid numeric value or range for "
                        + str(e.errors()[0]["loc"][0])
                    )
                if entry.score is not None and entry.score > entry.maximum:
                    raise ValueError("Marks exceed maximum")
                if entry.score is None:
                    warnings.append(
                        f"Row {row}, exam {exam} — "
                        + ("absent" if absent else "missing marks")
                    )
                date = d.get("date" + suffix) or d.get("date") or None
                if date:
                    date = dt.date.fromisoformat(date).isoformat()
                records.append(
                    dict(
                        row=row,
                        reg=reg,
                        name=name,
                        code=code,
                        subject=subject,
                        exam=exam,
                        score=entry.score,
                        maximum=entry.maximum,
                        absent=absent,
                        date=date,
                        attendance=entry.attendance,
                        extras=entry.model_dump(
                            include={"assignment", "practical", "gpa"}
                        ),
                    )
                )
                if len(records) > 10000:
                    return [], ["Limit 10,000 results per import"], warnings
        except ValueError as e:
            errors.append(f"Row {row} — {str(e)[:180]}")
    if not records:
        errors.append("No valid rows")
    return records, errors, warnings


def sheet_names(raw):
    if len(raw) > 5000000:
        return []
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if (
                len(z.infolist()) > 400
                or sum(x.file_size for x in z.infolist()) > 25000000
            ):
                return []
        book = load_workbook(io.BytesIO(raw), read_only=True, keep_links=False)
        names = book.sheetnames
        book.close()
        return names
    except Exception:
        return []
