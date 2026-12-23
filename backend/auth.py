from .db import *
from fastapi import FastAPI, Depends, Request, Response, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.orm.exc import StaleDataError
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pydantic import BaseModel, Field, ConfigDict
from hashlib import sha256
import jwt
import secrets, getpass, sys, re, threading


@asynccontextmanager
async def lifespan(app):
    migrate()
    if DEMO_MODE:
        from .demo import seed

        seed()
    yield


app = FastAPI(title="EduIntel", lifespan=lifespan)
hasher = PasswordHasher()
dummy = hasher.hash(secrets.token_hex(32))
secure = os.getenv("SECURE_COOKIE", "0") == "1"
ttl = int(os.getenv("SESSION_SECONDS", "28800"))


def stamp(t=None):
    return datetime.fromtimestamp(t or time.time(), timezone.utc).isoformat(
        timespec="seconds"
    )


def check(ok, msg="Access denied", status=403):
    if not ok:
        raise HTTPException(status, msg)


def valid(ok, msg):
    check(ok, msg, 422)


def audit(db, u, action, cid=None):
    db.add(Audit(uid=u.id, action=action, cid=cid))


secret = os.getenv("JWT_SECRET") or secrets.token_urlsafe(48)
if len(secret) < 32:
    raise RuntimeError("JWT_SECRET requires at least 32 characters")


def session(request: Request):
    demo = False
    raw = request.cookies.get("edu")
    path = request.url.path.replace("/api/v1/", "/api/", 1)
    if raw and path not in ("/api/login", "/api/logout", "/api/reset"):
        try:
            claims = jwt.decode(
                raw,
                secret,
                algorithms=["HS256"],
                issuer="eduintel",
                options={"require": ["exp", "sub", "jti", "demo"]},
            )
            demo = claims["demo"]
            check(not demo or DEMO_MODE, "Sign in again", 401)
        except jwt.InvalidTokenError:
            raise HTTPException(401, "Sign in again")
    elif raw and path == "/api/logout":
        try:
            demo = (
                DEMO_MODE
                and jwt.decode(raw, secret, algorithms=["HS256"], issuer="eduintel")[
                    "demo"
                ]
            )
        except jwt.InvalidTokenError:
            pass
    with (DemoSession if demo else Session)() as db:
        yield db


DB = Depends(session)


@app.exception_handler(RequestValidationError)
async def invalid(req, e):
    return JSONResponse(
        {
            "detail": "Check "
            + ", ".join(str(x["loc"][-1]) for x in e.errors() if x["loc"])
        },
        422,
    )


@app.exception_handler(IntegrityError)
@app.exception_handler(StaleDataError)
async def conflict(req, e):
    return JSONResponse(
        {"detail": "Duplicate or concurrent change. Refresh and check the records."},
        409,
    )


@app.middleware("http")
async def guard(req: Request, next):
    if req.method not in ("GET", "HEAD"):
        if req.headers.get("x-eduintel") != "1":
            return JSONResponse({"detail": "Missing request header"}, 403)
        if (
            not req.headers.get("content-length", "").isdigit()
            or int(req.headers["content-length"]) > 6000000
        ):
            return JSONResponse(
                {"detail": "Request exceeds limit or length missing"}, 413
            )
    r = await next(req)
    r.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; object-src 'none'",
            "Referrer-Policy": "no-referrer",
        }
    )
    return r


def digest(raw):
    return sha256(raw.encode()).hexdigest()


def issue(db, u, kind, life):
    raw = secrets.token_urlsafe(32)
    if kind == "session":
        raw = jwt.encode(
            dict(
                iss="eduintel",
                sub=str(u.id),
                demo=bool(db.info.get("demo")),
                jti=raw,
                exp=int(time.time() + life),
            ),
            secret,
            algorithm="HS256",
        )
    db.add(Token(uid=u.id, digest=digest(raw), expires=time.time() + life, kind=kind))
    return raw


def lookup(db, raw, kind):
    return db.scalar(
        select(User)
        .join(Token)
        .where(
            Token.digest == digest(raw),
            Token.kind == kind,
            Token.expires > time.time(),
            User.active,
        )
    )


def current(request: Request, db=DB):
    u = lookup(db, request.cookies.get("edu", ""), "session")
    check(u, "Sign in again", 401)
    return u


SIGNED_IN = Depends(current)


def faculty_only(u=SIGNED_IN):
    check(u.role in ("Teacher", "Advisor", "Administrator"))
    return u


USER = Depends(faculty_only)


def admin(u=USER):
    check(u.role == "Administrator")
    return u


ADMIN = Depends(admin)


def group(cid: int, u=USER, db=DB):
    g = db.get(Group, cid)
    check(
        g
        and (
            u.role == "Administrator"
            or db.scalar(select(Grant.id).where(Grant.uid == u.id, Grant.cid == cid))
        )
    )
    return g


GROUP = Depends(group)


def write(u, g):
    check(u.role != "Advisor")
    g.updated = time.time()


def scoped(db, table, g):
    return db.scalars(select(table).where(table.cid == g.id).order_by(table.id)).all()


def owned(db, t, i, g):
    x = db.get(t, i)
    check(x and x.cid == g.id)
    return x


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Login(Payload):
    remember: bool = False
    email: str = Field(max_length=254)
    password: str = Field(max_length=256)


class Reset(Payload):
    token: str
    password: str = Field(min_length=12, max_length=256)


attempts = {}
lock = threading.Lock()


@app.get("/api/capabilities")
def capabilities(request: Request):
    return {"demo": DEMO_MODE, "session": bool(request.cookies.get("edu"))}


@app.post("/api/login")
def login(data: Login, request: Request, response: Response):
    demo = data.email.strip().lower() in (DEMO_EMAIL, ARJUN_EMAIL)
    check(not demo or DEMO_MODE, "Invalid credentials", 401)
    with (DemoSession if demo else Session)() as db:
        return authenticate(data, request, response, db)


def authenticate(data, request, response, db):
    email = data.email.strip().lower()
    ip = request.client.host
    with lock:
        now = time.time()
        for key in list(attempts):
            if attempts[key][0] < now:
                del attempts[key]
        for key, limit in [("ip" + ip, 40), ("user" + email, 7)]:
            counter = attempts.setdefault(key, [now + 300, 0])
            check(counter[1] < limit, "Too many attempts. Wait five minutes.", 429)
            counter[1] += 1
    u = db.scalar(select(User).where(User.email == email))
    try:
        hasher.verify(u.password if u else dummy, data.password)
    except VerificationError:
        raise HTTPException(401, "Invalid credentials")
    check(u and u.active, "Invalid credentials", 401)
    db.execute(delete(Token).where(Token.expires < time.time()))
    response.set_cookie(
        "edu",
        issue(db, u, "session", ttl),
        httponly=True,
        secure=secure,
        samesite="strict",
        max_age=ttl if data.remember else None,
    )
    audit(db, u, "Login")
    db.commit()
    with lock:
        attempts.pop("user" + email, None)
        if "ip" + ip in attempts:
            attempts["ip" + ip][1] -= 1
    return True


@app.post("/api/logout")
def logout(request: Request, response: Response, db=DB):
    db.execute(
        delete(Token).where(Token.digest == digest(request.cookies.get("edu", "")))
    )
    db.commit()
    response.delete_cookie("edu")
    return True


@app.post("/api/reset")
def reset(data: Reset, db=DB):
    u = lookup(db, data.token, "recovery")
    valid(u, "Invalid or expired code")
    valid(
        db.execute(delete(Token).where(Token.digest == digest(data.token))).rowcount
        == 1,
        "Code already used",
    )
    db.execute(delete(Token).where(Token.uid == u.id))
    u.password = hasher.hash(data.password)
    audit(db, u, "Password reset")
    db.commit()
    return True


def create_user(db, email, password, role):
    email = email.lower().strip()
    valid(
        re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) and 12 <= len(password) <= 256,
        "Enter a valid email and a password of 12–256 characters",
    )
    u = User(email=email, password=hasher.hash(password), role=role)
    db.add(u)
    db.flush()
    return u


if __name__ == "__main__":
    migrate()
    with Session() as db:
        command, email = sys.argv[1:3]
        if command == "student":
            sid = int(sys.argv[3])
            if not db.get(Student, sid) or email.lower() in (DEMO_EMAIL, ARJUN_EMAIL):
                sys.exit("Invalid student ID or reserved email")
            password = getpass.getpass("New student password: ")
            if password != getpass.getpass("Repeat: "):
                sys.exit("Passwords differ")
            account = create_user(db, email, password, "Student")
            db.add(StudentLogin(uid=account.id, sid=sid))
            audit(db, account, "Student account provisioned")
            db.commit()
            sys.exit(0)
        if command == "admin":
            password = getpass.getpass("New administrator password: ")
            if password != getpass.getpass("Repeat: "):
                sys.exit("Passwords differ")
            u = create_user(db, email, password, "Administrator")
            audit(db, u, "Administrator provisioned")
        elif command == "recover":
            u = db.scalar(select(User).where(User.email == email.lower(), User.active))
            if not u:
                sys.exit("No active account")
            db.execute(delete(Token).where(Token.uid == u.id, Token.kind == "recovery"))
            raw = issue(db, u, "recovery", 900)
            audit(db, u, "Recovery issued by operator")
        else:
            sys.exit("Use admin or recover followed by email")
        db.commit()
        if command == "recover":
            print(raw)
