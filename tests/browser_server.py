import os, tempfile
import uvicorn

with tempfile.TemporaryDirectory() as folder:
    os.environ["DATABASE_URL"] = "sqlite:///" + folder + "/browser.db"
    os.environ["SECURE_COOKIE"] = "0"
    os.environ["DEMO_MODE"] = "true"
    os.environ["GEMINI_ENABLED"] = "false"
    os.environ["APP_ENV"] = "test"
    from backend.main import app
    from backend.auth import migrate, Session, engine, create_user
    from backend.db import Group, Grant
    from backend.manage import Policy

    migrate()
    with Session() as db:
        g = Group(
            label="A",
            department="Dept",
            year="2025",
            programme="Course",
            semester="1",
            section="B",
            policy=Policy().model_dump(),
        )
        db.add(g)
        create_user(db, "operator@example.test", "operator-test-only", "Administrator")
        u = create_user(db, "faculty@example.test", "test-faculty-only", "Teacher")
        db.add(Grant(cid=g.id, uid=u.id))
        db.commit()
    uvicorn.run(app, host="127.0.0.1", port=18127, access_log=False)
    engine.dispose()
