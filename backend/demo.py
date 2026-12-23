"""Synthetic records only. This script never seeds the faculty database."""

from .services import *
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

STUDENTS = [
    [
        "CSE001",
        "Arjun Kumar",
        19,
        96,
        [80, 85, 82, 78, 81],
        [85, 88, 86, 82, 84],
        [90, 92, 89, 86, 88],
    ],
    [
        "CSE002",
        "Priya Sharma",
        19,
        94,
        [86, 88, 84, 82, 85],
        [90, 92, 89, 85, 88],
        [88, 94, 92, 87, 91],
    ],
    [
        "CSE003",
        "Karthik Raj",
        20,
        85,
        [65, 60, 62, 55, 58],
        [68, 65, 70, 58, 62],
        [75, 70, 74, 62, 66],
    ],
    [
        "CSE004",
        "Divya Lakshmi",
        19,
        91,
        [75, 78, 72, 70, 74],
        [78, 80, 76, 72, 75],
        [80, 82, 79, 74, 78],
    ],
    [
        "CSE005",
        "Sanjay Kumar",
        20,
        68,
        [52, 48, 55, 45, 50],
        [48, 42, 50, 38, 45],
        [42, 38, 46, 32, 40],
    ],
    [
        "CSE006",
        "Meena Ravi",
        19,
        88,
        [68, 72, 70, 65, 67],
        [72, 75, 74, 68, 70],
        [76, 78, 80, 72, 75],
    ],
    [
        "CSE007",
        "Rahul Krishna",
        19,
        75,
        [70, 65, 68, 60, 62],
        [65, 60, 62, 55, 58],
        [55, 48, 52, 42, 46],
    ],
    [
        "CSE008",
        "Nisha Devi",
        20,
        97,
        [90, 92, 88, 85, 89],
        [94, 95, 92, 90, 93],
        [96, 97, 95, 93, 94],
    ],
    [
        "CSE009",
        "Vignesh S",
        20,
        62,
        [45, 42, 48, 38, 44],
        [40, 38, 42, 32, 36],
        [32, 35, 38, 28, 30],
    ],
    [
        "CSE010",
        "Ananya R",
        19,
        90,
        [62, 65, 60, 58, 64],
        [70, 72, 68, 65, 69],
        [82, 85, 80, 76, 81],
    ],
]
DATES = ["2026-07-15", "2026-09-04", "2026-11-06"]
SUBJECTS = [
    ("DS", "CS301", "Data Structures"),
    ("OOP", "CS302", "Object-Oriented Programming"),
    ("DBMS", "CS303", "Database Management Systems"),
    ("DM", "MA301", "Discrete Mathematics"),
    ("DLC", "CS304", "Digital Logic and Computer Organisation"),
]


def link_arjun(db):
    if db.scalar(select(User.id).where(User.email == ARJUN_EMAIL)):
        return
    student = db.scalar(select(Student).where(Student.reg == "CSE001", Student.name == "Arjun Kumar"))
    if student:
        account = create_user(db, ARJUN_EMAIL, "ArjunDemo@123", "Student")
        db.add(StudentLogin(uid=account.id, sid=student.id))
        db.commit()


def seed():
    if not DEMO_MODE:
        raise RuntimeError("Local demonstration is disabled")
    migrate(demo_engine)
    with DemoSession() as db:
        if db.scalar(select(User.id)):
            link_arjun(db)
            return
        teacher = create_user(db, DEMO_EMAIL, "EduIntelDemo@123", "Teacher")
        policy = Policy(
            passing=50,
            damping=0.5,
            moderate=25,
            high=50,
            critical=75,
            maxima=[100] * 50,
        ).model_dump()
        group = Group(
            year="Second Year",
            programme="B.E.",
            department="Computer Science and Engineering",
            section="A",
            semester="3",
            label="CSE",
            policy=policy,
        )
        db.add(group)
        db.flush()
        cid = group.id
        db.add(Grant(cid=cid, uid=teacher.id))
        batch = Batch(
            cid=cid, uid=teacher.id, filename="demo_academic_history.xlsx", count=150
        )
        subjects = [
            Subject(cid=cid, manual=True, code=c, subject=s) for _, c, s in SUBJECTS
        ]
        db.add_all([batch, *subjects])
        db.flush()
        for i, (reg, name, age, attendance, *exams) in enumerate(STUDENTS):
            student = Student(cid=cid, reg=reg, name=name, manual=True)
            db.add(student)
            db.flush()
            db.add(
                Biography(
                    cid=cid,
                    sid=student.id,
                    info=dict(
                        studentId="EDU-" + reg,
                        age=age,
                        birthDate=f"{2026-age}-{i+1:02d}-{10+i:02d}",
                        asOf="2026-11-06",
                        email=reg.lower() + "@college.example",
                        admissionYear=2025,
                        advisor="Dr. Kavya Rao",
                        status="Enrolled",
                        attendance=attendance,
                    ),
                )
            )
            for exam, scores in enumerate(exams):
                for j, score in enumerate(scores):
                    db.add(
                        Mark(
                            cid=cid,
                            batch=batch.id,
                            sid=student.id,
                            sub=subjects[j].id,
                            row=2 + exam * 50 + i * 5 + j,
                            exam=exam,
                            date=DATES[exam],
                            score=score,
                            maximum=100,
                            attendance=attendance,
                            absent=False,
                            extras={"synthetic": True},
                        )
                    )
        db.flush()
        refresh(db, group, load(db, group)[2])
        audit(db, teacher, "Created synthetic CSE demonstration", cid)
        db.commit()
        link_arjun(db)


def workbooks():
    dest = Path("datasets/demo")
    dest.mkdir(exist_ok=True, parents=True)
    for exam, filename in [
        (None, "demo_academic_history"),
        (1, "demo_internal_1"),
        (2, "demo_internal_2"),
        (-1, "blank_marks_template"),
    ]:
        wb = Workbook()
        ws = wb.active
        ws.title = "Marks" if exam == -1 else "Synthetic marks"
        if exam is None:
            ws.append(
                [
                    "Register_Number",
                    "Student_Name",
                    "Subject_Code",
                    "Subject_Name",
                    "Examination",
                    "Marks_Obtained",
                    "Maximum_Marks",
                    "Examination_Date",
                    "Attendance",
                ]
            )
            for e in range(3):
                for reg, name, _, attendance, *scores in STUDENTS:
                    for j, (_, code, subject) in enumerate(SUBJECTS):
                        ws.append(
                            [
                                reg,
                                name,
                                code,
                                subject,
                                "Internal " + str(e) if e else "Foundation Assessment",
                                scores[e][j],
                                100,
                                DATES[e],
                                attendance,
                            ]
                        )
        else:
            ws.append(
                [
                    "Register_Number",
                    "Student_Name",
                    "Examination",
                    *[s[0] for s in SUBJECTS],
                    "Examination_Date",
                    "Attendance",
                ]
            )
            if exam > 0:
                for reg, name, _, attendance, *scores in STUDENTS:
                    ws.append(
                        [
                            reg,
                            name,
                            "Internal " + str(exam),
                            *scores[exam],
                            DATES[exam],
                            attendance,
                        ]
                    )
        ws.freeze_panes = "C2"
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="34348D")
            ws.column_dimensions[c.column_letter].width = (
                42 if c.value == "Subject_Name" else 26
            )
        notes = wb.create_sheet("Instructions")
        notes.column_dimensions["A"].width = 105
        notes.append(
            [
                (
                    "Enter one student per row. Use Internal 3 for the next exam. AB means absent. Blank means missing."
                    if exam == -1
                    else "Synthetic teaching example. Existing examination results cannot be imported twice."
                )
            ]
        )
        for row in SUBJECTS:
            notes.append([" / ".join(row) + " / 100"])
        wb.save(dest / (filename + ".xlsx"))


if __name__ == "__main__":
    seed()
    workbooks()
