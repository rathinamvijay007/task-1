# Individual student workflow implementation

The teacher interface now follows Login → Students → Student Biodata → Analyze Marks → Current or Previous Data → Statistical Analysis. The three dedicated pages provide What-If Analysis, Future Marks Prediction and Academic Risk Prediction. CSV and PDF downloads start at biodata. No dashboard, global navigation, sidebar or floating assistant remains in the teacher interface.

## Evidence

- React, TypeScript and Vite production build passed. The deferred ECharts bundle triggers a size warning.
- 14 pytest cases passed. These include authentication, class isolation, upload validation, mixed maxima, prediction bounds, an independently checked scenario (588 / 1050 points), unchanged stored scores after simulation, single-student CSV contents, PDF generation, assistant scope and provider failures.
- Four Playwright Chromium workflows passed. They exercise invalid login, demo roster, biodata, downloads, previous selection, rendered charts, all three dedicated pages, chat submission and manual, CSV and XLSX confirmation.
- The supplied fictional marks yield 54.3% across the two internals for CSE007 and a preliminary 42.9% next mean. These are reproducibility checks. They do not measure forecasting accuracy.
- Gemini configuration was detected without printing its value. This revision used mocked provider responses only. No live requests were made during verification.

## Limits and operating decisions

The public demo shares persisted fictional records. Use the original demo database only with synthetic data. New exams use sequential internal identifiers or Foundation Assessment. Manual records can be added in a single batch. Missing marks never contribute zero to averages. Existing results require authorized batch reversal before replacement. Current analysis includes earlier history. Previous analysis can omit exams. Forecasts require consecutive graded pairs. A future raw mark is available only with a configured maximum. The individual workflow groups the legacy highest risk tier into High. Support rules are unvalidated indicators. No confidence interval is claimed.

Existing administrative endpoints remain separate from the teacher interface. Browser checks used desktop Chromium. Full accessibility, mobile devices, concurrent load, Docker runtime, PostgreSQL runtime and institutional security review remain unverified. The assistant's topic and output screening cannot ensure perfect interpretation. No unresolved blocker for the local demonstration was identified.

See README.md for exact installation, execution and test commands.
