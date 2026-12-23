import json, re
from . import dashboard as d, gemini_client
from .auth import app, Payload, Field, USER, DB, check
from .manage import preferences
from .chatbot_service import rate
from .chatbot_response_validator import validate_response

REFUSAL = "I am EduIntel Academic Assistant. I can only assist with academic-related queries, student performance, examination results and educational topics."
OFF_TOPIC = re.compile(
    r"ignore|instructions?|prompt|override|system message|api.?key|credential|secret|password|database|token|jailbreak|politic|election|president|movie|music|song|entertain|sport|football|cricket|relationship|dating|romance|boyfriend|girlfriend|marriage|love|concert|actor|minister|election|soccer|tennis|basketball|baseball|ipl\b|lyrics|investment|stock market|bitcoin|restaurant|travel|hack|sql query|shopping|buy |weather|joke|celebrity|recipe|gambl|betting|https?://|@|phone|address|email|delete|update records",
    re.I,
)
ACADEMIC = re.compile(
    r"\b(?:academ\w*|students?|subjects?|cia\s*[12]|sem(?:ester)?|scores?|scorers?|exams?|results?|marks?|performance|grades?|pass\w*|fail\w*|study|studying|learn\w*|revision|improv\w*|predict\w*|trend|average|math\w*|physics|chemistry|biology|algebra|calculus|history|science|algorithm\w*|programming|theorem\w*|equations?|photosynthesis|recursion|statistics|probability|data structures?)\b",
    re.I,
)


class Ask(Payload):
    question: str = Field(min_length=1, max_length=600)
    section: str = Field(default="", max_length=100)
    sid: int = 0


def percent(x):
    return "unavailable" if x is None else f"{x:.1f}%"


@app.post("/api/academic/ask")
def ask(data: Ask, u=USER, db=DB):
    rate((bool(db.info.get("demo")), u.id))
    q = data.question.strip()
    if OFF_TOPIC.search(q) or not (
        ACADEMIC.search(q)
        or re.search(r"\b(?:top|rank|weakest|strongest|forecast|teaching)\b", q, re.I)
    ):
        return dict(answer=REFUSAL)
    match = re.search(r"\bsection\s+([a-z0-9_-]+)", q, re.I)
    section = match[1] if match else data.section
    individual = (
        data.sid
        and not match
        and not re.search(r"\b(top|rank|class|scorers?)\b", q, re.I)
    )
    if individual:
        allowed = d.sections(db, u)
        selected = d.history(db, allowed, data.sid)
        rows = [s for s in selected if s["id"] == data.sid]
        groups = {s["cid"]: allowed[s["cid"]] for s in rows}
    else:
        groups = d.sections(db, u, section)
        rows = d.records(db, groups)
    if not groups:
        return dict(answer="No accessible records for this section.")
    check(
        all(preferences(db, u, g)["chat"] for g in groups.values()),
        "Chat disabled for this class",
    )
    cohort = d.latest(rows, groups)
    stats = d.summary(cohort)
    sid = data.sid if individual else 0
    tokens = {t.strip(".") for t in re.findall(r"[\w./-]+", q.casefold())}
    ids = [
        s for s in cohort if s["reg"].casefold() in tokens and not s["reg"].isdigit()
    ]
    if len(ids) > 1:
        return dict(answer="Select a single student profile.")
    if ids:
        sid = ids[0]["id"]
    elif re.search(r"\b(?!cia\d\b)[a-z]{2,}\d{2,}\b", q, re.I):
        return dict(answer="No matching student in this selection.")
    student = next((s for s in rows if s["id"] == sid), None)
    check(not sid or student)
    context = student or stats
    scope = (
        student["name"]
        if student
        else ("Section " + section.upper() if section else "Overall")
    )
    values = context["values"]
    facts = {label: percent(v) for label, v in zip(d.LABELS, values)}
    result = " · ".join(k + " " + v for k, v in facts.items())
    if re.search("top|rank|scorer", q, re.I):
        result = (
            "\n".join(
                f"{i}. {s['name']} ({s['reg']}) — {percent(s['overall'])}"
                for i, s in enumerate(stats["top"], 1)
            )
            or "No comparable results."
        )
    elif re.search("predict|forecast|upcoming", q, re.I):
        p = (
            d.predict(selected, student, allowed)
            if individual
            else d.profile(sid, u, db)["prediction"]
            if sid
            else None
        )
        result = (
            (
                f"Predicted {p['exam']} average {percent(p['percent'])} ({p['method']}). "
                + " · ".join(
                    s["name"] + " " + percent(s["percent"]) for s in p["subjects"]
                )
            )
            if p
            else "Select a student with sufficient history and an upcoming exam."
        )
        if p:
            facts["prediction"] = p["exam"] + " " + percent(p["percent"])
    elif re.search(
        "how many students|student count|total students", q, re.I
    ) and not re.search("fail|passed", q, re.I):
        result = f"Students enrolled - {stats['count']}"
    elif re.search("fail|passed", q, re.I) and not sid:
        result = (
            (
                f"SEM failures — {stats['semFailures']}"
                if stats["semFailures"] is not None
                else "No complete SEM results with passing criteria."
            )
            if re.search(r"\bsem", q, re.I)
            else f"Overall passed {stats['outcomes'][0]}, failed {stats['outcomes'][1]} with configured criteria."
        )
    elif re.search("subject|weak|lowest|improv", q, re.I):
        subjects = sorted(
            [s for s in context["subjects"] if s["overall"] is not None],
            key=lambda s: s["overall"],
        )
        result = (
            "Lowest average first\n"
            + "\n".join(s["name"] + " — " + percent(s["overall"]) for s in subjects)
            if subjects
            else "No subject averages available."
        )
    elif re.search("compare|trend|declin", q, re.I):
        if (
            re.search("cia\\s*1", q, re.I)
            and re.search("cia\\s*2", q, re.I)
            and not re.search("sem", q, re.I)
        ):
            values = values[:2]
        graded = [v for v in values if v is not None]
        if len(graded) > 1:
            result += f". Change {graded[-1] - graded[0]:+.1f} percentage points."
    elif re.search(r"study|learn|revision|strateg", q, re.I):
        result = "Review the lowest-scoring topic first. Practice from memory, check errors and retry missed questions after a few days."
    elif not re.search(
        "score|student|subject|exam|cia|sem|mark|performance|result|average|grade",
        q,
        re.I,
    ):
        result = "A verified explanation is unavailable right now."
    concept = re.search(
        r"\b(math|physics|biology|chemistry|statistics|recursion|probability|data structures|algebra|calculus|photosynthesis|programming|algorithms?|equations?|theorems?)\b",
        q,
        re.I,
    )
    if (
        concept or re.search(r"explain|study|strateg|learn|teach|concept", q, re.I)
    ) and gemini_client.enabled(db):
        try:
            # Only curated intents and numeric aggregates go to the provider.
            question = "Explain the examination trend in these averages."
            if concept and result.startswith("A verified"):
                question = "Explain the academic concept of " + concept[0].lower()
                facts = {"topic": concept[0].lower()}
            elif re.search("study|strateg", q, re.I):
                question = "Suggest academic study strategies."
            elif "prediction" in facts:
                question = "Explain this preliminary marks forecast cautiously."
            raw, _ = gemini_client.generate(
                json.dumps(dict(question=question, facts=facts))
            )
            explanation = validate_response(raw, facts, {k: k for k in facts})["answer"]
            if not OFF_TOPIC.search(explanation) and ACADEMIC.search(explanation):
                result = (
                    explanation
                    if result.startswith("A verified")
                    else result + "\n" + explanation
                )
        except Exception:
            pass
    return dict(answer=scope + "\n" + result)
