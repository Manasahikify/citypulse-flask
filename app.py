import sqlite3
import os
from flask import Flask, render_template, redirect, url_for

app = Flask(__name__)

DB = "citypulse.db"

DEMO_ISSUES = [
    {"id":"ext1","type":"pothole","lat":12.97,"lon":77.59,"depth":0.25,"reports":1,"time":"2025-06-01T10:00:00"},
    {"id":"ext2","type":"water_outage","lat":12.98,"lon":77.58,"reports":7,"time":"2025-06-01T11:00:00"},
    {"id":"ext3","type":"streetlight","lat":12.96,"lon":77.60,"reports":2,"time":"2025-06-02T20:00:00"},
    {"id":"ext4","type":"pothole","lat":12.99,"lon":77.61,"depth":0.1,"reports":6,"time":"2025-06-02T09:00:00"},
]

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS issues (
        id TEXT PRIMARY KEY,
        type TEXT,
        lat REAL,
        lon REAL,
        depth REAL,
        reports INTEGER,
        timestamp TEXT,
        severity TEXT
    )
    """)
    conn.commit()
    conn.close()

def severity_rule(issue):
    t = issue.get("type")
    reports = issue.get("reports",0)
    depth = issue.get("depth",0)
    if t == "pothole" and depth and depth > 0.2:
        return "high"
    if reports >= 5:
        return "medium"
    if t == "water_outage" and reports >= 3:
        return "medium"
    return "low"

def upsert_issue(issue):
    conn = get_db()
    c = conn.cursor()
    c.execute("""
    INSERT OR REPLACE INTO issues
    (id,type,lat,lon,depth,reports,timestamp,severity)
    VALUES (?,?,?,?,?,?,?,?)
    """, (
        issue.get("id"),
        issue.get("type"),
        issue.get("lat"),
        issue.get("lon"),
        issue.get("depth"),
        issue.get("reports",1),
        issue.get("time"),
        issue.get("severity")
    ))
    conn.commit()
    conn.close()

def get_summary():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT type, severity, COUNT(*) as count FROM issues GROUP BY type, severity")
    rows = c.fetchall()
    conn.close()
    return rows

def get_all_issues():
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT * FROM issues ORDER BY timestamp")
    rows = c.fetchall()
    conn.close()
    return rows

@app.route("/")
def index():
    issues = get_all_issues()
    summary = get_summary()
    return render_template("index.html", issues=issues, summary=summary)

@app.route("/ingest-demo")
def ingest_demo():
    # load demo issues and save to DB
    for item in DEMO_ISSUES:
        data = dict(item)
        data["severity"] = severity_rule(data)
        upsert_issue(data)
    return redirect(url_for("index"))

@app.route("/report")
def report():
    summary = get_summary()
    return render_template("report.html", summary=summary)

if __name__ == "__main__":
    # ensure DB exists before first request
    if not os.path.exists(DB):
        init_db()
    else:
        # just make sure table exists
        init_db()
    app.run(debug=True)
