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
    query="""SELECT count(*) FILTER(WHERE created_at>now()-interval '1 hour'),count(*)
        FROM decisions
        WHERE record->>'customer_id'=%s AND created_at>now()-interval '24 hours'"""
    
    with psycopg.connect() as con:
        con.execute(TABLE)
        return con.execute(query,(customer_id,)).fetchone()
REVIEWS="""CREATE TABLE IF NOT EXISTS reviews( 
      decision_id TEXT PRIMARY KEY REFERENCES decisions(id),reviewer_id TEXT NOT NULL,
      action TEXT NOT NULL,reason TEXT NOT NULL,new_limit NUMERIC,
      created_at TIMESTAMPTZ DEFAULT now())"""

def save_review(decision_id,review):
    query="""INSERT INTO reviews(decision_id,reviewer_id,action,reason,new_limit)
        VALUES(%(decision_id)s,%(reviewer_id)s,%(action)s,%(reason)s,%(new_limit)s)
        ON CONFLICT DO NOTHING"""

    with psycopg.connect() as conn:
        conn.execute(TABLE)
        conn.execute(REVIEWS)
        return conn.execute(query,review | {"decision_id":decision_id}).rowcount==1

def list_decisions(status,pending,limit):
    query= """ SELECT d.id,d.created_at,d.record,r.action
          FROM decisions d LEFT JOIN reviews r ON r.decision_id = d.id
	    WHERE (%(status)s::text IS NULL OR d.record->>'decision'=%(status)s)
		AND (NOT %(pending)s OR r.decision_id IS NULL)
	    ORDER BY d.created_at DESC LIMIT %(limit)s"""
     
    with psycopg.connect() as con:
        con.execute(TABLE)
        con.execute(REVIEWS)
        rows=con.execute(query,{"status":status,"pending":pending,"limit":limit}).fetchall()
    return [record | {'decision_id':i,"created_at":t,"review":a}for i,t,record, a in rows]
