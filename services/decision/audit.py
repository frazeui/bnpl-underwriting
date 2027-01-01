import json
import uuid

import psycopg

TABLE="""CREATE TABLE IF NOT EXISTS decisions (
    id TEXT PRIMARY KEY, created_at TIMESTAMPTZ DEFAULT now(),record JSONB)"""

def save(record):
    decision_id=str(uuid.uuid4())
    
    with psycopg.connect() as con:
        con.execute(TABLE)
        con.execute("INSERT INTO decisions (id,record) VALUES(%s, %s::jsonb)",
                    (decision_id,json.dumps(record,default=str)))
    
    return decision_id

def load(decision_id):
    with psycopg.connect() as con:
        con.execute(TABLE)
        row=con.execute("SELECT record FROM decisions WHERE id=%s",(decision_id,)).fetchone()
    return row[0] if row else None

def recent_customer(customer_id):
    query="""SELECT count(*) FILTER(WHERE created_at>now()-interval '1_hour'),count(*)
        FROM decisions
        WHERE record->>'customer_id'=%s AND created_at>now()-interval '24_hours'"""
    
    with psycopg.connect() as con:
        con.execute(TABLE)
        return con.execute(query,(customer_id,)).fetchone()