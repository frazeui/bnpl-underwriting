import json
import sqlite3
import uuid
from contextlib import closing
from datetime import UTC, datetime


def _connect():
    con=sqlite3.connect("audit.db")
    con.execute("CREATE TABLE IF NOT EXISTS decisions (id TEXT PRIMARY KEY, created_at TEXT,record TEXT)")
    return con

def save(record):
    decision_id=str(uuid.uuid4())
    row=(decision_id,datetime.now(UTC).isoformat(),json.dumps(record,default=str))
    with closing(_connect()) as con,con:
        con.execute("INSERT INTO decisions VALUES(?,?,?)",row)
    
    return decision_id

def load(decision_id):
    with closing(_connect()) as con:
        row=con.execute("SELECT record FROM decisions WHERE id=?",(decision_id,)).fetchone()
    return json.loads(row[0]) if row else None