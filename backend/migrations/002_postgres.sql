
CREATE TABLE biographies (
	sid INTEGER NOT NULL, 
	info JSON NOT NULL, 
	cid INTEGER NOT NULL, 
	id SERIAL NOT NULL, 
	created FLOAT NOT NULL, 
	updated FLOAT, 
	PRIMARY KEY (id), 
	UNIQUE (sid), 
	FOREIGN KEY(sid) REFERENCES students (id), 
	FOREIGN KEY(cid) REFERENCES classes (id)
)

;
CREATE INDEX ix_biographies_cid ON biographies (cid);
CREATE INDEX ix_biographies_sid ON biographies (sid);

CREATE TABLE workspace_history (
	uid INTEGER NOT NULL, 
	kind VARCHAR(200) NOT NULL, 
	info JSON NOT NULL, 
	cid INTEGER NOT NULL, 
	id SERIAL NOT NULL, 
	created FLOAT NOT NULL, 
	updated FLOAT, 
	PRIMARY KEY (id), 
	FOREIGN KEY(uid) REFERENCES users (id), 
	FOREIGN KEY(cid) REFERENCES classes (id)
)

;
CREATE INDEX ix_workspace_history_cid ON workspace_history (cid);
CREATE INDEX ix_workspace_history_uid ON workspace_history (uid);