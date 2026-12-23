from .services import *


def view(db, g, filters):
    students, subjects, rows = load(db, g)
    series = indexed(rows)
    forecasts = {}
    evaluations = []
    for x in scoped(db, Forecast, g):
        if not x.valid:
            continue
        item = dict(
            **x.info,
            generated=stamp(x.created),
            sid=x.sid,
            code=subjects[x.sub].code,
            reg=students[x.sid].reg,
            actual=x.actual,
            error=x.error,
        )
        if x.actual is None:
            if max((r["exam"] for r in series[x.sid, x.sub]), default=0) == x.exam - 1:
                forecasts[x.sid, x.sub] = item
        else:
            evaluations.append(item)
    bios = {x.sid: x.info for x in scoped(db, Biography, g)}
    for (sid, sub), forecast in forecasts.items():
        if "historicalAverage" not in forecast:
            forecast["historicalAverage"] = avg(
                r["percent"] for r in series[sid, sub] if r["exam"] < forecast["exam"]
            )
    data = dashboard(
        [
            dict(**fields(x, "id reg name"), bio=bios.get(x.id, {}))
            for x in students.values()
        ],
        rows,
        g.policy,
        forecasts,
        filters,
    )
    ids = {x["id"] for x in data["students"]}

    def match(x):
        return (
            x["sid"] in ids
            and (not filters.get("code") or x["code"] == filters["code"])
            and (not filters.get("exam") or str(x.get("exam", "")) == filters["exam"])
        )

    evaluations = [x for x in evaluations if match(x)]
    plans = []
    staff = faculty(db, g)
    for x in scoped(db, Plan, g):
        if x.sid not in ids or (
            filters.get("code") and subjects[x.sub].code != filters["code"]
        ):
            continue
        after = avg(
            r["percent"]
            for r in series[x.sid, x.sub]
            if r["exam"] > x.through
            and (not r["date"] or r["date"] > stamp(x.created)[:10])
        )
        plans.append(
            dict(
                **fields(x, "id sid sub owner due goal status history before through"),
                faculty=staff.get(x.owner, "Reassign"),
                reg=students[x.sid].reg,
                code=subjects[x.sub].code,
                after=after,
                difference=(
                    after - x.before
                    if after is not None and x.before is not None
                    else None
                ),
            )
        )
    for item in plans:
        item.update(
            target=item["history"][-1].get("target"),
            activity=item["history"][-1].get("activity"),
        )
    statuses = groups(plans, "sid")
    for s in data["students"]:
        s["status"] = (
            ", ".join(sorted({x["status"] for x in statuses[s["id"]]})) or "None"
        )
    actual = [x["actual"] for x in evaluations]
    history = scoped(db, History, g)
    staffIds = {
        x.id: x.email
        for x in db.scalars(
            select(User).where(User.id.in_({b.uid for b in scoped(db, Batch, g)}))
        )
    }
    data.update(
        failedImports=[
            dict(id=x.id, time=stamp(x.created), **x.info)
            for x in history
            if x.kind == "validation" and x.uid == getattr(db, "viewer", None)
        ],
        evaluations=evaluations,
        metrics=metrics(actual, [x["percentage"] for x in evaluations]),
        baseline=metrics(actual, [x["baseline"] for x in evaluations]),
        plans=plans,
        faculty=staff,
        subjects=[fields(x, "id code subject") for x in subjects.values()],
        exams=sorted({r["exam"] for r in rows}),
        imports=[
            dict(
                **fields(x, "id filename uid count reversed"),
                time=stamp(x.created),
                teacher=staffIds.get(x.uid),
                exams=", ".join(
                    assessment(e)
                    for e in sorted({r["exam"] for r in rows if r["batch"] == x.id})
                ),
            )
            for x in reversed(scoped(db, Batch, g))
        ],
        models=[
            dict(
                id=x.id,
                active=x.active,
                time=stamp(x.created),
                **{
                    k: v
                    for k, v in x.info.items()
                    if k not in ("seen", "artifact", "trees")
                },
            )
            for x in scoped(db, Model, g)
        ],
        eligible=len(triples(rows)),
    )
    return data


def alerts(data):
    notices = {
        "validation" + str(x["id"]): "Import rejected · " + x["filename"]
        for x in data["failedImports"]
    }
    for s in data["students"]:
        for d in s["details"]:
            end = max(r["id"] for r in s["rows"] if r["sub"] == d["sub"])
            key = f"{s['id']}-{d['sub']}-{end}"
            title = s["reg"] + " · " + d["code"] + " · "
            if not d["prediction"]:
                notices["insufficient" + key] = (
                    title + "Insufficient data for prediction"
                )
            if d["risk"] != "Low":
                notices["risk" + key + d["risk"]] = (
                    title
                    + d["risk"]
                    + " — "
                    + ", ".join(r["reason"] for r in d["reasons"])
                )
    for x in data["courses"]:
        if x["support"] >= 2:
            notices["course" + x["code"] + str(x["records"])] = (
                f"{x['code']} · {x['support']} students with below-pass results"
            )
    for x in data["plans"]:
        if x["due"] <= dt.date.today().isoformat() and x["status"] != "Completed":
            notices[f"due{x['id']}-{x['due']}"] = (
                x["reg"] + " · Follow-up due " + x["due"]
            )
    for x in data["imports"]:
        if not x["reversed"]:
            notices["batch" + str(x["id"])] = (
                f"Imported {x['count']} results · {x['filename']}"
            )
    return notices


class Update(Payload):
    key: Annotated[str, Field(min_length=1, max_length=200)]
    state: Literal["Read", "New", "Acknowledged", "Resolved"]


@app.post("/api/{cid}/alerts")
def acknowledge(data: Update, g=GROUP, u=USER, db=DB):
    x = db.scalar(
        select(Notice).where(
            Notice.cid == g.id, Notice.uid == u.id, Notice.key == data.key
        )
    )
    if not x:
        x = Notice(cid=g.id, uid=u.id, key=data.key)
    x.state = data.state
    db.add(x)
    db.commit()
    return True


def filters(req):
    return {
        k: v[:100]
        for k, v in req.query_params.items()
        if k in ("q", "code", "exam", "risk", "trend") and v
    }


@app.get("/api/{cid}/analytics")
def analytics(request: Request, g=GROUP, u=USER, db=DB):
    db.viewer = u.id
    f = filters(request)
    data = view(db, g, f)
    states = {
        n.key: n.state
        for n in db.scalars(
            select(Notice).where(Notice.uid == u.id, Notice.cid == g.id)
        )
    }
    data["alerts"] = [
        dict(key=k, message=v, state=states.get(k, "New"))
        for k, v in alerts(view(db, g, {}) if f else data).items()
    ]
    return data


@app.get("/api/{cid}/students")
def listing(request: Request, page: int = 1, size: int = 25, g=GROUP, u=USER, db=DB):
    valid(1 <= size <= 100 and page > 0, "Invalid pagination")
    people = view(db, g, filters(request))["students"]
    return dict(total=len(people), items=people[(page - 1) * size : page * size])


@app.post("/api/{cid}/purge")
def purge(confirm: str, g=GROUP, u=ADMIN, db=DB):
    valid(confirm == f"DELETE-{g.id}", "Confirmation mismatch")
    g.updated = time.time()
    for t in [
        Biography,
        History,
        Notice,
        Forecast,
        Plan,
        Mark,
        Model,
        Batch,
        Subject,
        Student,
    ]:
        db.execute(delete(t).where(t.cid == g.id))
    audit(db, u, "Purged academic data", g.id)
    db.commit()
    return True
