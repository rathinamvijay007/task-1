from .individual import *


def build(db, g, sid, f, page):
    student, rows = selected(db, g, sid, f["exams"])
    s = summarize(student, rows, g.policy)
    facts = {
        "overall": f"Selected results {s['overall']:.2f}%, mean {s['average']:.2f}%, risk {s['risk']}. "
        + ", ".join(
            f"{x['assessment']} {x['average']:.2f}%" for x in s["exams"] if x["n"]
        ),
        "strength": f"Highest mean subject {s['best']}. Lowest mean subject {s['weakest']}.",
    }
    for i, d in enumerate(s["details"]):
        name = d["subject"]
        facts[f"subject{i}"] = (
            name
            + " · "
            + ", ".join(
                f"{assessment(k)} {v:.2f}%"
                for k, v in d["marks"].items()
                if v is not None
            )
        )
        facts[f"risk{i}"] = (
            name
            + " · "
            + d["risk"]
            + " · "
            + " ".join(x["reason"] + ". " + x["action"] for x in d["reasons"])
        )
        if d["prediction"]:
            facts[f"estimate{i}"] = (
                name
                + f" preliminary estimate {d['prediction']['percentage']:.2f}%. "
                + d["prediction"]["limit"]
            )
    return facts, {k: k for k in facts}


def redact(text, db, g):
    return re.sub(r"\S+@\S+|\d{6,}", "[removed]", text)
