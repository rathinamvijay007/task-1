from datetime import date, timedelta
from statistics import pstdev, mean

LEVELS = ["Insufficient Data", "Low", "Moderate", "High", "Critical"]


def category(score, p):
    if score is None:
        return LEVELS[0]
    return LEVELS[1 + sum(score >= p[k] for k in ("moderate", "high", "critical"))]


def assessment(i):
    if i == 51:
        return "SEM"
    return f"Internal {i}" if i else "Foundation Assessment"


def score_subject(rows, p, predicted=None):
    records = sorted(rows, key=lambda x: x["exam"])
    graded = [r for r in records if r["percent"] is not None]
    evidence = []

    def note(why, action, points=0):
        evidence.append(dict(reason=why, action=action, points=points))

    if len(graded) < len(rows):
        note(
            "Missing or absent assessment",
            "Verify attendance and arrange a follow-up assessment",
        )
    if not graded:
        return dict(score=None, risk=LEVELS[0], reasons=evidence)
    latest = graded[-1]
    y = latest["percent"]
    x = graded[-2]["percent"] if len(graded) > 1 else None
    cut = p["passing"]
    attendance = next(
        (r["attendance"] for r in reversed(records) if r.get("attendance") is not None),
        None,
    )
    weights = p.get("factors", [35, 25, 20, 10, 10])
    present = [
        True,
        x is not None,
        x is not None,
        predicted is not None,
        attendance is not None,
    ]
    denom = sum(w for w, ok in zip(weights, present) if ok)
    factor = [w * 100 / denom for w in weights]
    label = assessment(latest["exam"])
    if y < cut:
        note(
            f"{label} at {y:.2f}% below {cut:g}%",
            (
                "Arrange targeted mathematics practice"
                if latest.get("code", "").startswith("MA")
                else "Arrange targeted revision"
            ),
            factor[0],
        )
    if x is not None:
        if max(x, y) < cut:
            note(
                f"Both latest graded results below pass ({x:g}%, {y:g}%)",
                "Schedule remedial support",
                factor[1],
            )
        if y < x:
            note(
                f"{assessment(graded[-2]['exam'])} to {label} declined {x-y:.2f} pp",
                "Review errors across both assessments",
                factor[2] * min(1, (x - y) / max(0.01, p["decline"])),
            )
        if y > x:
            note(
                f"{label} improved by {y-x:.2f} pp",
                "Maintain effective practice and review next exam",
            )
    if predicted is not None and predicted < cut:
        note(
            f"Preliminary outlook {predicted:.2f}% below pass",
            "Arrange early intervention and reassess",
            factor[3],
        )
    if attendance is not None and attendance < p["attendance"]:
        note(
            f"Attendance {attendance:g}% below {p['attendance']:g}%",
            "Review attendance with the student",
            factor[4],
        )
    if len(graded) > 2 and pstdev(r["percent"] for r in graded) >= 12:
        note(
            "Standard deviation at least 12 percentage points",
            "Add formative assessments",
        )
    if not evidence:
        note(f"{label} at {y:.2f}% meets threshold", "Continue regular practice")
    score = min(100, sum(r["points"] for r in evidence))
    return dict(score=score, risk=category(score, p), reasons=evidence)


def overall(details, p):
    scores = [d["score"] for d in details if d["score"] is not None]
    if not scores:
        return None
    weak = sum(d["latest"] is not None and d["latest"] < p["passing"] for d in details)
    return min(
        100, 0.65 * max(scores) + 0.35 * mean(scores) + min(15, max(0, weak - 1) * 5)
    )


def recommend(student, d):
    days = {"Critical": 3, "High": 7, "Moderate": 14}.get(d["risk"], 21)
    return [
        dict(
            student=student,
            subject=d["code"],
            priority=d["risk"],
            issue=r["reason"],
            action=r["action"],
            review=(date.today() + timedelta(days=days)).isoformat(),
        )
        for r in d["reasons"]
    ]
