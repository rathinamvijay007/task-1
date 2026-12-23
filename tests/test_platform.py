import os, tempfile, io

tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + tmp.name + "/test.db"
os.environ["SECURE_COOKIE"] = "0"
os.environ["DEMO_MODE"] = "true"
os.environ["APP_ENV"] = "test"
os.environ["GEMINI_ENABLED"] = "false"
from backend.main import app
from backend.reports import *
from fastapi.testclient import TestClient
from openpyxl import load_workbook
import pytest

policy = Policy().model_dump()


def test_numbers():
    assert pct(20, 40) == 50 and pct(None, 50) is None and pct(2, 0) is None
    rows = [
        dict(percent=x, exam=i + 1, attendance=None, absent=False)
        for i, x in enumerate([50, 20])
    ]
    a = stats(rows, policy)
    assert a["passed"] == 50 and a["average"] == 35 and change(rows) == -30
    assert risk(rows, policy)["risk"] == "Critical"
    assert risk(rows, policy)["reasons"][0]["action"]
    assert simulate(rows, policy, 50, 100, 40, 1)["targetMarks"] == pytest.approx(50)
    assert estimate(rows, policy)["percentage"] == 5.0
    assert estimate(rows[:1], policy) is None
    rows[1]["percent"] = 100
    assert estimate(rows, policy)["percentage"] == 100
    assert safe(" =A1").startswith("'")


def test_learning():
    rows = [
        dict(
            reg=str(i), sub=1, exam=j + 1, date=f"202{int(i>=60)}-0{j+1}-01", percent=x
        )
        for i in range(80)
        for j, x in enumerate([i, 100 - i, i])
    ]
    with pytest.raises(ValueError):
        train(rows[:6])
    m = train(rows)
    assert m["training"] == 60 and m["promoted"] and m == train(rows)
    assert m["scores"][m["name"]]["mae"] < m["scores"]["last"]["mae"]
    with pytest.raises(ValueError):
        train(rows, m)
    for r in rows[180:]:
        r["reg"] = str(int(r["reg"]) - 60)
    with pytest.raises(ValueError):
        train(rows)


def seed():
    migrate()
    with Session() as db:
        create_user(db, "admin@example.test", "temporary-test-pass", "Administrator")
        db.commit()


def test_workflow():
    seed()
    with TestClient(app, headers={"x-eduintel": "1"}) as c:

        def post(path, **data):
            r = c.post("/api/" + path, json=data)
            assert r.status_code == 200, r.text
            return r.json()

        assert c.get("/api/me").status_code == 401
        post("login", email="admin@example.test", password="temporary-test-pass")
        for label in ("A", "B"):
            post(
                "classes",
                year="2024",
                department="D",
                programme="P",
                semester="1",
                section="A",
                label=label,
            )
        post(
            "accounts",
            email="teacher@example.test",
            role="Teacher",
            active=True,
            classes=[1],
            password="temporary-test-pass",
        )
        post("logout")
        post("login", email="teacher@example.test", password="temporary-test-pass")
        assert c.get("/api/2/analytics").status_code == 403
        assert c.get("/api/admin").status_code == 403

        def send(content, confirm="", name="data.csv"):
            r = c.post(
                "/api/1/imports",
                files={"file": (name, content)},
                data={"confirm": confirm},
            )
            assert r.status_code == 200, r.text
            return r.json()

        def get():
            return c.get("/api/1/analytics").json()

        assert get()["students"] == []
        csv = b"Reg,Name,Code,Subject,Internal 1,Max Internal 1,Internal 2,Max Internal 2\n01,Alpha,M,Math,25,50,10,100\n02,Beta,M,Math,AB,50,0,100\n03,Gamma,M,Math,,50,90,100"
        assert send(csv.replace(b"25,50", b"55,50"))["errors"]
        a = send(csv)
        assert len(a["warnings"]) == 2 and not a["errors"]
        assert not get()["students"]
        send(csv, a["token"])
        assert send(csv)["errors"]
        d = get()
        assert d["summary"]["graded"] == 4 and d["students"][0]["risk"] == "Critical"
        assert d["students"][0]["estimated"] == 0
        post(
            "1/plans",
            sid=1,
            sub=1,
            goal="Practice",
            note="",
            owner=2,
            due="2024-01-01",
            status="Pending",
        )
        assert get()["plans"][0]["before"] == 30
        post("1/alerts", key=d["alerts"][0]["key"], state="Acknowledged")
        post("1/simulate", sid=1, sub=1, score=20, maximum=30, target=50, weight=1)
        wb = load_workbook(io.BytesIO(c.get("/api/template/long").content))
        wb.active.append(["01", "Alpha", "M", "Math", 3, 25, 50])
        buf = io.BytesIO()
        wb.save(buf)
        x = buf.getvalue()
        preview = send(x, name="marks.xlsx")
        assert not preview["errors"], preview
        send(x, preview["token"], "marks.xlsx")
        assert get()["metrics"]["mae"] == 50 and get()["plans"][0]["after"] == 50
        for fmt, magic in [("pdf", b"%PDF"), ("xlsx", b"PK"), ("csv", b"\xef\xbb")]:
            r = c.get("/api/1/reports/Class/" + fmt)
            assert r.content.startswith(magic)
        post("1/reverse/2")
        assert get()["metrics"]["n"] == 0 and get()["summary"]["graded"] == 4
        post("logout")
        assert c.get("/api/1/analytics").status_code == 401


def teardown_module():
    engine.dispose()
    demo_engine.dispose()
    tmp.cleanup()


@pytest.mark.parametrize(
    "value,maximum,attendance",
    [
        ("-1", "50", "75"),
        ("60", "50", "75"),
        ("0", "0", "75"),
        ("NaN", "50", "75"),
        ("10", "50", "101"),
        ("=10+5", "50", "75"),
    ],
)
def test_bad_cells(value, maximum, attendance):
    headers = "reg name code subject exam score maximum attendance".split()
    records, errors, _ = ingest.validate(
        headers,
        [["01", "Person", "X", "Course", "1", value, maximum, attendance]],
        {},
        {},
        {},
        set(),
        {},
    )
    assert errors and not records


def test_policy_and_archives():
    with pytest.raises(ValueError):
        Policy(moderate=50, high=30)
    with pytest.raises(ValueError):
        ingest.read(b"not an archive", "invalid.xlsx")
    with pytest.raises(ValueError):
        ingest.read(b"x" * 5000001, "invalid.csv")
    for wide in (True, False):
        names, headers, rows = ingest.read(ingest.template(wide), "template.xlsx")
        assert (
            names == ["Marks", "Instructions"]
            and not rows
            and all(map(ingest.suggest, headers))
        )


def test_recovery_and_advisor():
    migrate()
    with Session() as db:
        x = create_user(db, "advisor@example.test", "temporary-test-pass", "Advisor")
        g = Group(
            year="Y",
            department="D",
            programme="P",
            semester="2",
            section="A",
            label="Z",
            policy=policy,
        )
        db.add(g)
        db.flush()
        db.add(Grant(uid=x.id, cid=g.id))
        raw = issue(db, x, "recovery", 900)
        db.commit()
    with TestClient(app) as c:
        payload = dict(email=x.email, password="temporary-test-pass")
        assert c.post("/api/login", json=payload).status_code == 403
        c.headers.update({"x-eduintel": "1"})
        assert c.post("/api/login", json=payload).status_code == 200
        assert c.get(f"/api/{g.id}/analytics").status_code == 200
        assert (
            c.post(
                f"/api/{g.id}/students", json={"reg": "x", "name": "Student"}
            ).status_code
            == 403
        )
        assert (
            c.post(
                f"/api/{g.id}/imports", files={"file": ("data.csv", b"x")}
            ).status_code
            == 403
        )
        body = dict(token=raw, password="changed-test-pass")
        assert c.post("/api/reset", json=body).status_code == 200
        assert c.get("/api/me").status_code == 401
        assert c.post("/api/reset", json=body).status_code == 422
        assert c.post("/api/login", json=payload).status_code == 401
        payload["password"] = body["password"]
        assert c.post("/api/login", json=payload).status_code == 200
        with Session() as db:
            db.get(User, x.id).active = False
            db.commit()
        assert c.get("/api/me").status_code == 401


def test_versioned_training_and_forecast():
    migrate()
    with Session() as db:
        g = Group(
            year="Y",
            department="D",
            programme="P",
            semester="3",
            section="A",
            label="Z",
            policy=policy,
        )
        db.add(g)
        db.flush()
        op = create_user(
            db, "model@example.test", "temporary-test-pass", "Administrator"
        )
        b = Batch(cid=g.id, uid=op.id, filename="training.csv", count=240)
        subject = Subject(cid=g.id, code="X", subject="Course")
        db.add_all([b, subject])
        db.flush()
        for i in range(80):
            s = Student(cid=g.id, reg=str(i), name="Test " + str(i))
            db.add(s)
            db.flush()
            for j, x in enumerate([i, 100 - i, i]):
                db.add(
                    Mark(
                        cid=g.id,
                        batch=b.id,
                        sid=s.id,
                        sub=subject.id,
                        exam=j + 1,
                        score=x,
                        maximum=100,
                        absent=False,
                        date=f"202{int(i>=60)}-0{j+1}-01",
                    )
                )
        db.commit()
        assert training(g, op, db)
        model = db.scalar(select(Model).where(Model.cid == g.id))
        assert model.active and model.info["training"] == 60
        latest = db.scalar(select(Forecast).where(Forecast.sid == s.id))
        assert latest.info["version"] == model.id and latest.exam == 4
        with pytest.raises(HTTPException):
            training(g, op, db)


from tests.demo_checks import test_demo_isolation, test_chat
from tests.academic_checks import test_dashboard, test_demo_backtest
