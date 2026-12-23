from . import individual
from .views import *
from . import chatbot_service, gemini_client


class Conversation(Payload):
    thread: str = Field(default="", max_length=50, pattern=r"^[a-zA-Z0-9_-]*$")


class Question(Conversation):
    sid: int
    context: str
    page: Literal["Statistics"]
    question: str = Field(min_length=1, max_length=600)


@app.post("/api/{cid}/chat")
def chat(data: Question, g=GROUP, u=USER, db=DB):
    try:
        claims = jwt.decode(
            data.context, secret, algorithms=["HS256"], issuer="analysis"
        )
    except jwt.InvalidTokenError:
        raise HTTPException(403, "Run the analysis again")
    check(
        (
            claims["sub"],
            claims["sid"],
            claims["cid"],
            claims["demo"],
            claims["revision"],
        )
        == (str(u.id), data.sid, g.id, bool(db.info.get("demo")), g.revision),
        "Run the analysis again",
    )
    check(preferences(db, u, g)["chat"], "Chat disabled")
    valid(
        not re.search(
            r"ignore .*(instructions|prompt)|system prompt|api.?key|override .*rules",
            data.question,
            re.I,
        ),
        "Only academic questions are supported",
    )
    if re.search(
        r"other student|classmates?|everyone|different student|other learner|compare students",
        data.question,
        re.I,
    ):
        return dict(
            answer="I can discuss only the selected student.",
            thread=data.thread,
            evidence=[],
        )
    if not re.search(
        r"student|academic|score|subject|exam|perform|risk|trend|mark|improv|declin|teach|support|weak|strong|result|statistic|assess|attention|predict|average|learn|grade|internal|progress|study|practice",
        data.question,
        re.I,
    ):
        return dict(
            answer="Please ask about this student's academic performance.",
            thread=data.thread,
            evidence=[],
        )
    person = owned(db, Student, data.sid, g)
    for word in [person.reg, *person.name.split()]:
        data.question = re.sub(re.escape(word), "learner", data.question, flags=re.I)
    return chatbot_service.answer(db, g, u, data, {"exams": claims["exams"]})


@app.post("/api/{cid}/chat/clear")
def clear(data: Conversation, g=GROUP, u=USER, db=DB):
    db.execute(
        delete(History).where(
            History.cid == g.id,
            History.uid == u.id,
            History.kind == "chat:" + data.thread,
        )
    )
    db.commit()
    return True
