-- Standard FreeRADIUS SQL schema (PostgreSQL), the subset this project's
-- integrations/radius/provisioner.py reads/writes. Not auto-run by the postgres image
-- (lives under a subdirectory so docker-entrypoint-initdb.d skips it) — loaded explicitly
-- by ../01-radius-db.sh into the dedicated `radius` database.

CREATE TABLE radcheck (
    id SERIAL PRIMARY KEY,
    username VARCHAR(64) NOT NULL DEFAULT '',
    attribute VARCHAR(64) NOT NULL DEFAULT '',
    op VARCHAR(2) NOT NULL DEFAULT '==',
    value VARCHAR(253) NOT NULL DEFAULT ''
);
CREATE INDEX radcheck_username ON radcheck (username, attribute);

CREATE TABLE radreply (
    id SERIAL PRIMARY KEY,
    username VARCHAR(64) NOT NULL DEFAULT '',
    attribute VARCHAR(64) NOT NULL DEFAULT '',
    op VARCHAR(2) NOT NULL DEFAULT '=',
    value VARCHAR(253) NOT NULL DEFAULT ''
);
CREATE INDEX radreply_username ON radreply (username, attribute);

CREATE TABLE radgroupcheck (
    id SERIAL PRIMARY KEY,
    groupname VARCHAR(64) NOT NULL DEFAULT '',
    attribute VARCHAR(64) NOT NULL DEFAULT '',
    op VARCHAR(2) NOT NULL DEFAULT '==',
    value VARCHAR(253) NOT NULL DEFAULT ''
);
CREATE INDEX radgroupcheck_groupname ON radgroupcheck (groupname, attribute);

CREATE TABLE radgroupreply (
    id SERIAL PRIMARY KEY,
    groupname VARCHAR(64) NOT NULL DEFAULT '',
    attribute VARCHAR(64) NOT NULL DEFAULT '',
    op VARCHAR(2) NOT NULL DEFAULT '=',
    value VARCHAR(253) NOT NULL DEFAULT ''
);
CREATE INDEX radgroupreply_groupname ON radgroupreply (groupname, attribute);

CREATE TABLE radusergroup (
    id SERIAL PRIMARY KEY,
    username VARCHAR(64) NOT NULL DEFAULT '',
    groupname VARCHAR(64) NOT NULL DEFAULT '',
    priority INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX radusergroup_username ON radusergroup (username);

CREATE TABLE radacct (
    radacctid BIGSERIAL PRIMARY KEY,
    acctsessionid VARCHAR(64) NOT NULL DEFAULT '',
    acctuniqueid VARCHAR(32) NOT NULL DEFAULT '' UNIQUE,
    username VARCHAR(64) NOT NULL DEFAULT '',
    nasipaddress INET NOT NULL,
    acctstarttime TIMESTAMP WITH TIME ZONE,
    acctupdatetime TIMESTAMP WITH TIME ZONE,
    acctstoptime TIMESTAMP WITH TIME ZONE,
    acctsessiontime BIGINT,
    acctinputoctets BIGINT,
    acctoutputoctets BIGINT,
    callingstationid VARCHAR(50) NOT NULL DEFAULT '',
    acctterminatecause VARCHAR(32) NOT NULL DEFAULT '',
    framedipaddress INET
);
CREATE INDEX radacct_username ON radacct (username);
CREATE INDEX radacct_nasipaddress ON radacct (nasipaddress);
CREATE INDEX radacct_starttime ON radacct (acctstarttime);
CREATE INDEX radacct_open ON radacct (acctstoptime) WHERE acctstoptime IS NULL;

CREATE TABLE radpostauth (
    id BIGSERIAL PRIMARY KEY,
    username VARCHAR(64) NOT NULL DEFAULT '',
    pass VARCHAR(64) NOT NULL DEFAULT '',
    reply VARCHAR(32) NOT NULL DEFAULT '',
    authdate TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);
CREATE INDEX radpostauth_username ON radpostauth (username);

CREATE TABLE nas (
    id SERIAL PRIMARY KEY,
    nasname VARCHAR(128) NOT NULL,
    shortname VARCHAR(32) NOT NULL,
    type VARCHAR(30) NOT NULL DEFAULT 'other',
    secret VARCHAR(60) NOT NULL DEFAULT 'secret',
    description VARCHAR(200)
);

-- PRD §7 roadmap: "suspended group (Auth-Type Reject)" — any connection whose status is
-- `suspended` is assigned this radusergroup by integrations/radius/provisioner.py
-- (SUSPENDED_GROUP), and FreeRADIUS must then reject authentication outright.
INSERT INTO radgroupcheck (groupname, attribute, op, value)
VALUES ('suspended', 'Auth-Type', ':=', 'Reject');

-- Plan-named groups (one per active Plan, e.g. "5 Mbps Home") are created on demand by
-- `radusergroup` inserts when a connection is provisioned; their Mikrotik-Rate-Limit is
-- synced into radgroupreply by `manage.py sync_radius_plan_groups` (backend/apps/plans/
-- management/commands/) — no static seed needed here since plans are managed in the app.
