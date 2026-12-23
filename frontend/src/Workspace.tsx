import ElectricBorder from "./ElectricBorder";
import SpecularButton from "./SpecularButton";
import MagicBento from "./MagicBento";
import "./bento.css";
import React, {
  useEffect,
  useState as state,
  useRef,
  lazy,
  Suspense,
} from "react";
import {
  GraduationCap,
  LayoutDashboard,
  Users,
  ArrowLeftRight,
  MessagesSquare,
  LogOut,
  Menu,
  ChevronDown,
  Upload,
  Download,
  BookOpen,
  ClipboardCheck,
  FileCheck2,
  Trophy,
  Crown,
  ArrowLeft,
  Search,
  ChevronRight,
  ChevronLeft,
  ChartColumn,
  TrendingUp,
  ChartPie,
  Send,
  Minus,
  BrainCircuit,
  UserRound,
} from "lucide-react";
import "./workspace.css";
import Transfer from "./Transfer";
const StudentBadge = lazy(() => import("./StudentBadge"));
const Plot = lazy(() => import("./Plot"));
const exams = ["CIA 1", "CIA 2", "SEM"];
const pct = (n) => (n == null ? "—" : n.toFixed(1) + "%");
const num = (n) => (n == null ? "—" : Number(n.toFixed(2)));
const initials = (name) =>
  name
    .split(/\s+/)
    .slice(0, 2)
    .map((x) => x[0])
    .join("")
    .toUpperCase();
function Resource({ api, url, children }) {
  const [result, set] = state<any>(null);
  useEffect(() => {
    let live = true;
    api(url)
      .then((data) => live && set({ data, url }))
      .catch((e) => live && set({ error: e.message, url }));
    return () => {
      live = false;
    };
  }, [url]);
  if (result?.url !== url)
    return (
      <div className="panel empty" role="status">
        Loading records…
      </div>
    );
  return result.error ? (
    <p role="alert">{result.error}</p>
  ) : (
    children(result.data)
  );
}
function Export({ query }) {
  const [open, set] = state(false);
  return (
    <div
      className="export"
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) set(false);
      }}
    >
      <SpecularButton
        className="outline"
        aria-expanded={open}
        onClick={() => set(!open)}
      >
        <Download />
        Export Data
        <ChevronDown />
      </SpecularButton>
      {open && (
        <div>
          {["xlsx", "csv"].map((f) => (
            <a
              key={f}
              href={"/api/academic/file/" + f + "?" + query}
              onClick={() => setTimeout(() => set(false), 0)}
            >
              Export {f === "csv" ? "CSV" : "Excel"} (.{f})
            </a>
          ))}
        </div>
      )}
    </div>
  );
}
export function Workspace({ me, api }) {
  const [page, view] = state("Dashboard"),
    [section, select] = state(""),
    [sid, student] = state(0),
    [chat, talk] = state(false),
    [nav, menu] = state(false),
    [error, err] = state(""),
    [notice, notify] = state("");
  const [tab, setTab] = state("Biodata");
  const query = "section=" + encodeURIComponent(section);
  function go(name, id = 0) {
    view(name);
    student(id);
    setTab("Biodata");
    menu(false);
    notify("");
    window.scrollTo(0, 0);
  }
  const open = (s) => go("Student Profile", s.id);
  const home = page === "Dashboard",
    list = page === "Students",
    files = page === "Import / Export";
  const options = Array.from(
    new Set([
      "A",
      "B",
      "C",
      ...me.classes.map((g) =>
        g.section.replace(/^section\s+/i, "").toUpperCase(),
      ),
    ]),
  );
  const filter = (
    <select
      aria-label="Section"
      value={section}
      onChange={(e) => {
        select(e.target.value);
        notify("");
      }}
    >
      <option value="">Overall</option>
      {options.map((v) => (
        <option key={v} value={v}>
          Section {v}
        </option>
      ))}
    </select>
  );
  return (
    <div className="edu">
      {nav && (
        <button
          className="veil"
          aria-label="Close menu"
          onClick={() => menu(false)}
        />
      )}
      <nav className={nav ? "shown" : ""}>
        <div className="logo">
          <GraduationCap />
          EduIntel
        </div>
        {[
          [LayoutDashboard, "Dashboard"],
          [Users, "Students"],
          [ArrowLeftRight, "Import / Export"],
          [MessagesSquare, "Academic Chatbot"],
        ].map(([Icon, name]: any) => (
          <SpecularButton
            key={name}
            className={
              page === name || (sid && name === "Students") ? "selected" : ""
            }
            onClick={() => {
              if (name === "Academic Chatbot") {
                talk(true);
                menu(false);
              } else go(name);
            }}
          >
            <Icon />
            {name}
          </SpecularButton>
        ))}
        <SpecularButton
          className="logout"
          onClick={() =>
            api("logout", {})
              .then(() => window.location.reload())
              .catch((e) => err(e.message))
          }
        >
          <LogOut />
          Logout
        </SpecularButton>
      </nav>
      <div className="topline">
        <SpecularButton
          className="hamburger"
          aria-label="Menu"
          onClick={() => menu(true)}
        >
          <Menu />
        </SpecularButton>
        <span>Faculty portal</span>
        <ChevronRight />
        <b>{page}</b>
        <div className="account">
          <span className="avatar">{initials(me.email.split("@")[0])}</span>
          <div>
            {me.demo ? "Demo teacher" : me.role}
            <small>{me.email}</small>
          </div>
        </div>
      </div>
      <div className="body" key={page}>
        {error && <p role="alert">{error}</p>}
        {!home && (
          <SpecularButton
            className="back"
            onClick={() => go(sid ? "Students" : "Dashboard")}
          >
            <ArrowLeft />
            Back to {sid ? "Class" : "Dashboard"}
          </SpecularButton>
        )}
        <div className="heading">
          <h1>{home ? "Academic Dashboard" : page}</h1>
          <div className="actions">
            {!sid && filter}
            {home && (
              <SpecularButton className="blue" onClick={() => go("Students")}>
                <Users />
                View Class
              </SpecularButton>
            )}
            {(home || list) && me.role !== "Advisor" && (
              <SpecularButton
                className="outline"
                onClick={() => go("Import / Export")}
              >
                <Upload />
                Import Data
              </SpecularButton>
            )}
            <Export query={sid ? "sid=" + sid : query} />
          </div>
        </div>
        {notice && <p role="status">{notice}</p>}
        {home ? (
          <Resource api={api} url={"academic?" + query}>
            {(d) => <Overview d={d} open={open} />}
          </Resource>
        ) : list ? (
          <Roster key={section} {...{ api, query, open }} />
        ) : files ? (
          <Transfer
            key={section}
            {...{ api, me, section }}
            saved={(n) => {
              go("Dashboard");
              notify("Import complete · " + n + " results saved");
            }}
          />
        ) : (
          <Resource api={api} url={"academic/profile/" + sid}>
            {(s) => <Profile s={s} student={student} tab={tab} set={setTab} />}
          </Resource>
        )}
      </div>
      {!chat && (
        <SpecularButton
          className="launcher"
          aria-label="Open academic chatbot"
          onClick={() => talk(true)}
        >
          <MessagesSquare />
        </SpecularButton>
      )}
      <Chat key={section + "-" + sid} {...{ api, section, sid, chat, talk }} />
    </div>
  );
}
function Panel({ icon: Icon, title, children, css = "" }: any) {
  return (
    <section className={"panel " + css}>
      <h2>
        <Icon />
        {title}
      </h2>
      {children}
    </section>
  );
}
function Graph({ title, kind, data, icon = ChartColumn }: any) {
  const grades = kind === "line" ? data.filter((v) => v != null) : [];
  const change = grades.length > 1 ? grades.at(-1) - grades[0] : null;
  return (
    <Panel icon={icon} title={title} css="plotPanel">
      {change != null && (
        <span
          className={"delta " + (change < 0 ? "negative" : "")}
          title="Change from first to last graded examination"
        >
          {change > 0 ? "+" : ""}
          {change.toFixed(1)} pp
        </span>
      )}
      <Suspense fallback={<p>Loading chart…</p>}>
        <Plot kind={kind} data={data} />
      </Suspense>
    </Panel>
  );
}
function Overview({ d, open }) {
  const metrics = [Users, BookOpen, ClipboardCheck, FileCheck2].map(
    (Icon, i) => {
      const value = d.values[i - 1];
      const label = [
        "Total Students",
        "Average CIA 1 Score",
        "Average CIA 2 Score",
        "Average SEM Score",
      ][i];
      const subjects = d.subjects.filter((r) => r.values[i - 1] != null);
      return {
        id: label,
        content: (
          <div className="metric">
            <div className="metricTitle">
              <Icon />
              {label}
            </div>
            <strong>{i ? pct(value) : d.count}</strong>
            {i === 0 ? (
              <>
                <div className="studentDots" aria-hidden="true">
                  {Array.from({ length: Math.min(32, d.count) }, (_, j) => (
                    <i key={j} />
                  ))}
                </div>
                <small>{d.ranked} eligible for ranking</small>
              </>
            ) : (
              <>
                <div className="meter">
                  <i style={{ width: (value ?? 0) + "%" }} />
                </div>
                <small>
                  {subjects.length
                    ? subjects.length +
                      " graded subject" +
                      (subjects.length === 1 ? "" : "s")
                    : "No results recorded"}
                </small>
              </>
            )}
          </div>
        ),
      };
    },
  );
  const panels = [
    <Panel title="Top 3 Scorers" icon={Trophy} css="leaders">
      {d.top.length ? (
        <div className="podium">
          {[2, 1, 3].map((rank) => {
            const s = d.top[rank - 1];
            return s ? (
              <SpecularButton
                key={rank}
                className={"rank r" + rank}
                onClick={() => open(s)}
              >
                {rank === 1 && <Crown />}
                <span className="avatar">{initials(s.name)}</span>
                <b title={s.name}>{s.name}</b>
                <strong>{pct(s.overall)}</strong>
                <span className="step">{rank}</span>
              </SpecularButton>
            ) : (
              <div key={rank} />
            );
          })}
        </div>
      ) : (
        <div className="empty">No comparable exam results</div>
      )}
    </Panel>,
    <Graph
      title="Performance Trend"
      kind="line"
      data={d.values}
      icon={TrendingUp}
    />,
    <Graph
      title="Subject-wise Performance"
      kind="subjects"
      data={d.subjects}
    />,
    <Graph
      title="Score Distribution"
      kind="distribution"
      data={d.distribution}
      icon={ChartPie}
    />,
    <Graph title="Exam-wise Comparison" kind="bar" data={d.values} />,
    <Graph
      title="Pass/Fail Analysis"
      kind="outcomes"
      data={d.outcomes}
      icon={ChartPie}
    />,
  ];
  return (
    <>
      <MagicBento
        columns={4}
        rowHeight={200}
        gap={12}
        radius={20}
        enableBorderGlow
        enableSpotlight
        spotlightRadius={300}
        clickEffect
        enableStars={false}
        particleCount={24}
        enableTilt={false}
        enableMagnetism={false}
        textAutoHide
        intro
        items={[
          ...metrics,
          ...panels.map((content, i) => ({
            id: i,
            content,
            colSpan: 2,
            rowSpan:
              i === 2
                ? Math.max(2, Math.ceil((d.subjects.length * 43 + 170) / 212))
                : 2,
          })),
        ]}
      />

      <small>
        Rankings and distribution include {d.ranked} of {d.count} students with
        comparable completed exams. Pass/fail uses each class’s configured
        threshold.
      </small>
    </>
  );
}
function Roster({ api, query, open }) {
  const [text, type] = state(""),
    [term, search] = state(""),
    [page, set] = state(1);
  useEffect(() => {
    const t = setTimeout(() => {
      search(text);
      set(1);
    }, 250);
    return () => clearTimeout(t);
  }, [text]);
  return (
    <div className="panel">
      <div className="search">
        <Search />
        <input
          type="search"
          aria-label="Search students"
          placeholder="Search name or register number"
          value={text}
          onChange={(e) => type(e.target.value)}
        />
      </div>
      <Resource
        api={api}
        url={
          "academic/class-list?" +
          query +
          "&search=" +
          encodeURIComponent(term) +
          "&page=" +
          page
        }
      >
        {(d) => (
          <>
            <p>
              {d.total} students {term && " · " + d.count + " matches"}
            </p>
            <table className="rosterTable">
              <thead>
                <tr>
                  <th>S.No</th>
                  <th>Register Number</th>
                  <th>Student Name</th>
                </tr>
              </thead>
              <tbody>
                {d.rows.map((s, i) => (
                  <tr
                    tabIndex={0}
                    key={s.id}
                    onClick={() => open(s)}
                    onKeyDown={(e) => e.key === "Enter" && open(s)}
                  >
                    <td>{20 * (page - 1) + i + 1}</td>
                    <td>{s.reg}</td>
                    <td>{s.name}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {!d.count && <p className="empty">No students found</p>}
            <div className="pager">
              <SpecularButton
                aria-label="Previous page"
                disabled={page === 1}
                onClick={() => set(page - 1)}
              >
                <ChevronLeft />
              </SpecularButton>
              {page} / {Math.max(1, Math.ceil(d.count / 20))}
              <SpecularButton
                aria-label="Next page"
                disabled={page * 20 >= d.count}
                onClick={() => set(page + 1)}
              >
                <ChevronRight />
              </SpecularButton>
            </div>
          </>
        )}
      </Resource>
    </div>
  );
}
function Profile({ s, student, tab, set }) {
  const b = s.bio,
    fields = [
      "department",
      "programme",
      "section",
      "year",
      "semester",
      "birthDate",
      "gender",
      "email",
      "phone",
      "address",
      "guardian",
      "guardianPhone",
    ];
  const photo = b.photo || b.photoUrl;
  const [failed, fail] = state(false);
  const identity = (
    <div className="panel identity">
      {!failed &&
      photo &&
      /^\/(?!\/)|^data:image\/(png|jpeg|webp);base64,/.test(photo) ? (
        <img className="avatar" src={photo} alt="" onError={() => fail(true)} />
      ) : (
        <span className="avatar">{initials(s.name)}</span>
      )}
      <div>
        <h2>{s.name}</h2>
        {s.reg} · Section {s.section}
      </div>
      {s.terms.length > 1 && (
        <select
          aria-label="Semester"
          value={s.id}
          onChange={(e) => student(+e.target.value)}
        >
          {s.terms.map((t) => (
            <option key={t.id} value={t.id}>
              Semester {t.semester}
            </option>
          ))}
        </select>
      )}
    </div>
  );
  return (
    <>
      {tab !== "Biodata" && identity}
      <div className="actions tabs">
        {["Biodata", "View Scores", "Predict Marks"].map((name, i) => {
          const Icon = [UserRound, ChartColumn, BrainCircuit][i];
          return (
            <SpecularButton
              key={name}
              className={tab === name ? "blue" : "outline"}
              onClick={() => set(name)}
            >
              <Icon />
              {name}
            </SpecularButton>
          );
        })}
      </div>
      {tab === "Biodata" ? (
        <div className="bioGrid">
          <Suspense
            fallback={<div className="badgeStage">Loading ID card...</div>}
          >
            <StudentBadge
              key={s.id}
              s={s}
              photo={
                !failed &&
                photo &&
                /^\/(?!\/)|^data:image\/(png|jpeg|webp);base64,/.test(photo)
                  ? photo
                  : undefined
              }
            />
          </Suspense>
          <div>
            {identity}
            <Panel title="Student biodata" icon={UserRound}>
              <div className="details">
                {Array.from(new Set([...fields, ...Object.keys(b)]))
                  .filter((k) => !/attendance|placement|photo/i.test(k))
                  .map((k) => (
                    <div key={k}>
                      <small>
                        {k === "birthDate"
                          ? "Date of birth"
                          : k.replace(/([A-Z])/g, " $1")}
                      </small>
                      {b[k] === null || b[k] === undefined || b[k] === ""
                        ? "Not Available"
                        : String(b[k])}
                    </div>
                  ))}
              </div>
            </Panel>
          </div>
        </div>
      ) : tab === "View Scores" ? (
        <Scores s={s} />
      ) : (
        <Prediction s={s} />
      )}
    </>
  );
}
function Scores({ s }) {
  const status = (v) =>
    s.passing == null || v == null ? "" : v >= s.passing ? "Pass" : "Fail";
  return (
    <>
      <Panel icon={BookOpen} title="Examination scores">
        <div className="overflow">
          <table>
            <thead>
              <tr>
                {["S.No", "Subject", ...exams, "Overall %"].map((x) => (
                  <th key={x}>{x}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {s.subjects.map((r, i) => (
                <tr key={r.code}>
                  <td>{i + 1}</td>
                  <td>{r.name}</td>
                  {r.marks.map((m, j) => (
                    <td key={j}>
                      {m
                        ? (m.absent ? "Absent" : num(m.score)) +
                          " / " +
                          num(m.maximum)
                        : "—"}
                      <small>
                        {pct(m?.percent)} {status(m?.percent)}
                      </small>
                    </td>
                  ))}
                  <td>
                    {pct(r.overall)}
                    <small>{status(r.overall)}</small>
                  </td>
                </tr>
              ))}
              <tr>
                <td colSpan={2}>
                  <b>Total marks</b>
                </td>
                {exams.map((x, i) => {
                  const a = s.subjects
                    .map((r) => r.marks[i])
                    .filter((m) => m?.percent != null);
                  return (
                    <td key={x}>
                      {a.length
                        ? ["score", "maximum"]
                            .map((k) => num(a.reduce((t, m) => t + m[k], 0)))
                            .join(" / ")
                        : "—"}
                      <small>
                        {pct(s.values[i])} {status(s.values[i])}
                      </small>
                    </td>
                  );
                })}
                <td>
                  <b>{pct(s.overall)}</b>
                  <small>{status(s.overall)}</small>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </Panel>
      <div className="analytics">
        <Graph
          title="Subject-wise Performance"
          kind="subjects"
          data={s.subjects}
        />
        <Graph
          title="Performance Trend"
          kind="line"
          data={s.values}
          icon={TrendingUp}
        />
      </div>
    </>
  );
}
function Prediction({ s }) {
  const p = s.prediction;
  const score = (r) =>
    p.maximum
      ? num(r.marks) + " / " + num(p.maximum) + " (" + pct(r.percent) + ")"
      : pct(r.percent);
  return !p ? (
    <p className="panel">
      Insufficient history or no upcoming examination in this semester.
      Predictions need two prior scores per subject.
    </p>
  ) : (
    <div className="analytics">
      <Panel title={"Upcoming " + p.exam + " prediction"} icon={BrainCircuit}>
        <small>Predicted average per subject</small>
        <h2>{score(p)}</h2>
        <p>
          {p.method} · Preliminary estimate based on prior marks.
          {!p.maximum && " Maximum marks unavailable."}
        </p>
        <table className="predictionTable">
          <thead>
            <tr>
              <th>Subject</th>
              <th>Predicted marks</th>
            </tr>
          </thead>
          <tbody>
            {p.subjects.map((r, i) => (
              <tr key={i}>
                <td>{r.name}</td>
                <td>{score(r)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p>Review first · {p.subjects[0].name}</p>
      </Panel>
      <Graph
        title="Actual and predicted trend"
        kind="forecast"
        data={{ actual: s.values, p }}
        icon={TrendingUp}
      />
    </div>
  );
}
function Chat({ api, section, sid, chat, talk }) {
  const [q, type] = state(""),
    [messages, set] = state<string[]>([]),
    [busy, wait] = state(false),
    end = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (chat) end.current?.scrollIntoView({ block: "nearest" });
  }, [messages, chat, busy]);
  async function ask(question) {
    if (!question.trim() || busy) return;
    set((m) => [...m, question]);
    type("");
    wait(true);
    try {
      const r = await api("academic/ask", { question, sid, section });
      set((m) => [...m, r.answer]);
    } catch (e: any) {
      set((m) => [...m, e.message]);
    } finally {
      wait(false);
    }
  }
  if (!chat) return null;
  return (
    <ElectricBorder
      className="chatFrame"
      color="#7df9ff"
      speed={1}
      chaos={0.5}
      spread={0.6}
      strands={3}
      thickness={1.5}
      borderRadius={24}
    >
      <div className="conversation panel">
        <div>
          <MessagesSquare />
          Academic Chatbot
          <SpecularButton aria-label="Minimize" onClick={() => talk(false)}>
            <Minus />
          </SpecularButton>
        </div>
        <div className="messages" aria-live="polite">
          <small>
            {sid
              ? "Selected student"
              : section
                ? "Section " + section
                : "Overall"}
          </small>
          {(sid
            ? [
                "Explain the performance trend",
                "Predict my student's marks",
                "Which subjects need improvement?",
              ]
            : [
                "Who are the top three scorers?",
                "Compare CIA 1 and CIA 2",
                "Which subject has the lowest average?",
              ]
          ).map((x) => (
            <SpecularButton key={x} disabled={busy} onClick={() => ask(x)}>
              {x}
            </SpecularButton>
          ))}
          {messages.map((x, i) => (
            <p key={i}>{x}</p>
          ))}
          {busy && <p>Checking academic records…</p>}
          <div ref={end} />
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            ask(q);
          }}
        >
          <input
            maxLength={600}
            value={q}
            onChange={(e) => type(e.target.value)}
            placeholder="Ask an academic question"
          />
          <SpecularButton
            type="submit"
            className="blue"
            disabled={busy || !q.trim()}
            aria-label="Send"
          >
            <Send />
          </SpecularButton>
        </form>
      </div>
    </ElectricBorder>
  );
}

export function StudentPortal({ me, api }) {
  const s = me.student;
  const [tab, set] = state("My progress"),
    [error, err] = state("");
  const rank = s.leaderboard.find((r) => r.mine)?.rank;
  const ahead = s.leaderboard.find((r) => r.rank === rank - 1);
  const gap = ahead ? ahead.overall - s.overall : 0;
  const focus = s.subjects
    .filter((r) => r.overall != null)
    .sort((a, b) => a.overall - b.overall)
    .slice(0, 3);
  return (
    <div className="edu">
      <nav>
        <div className="logo">
          <GraduationCap />
          EduIntel
        </div>
        {["My progress", "My scores", "Predicted marks"].map((name, i) => {
          const Icon = [LayoutDashboard, BookOpen, BrainCircuit][i];
          return (
            <SpecularButton
              key={name}
              className={tab === name ? "selected" : ""}
              onClick={() => set(name)}
            >
              <Icon />
              {name}
            </SpecularButton>
          );
        })}
        <SpecularButton
          className="logout"
          onClick={() =>
            api("logout", {})
              .then(() => location.reload())
              .catch((e) => err(e.message))
          }
        >
          <LogOut />
          Logout
        </SpecularButton>
      </nav>
      <div className="topline">
        Student portal <ChevronRight />
        <b>{tab}</b>
        <div className="account">
          <span className="avatar">{initials(s.name)}</span>
          {s.name}
        </div>
      </div>
      <div className="body" key={tab}>
        {error && <p role="alert">{error}</p>}
        <div className="heading">
          <div>
            <h1>
              {tab === "My progress" ? "Welcome, " + s.name.split(" ")[0] : tab}
            </h1>
            <small>
              {s.reg} / Section {s.section} / Semester {s.semester}
            </small>
          </div>
          <div className="actions">
            {tab !== "My progress" && (
              <SpecularButton
                className="outline"
                onClick={() => set("My progress")}
              >
                My progress
              </SpecularButton>
            )}
            {tab !== "My scores" && (
              <SpecularButton
                className="outline"
                onClick={() => set("My scores")}
              >
                View scores
              </SpecularButton>
            )}
            {tab !== "Predicted marks" && (
              <SpecularButton
                className="blue"
                onClick={() => set("Predicted marks")}
              >
                View prediction
              </SpecularButton>
            )}
          </div>
        </div>
        {tab === "My scores" ? (
          <Scores s={s} />
        ) : tab === "Predicted marks" ? (
          <Prediction s={s} />
        ) : (
          <>
            <MagicBento
              columns={4}
              gap={12}
              radius={20}
              rowHeight={158}
              enableBorderGlow
              enableSpotlight
              spotlightRadius={300}
              clickEffect
              intro
              items={[Trophy, BookOpen, ClipboardCheck, FileCheck2].map(
                (Icon, i) => {
                  const value = i ? s.values[i - 1] : s.overall;
                  const label = i ? exams[i - 1] : "Overall score";
                  return {
                    id: label,
                    content: (
                      <div className="metric">
                        <div className="metricTitle">
                          <Icon />
                          {label}
                        </div>
                        <strong>{pct(value)}</strong>
                        <div className="meter">
                          <i style={{ width: (value ?? 0) + "%" }} />
                        </div>
                      </div>
                    ),
                  };
                },
              )}
            />
            <div className="analytics">
              <Panel title="Section leaderboard" icon={Trophy}>
                <h2>
                  {rank
                    ? "Your rank is " + rank + " of " + s.ranked
                    : "Waiting for comparable scores"}
                </h2>
                <div className="places">
                  {s.leaderboard
                    .filter((r) => r.rank <= 3 || r.mine || r.rank === rank - 1)
                    .map((r) => (
                      <div key={r.rank} className={r.mine ? "mine" : ""}>
                        <b>#{r.rank}</b>
                        {r.name}
                        {r.mine ? " (you)" : ""}
                        <strong>{pct(r.overall)}</strong>
                      </div>
                    ))}
                </div>
                <small>
                  {ahead ? (
                    gap > 0 ? (
                      <>
                        You are{" "}
                        <b>
                          {gap < 0.05 ? "less than 0.1" : gap.toFixed(1)}{" "}
                          percentage points
                        </b>{" "}
                        behind {ahead.name} at #{ahead.rank}.
                      </>
                    ) : (
                      <>You are level with {ahead.name} on overall score.</>
                    )
                  ) : rank === 1 ? (
                    "You lead your section. Keep it up!"
                  ) : (
                    "Rankings use completed exams."
                  )}
                </small>
              </Panel>
              <Graph
                title="My performance trend"
                kind="line"
                data={s.values}
                icon={TrendingUp}
              />
            </div>
            <Panel title="Areas for improvement" icon={BrainCircuit}>
              {!focus.length && (
                <p>
                  Study suggestions will appear after your first graded exam.
                </p>
              )}
              <div className="study">
                {focus.map((r, i) => {
                  const v = r.values.filter((x) => x != null),
                    delta = v.at(-1) - v.at(-2);
                  return (
                    <div key={r.code}>
                      <small>
                        {["Start here", "Next priority", "Keep practicing"][i]}{" "}
                        / {pct(r.overall)}
                      </small>
                      <h3>{r.name}</h3>
                      {delta < 0
                        ? "Your score dropped " +
                          Math.abs(delta).toFixed(1) +
                          " percentage points. Rework missed questions and write down why each answer went wrong."
                        : i === 0
                          ? "Review the last paper, redo three missed questions without notes, then retry them in two days."
                          : i === 1
                            ? "Try a timed practice set. Check each answer and revise the topic that took the longest."
                            : "Explain a difficult concept from memory, then check your notes for gaps."}
                    </div>
                  );
                })}
              </div>
            </Panel>
          </>
        )}
      </div>
    </div>
  );
}
