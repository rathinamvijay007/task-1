# Storage and import contract

The [initial PostgreSQL DDL](../backend/migrations/001_postgres.sql) shows columns, foreign keys, unique constraints and indexes. The [migration guide](../backend/migrations/README.md) describes startup. All records use integer identifiers and creation/update timestamps in Unix seconds.

- users contain a unique email, role, active flag and Argon2id hash. tokens store a digest, purpose and expiry. assignments link accounts to classes. audit records operator actions.
- classes hold the academic context and policy JSON. Students and subjects are unique per class by register number and code. Context is stored on the class rather than global department tables.
- imports identify the uploader, filename, time, result count and reversal. results identify the batch and input row. Each student, subject and exam combination is unique.
- predictions store method, input evidence, model reference, target, generation time and optional actual/error. Invalidated versions remain for provenance. models store training information, validation scores and linear coefficients.
- interventions store faculty, subject, student, target, dates, status, baseline and update history. notifications store individual acknowledgement and resolution against a derived key.

## Columns

Use reg, name, code and subject. Long format adds exam, score and maximum. The five-subject demo format uses DS, OOP, DBMS, DM and DLC columns with an implicit maximum of 100. The alternate wide format adds score1, score2 and so on with maximum1, maximum2 or a shared maximum. Templates use recognizable aliases. Use Foundation Assessment (stored as 0) and sequential internal numbers from 1 to 50. For another spreadsheet convention, map manually before confirmation. Text IDs are trimmed and uppercased. Numeric Excel cells cannot preserve lost leading zeroes.

AB and Absent are distinct from blank and from zero. Use percentages from 0 through 100 for attendance. Optional fields include date (ISO), assignment, practical, gpa, department, semester, section and year. Wide date1 and date2 are supported. Optional assignment, GPA and practical values are preserved without assuming a scoring scale. Do not upload formulas or external references. Exam scores must be numeric, finite, nonnegative and at most their positive maximum.
