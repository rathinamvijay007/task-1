from collections import defaultdict, Counter
from statistics import mean, median, pstdev
import numpy as np
import bisect
from .risk_engine import assessment, score_subject as risk, overall, recommend, category


def pct(score, maximum):
    return score * 100 / maximum if score is not None and maximum > 0 else None


def avg(xs):
    values = [v for v in xs if v is not None]
    return mean(values) if values else None


def groups(items, k):
    d = defaultdict(list)
    for x in items:
        d[x[k]].append(x)
    return d


def weight(p, i):
    return p["weights"][i - 1] if 0 < i <= len(p["weights"]) else 1


def weighted(rows, p):
    values = [
        (r["percent"], weight(p, r["exam"])) for r in rows if r["percent"] is not None
    ]
    return sum(x * w for x, w in values) / sum(w for _, w in values) if values else None


def trend(delta):
    return (
        "Unpaired"
        if delta is None
        else "Improving" if delta > 0 else "Declining" if delta < 0 else "Consistent"
    )


def stats(rows, p):
    x = [r["percent"] for r in rows if r["percent"] is not None]
    paired = [
        (r["attendance"], r["percent"])
        for r in rows
        if r["attendance"] is not None and r["percent"] is not None
    ]
    rate = pct(sum(y >= p["passing"] for y in x), len(x))
    exams = [
        dict(
            exam=i,
            assessment=assessment(i),
            date=next((r.get("date") for r in v if r.get("date")), None),
            total=(
                sum(r.get("score") or 0 for r in v)
                if any(r.get("score") is not None for r in v)
                else None
            ),
            maximum=sum(r.get("maximum", 0) for r in v if r["percent"] is not None),
            passed=sum(
                r["percent"] is not None and r["percent"] >= p["passing"] for r in v
            ),
            average=avg(y["percent"] for y in v),
            n=sum(y["percent"] is not None for y in v),
        )
        for i, v in sorted(groups(rows, "exam").items())
    ]
    return dict(
        variance=float(np.var(x)) if len(x) > 1 else None,
        iqr=float(np.subtract(*np.percentile(x, [75, 25]))) if len(x) > 1 else None,
        records=len(rows),
        graded=len(x),
        absent=sum(r["absent"] for r in rows),
        missing=len(rows) - len(x) - sum(r["absent"] for r in rows),
        average=avg(x),
        weighted=weighted(rows, p),
        median=median(x) if x else None,
        volatility=pstdev(x) if len(x) > 1 else None,
        highest=max(x, default=None),
        lowest=min(x, default=None),
        passed=rate,
        failed=100 - rate if x else None,
        passCount=sum(y >= p["passing"] for y in x),
        failCount=sum(y < p["passing"] for y in x),
        exams=exams,
        box=np.percentile(x, [0, 25, 50, 75, 100]).tolist() if x else [],
        attendancePairs=len(paired),
        correlation=(
            float(np.corrcoef(np.array(paired).T)[0, 1])
            if len(paired) >= 3 and all(len(set(a)) > 1 for a in zip(*paired))
            else None
        ),
        histogram=np.histogram(x, bins=10, range=(0, 100))[0].tolist(),
    )


def change(rows):
    d = {r["exam"]: r["percent"] for r in rows if r["percent"] is not None}
    last = max((r["exam"] for r in rows), default=0)
    return d[last] - d[last - 1] if last in d and last - 1 in d else None


levels = ["Insufficient Data", "Low", "Moderate", "High", "Critical"]


def simulate(rows, p, score, maximum, target, w):
    graded = [r for r in rows if r["percent"] is not None]
    total = sum(weight(p, r["exam"]) for r in graded)
    earned = sum(weight(p, r["exam"]) * r["percent"] for r in graded)

    def need(t):
        raw = max(0, (t * (total + w) - earned) / w)
        return raw * maximum / 100 if raw <= 100 else "Unreachable"

    value = pct(score, maximum)
    future = rows + [
        dict(
            exam=max((r["exam"] for r in rows), default=0) + 1,
            percent=value,
            attendance=None,
        )
    ]
    return dict(
        currentAverage=weighted(rows, p),
        hypotheticalAverage=(earned + value * w) / (total + w),
        targetMarks=need(target),
        passMarks=need(p["passing"]),
        before=risk(rows, p)["risk"],
        after=risk(future, p)["risk"],
    )


def dashboard(roster, rows, p, forecasts, filters):
    by = groups(rows, "sid")
    people = []
    for s in roster:
        subset = by[s["id"]]
        if filters.get("code") or filters.get("exam"):
            subset = [
                r
                for r in subset
                if (not filters.get("code") or r["code"] == filters["code"])
                and (not filters.get("exam") or str(r["exam"]) == filters["exam"])
            ]
            if not subset:
                continue
        if (
            filters.get("q", "").casefold()
            not in (s["reg"] + " " + s["name"]).casefold()
        ):
            continue
        details = []
        for sub, v in groups(subset, "sub").items():
            f = forecasts.get((s["id"], sub)) if not filters.get("exam") else None
            details.append(
                dict(
                    sub=sub,
                    code=v[0]["code"],
                    subject=v[0]["subject"],
                    average=avg(x["percent"] for x in v),
                    latest=max(v, key=lambda r: r["exam"])["percent"],
                    latestExam=assessment(max(r["exam"] for r in v)),
                    consistency=(
                        pstdev([r["percent"] for r in v if r["percent"] is not None])
                        if sum(r["percent"] is not None for r in v) > 1
                        else None
                    ),
                    change=change(v),
                    prediction=f,
                    **risk(v, p, f["percentage"] if f else None),
                )
            )
        score = overall(details, p)
        severity = levels.index(category(score, p))
        for detail in details:
            detail["recommendations"] = recommend(s["reg"], detail)
        timeline = []
        for i in sorted({r["exam"] for r in subset}):
            contributions = []
            for v in groups([r for r in subset if r["exam"] <= i], "sub").values():
                contributions.append(
                    dict(
                        latest=max(v, key=lambda r: r["exam"])["percent"], **risk(v, p)
                    )
                )
            timeline.append(
                dict(assessment=assessment(i), score=overall(contributions, p))
            )
        delta = avg(a["change"] for a in details)
        first, second = [
            avg(x["percent"] for x in subset if x["exam"] == i) for i in (1, 2)
        ]
        person = dict(
            **s,
            latestMean=avg(d["latest"] for d in details),
            rows=subset,
            score=score,
            timeline=timeline,
            attendance=next(
                (
                    r["attendance"]
                    for r in sorted(subset, key=lambda r: -r["exam"])
                    if r["attendance"] is not None
                ),
                None,
            ),
            nextExam=max((r["exam"] for r in subset), default=0) + 1,
            details=details,
            first=first,
            second=second,
            change=delta,
            trend=trend(delta),
            risk=levels[severity],
            severity=severity,
            estimated=avg(
                a["prediction"]["percentage"] for a in details if a["prediction"]
            ),
            total=(
                sum(x["score"] for x in subset if x["score"] is not None)
                if any(x["score"] is not None for x in subset)
                else None
            ),
            **stats(subset, p),
        )
        if all(
            not filters.get(k) or person[k] == filters[k] for k in ("risk", "trend")
        ):
            people.append(person)
    selected = [r for s in people for r in s["rows"]]
    summary = stats(selected, p)
    ranked = sorted(s["average"] for s in people if s["average"] is not None)
    courses = []
    for code, v in groups(selected, "code").items():
        counts = Counter(trend(change(x)) for x in groups(v, "sid").values())
        course = stats(v, p)
        courses.append(
            dict(
                code=code,
                subject=v[0]["subject"],
                students=len(groups(v, "sid")),
                riskCounts=Counter(
                    item["risk"]
                    for person in people
                    for item in person["details"]
                    if item["code"] == code
                ),
                improving=counts["Improving"],
                declining=counts["Declining"],
                support=len(
                    {
                        r["sid"]
                        for r in v
                        if r["percent"] is not None and r["percent"] < p["passing"]
                    }
                ),
                **course,
            )
        )
    means = {x["code"]: x["average"] for x in courses}
    for s in people:
        s["percentile"] = (
            pct(bisect.bisect_right(ranked, s["average"]), len(ranked))
            if s["average"] is not None
            else None
        )
        for d in s["details"]:
            d["gap"] = (
                d["average"] - means[d["code"]] if d["average"] is not None else None
            )
            d["standing"] = (
                "Unassessed"
                if d["average"] is None
                else (
                    "Meets threshold"
                    if d["average"] >= p["passing"]
                    else "Needs practice"
                )
            )
    possible = sum(len(s["details"]) for s in people)
    generated = sum(bool(d["prediction"]) for s in people for d in s["details"])
    summary.update(
        students=len(people),
        latest=assessment(max(r["exam"] for r in selected)) if selected else None,
        atRisk=sum(s["severity"] >= 2 for s in people),
        estimated=avg(s["estimated"] for s in people),
        belowForecast=sum(
            s["estimated"] is not None and s["estimated"] < p["passing"] for s in people
        ),
        internal1=avg(s["first"] for s in people),
        internal2=avg(s["second"] for s in people),
        subjects=len(courses),
        immediate=sum(s["severity"] >= 3 for s in people),
        covered=generated,
        possible=possible,
        coverage=pct(generated, possible),
        insufficient=sum(s["estimated"] is None for s in people),
    )
    return dict(
        summary=summary,
        students=people,
        courses=courses,
        riskTimeline=[
            dict(
                assessment=e["assessment"],
                score=avg(
                    x["score"]
                    for s in people
                    for x in s["timeline"]
                    if x["assessment"] == e["assessment"]
                ),
            )
            for e in summary["exams"]
        ],
        risks=Counter(s["risk"] for s in people),
        trends=Counter(s["trend"] for s in people),
    )
