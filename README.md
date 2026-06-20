# ResolveX – Transparent Digital Grievance Redressal System

A hackathon-ready full-stack web application for managing complaints with AI-powered analysis, real-time tracking, and an analytics dashboard.

## Tech Stack
- **Backend:** Python Flask
- **Database:** SQLite (auto-created on first run)
- **Frontend:** HTML5, CSS3, Bootstrap 5, Chart.js, Bootstrap Icons

## Features
- 📋 Complaint submission with auto-generated Complaint IDs
- 🤖 AI-powered priority classification (High / Medium / Low)
- 🔍 Real-time status tracking with progress timeline
- 📊 Interactive analytics dashboard (pie + bar charts)
- ⚙️ Admin panel with filters, search, and status updates
- 🎨 Dark glassmorphism UI with responsive design

## Quick Start

```bash
# 1. Clone / unzip the project
cd resolvex

# 2. Create a virtual environment (recommended)
python -m venv venv
source venv/bin/activate        # macOS/Linux
# venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app
python app.py
```

Open **http://localhost:5000** in your browser.

## Project Structure
```
resolvex/
├── app.py              ← Flask backend, routes, AI logic
├── requirements.txt
├── grievance.db        ← SQLite DB (auto-created)
├── templates/
│   ├── index.html      ← Submit complaint
│   ├── track.html      ← Track by complaint ID
│   ├── dashboard.html  ← Analytics charts
│   └── admin.html      ← Admin panel
└── static/
    └── style.css       ← All styles
```

## Database Schema
```sql
complaints (
  id, complaint_id, name, email, department, category,
  title, description, priority, status,
  ai_summary, ai_category, ai_action,
  created_at, updated_at
)
status_history (
  id, complaint_id, old_status, new_status, changed_at
)
```

## API Endpoints
| Method | URL | Description |
|--------|-----|-------------|
| POST | `/api/submit` | Submit a new complaint |
| GET | `/api/track/<id>` | Get complaint details |
| GET | `/api/complaints` | List all (with filters) |
| POST | `/api/update_status` | Update complaint status |
| GET | `/api/analytics` | Aggregated analytics data |
# ResolveX
