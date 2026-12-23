from .views import *
import io, csv, textwrap
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pathlib import Path


def safe(x):
    if isinstance(x, float):
        return round(x, 4)
    if x is None:
        return ""
    if isinstance(x, str) and x.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + x
    return x


def table(kind, d):
    if kind == "Predictions":
        return [
            [
                "Register",
                "Subject",
                "Latest %",
                "Target",
                "Estimate %",
                "Method",
                "Baseline",
                "Version",
                "Generated",
            ]
        ] + [
            [
                s["reg"],
                x["code"],
                x["latest"],
                p.get("exam"),
                p.get("percentage"),
                p.get("method", "Insufficient data"),
                p.get("baseline"),
                p.get("version"),
                p.get("generated"),
            ]
            for s in d["students"]
            for x in s["details"]
            for p in [x["prediction"] or {}]
        ]
    if kind == "Subjects":
        return [
            [
                "Subject",
                "Enrolled",
                "Graded",
                "Mean %",
                "Pass %",
                "Fail %",
                "Low",
                "High",
                "Improving",
                "Declining",
            ]
        ] + [
            [
                x[k]
                for k in "code students graded average passed failed lowest highest improving declining".split()
            ]
            for x in d["courses"]
        ]
    if kind == "Interventions":
        return [
            [
                "Register",
                "Subject",
                "Goal",
                "Due",
                "Status",
                "Before",
                "After",
                "Change (pp)",
            ]
        ] + [
            [x[k] for k in "reg code goal due status before after difference".split()]
            for x in d["plans"]
        ]
    if kind == "Evaluation":
        return [
            [
                "Register",
                "Subject",
                "Exam",
                "Estimated %",
                "Actual %",
                "Error",
                "Baseline",
                "Method",
                "Version",
                "Generated",
                "Limit",
            ]
        ] + [
            [
                x[k]
                for k in "reg code exam percentage actual error baseline method version generated limit".split()
            ]
            for x in d["evaluations"]
        ]
    if kind == "Risk":
        return [
            ["Register", "Subject", "Risk", "Score", "Evidence", "Recommended action"]
        ] + [
            [s["reg"], x["code"], x["risk"], x["score"], r["reason"], r["action"]]
            for s in d["students"]
            for x in s["details"]
            for r in x["reasons"]
        ]
    if kind in ("Individual", "Records"):
        return [
            [
                "Register",
                "Name",
                "Subject",
                "Exam",
                "Score",
                "Max",
                "%",
                "Status",
                "Risk",
                "Source",
                "Date",
            ]
        ] + [
            [
                s["reg"],
                s["name"],
                r["code"],
                r["assessment"],
                r["score"],
                r["maximum"],
                r["percent"],
                (
                    "Absent"
                    if r["absent"]
                    else "Missing" if r["score"] is None else r["outcome"]
                ),
                s["risk"],
                r["batch"],
                r["date"],
            ]
            for s in d["students"]
            for r in s["rows"]
        ]
    return [
        [
            "Register",
            "Student",
            "Graded",
            "Average %",
            "I1 %",
            "I2 %",
            "Change pp",
            "Risk",
            "Estimate %",
            "Status",
        ]
    ] + [
        [
            s[k]
            for k in "reg name graded average first second change risk estimated status".split()
        ]
        for s in d["students"]
    ]


def render(fmt, meta, rows, graph):
    rows = [list(map(safe, r)) for r in rows]
    out = io.BytesIO()
    if fmt == "csv":
        buf = io.StringIO()
        csv.writer(buf).writerows([[safe(line)] for line in meta] + [[]] + rows)
        return buf.getvalue().encode("utf-8-sig")
    if fmt == "xlsx":
        wb = Workbook()
        sheet = wb.active
        sheet.title = "Report"
        for row in rows:
            sheet.append(row)
        sheet.freeze_panes = "A2"
        for cell in sheet[1]:
            sheet.column_dimensions[cell.column_letter].width = 26
        info = wb.create_sheet("Context")
        for line in meta:
            info.append([safe(line)])
        if graph:
            chart = BarChart()
            start = info.max_row + 1
            for row in graph:
                info.append(row)
            chart.add_data(
                Reference(info, min_col=2, min_row=start, max_row=info.max_row)
            )
            chart.set_categories(
                Reference(info, min_col=1, min_row=start, max_row=info.max_row)
            )
            chart.title = "Exam averages (%)"
            chart.legend = None
            info.add_chart(chart, "D" + str(start))
        wb.save(out)
    else:
        pdf = canvas.Canvas(out, pagesize=landscape(A4))
        font = "Helvetica"
        if os.getenv("REPORT_FONT"):
            pdfmetrics.registerFont(TTFont("Local", os.environ["REPORT_FONT"]))
            font = "Local"

        def page():
            pdf.setFillColorRGB(0.09, 0.15, 0.32)
            pdf.setFont(font, 17)
            pdf.drawString(30, 557, "EduIntel   /   Academic report")
            pdf.setFont(font, 9)
            return 532

        y = page()
        for line in meta:
            for part in textwrap.wrap(line, 130):
                if y < 42:
                    pdf.showPage()
                    y = page()
                pdf.drawString(30, y, part)
                y -= 13
        for exam, value in graph:
            if y < 50:
                pdf.showPage()
                y = page()
            pdf.drawString(30, y, f"Exam {exam}    {value:.2f}%")
            pdf.rect(150, y, value * 5, 5, fill=1)
            y -= 14
        width = 780 / len(rows[0])

        def draw(row, y):
            pdf.setFont(font, 8)
            cells = [textwrap.wrap(str(v), max(5, int(width / 5.6))) for v in row]
            for i, cell in enumerate(cells):
                for j, line in enumerate(cell):
                    pdf.drawString(30 + i * width, y - j * 10, line)
            y -= 10 * max(map(len, cells)) + 8
            pdf.line(30, y + 4, 810, y + 4)
            return y - 7

        y = draw(rows[0], y - 12)
        for row in rows[1:]:
            if y < 45 + 10 * max(
                len(textwrap.wrap(str(v), max(5, int(width / 5.6)))) for v in row
            ):
                pdf.showPage()
                y = draw(rows[0], page())
            y = draw(row, y)
        pdf.save()
    return out.getvalue()


@app.get("/api/{cid}/reports/{kind}/{fmt}")
def report(
    request: Request,
    kind: Literal[
        "Individual",
        "Class",
        "Subjects",
        "Risk",
        "Comparison",
        "Predictions",
        "Interventions",
        "Evaluation",
        "Records",
    ],
    fmt: Literal["csv", "xlsx", "pdf"],
    sid: int = 0,
    g=GROUP,
    u=USER,
    db=DB,
):
    f = filters(request)
    if kind == "Individual":
        from .individual import history, summarize

        student, rows = history(db, g, sid)
        d = {"students": [summarize(student, rows, g.policy)]}
    else:
        d = view(db, g, f)
    if kind == "Individual":
        d["students"] = [s for s in d["students"] if s["id"] == sid]
        valid(d["students"], "Select a student")
        d["summary"] = d["students"][0]
    a = d["summary"]
    meta = [
        f"{kind} / {stamp()} / {g.year} {g.department} {g.programme} {g.label} {g.semester} {g.section}",
        f"Filters {f} / Graded {a['graded']} of {a['records']} / Pass threshold {g.policy['passing']}%",
        "Percentages normalized per result. Changes in percentage points. Before/after differences do not establish cause.",
        "Estimates use clipped damped change or validated linear models. Two scores cannot establish accuracy. No calibrated intervals.",
    ]
    if kind == "Evaluation":
        meta.extend([str(d["metrics"]), "Last-score baseline " + str(d["baseline"])])
    meta.append(
        "Synthetic demonstration" if db.info.get("demo") else "Faculty workspace"
    )
    meta.append(
        f"Average {a['average']} | Median {a['median']} | Standard deviation {a['volatility']} | Pass % {a['passed']}"
    )
    if kind == "Individual":
        meta.append(
            f"{a['name']} / {a['reg']} / {a['total']} of {a['maximum']} points / Overall {a['overall']:.2f}%"
        )
        for item in a["details"]:
            meta.append(f"{item['code']} - {item['risk']} risk / {item['score']}")
            meta.extend(
                f"{r['issue']} - {r['action']} / review {r['review']}"
                for r in item["recommendations"]
            )
    if kind in ("Individual", "Comparison", "Class", "Predictions"):
        for s in d["students"]:
            for item in s["details"]:
                x = item["prediction"]
                if x:
                    meta.append(
                        f"{s['reg']} {item['code']} exam {x['exam']} / {x['method']} v{x['version']} / {x['formula']} = {x['percentage']:.2f}% / {x['generated']} / {x['limit']}"
                    )
    body = render(
        fmt,
        meta,
        table(kind, d),
        [(r["exam"], r["average"]) for r in a["exams"] if r["n"]],
    )
    audit(db, u, "Downloaded " + kind + " " + fmt, g.id)
    db.commit()
    return Response(
        body,
        media_type={
            "pdf": "application/pdf",
            "csv": "text/csv",
            "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        }[fmt],
        headers={
            "Content-Disposition": f'attachment; filename="EduIntel-{kind}.{fmt}"'
        },
    )
