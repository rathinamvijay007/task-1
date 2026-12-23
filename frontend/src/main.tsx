import SpecularButton from "./SpecularButton";
import React, { useState as state, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  GraduationCap,
  Mail,
  LockKeyhole,
  Eye,
  EyeOff,
  ShieldCheck,
  ArrowRight,
  Sparkles,
} from "lucide-react";
import "../style.css";
import { Workspace, StudentPortal } from "./Workspace";
import "./specular.css";
type Session = { demo: boolean; email: string; role: string; classes: any[] };
const pretty = (k) =>
  k.replace(/([A-Z])/g, " $1").replace(/^./, (x) => x.toUpperCase());
async function api(url: string, body?: any) {
  const form = body instanceof FormData;
  const r = await fetch("/api/" + url, {
    method: body ? "POST" : "GET",
    headers: {
      "X-EduIntel": "1",
      ...(body && !form ? { "Content-Type": "application/json" } : {}),
    },
    body: form ? body : JSON.stringify(body),
  });
  if (!r.ok) {
    if (r.status === 401) window.dispatchEvent(new Event("signedout"));
    throw Error((await r.json().catch(() => ({}))).detail || "Request failed");
  }
  return r.json();
}
function Field({
  k,
  title = pretty(k),
  type = "text",
  value = "",
  optional = false,
  ...rest
}: any) {
  return (
    <label>
      {title}
      <input
        name={k}
        type={type}
        required={!optional}
        defaultValue={value}
        step={type === "number" ? "any" : undefined}
        {...rest}
      />
    </label>
  );
}
function Form({ children, onSave, text = "Save", css = "form" }: any) {
  const [busy, set] = state(false),
    [error, err] = state("");
  return (
    <form
      className={css}
      onSubmit={async (e) => {
        e.preventDefault();
        if (busy) return;
        set(true);
        err("");
        try {
          await onSave(
            Object.fromEntries(new FormData(e.currentTarget)),
            e.currentTarget,
          );
        } catch (ex: any) {
          err(ex.message);
        } finally {
          set(false);
        }
      }}
    >
      {children}
      <SpecularButton type="submit" className="primary" disabled={busy}>
        {busy ? "Working…" : text}
        <ArrowRight />
      </SpecularButton>
      {error && (
        <div className="error" role="alert">
          {error}
        </div>
      )}
    </form>
  );
}
const brand = (
  <div className="brand">
    <GraduationCap />
    EduIntel
  </div>
);
function Login({ reload }) {
  const [reset, set] = state(false),
    [show, toggle] = state(false);
  return (
    <main className="login" style={{ margin: 0 }}>
      <section className="hero">
        {brand}
        <div className="intro">
          <h1>
            See the progress
            <br />
            behind <span>every mark.</span>
          </h1>
          <p>
            Track performance, spot students who need support and plan your next
            steps in one place.
          </p>
        </div>
        <img src="/campus.svg" alt="" />
      </section>
      <section className="signin">
        <div>
          <div className="eyebrow">Teacher & student portal</div>
          <h1>{reset ? "Reset password" : "Welcome back"}</h1>
          <p className="muted">
            {reset
              ? "After verifying your identity, your administrator can issue a one-time code valid for 15 minutes."
              : "Sign in to your EduIntel workspace."}
          </p>
          <Form
            key={String(reset)}
            css=""
            text={reset ? "Reset password" : "Sign in"}
            onSave={async (v) => {
              await api(reset ? "reset" : "login", v);
              if (reset) set(false);
              else await reload();
            }}
          >
            {reset ? (
              <Field k="token" title="Recovery code" />
            ) : (
              <label>
                Teacher or student email
                <span className="field">
                  <Mail />
                  <input
                    name="email"
                    required
                    type="email"
                    placeholder="Enter your email"
                    autoComplete="username"
                  />
                </span>
              </label>
            )}
            <div>
              <div className="bar">
                <label htmlFor="pwd">
                  {reset ? "New password" : "Password"}
                </label>
                <SpecularButton
                  type="button"
                  className="link"
                  onClick={() => set(!reset)}
                >
                  {reset ? "Back to login" : "Forgot password?"}
                </SpecularButton>
              </div>
              <div className="field">
                <LockKeyhole />
                <input
                  id="pwd"
                  name="password"
                  type={show ? "text" : "password"}
                  required
                  autoComplete={reset ? "new-password" : "current-password"}
                  placeholder={
                    reset ? "At least 12 characters" : "Enter your password"
                  }
                />
                <SpecularButton
                  type="button"
                  aria-label={show ? "Hide password" : "Show password"}
                  onClick={() => toggle(!show)}
                >
                  {show ? <EyeOff /> : <Eye />}
                </SpecularButton>
              </div>
            </div>
            {!reset && (
              <label>
                <input type="checkbox" name="remember" value="true" />
                Remember me
              </label>
            )}
          </Form>
          {!reset && <DemoLogin reload={reload} />}
          <div className="note">
            <ShieldCheck />
            Access is restricted to authorised teachers and students.
          </div>
        </div>
      </section>
    </main>
  );
}
function App() {
  const [me, setMe] = state<Session | null>(),
    [error, err] = state("");
  const reload = () => api("me").then(setMe);
  useEffect(() => {
    const off = () => setMe(null);
    window.addEventListener("signedout", off);
    api("capabilities")
      .then((c) => (c.session ? reload() : setMe(null)))
      .catch((e) => {
        if (e.message !== "Sign in again") err(e.message);
      });
    return () => window.removeEventListener("signedout", off);
  }, []);
  if (me === undefined) return <p>{error || "Opening EduIntel…"}</p>;
  return me?.role === "Student" ? (
    <StudentPortal me={me} api={api} />
  ) : me ? (
    <Workspace me={me} api={api} />
  ) : (
    <Login reload={reload} />
  );
}
export function DemoLogin({ reload }) {
  const [enabled, set] = state(false),
    [busy, wait] = state(false),
    [error, err] = state("");
  useEffect(() => {
    api("capabilities")
      .then((x) => set(x.demo))
      .catch(() => set(false));
  }, []);
  return enabled ? (
    <>
      <div className="demoChoices">
        {["Demo Login", "Arjun Kumar"].map((label, i) => (
          <SpecularButton
            key={label}
            className="secondary demoLogin"
            disabled={busy}
            onClick={async () => {
              wait(true);
              try {
                await api(
                  "login",
                  i
                    ? {
                        email: "arjun@eduintel.demo",
                        password: "ArjunDemo@123",
                      }
                    : {
                        email: "teacher@eduintel.demo",
                        password: "EduIntelDemo@123",
                      },
                );
                await reload();
              } catch (e: any) {
                err(e.message);
              } finally {
                wait(false);
              }
            }}
          >
            <Sparkles />
            <span>
              <small aria-hidden="true">
                {i ? "Student demo" : "Teacher demo"}
              </small>
              {label}
            </span>
          </SpecularButton>
        ))}
      </div>
      {error && <p className="error">{error}</p>}
    </>
  ) : null;
}
createRoot(document.getElementById("root")!).render(<App />);
