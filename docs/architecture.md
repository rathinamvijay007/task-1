# Student workflow

React in frontend/src/main.tsx renders a single sequence with contextual back controls. The roster endpoint returns identity information only. Clicking a row shows biodata. backend/individual.py joins results and subjects for the authorized student and class only. A single summary function computes normalized statistics, exam comparisons, damped projections and risk for the selected records. Current data uses the complete updated history. Prior selections use only checked exams. The same summary drives reports and hypothetical comparisons. What-if scenarios use in-memory rows and never commit them.

Manual records travel as CSV through the shared ingestion engine. Parsing, validation and confirmation use backend/ingest.py and backend/services.py. Users preview every batch before committing. The original class management APIs remain available outside the teacher UI. SQLite is the default and the synthetic demo uses a separate file. The JWT session and database are verified before each request. See the migration and security notes before deployment.

Only submitted statistics questions go through backend/chatbot_routes.py. See gemini_integration.md. All numerical results come from Python.
