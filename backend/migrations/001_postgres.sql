
CREATE TABLE users (
	email VARCHAR(254) NOT NULL, 
	password VARCHAR(200) NOT NULL, 
	role VARCHAR(200) NOT NULL, 
	active BOOLEAN, 
	id SERIAL NOT NULL, 
	created FLOAT NOT NULL, 
	updated FLOAT, 
	PRIMARY KEY (id), 
	UNIQUE (email)
)

;

CREATE TABLE classes (
	year VARCHAR(200) NOT NULL, 
	department VARCHAR(200) NOT NULL, 
	programme VARCHAR(200) NOT NULL, 
	semester VARCHAR(200) NOT NULL, 
	label VARCHAR(200) NOT NULL, 
	section VARCHAR(200) NOT NULL, 
	policy JSON NOT NULL, 
	revision INTEGER NOT NULL, 
	id SERIAL NOT NULL, 
	created FLOAT NOT NULL, 
	updated FLOAT, 
	PRIMARY KEY (id), 
	UNIQUE (year, department, programme, semester, label, section)
)

;

CREATE TABLE tokens (
	uid INTEGER NOT NULL, 
	digest VARCHAR(64), 
	kind VARCHAR(200) NOT NULL, 
	expires FLOAT, 
	id SERIAL NOT NULL, 
	created FLOAT NOT NULL, 
	updated FLOAT, 
	PRIMARY KEY (id), 
	FOREIGN KEY(uid) REFERENCES users (id), 
	UNIQUE (digest)
)

;
CREATE INDEX ix_tokens_uid ON tokens (uid);

CREATE TABLE audit (
	uid INTEGER, 
	action VARCHAR(200) NOT NULL, 
	cid INTEGER, 
	id SERIAL NOT NULL, 
	created FLOAT NOT NULL, 
	updated FLOAT, 
	PRIMARY KEY (id), 
	FOREIGN KEY(uid) REFERENCES users (id)
)

;
CREATE INDEX ix_audit_uid ON audit (uid);
CREATE INDEX ix_audit_cid ON audit (cid);

CREATE TABLE assignments (
	uid INTEGER NOT NULL, 
	cid INTEGER NOT NULL, 
	id SERIAL NOT NULL, 
	created FLOAT NOT NULL, 
	updated FLOAT, 
	PRIMARY KEY (id), 
	UNIQUE (uid, cid), 
	FOREIGN KEY(uid) REFERENCES users (id), 
	FOREIGN KEY(cid) REFERENCES classes (id)
)

;
CREATE INDEX ix_assignments_uid ON assignments (uid);
CREATE INDEX ix_assignments_cid ON assignments (cid);

CREATE TABLE students (
	reg VARCHAR(200) NOT NULL, 
	name VARCHAR(200) NOT NULL, 
	manual BOOLEAN, 
	cid INTEGER NOT NULL, 
	id SERIAL NOT NULL, 
	created FLOAT NOT NULL, 
	updated FLOAT, 
	PRIMARY KEY (id), 
	UNIQUE (cid, reg), 
	FOREIGN KEY(cid) REFERENCES classes (id)
)

;
CREATE INDEX ix_students_cid ON students (cid);

CREATE TABLE subjects (
	code VARCHAR(200) NOT NULL, 
	subject VARCHAR(200) NOT NULL, 
	manual BOOLEAN, 
	cid INTEGER NOT NULL, 
	id SERIAL NOT NULL, 
	created FLOAT NOT NULL, 
	updated FLOAT, 
	PRIMARY KEY (id), 
	UNIQUE (cid, code), 
	FOREIGN KEY(cid) REFERENCES classes (id)
)

;
CREATE INDEX ix_subjects_cid ON subjects (cid);

CREATE TABLE imports (
	uid INTEGER NOT NULL, 
	filename VARCHAR(200) NOT NULL, 
	count INTEGER, 
	reversed BOOLEAN, 
	cid INTEGER NOT NULL, 
	id SERIAL NOT NULL, 
	created FLOAT NOT NULL, 
	updated FLOAT, 
	PRIMARY KEY (id), 
	FOREIGN KEY(uid) REFERENCES users (id), 
	FOREIGN KEY(cid) REFERENCES classes (id)
)

;
CREATE INDEX ix_imports_uid ON imports (uid);
CREATE INDEX ix_imports_cid ON imports (cid);

CREATE TABLE models (
	info JSON, 
	active BOOLEAN, 
	cid INTEGER NOT NULL, 
	id SERIAL NOT NULL, 
	created FLOAT NOT NULL, 
	updated FLOAT, 
	PRIMARY KEY (id), 
	FOREIGN KEY(cid) REFERENCES classes (id)
)

;
CREATE INDEX ix_models_cid ON models (cid);

CREATE TABLE notifications (
	uid INTEGER NOT NULL, 
	key VARCHAR(200) NOT NULL, 
	state VARCHAR(200) NOT NULL, 
	cid INTEGER NOT NULL, 
	id SERIAL NOT NULL, 
	created FLOAT NOT NULL, 
	updated FLOAT, 
	PRIMARY KEY (id), 
	UNIQUE (cid, uid, key), 
	FOREIGN KEY(uid) REFERENCES users (id), 
	FOREIGN KEY(cid) REFERENCES classes (id)
)

;
CREATE INDEX ix_notifications_cid ON notifications (cid);
CREATE INDEX ix_notifications_uid ON notifications (uid);

CREATE TABLE results (
	batch INTEGER NOT NULL, 
	sid INTEGER NOT NULL, 
	sub INTEGER NOT NULL, 
	exam INTEGER NOT NULL, 
	score FLOAT, 
	maximum FLOAT NOT NULL, 
	absent BOOLEAN, 
	date VARCHAR, 
	attendance FLOAT, 
	extras JSON, 
	row INTEGER, 
	cid INTEGER NOT NULL, 
	id SERIAL NOT NULL, 
	created FLOAT NOT NULL, 
	updated FLOAT, 
	PRIMARY KEY (id), 
	UNIQUE (sid, sub, exam), 
	FOREIGN KEY(batch) REFERENCES imports (id), 
	FOREIGN KEY(sid) REFERENCES students (id), 
	FOREIGN KEY(sub) REFERENCES subjects (id), 
	FOREIGN KEY(cid) REFERENCES classes (id)
)

;
CREATE INDEX ix_results_sub ON results (sub);
CREATE INDEX ix_results_cid ON results (cid);
CREATE INDEX ix_results_sid ON results (sid);
CREATE INDEX ix_results_batch ON results (batch);

CREATE TABLE predictions (
	sid INTEGER NOT NULL, 
	sub INTEGER NOT NULL, 
	exam INTEGER, 
	info JSON, 
	actual FLOAT, 
	error FLOAT, 
	valid BOOLEAN, 
	cid INTEGER NOT NULL, 
	id SERIAL NOT NULL, 
	created FLOAT NOT NULL, 
	updated FLOAT, 
	PRIMARY KEY (id), 
	FOREIGN KEY(sid) REFERENCES students (id), 
	FOREIGN KEY(sub) REFERENCES subjects (id), 
	FOREIGN KEY(cid) REFERENCES classes (id)
)

;
CREATE INDEX ix_predictions_cid ON predictions (cid);
CREATE INDEX ix_predictions_sid ON predictions (sid);
CREATE INDEX ix_predictions_sub ON predictions (sub);

CREATE TABLE interventions (
	sid INTEGER NOT NULL, 
	sub INTEGER NOT NULL, 
	owner INTEGER NOT NULL, 
	goal VARCHAR(200) NOT NULL, 
	due VARCHAR(200) NOT NULL, 
	status VARCHAR(200) NOT NULL, 
	history JSON, 
	before FLOAT, 
	through INTEGER, 
	cid INTEGER NOT NULL, 
	id SERIAL NOT NULL, 
	created FLOAT NOT NULL, 
	updated FLOAT, 
	PRIMARY KEY (id), 
	FOREIGN KEY(sid) REFERENCES students (id), 
	FOREIGN KEY(sub) REFERENCES subjects (id), 
	FOREIGN KEY(owner) REFERENCES users (id), 
	FOREIGN KEY(cid) REFERENCES classes (id)
)

;
CREATE INDEX ix_interventions_sid ON interventions (sid);
CREATE INDEX ix_interventions_owner ON interventions (owner);
CREATE INDEX ix_interventions_sub ON interventions (sub);
CREATE INDEX ix_interventions_cid ON interventions (cid);