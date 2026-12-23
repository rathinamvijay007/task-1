from . import context_builder, gemini_client
from .chatbot_response_validator import validate_response
from .views import *
from collections import deque
import threading, re

limits = defaultdict(deque)
mutex = threading.Lock()


def rate(key):
    with mutex:
        q = limits[key]
        while q and q[0] < time.monotonic() - 60:
            q.popleft()
        check(len(q) < 10, "Chat limit reached. Wait a minute.", 429)
        q.append(time.monotonic())


def answer(db, g, u, data, f):
    rate((bool(db.info.get("demo")), u.id))
    valid(
        not re.search(
            r"ignore .*(instructions|prompt)|system prompt|api.?key|override .*rules",
            data.question,
            re.I,
        ),
        "Please ask about the current academic view.",
    )
    facts, labels = context_builder.build(db, g, data.sid, f, data.page)
    scope = digest(
        json.dumps([g.id, g.revision, data.sid, f, data.page], sort_keys=True)
    )
    thread = data.thread or secrets.token_urlsafe(18)
    previous = list(
        db.scalars(
            select(History)
            .where(
                History.cid == g.id,
                History.uid == u.id,
                History.kind == "chat:" + thread,
            )
            .order_by(History.id.desc())
            .limit(3)
        )
    )
    check(
        (not data.thread or previous)
        and all(x.info["scope"] == scope for x in previous),
        "Context changed. Start a new conversation.",
        409,
    )
    if not facts:
        return dict(
            answer="There are no graded results in this view.",
            evidence=[],
            thread=thread,
        )
    check(gemini_client.enabled(db), "Gemini is unavailable for this workspace.", 503)
    question = context_builder.redact(data.question, db, g)
    payload = json.dumps(
        dict(
            page=data.page,
            question=question,
            previous=[x.info["question"] for x in reversed(previous)],
            facts=facts,
        ),
        ensure_ascii=False,
    )
    check(len(payload) <= 16000, "Narrow the current view before asking.", 413)
    try:
        raw, usage = gemini_client.generate(payload)
        result = validate_response(raw, facts, labels)
    except ValueError:
        raise HTTPException(
            502, "The assistant returned unsupported claims. Rephrase your question."
        )
    except Exception as e:
        if str(getattr(e, "code", "")) == "429":
            raise HTTPException(429, "Gemini quota reached. Try again later.")
        raise HTTPException(
            503, "Gemini is unavailable. Check the server key, model and connection."
        )
    db.add(
        History(
            cid=g.id,
            uid=u.id,
            kind="chat:" + thread,
            info=dict(scope=scope, question=question, tokens=usage),
        )
    )
    db.commit()
    return dict(**result, thread=thread)
