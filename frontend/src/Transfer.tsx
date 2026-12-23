import SpecularButton from "./SpecularButton";
import { useState as state } from "react";
import { Download, Upload } from "lucide-react";
export default function Transfer({ me, section, api, saved }) {
  const classes = me.classes.filter(
    (g) =>
      !section ||
      g.section.replace(/^section\s+/i, "").toUpperCase() === section,
  );
  const [id, choose] = state(classes[0]?.id),
    [file, pick] = state<File>(),
    [preview, set] = state<any>(),
    [mapping, map] = state({}),
    [busy, wait] = state(false),
    [error, err] = state(""),
    [dirty, change] = state(false);
  async function validate(file, confirm = "") {
    if (!file || busy) return;
    const form = new FormData();
    form.append("file", file);
    form.append("mapping", JSON.stringify(mapping));
    form.append("confirm", confirm);
    wait(true);
    err("");
    try {
      const data = await api(id + "/academic-import", form);
      if (confirm) saved(data.saved);
      else {
        set(data);
        map(data.mapping);
        change(false);
      }
    } catch (e: any) {
      err(e.message);
      change(true);
    } finally {
      wait(false);
    }
  }
  return (
    <div className="panel transfer">
      <h2>
        <Upload />
        Import Data
      </h2>
      <p>
        Use one row per student and subject. Upload one class and semester at a
        time. Leave missing results blank or enter AB for an absence.
      </p>
      {me.demo && (
        <p>Shared demo · Use only existing fictional students and subjects.</p>
      )}
      <div className="actions">
        {["xlsx", "csv"].map((f) => (
          <a key={f} href={"/api/academic/file/" + f + "?template=true"}>
            <Download />
            {f === "csv" ? "CSV" : "Excel"} template
          </a>
        ))}
      </div>
      {me.role === "Advisor" ? (
        <p>Read-only access</p>
      ) : !id ? (
        <p>No assigned class in this section.</p>
      ) : (
        <>
          <label>
            Destination class
            <select
              disabled={busy}
              value={id}
              onChange={(e) => {
                choose(+e.target.value);
                change(true);
              }}
            >
              {classes.map((g) => (
                <option key={g.id} value={g.id}>
                  {g.department} · {g.label} · {g.year} · Section {g.section} ·
                  Semester {g.semester}
                </option>
              ))}
            </select>
          </label>
          <label>
            Excel or CSV file
            <input
              disabled={busy}
              type="file"
              accept=".csv,.xlsx"
              onChange={(e) => {
                pick(e.target.files?.[0]);
                set(null);
                map({});
                err("");
              }}
            />
          </label>
          {preview && (
            <>
              <h2>Map columns</h2>
              <div className="details">
                {preview.headers.map((h) => (
                  <label key={h}>
                    {h}
                    <select
                      disabled={busy}
                      value={mapping[h]}
                      onChange={(e) => {
                        map({ ...mapping, [h]: e.target.value });
                        change(true);
                      }}
                    >
                      <option value="">Skip</option>
                      {preview.fields.map((x) => (
                        <option key={x}>{x}</option>
                      ))}
                    </select>
                  </label>
                ))}
              </div>
              <h2>Preview · first {preview.sample.length} rows</h2>
              <div className="overflow">
                <table>
                  <thead>
                    <tr>
                      {preview.headers.map((h) => (
                        <th key={h}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {preview.sample.map((r, i) => (
                      <tr key={i}>
                        {r.map((x, j) => (
                          <td key={j}>{x}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {!dirty && (
                <>
                  <b>
                    {preview.students} students · {preview.count} results
                  </b>
                  {preview.errors.length > 0 && (
                    <div role="alert">
                      {preview.errors.map((x, i) => (
                        <div key={i}>{x}</div>
                      ))}
                    </div>
                  )}
                  {preview.warnings.length > 0 && (
                    <details>
                      <summary>Review skipped or missing marks</summary>
                      {preview.warnings.map((x, i) => (
                        <div key={i}>{x}</div>
                      ))}
                    </details>
                  )}
                </>
              )}
            </>
          )}
          {error && <p role="alert">{error}</p>}
          <div className="actions">
            <SpecularButton
              className="outline"
              disabled={busy || !file}
              onClick={() => validate(file)}
            >
              {busy
                ? "Working…"
                : preview
                  ? "Validate records"
                  : "Preview records"}
            </SpecularButton>
            {preview && (
              <SpecularButton
                className="blue"
                disabled={busy || dirty || preview.errors.length > 0}
                onClick={() => validate(file, preview.token)}
              >
                Confirm Import
              </SpecularButton>
            )}
          </div>
        </>
      )}
    </div>
  );
}
