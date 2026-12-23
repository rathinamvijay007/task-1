from .views import *


@app.get("/api/institution")
def institution(u=ADMIN, db=DB):
    results = []
    for g in db.scalars(select(Group).order_by(Group.id)):
        students, subjects, rows = load(db, g)
        results.append(
            dict(
                **fields(g, "year department programme semester label section"),
                students=len(students),
                subjects=len(subjects),
                passing=g.policy["passing"],
                **stats(rows, g.policy)
            )
        )
    return results
