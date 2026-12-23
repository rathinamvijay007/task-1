import React, {
  useState as state,
  useEffect,
  useRef,
  useContext,
  createContext,
} from "react";
import { createRoot } from "react-dom/client";
import {
  GraduationCap,
  Mail,
  LockKeyhole,
  Eye,
  EyeOff,
  ShieldCheck,
  ArrowRight,
  LayoutDashboard,
  Users,
  Upload,
  ChartColumn,
  BookOpen,
  Sparkles,
  ShieldAlert,
  SlidersHorizontal,
  ClipboardList,
  Files,
  Bell,
  History,
  Settings,
  Moon,
  LogOut,
  Menu,
  Download,
  FolderOpen,
} from "lucide-react";
import "../style.css";
import "./faculty.css";
type Row = Record<string, any>;
type Student = Row & {
  id: number;
  reg: string;
  name: string;
  rows: Row[];
  details: Row[];
};
type Session = { demo: boolean; email: string; role: string; classes: Row[] };
const C = createContext<any>(null),
  useApp = () => useContext(C);
const pretty = (k) =>
  k.replace(/([A-Z])/g, " $1").replace(/^./, (x) => x.toUpperCase());
const fmt = (v) =>
  v == null ? "—" : typeof v === "number" ? Number(v.toFixed(2)) : String(v);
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
function Options({ items }) {
  return items.map((x) => {
    const [k, v] = Array.isArray(x) ? x : [x, x];
    return (
      <option key={k} value={k}>
        {v}
      </option>
    );
  });
}
function Pick({ k, title = pretty(k), items, value, ...rest }: any) {
  return (
    <label>
      {title}
      <select name={k} defaultValue={value} {...rest}>
        <Options items={items} />
      </select>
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
      <button className="primary" disabled={busy}>
        {busy ? "Working…" : text}
        <ArrowRight />
      </button>
      {error && (
        <div className="error" role="alert">
          {error}
        </div>
      )}
    </form>
  );
}
function Card({ title, children }: any) {
  return (
    <section className="card">
      {title && <h2>{title}</h2>}
      {children}
    </section>
  );
}
function Table({ heads, rows }) {
  return !rows.length ? (
    <p className="muted">No matching records.</p>
  ) : (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {heads.map((x, i) => (
              <th key={i}>{x}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {r.map((x, j) => (
                <td key={j}>{x}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
function Grid({ rows, cols }) {
  const a = cols.split(" ");
  return (
    <Table
      heads={a.map(pretty)}
      rows={rows.map((r) => a.map((k) => fmt(r[k])))}
    />
  );
}
function Stats({ data }) {
  return (
    <div className="metrics">
      {Object.entries(data)
        .filter(([k, v]) => v === null || typeof v !== "object")
        .map(([k, v]) => (
          <div className="stat" key={k}>
            <small>{pretty(k)}</small>
            <strong>{fmt(v)}</strong>
          </div>
        ))}
    </div>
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
          <div className="eyebrow">Faculty portal</div>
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
                Teacher username (email)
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
                <button
                  type="button"
                  className="link"
                  onClick={() => set(!reset)}
                >
                  {reset ? "Back to login" : "Forgot password?"}
                </button>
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
                <button
                  type="button"
                  aria-label={show ? "Hide password" : "Show password"}
                  onClick={() => toggle(!show)}
                >
                  {show ? <EyeOff /> : <Eye />}
                </button>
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
            Access is restricted to authorised faculty.
          </div>
        </div>
      </section>
    </main>
  );
}
function App() {
  const [me, setMe] = state<Session | null>(),
    [error, err] = state(""),
    [dark, theme] = state(localStorage.theme === "dark");
  const reload = () => api("me").then(setMe);
  useEffect(() => {
    const off = () => setMe(null);
    window.addEventListener("signedout", off);
    reload().catch((e) => {
      if (e.message !== "Sign in again") err(e.message);
    });
    return () => window.removeEventListener("signedout", off);
  }, []);
  useEffect(() => {
    document.body.className = dark && me ? "dark" : "";
    localStorage.theme = dark ? "dark" : "light";
  }, [dark, me]);
  if (me === undefined) return <p>{error || "Opening EduIntel…"}</p>;
  return me ? (
    <Workspace {...{ me, reload, dark, theme }} />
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
      <button
        className="secondary demoLogin"
        disabled={busy}
        onClick={async () => {
          wait(true);
          try {
            await api("login", {
              email: "teacher@eduintel.demo",
              password: "EduIntelDemo@123",
            });
            await reload();
          } catch (e: any) {
            err(e.message);
          } finally {
            wait(false);
          }
        }}
      >
        <Sparkles />
        {busy ? "Signing in…" : "Demo Login"}
      </button>
      <small>
        Demo username <strong>teacher@eduintel.demo</strong>
        <br />
        Password <strong>EduIntelDemo@123</strong>
      </small>
      {error && <p className="error">{error}</p>}
    </>
  ) : null;
}
function Importer({ student }: any = {}) {
  const { cid, go, refresh, me, mode } = useApp();
  const [file, pick] = state<File>(),
    [p, set] = state<any>(),
    [sheet, choose] = state(""),
    [header, row] = state(1),
    [mapping, map] = state<Row>({}),
    [token, confirmToken] = state(""),
    [busy, wait] = state(false),
    [error, err] = state("");
  const [paste, writePaste] = state("");
  const csvMode = mode === "CSV Upload";
  const sampleUrl =
    "/api/" +
    cid +
    "/students/" +
    student.id +
    "/sample/" +
    (csvMode ? "csv" : "xlsx");
  function reset(f, raw = "") {
    writePaste(raw);
    pick(f);
    set(null);
    choose("");
    map({});
    row(1);
    confirmToken("");
    err("");
  }
  async function send(confirm = false) {
    if (!file) return;
    if (
      !file.name
        .toLowerCase()
        .endsWith(mode === "CSV Upload" ? ".csv" : ".xlsx")
    ) {
      err("Choose the selected file type");
      return;
    }
    const body = new FormData();
    body.append("file", file);
    if (student) body.append("student_id", student.id);
    body.append("header", String(header));
    body.append("sheet", sheet);
    body.append("mapping", JSON.stringify(mapping));
    if (confirm) body.append("confirm", token);
    wait(true);
    err("");
    try {
      const x = await api(cid + "/imports", body);
      if (confirm) {
        await refresh("Imported " + x.count + " results");
        if (student) return;
        else go("Overview");
      } else {
        set(x);
        map(x.mapping);
        confirmToken(x.token);
      }
    } catch (e: any) {
      err(e.message);
      confirmToken("");
    } finally {
      wait(false);
    }
  }
  return (
    <>
      <Card title="Import academic results">
        {me.demo && (
          <p className="demo">
            Synthetic records only. Never enter personal data here.
          </p>
        )}
        <p>
          Only {student.reg} will be accepted. Use AB for absence and leave
          missing marks blank. Maximum file size is 5 MB.
        </p>
        {me.demo && (
          <div className="example">
            <a className="primary" href={sampleUrl} download>
              <Download />
              Download demo {csvMode ? "CSV" : "Excel"}
            </a>
            <p>
              Filled in for {student.name} with five fictional marks out of 100
              for the next internal exam. Upload the file unchanged or edit the
              scores first.
            </p>
          </div>
        )}
        <div className="row">
          {!csvMode &&
            ["long", "wide"].map((k) => (
              <a key={k} href={"/api/template/" + k} download>
                <Download />
                {pretty(k)} template
              </a>
            ))}
        </div>
        <label
          className="drop"
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            reset(e.dataTransfer.files[0]);
          }}
        >
          {file
            ? file.name + " · " + file.size + " bytes"
            : "Drop a file here or browse"}
          <input
            key={paste ? "paste" : "file"}
            type="file"
            accept={mode === "CSV Upload" ? ".csv" : ".xlsx"}
            onChange={(e) => reset(e.target.files?.[0])}
          />
        </label>
        {csvMode && (
          <label>
            Or paste CSV or Excel rows, including the headings
            <textarea
              rows={4}
              value={paste}
              placeholder="Paste the header and data rows here"
              onChange={(e) => {
                const raw = e.target.value;
                const csv = raw.includes("\t")
                  ? raw
                      .split(/\r?\n/)
                      .map((line) =>
                        line
                          .split("\t")
                          .map((v) => '"' + v.replaceAll('"', '""') + '"')
                          .join(","),
                      )
                      .join("\n")
                  : raw;
                reset(
                  raw.trim()
                    ? new File([csv], "Pasted.csv", { type: "text/csv" })
                    : undefined,
                  raw,
                );
              }}
            />
          </label>
        )}
        <p className="muted">
          Header row tells us where the column names are. Keep 1 for the demo.
          If a title appears above the headings, use 2.
        </p>
        <div className="form">
          <Field
            key={file?.name || "empty"}
            k="header"
            title="Header row"
            type="number"
            min="1"
            value={header}
            step={1}
            max={5000}
            onChange={(e) => {
              row(+e.target.value);
              map({});
              confirmToken("");
            }}
          />
          {p && (
            <Pick
              k="sheet"
              title="Worksheet"
              items={p.sheets}
              value={sheet || p.sheets[0]}
              onChange={(e) => {
                choose(e.target.value);
                map({});
                confirmToken("");
              }}
            />
          )}
          <button
            disabled={
              !file ||
              busy ||
              !Number.isInteger(header) ||
              header < 1 ||
              header > 5000
            }
            className="primary"
            onClick={() => send()}
          >
            Preview and validate
          </button>
        </div>
        {busy && <progress />}
        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}
      </Card>
      {p && (
        <>
          <Card title="Column mapping">
            <p>
              Use score1 and maximum1 for the first exam, score2 and maximum2
              for the second, and so on. Preview again after changing mappings.
            </p>
            <div className="form">
              {p.headers.map((h) => (
                <label key={h}>
                  {h}
                  <input
                    list="fields"
                    value={mapping[h] ?? ""}
                    onChange={(e) => {
                      map({ ...mapping, [h]: e.target.value });
                      confirmToken("");
                    }}
                  />
                </label>
              ))}
            </div>
            <datalist id="fields">
              <Options
                items={"DS OOP DBMS DM DLC reg name code subject exam score maximum score1 maximum1 score2 maximum2 date date1 date2 absent attendance assignment practical gpa year department semester section".split(
                  " ",
                )}
              />
            </datalist>
            <Table heads={p.headers} rows={p.sample} />
            <button
              disabled={busy}
              className="secondary"
              onClick={() => send()}
            >
              Validate mapping
            </button>
          </Card>
          {token && (
            <Card title={p.count + " results in preview"}>
              {p.errors.length > 0 && (
                <div className="error scroll">{p.errors.join("\n")}</div>
              )}
              {p.warnings.length > 0 && (
                <details>
                  <summary>Warnings ({p.warnings.length})</summary>
                  {p.warnings.map((w, i) => (
                    <div key={i}>{w}</div>
                  ))}
                </details>
              )}
              <Grid
                rows={p.records}
                cols="row reg name code subject exam score maximum absent date attendance"
              />
              {!p.errors.length && (
                <button
                  className="primary"
                  disabled={busy}
                  onClick={() => send(true)}
                >
                  {student ? "Confirm Import and Analyse" : "Confirm import"}
                </button>
              )}
            </Card>
          )}
        </>
      )}
    </>
  );
}
function Chart({ title, option, click }: any) {
  const { dark } = useApp(),
    ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let chart: any,
      observer: ResizeObserver,
      live = true;
    import("echarts").then((e) => {
      if (!live || !ref.current) return;
      chart = e.init(ref.current, dark ? "dark" : undefined);
      chart.setOption({
        backgroundColor: "transparent",
        color: ["#6265e5", "#129786", "#e79432", "#da5675", "#65a8ee"],
        tooltip: { renderMode: "richText" },
        legend: { type: "scroll", bottom: 0 },
        grid: { containLabel: true, left: 8, right: 15, top: 45, bottom: 50 },
        toolbox: { feature: { saveAsImage: { title: "Save PNG" } } },
        ...option,
      });
      if (click) chart.on("click", click);
      observer = new ResizeObserver(() => chart.resize());
      observer.observe(ref.current);
    });
    return () => {
      live = false;
      observer?.disconnect();
      chart?.dispose();
    };
  }, [dark, option]);
  return (
    <Card title={title}>
      <div role="img" aria-label={title} ref={ref} className="chart" />
    </Card>
  );
}
const axes = (labels, series, max: any = 100) => ({
  xAxis: { type: "category", data: labels },
  yAxis: { type: "value", max },
  series,
});
function Ring({ title, counts, click }: any) {
  return (
    <Chart
      title={title}
      option={{
        series: [
          {
            type: "pie",
            radius: ["39%", "64%"],
            center: ["50%", "43%"],
            label: { show: false },
            data: Object.entries(counts).map(([name, value]) => ({
              name,
              value,
            })),
          },
        ],
      }}
      click={click}
    />
  );
}
function Workspace({ me }: any) {
  const [people, set] = state<any[]>(),
    [s, pick] = state<any>(),
    [page, show] = state("Students"),
    [data, result] = state<any>(),
    [records, store] = state<any>(),
    [error, err] = state(""),
    [busy, wait] = state(false),
    [mode, choose] = state("Manual Input"),
    [exporting, open] = state(false);
  useEffect(() => {
    Promise.all(
      me.classes.map(async (g) =>
        (await api(g.id + "/roster")).map((x) => ({ ...x, g })),
      ),
    )
      .then((x) => set(x.flat()))
      .catch((e) => err(e.message));
  }, []);
  function go(p) {
    show(p);
    open(false);
    err("");
    window.scrollTo(0, 0);
  }
  const url = s?.cid + "/students/" + s?.id;
  async function run(fn) {
    wait(true);
    err("");
    try {
      await fn();
    } catch (e: any) {
      err(e.message);
    } finally {
      wait(false);
    }
  }
  async function analyze(exams) {
    result(await api(url + "/analysis", { exams }));
    go("Statistical Analysis");
  }
  async function refresh() {
    const r = await api(url + "/history");
    store(r);
    if (r.exams.some((x) => x.n)) await analyze(r.exams.map((x) => x.exam));
    else {
      go("Analyze Previous Data");
      err("Saved. No graded marks are available.");
    }
  }
  const back =
    {
      "Student Biodata": "Students",
      "Analyze Marks": "Student Biodata",
      "Analyze Current Data": "Analyze Marks",
      "Analyze Previous Data": "Analyze Marks",
      "Statistical Analysis": "Analyze Marks",
    }[page] || "Statistical Analysis";
  const actions = [
    "What-If Analysis",
    "Future Marks Prediction",
    "Academic Risk Prediction",
  ];
  const studentId = (x) => x.bio.studentId || x.id;
  return (
    <C.Provider value={{ cid: s?.cid, me, refresh, go, mode, dark: false }}>
      <main className="flow">
        <div className="bar">
          {page === "Students" ? (
            brand
          ) : (
            <button onClick={() => go(back)} disabled={busy}>
              ← {back}
            </button>
          )}
          {me.demo && <span className="demo">Fictional demo records</span>}
          {page === "Students" && (
            <button
              onClick={async () => {
                await api("logout", {});
                location.reload();
              }}
            >
              Sign out
            </button>
          )}
        </div>
        <section key={page} className="stage">
          <div className="bar">
            <div>
              {s && page !== "Students" && (
                <small>
                  {s.name} · {s.reg}
                </small>
              )}
              <h1>{page}</h1>
            </div>
            {page === "Student Biodata" && (
              <div className="row">
                <button className="primary" onClick={() => go("Analyze Marks")}>
                  Analyze Marks
                </button>
                <button
                  className="secondary"
                  onClick={() =>
                    run(async () => {
                      const r = await api(url + "/history");
                      if (!r.exams.some((x) => x.n))
                        throw Error("No graded marks to export.");
                      open(!exporting);
                    })
                  }
                >
                  <Download />
                  Export Data
                </button>
              </div>
            )}
          </div>
          {error && (
            <p role="alert" className="error">
              {error}
            </p>
          )}
          {(busy || (!people && !error)) && <progress />}
          {page === "Students" &&
            people &&
            (people.length ? (
              <div className="card scroll roster">
                <table>
                  <thead>
                    <tr>
                      {[
                        "Student ID",
                        "Student Name",
                        "Roll Number",
                        "Class",
                        "Department",
                        "Section",
                      ].map((k) => (
                        <th key={k}>{k}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {people.map((x) => {
                      const visit = () => {
                        pick(x);
                        go("Student Biodata");
                      };
                      return (
                        <tr
                          key={x.id}
                          tabIndex={0}
                          onClick={visit}
                          onKeyDown={(e) => {
                            if (e.key === "Enter") visit();
                          }}
                        >
                          <td>{studentId(x)}</td>
                          <td>
                            <strong>{x.name}</strong>
                          </td>
                          <td>{x.reg}</td>
                          <td>{x.g.label}</td>
                          <td>{x.g.department}</td>
                          <td>{x.g.section}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            ) : (
              <p>No students assigned. Contact your administrator.</p>
            ))}
          {page === "Student Biodata" && (
            <>
              {exporting && (
                <div className="row exports">
                  {["csv", "pdf"].map((k) => (
                    <a
                      key={k}
                      download
                      href={
                        "/api/" +
                        s.cid +
                        "/reports/Individual/" +
                        k +
                        "?sid=" +
                        s.id
                      }
                    >
                      {k === "pdf"
                        ? "Export Performance Report as PDF"
                        : "Export Marks as CSV"}
                    </a>
                  ))}
                </div>
              )}
              <Card>
                <div className="row">
                  <span className="initials">
                    {s.name
                      .split(" ")
                      .map((n) => n[0])
                      .join("")}
                  </span>
                  <h2>{s.name}</h2>
                </div>
                <dl>
                  {Object.entries({
                    "Student ID": studentId(s),
                    "Roll number": s.reg,
                    Class: s.g.label,
                    Department: s.g.department,
                    Section: s.g.section,
                    "Academic year": s.g.year,
                    Programme: s.g.programme,
                    Semester: s.g.semester,
                    "Birth date": s.bio.birthDate,
                    Email: s.bio.email,
                    Advisor: s.bio.advisor,
                    Enrollment: s.bio.status,
                  })
                    .filter(([, v]) => v != null)
                    .map(([k, v]) => (
                      <div key={k}>
                        <dt>{k}</dt>
                        <dd>{String(v)}</dd>
                      </div>
                    ))}
                </dl>
              </Card>
            </>
          )}
          {page === "Analyze Marks" && (
            <div className="grid">
              {["Analyze Current Data", "Analyze Previous Data"].map((k) => (
                <button
                  key={k}
                  className="card choice"
                  disabled={busy}
                  onClick={() =>
                    run(async () => {
                      store(await api(url + "/history"));
                      go(k);
                    })
                  }
                >
                  {k}
                  <ArrowRight />
                </button>
              ))}
            </div>
          )}
          {page === "Analyze Previous Data" &&
            (records.exams.length ? (
              <Form
                text="Analyze selected exams"
                onSave={(_, el) =>
                  analyze(new FormData(el).getAll("exam").map(Number))
                }
              >
                {records.exams.map((x) => (
                  <label key={x.exam}>
                    <input
                      type="checkbox"
                      name="exam"
                      value={x.exam}
                      defaultChecked={!!x.n}
                      disabled={!x.n}
                    />
                    {x.assessment} · {x.date || "Undated"} · {x.n} graded
                  </label>
                ))}
              </Form>
            ) : (
              <Card>No previous records available.</Card>
            ))}
          {page === "Analyze Current Data" &&
            (me.role === "Advisor" ? (
              <p>Only teachers may enter marks.</p>
            ) : (
              <>
                <div className="tabs">
                  {["CSV Upload", "Excel Upload", "Manual Input"].map((k) => (
                    <button
                      key={k}
                      className={mode === k ? "active" : ""}
                      onClick={() => choose(k)}
                    >
                      {k}
                    </button>
                  ))}
                </div>
                {mode === "Manual Input" ? (
                  <ManualRows s={s} records={records} refresh={refresh} />
                ) : (
                  <Importer key={mode} student={s} />
                )}
              </>
            ))}
          {page === "Statistical Analysis" && (
            <>
              <Statistics a={data} />
              <div className="grid">
                {actions.map((k) => (
                  <button className="primary" key={k} onClick={() => go(k)}>
                    {k}
                    <ArrowRight />
                  </button>
                ))}
              </div>
              <Discussion a={data} cid={s.cid} />
            </>
          )}
          {page === actions[0] && <Scenario a={data} url={url} />}
          {page === actions[1] && <Forecast a={data} />}
          {page === actions[2] && <Risk a={data} />}
        </section>
      </main>
    </C.Provider>
  );
}
function ManualRows({ s, records, refresh }) {
  const [count, set] = state(1),
    [preview, review] = state<any>();
  const subjects = records.subjects;
  const escape = (x) => '"' + String(x).replaceAll('"', '""') + '"';
  return (
    <Card title="Examination records">
      <p>
        Enter Internal Examination 1, Internal Examination 2 or another numbered
        internal. Use AB for absence. Blank scores stay missing.
      </p>
      <div onChange={() => review(null)}>
        <Form
          text={
            preview && !preview.errors.length
              ? "Confirm and analyze"
              : "Preview records"
          }
          onSave={async (v) => {
            const lines = ["reg,name,exam,date,code,subject,score,maximum"];
            for (let i = 0; i < count; i++) {
              const subject = subjects.find((x) => x.code === v["code" + i]);
              lines.push(
                [
                  s.reg,
                  s.name,
                  v["exam" + i],
                  v["date" + i],
                  v["code" + i],
                  subject?.subject || v["subject" + i],
                  v["score" + i],
                  v["max" + i],
                ]
                  .map(escape)
                  .join(","),
              );
            }
            const body = new FormData();
            body.append(
              "file",
              new Blob([lines.join("\n")]),
              "Manual-entry.csv",
            );
            body.append("student_id", s.id);
            const commit = preview && !preview.errors.length;
            if (commit) body.append("confirm", preview.token);
            const r = await api(s.cid + "/imports", body);
            if (commit) await refresh();
            else review(r);
          }}
        >
          {Array.from({ length: count }, (_, i) => (
            <div className="form full" key={i}>
              <Field
                k={"exam" + i}
                title="Examination name"
                value={"Internal " + ((records.exams.at(-1)?.exam ?? 0) + 1)}
              />
              <Field k={"date" + i} title="Examination date" type="date" />
              {subjects.length ? (
                <Pick
                  k={"code" + i}
                  title="Subject name"
                  items={subjects.map((x) => [x.code, x.subject])}
                  value={subjects[i % subjects.length].code}
                />
              ) : (
                <>
                  <Field k={"code" + i} title="Subject code" />
                  <Field k={"subject" + i} title="Subject name" />
                </>
              )}
              <Field k={"score" + i} title="Marks obtained" optional />
              <Field
                k={"max" + i}
                title="Maximum marks"
                type="number"
                min={0.01}
                value={s.g.policy.maxima[records.exams.at(-1)?.exam ?? 0]}
              />
            </div>
          ))}
          <button
            type="button"
            onClick={() => {
              set(count + 1);
              review(null);
            }}
          >
            + Add record
          </button>
          {count > 1 && (
            <button
              type="button"
              onClick={() => {
                set(count - 1);
                review(null);
              }}
            >
              Remove last
            </button>
          )}
          {preview && (
            <div className="full">
              <Grid
                rows={preview.records}
                cols="exam date subject score maximum absent"
              />
              {preview.errors.length > 0 && (
                <p className="error">{preview.errors.join("\n")}</p>
              )}
              {preview.warnings.join(" · ")}
            </div>
          )}
        </Form>
      </div>
    </Card>
  );
}
function Statistics({ a }) {
  const d = a.details.filter((x) => x.average != null),
    e = a.exams.filter((x) => x.n),
    names = d.map((x) => x.code);
  return (
    <>
      <Stats
        data={{
          "Overall %": a.overall,
          "Mean %": a.average,
          "Highest subject": a.best,
          "Lowest subject": a.weakest,
          "Change (pp)": a.change,
          "Consistency SD (pp)": a.volatility,
        }}
      />
      <Card title="Selected results">
        <p>
          {a.total} / {a.maximum} points · {a.graded} graded of {a.records} ·
          Pass threshold {a.threshold}%
        </p>
        <p>
          Overall uses total points. Mean and standard deviation use normalized
          results. Lower deviation indicates greater consistency.
        </p>
        <Stats
          data={{
            "Mean marks": a.meanMarks,
            "Highest marks": a.highestMarks,
            "Lowest marks": a.lowestMarks,
            "Median %": a.median,
          }}
        />
        <Grid
          rows={a.rows}
          cols="assessment date code subject score maximum percent outcome"
        />
      </Card>
      <div className="grid">
        <Chart
          title="Subject means (%)"
          option={axes(names, [
            { type: "bar", name: "Mean %", data: d.map((x) => x.average) },
          ])}
        />
        {e.length > 1 && (
          <Chart
            title="Exam trend (%)"
            option={axes(
              e.map((x) => x.assessment),
              [
                {
                  name: "Exam mean %",
                  type: "line",
                  data: e.map((x) => x.average),
                },
              ],
            )}
          />
        )}
        {d.some((x) => x.marks[1] != null && x.marks[2] != null) && (
          <Chart
            title="Internal comparison (%)"
            option={axes(
              names,
              [1, 2].map((i) => ({
                type: "bar",
                name: "Internal " + i,
                data: d.map((x) => x.marks[i]),
              })),
            )}
          />
        )}
        <Ring
          title="Subjects by mean result"
          counts={{ Pass: a.passSubjects, Fail: a.failSubjects }}
        />
        {d.length >= 3 && (
          <Chart
            title="Normalized performance (%)"
            option={{
              radar: { indicator: d.map((x) => ({ name: x.code, max: 100 })) },
              series: [
                {
                  type: "radar",
                  data: [{ name: "Mean %", value: d.map((x) => x.average) }],
                },
              ],
            }}
          />
        )}
        {a.graded >= 5 && (
          <Chart
            title="Distribution · 10-point bands (%)"
            option={axes(
              a.histogram.map((_, i) => i * 10 + "+"),
              [{ name: "Result count", type: "bar", data: a.histogram }],
              "dataMax",
            )}
          />
        )}
      </div>
    </>
  );
}
function Forecast({ a }) {
  const rows = a.details.filter((x) => x.prediction);
  if (!rows.length)
    return (
      <Card>
        Insufficient evidence. Select two consecutive graded exams for the same
        subject.
      </Card>
    );
  return (
    <Card title={"Estimated mean · " + fmt(a.estimated) + "%"}>
      <p>
        Preliminary statistical estimate using damped change, bounded to 0–100%.
        Limited evidence from the latest pair cannot establish accuracy. Marks
        use the configured future maximum where available.
      </p>
      <Chart
        title="Historical and estimated results (%)"
        option={axes(
          rows.map((x) => x.code),
          [
            ...a.exams.map((e) => ({
              name: e.assessment,
              type: "bar",
              data: rows.map((x) => x.marks[e.exam]),
            })),
            {
              type: "bar",
              name: "Next estimate",
              itemStyle: { color: "#dd8826" },
              data: rows.map((x) => x.prediction.percentage),
            },
          ],
        )}
      />
      <Table
        heads={["Subject", "Target", "Marks", "Estimate %", "Calculation"]}
        rows={a.details.map((x) => [
          x.subject,
          fmt(x.prediction?.exam),
          x.prediction?.marks == null
            ? "—"
            : fmt(x.prediction.marks) + " / " + x.prediction.maximum,
          fmt(x.prediction?.percentage),
          x.prediction?.formula || "Insufficient data",
        ])}
      />
    </Card>
  );
}
function Risk({ a }) {
  return (
    <Card title={"Overall · " + a.risk}>
      <p>
        Support indicator only. The overall score combines the highest subject
        score (65%), mean score (35%) and up to 15 points for multiple weak
        subjects.
      </p>
      <p>Priority subjects · {a.priority.join(", ") || "None identified"}</p>
      {a.details.map((x) => (
        <section key={x.code}>
          <h3>
            {x.subject} · {x.risk} · {fmt(x.score)}
          </h3>
          {x.reasons.map((r, i) => (
            <p key={i}>
              {r.reason} (+{fmt(r.points)}) · {r.action}
            </p>
          ))}
        </section>
      ))}
    </Card>
  );
}
function Scenario({ a, url }) {
  const [sub, pick] = state(a.details[0].sub),
    [r, set] = state<any>();
  return (
    <Card title="Hypothetical marks">
      <p>Only this comparison changes. Stored records remain untouched.</p>
      <div onChange={() => set(null)}>
        <Form
          text="Calculate"
          onSave={async (v) =>
            set(
              await api(url + "/what-if", {
                ...v,
                replace: v.replace || null,
                exams: a.exams.map((x) => x.exam),
              }),
            )
          }
        >
          <Pick
            k="sub"
            title="Subject"
            items={a.details.map((x) => [x.sub, x.subject])}
            onChange={(e) => pick(+e.target.value)}
          />
          <Pick
            key={sub}
            k="replace"
            title="Scenario"
            items={[
              ["", "Next exam"],
              ...a.rows
                .filter((x) => x.sub === sub)
                .map((x) => [
                  x.id,
                  x.assessment + " · " + fmt(x.score) + "/" + x.maximum,
                ]),
            ]}
          />
          {["score", "maximum", "target"].map((k) => (
            <Field
              key={k}
              k={k}
              title={k === "target" ? "Overall target %" : pretty(k)}
              type="number"
              min={0}
            />
          ))}
        </Form>
      </div>
      {r && (
        <>
          <Table
            heads={["Performance", "Original", "Hypothetical"]}
            rows={["overall", "subject", "risk"].map((k) => [
              k === "risk" ? "Risk" : pretty(k) + " %",
              fmt(r.original[k]),
              fmt(r.simulated[k]),
            ])}
          />
          <p>
            Change {fmt(r.change)} pp · Required marks {fmt(r.required)} ·{" "}
            {r.achievable ? "Achievable" : "Unreachable"}
          </p>
        </>
      )}
    </Card>
  );
}
function Discussion({ a, cid }) {
  const [messages, set] = state<any[]>([]),
    [thread, save] = state("");
  return (
    <Card title="Discuss this analysis">
      <p>
        Ask about the selected exams. Keep personal information out of your
        questions.
      </p>
      {messages.map((m, i) => (
        <div key={i}>
          <strong>{m.q}</strong>
          <p>{m.answer}</p>
          {m.evidence.map((e, j) => (
            <p key={j}>{e.text}</p>
          ))}
        </div>
      ))}
      <Form
        text="Send"
        onSave={async (v, el) => {
          const x = await api(cid + "/chat", {
            ...v,
            thread,
            page: "Statistics",
            sid: a.id,
            context: a.context,
          });
          save(x.thread);
          set([...messages, { q: v.question, ...x }]);
          el.reset();
        }}
      >
        <Field
          k="question"
          title="Ask about this student's performance"
          maxLength={600}
        />
      </Form>
    </Card>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
