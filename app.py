"""
ResolveX – Transparent Digital Grievance Redressal System
Flask backend with SQLite, AI-powered analysis, and full CRUD operations.
"""

import sqlite3
import uuid
import re
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, url_for


app = Flask(__name__)
DB_PATH = "grievance.db"
# ─── Priority keyword rules ──────────────────────────────────────────────────

HIGH_KEYWORDS = [
    "fire", "smoke", "electrical", "shock", "hazard", "accident", "injury",
    "violence", "threat", "assault", "security", "emergency", "urgent",
    "danger", "flood", "gas", "explosion", "break-in", "theft", "attack"
]
MEDIUM_KEYWORDS = [
    "water", "leakage", "leak", "internet", "wifi", "network", "hostel",
    "toilet", "bathroom", "light", "fan", "ac", "air conditioning", "lift",
    "elevator", "parking", "canteen", "food", "noise", "smell", "dirty"
]

CATEGORY_RULES = {
    "Infrastructure": ["water", "leakage", "light", "fan", "ac", "lift", "elevator", "electrical", "building", "maintenance", "repair"],
    "Security": ["fire", "smoke", "security", "threat", "assault", "violence", "theft", "break-in", "attack", "danger"],
    "IT/Network": ["internet", "wifi", "network", "computer", "system", "software", "hardware", "email", "access"],
    "Hostel": ["hostel", "room", "dormitory", "warden", "bed", "mess", "laundry", "bathroom", "toilet"],
    "Academic": ["exam", "grade", "marks", "teacher", "faculty", "lecture", "assignment", "result", "course", "syllabus"],
    "Administration": ["fee", "fees", "certificate", "document", "id card", "id", "admission", "registration", "scholarship"],
    "Canteen": ["food", "canteen", "cafeteria", "meal", "lunch", "dinner", "breakfast", "water bottle"],
    "General": []
}

ACTION_MAP = {
    "Infrastructure": "Assign maintenance team; inspect and resolve within 48 hours.",
    "Security": "Alert security officer immediately; file incident report.",
    "IT/Network": "Escalate to IT helpdesk; diagnose and restore service.",
    "Hostel": "Notify hostel warden; conduct room inspection.",
    "Academic": "Forward to Head of Department for review and response.",
    "Administration": "Route to registrar's office; provide status update within 3 working days.",
    "Canteen": "Notify canteen supervisor; conduct quality inspection.",
    "General": "Route to appropriate department; respond within 5 working days."
}

# ─── DB helpers ──────────────────────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Create tables if they don't exist."""
    with get_db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS complaints (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                complaint_id TEXT UNIQUE NOT NULL,
                name        TEXT NOT NULL,
                email       TEXT NOT NULL,
                department  TEXT NOT NULL,
                category    TEXT NOT NULL,
                title       TEXT NOT NULL,
                description TEXT NOT NULL,
                priority    TEXT NOT NULL DEFAULT 'Low',
                status      TEXT NOT NULL DEFAULT 'Submitted',
                ai_summary  TEXT,
                ai_category TEXT,
                ai_action   TEXT,
                created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at  DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS status_history (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                complaint_id TEXT NOT NULL,
                old_status   TEXT,
                new_status   TEXT NOT NULL,
                changed_at   DATETIME DEFAULT CURRENT_TIMESTAMP
            );
        """)

# ─── AI / NLP helpers ────────────────────────────────────────────────────────

def classify_priority(text: str) -> str:
    t = text.lower()
    if any(k in t for k in HIGH_KEYWORDS):
        return "High"
    if any(k in t for k in MEDIUM_KEYWORDS):
        return "Medium"
    return "Low"

def detect_category(text: str) -> str:
    t = text.lower()
    scores = {}
    for cat, keywords in CATEGORY_RULES.items():
        scores[cat] = sum(1 for k in keywords if k in t)
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "General"

def summarize(title: str, description: str) -> str:
    words = description.split()
    snippet = " ".join(words[:25]) + ("…" if len(words) > 25 else "")
    return f"Complaint titled '{title}': {snippet}"

def ai_analyze(title: str, description: str, dept: str):
    combined = f"{title} {description}"
    priority = classify_priority(combined)
    category = detect_category(combined)
    summary  = summarize(title, description)
    action   = ACTION_MAP.get(category, ACTION_MAP["General"])
    return priority, category, summary, action

def generate_complaint_id() -> str:
    ts = datetime.now().strftime("%Y%m")
    uid = uuid.uuid4().hex[:6].upper()
    return f"RX-{ts}-{uid}"

# ─── Routes ──────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/track")
def track():
    return render_template("track.html")

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")

@app.route("/admin")
def admin():
    return render_template("admin.html")

@app.route("/login", methods=["POST"])
def login():

    reg_no = request.form["reg_no"]
    password = request.form["password"]

    if reg_no and password:
        session["user"] = reg_no
        return redirect("/dashboard")

    return "Invalid Login"

# ── Submit complaint ─────────────────────────────────────────────────────────

@app.route("/api/submit", methods=["POST"])
def submit_complaint():
    data = request.get_json()
    required = ["name", "email", "department", "category", "title", "description"]
    for field in required:
        if not data.get(field, "").strip():
            return jsonify({"success": False, "error": f"Field '{field}' is required."}), 400

    cid = generate_complaint_id()
    priority, ai_cat, ai_summary, ai_action = ai_analyze(
        data["title"], data["description"], data["department"]
    )

    with get_db() as conn:
        conn.execute("""
            INSERT INTO complaints
              (complaint_id, name, email, department, category, title, description,
               priority, status, ai_summary, ai_category, ai_action)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            cid, data["name"].strip(), data["email"].strip(),
            data["department"].strip(), data["category"].strip(),
            data["title"].strip(), data["description"].strip(),
            priority, "Submitted", ai_summary, ai_cat, ai_action
        ))
        conn.execute("""
            INSERT INTO status_history (complaint_id, old_status, new_status)
            VALUES (?, NULL, 'Submitted')
        """, (cid,))

    return jsonify({
        "success": True,
        "complaint_id": cid,
        "priority": priority,
        "ai_summary": ai_summary,
        "ai_category": ai_cat,
        "ai_action": ai_action
    })

# ── Track complaint ──────────────────────────────────────────────────────────

@app.route("/api/track/<complaint_id>")
def track_complaint(complaint_id):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM complaints WHERE complaint_id = ?", (complaint_id.upper(),)
        ).fetchone()
        if not row:
            return jsonify({"success": False, "error": "Complaint not found."}), 404
        history = conn.execute(
            "SELECT * FROM status_history WHERE complaint_id = ? ORDER BY changed_at",
            (complaint_id.upper(),)
        ).fetchall()
    return jsonify({
        "success": True,
        "complaint": dict(row),
        "history": [dict(h) for h in history]
    })

# ── Admin: list complaints ────────────────────────────────────────────────────

@app.route("/api/complaints")
def list_complaints():
    filters  = []
    params   = []
    search   = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()
    status   = request.args.get("status", "").strip()
    priority = request.args.get("priority", "").strip()
    sort     = request.args.get("sort", "created_at")
    order    = "DESC" if request.args.get("order", "desc") == "desc" else "ASC"

    safe_sort = sort if sort in ("created_at", "priority", "status", "category") else "created_at"

    if search:
        filters.append("(complaint_id LIKE ? OR name LIKE ? OR title LIKE ?)")
        params += [f"%{search}%", f"%{search}%", f"%{search}%"]
    if category:
        filters.append("category = ?"); params.append(category)
    if status:
        filters.append("status = ?"); params.append(status)
    if priority:
        filters.append("priority = ?"); params.append(priority)

    where = ("WHERE " + " AND ".join(filters)) if filters else ""
    query = f"SELECT * FROM complaints {where} ORDER BY {safe_sort} {order}"

    with get_db() as conn:
        rows = conn.execute(query, params).fetchall()
    return jsonify({"success": True, "complaints": [dict(r) for r in rows]})

# ── Admin: update status ─────────────────────────────────────────────────────

@app.route("/api/update_status", methods=["POST"])
def update_status():
    data = request.get_json()
    cid    = data.get("complaint_id", "").strip().upper()
    status = data.get("status", "").strip()
    valid  = ["Submitted", "Under Review", "In Progress", "Resolved"]
    if status not in valid:
        return jsonify({"success": False, "error": "Invalid status."}), 400

    with get_db() as conn:
        row = conn.execute(
            "SELECT status FROM complaints WHERE complaint_id = ?", (cid,)
        ).fetchone()
        if not row:
            return jsonify({"success": False, "error": "Complaint not found."}), 404
        old_status = row["status"]
        conn.execute(
            "UPDATE complaints SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE complaint_id = ?",
            (status, cid)
        )
        conn.execute(
            "INSERT INTO status_history (complaint_id, old_status, new_status) VALUES (?,?,?)",
            (cid, old_status, status)
        )
    return jsonify({"success": True})

# ── Analytics ────────────────────────────────────────────────────────────────

@app.route("/api/analytics")
def analytics():
    with get_db() as conn:
        total     = conn.execute("SELECT COUNT(*) FROM complaints").fetchone()[0]
        pending   = conn.execute("SELECT COUNT(*) FROM complaints WHERE status != 'Resolved'").fetchone()[0]
        resolved  = conn.execute("SELECT COUNT(*) FROM complaints WHERE status = 'Resolved'").fetchone()[0]
        high      = conn.execute("SELECT COUNT(*) FROM complaints WHERE priority = 'High'").fetchone()[0]

        by_cat    = conn.execute(
            "SELECT category, COUNT(*) as cnt FROM complaints GROUP BY category"
        ).fetchall()
        by_status = conn.execute(
            "SELECT status, COUNT(*) as cnt FROM complaints GROUP BY status"
        ).fetchall()
        by_pri    = conn.execute(
            "SELECT priority, COUNT(*) as cnt FROM complaints GROUP BY priority"
        ).fetchall()
        by_dept   = conn.execute(
            "SELECT department, COUNT(*) as cnt FROM complaints GROUP BY department ORDER BY cnt DESC LIMIT 8"
        ).fetchall()

    return jsonify({
        "total": total, "pending": pending, "resolved": resolved, "high": high,
        "by_category": [dict(r) for r in by_cat],
        "by_status":   [dict(r) for r in by_status],
        "by_priority": [dict(r) for r in by_pri],
        "by_dept":     [dict(r) for r in by_dept],
    })

# ─── Entry point ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    init_db()
    # No demo/seed data — the database only ever stores complaints that
    # are actually raised through the /api/submit endpoint.
    app.run(debug=True, port=5000)


from flask import Flask, render_template, request, redirect, session

app = Flask(__name__)
app.secret_key = "resolvex"
