# EventOS: College Event Management System
### Technical Project Portal & Internship Showcase (Infosys Springboard Virtual Internship)

---

## 🚀 Welcome to EventOS
**EventOS** is a comprehensive, production-ready campus event management system. It provides academic coordinators and students with a unified portal to organize, attend, and optimize event logistics, budgets, schedules, resources, and check-ins.

---

## 🎨 System Walkthrough & Feature Highlights

### 🛡️ 1. Role-Based Permissions & Isolation
The platform implements strict role-based authorization to separate participant-level access from coordinator control:
*   **Participant Logins:** Can browse active events, register, download ticket PDFs, configure HSL swatches/Dark Mode, and ask questions to the AI assistant. All vendor contacts, invoice ledgers, and venue allocations are hidden.
*   **Admin Logins:** Full access to create/clone events, review budgets, manage logistics resources, write supplier contracts, and check in attendees.

### 🤖 2. Hybrid AI Chatbot Assistant
*   Uses **`gemini-3.6-flash`** to analyze local database statistics (registrations, active events, attendee name, active page context) and answer user queries.
*   Includes a **zero-cost local fallback** offline matching system in python if the API key is not present or if connectivity fails.
*   Polished, glassmorphism UI with smooth GPU-accelerated transitions and interactive link parsing.

### 📊 3. Real-Time AI Insights Feed
*   Evaluates database states on the dashboard to warn about registration limits, budget overruns, and scheduling conflicts.
*   Insights are customized based on the user's role—budget alerts are automatically filtered out for participant accounts.

### 🎫 4. Shareable Event QR Codes & Check-Ins
*   **Promotional Share Modal:** Generate event registration flyers with client-side QR Codes using `QRious.js` to copy urls or download PNG files.
*   **Webcam Scanner Check-In:** Admin scanner page that decodes tickets via webcam streams to record attendance instantly in the database.

---

## 🛠️ Technology Stack
*   **Backend Framework:** Python (v3), Django Web Framework (v6.0.7)
*   **Database Engine:** SQLite (with `is_active` soft-delete flags)
*   **Frontend Interface:** HTML5, CSS3 (Vanilla + glassmorphism themes), JavaScript, Bootstrap 5, Crispy Forms
*   **Libraries & APIs:**
    *   `google-generativeai` (Gemini AI API)
    *   `ReportLab` (Attendee PDFs & financial CSV exports)
    *   `QRious.js` (Client-side QR generation)
    *   `html5-qrcode` (Webcam check-in scanner)
    *   `Chart.js` (Dashboard registration analytics graphs)
    *   `Marked.js` (Markdown renderer for event notes)

---

## 🗂️ Project Directory Layout
*   `EventManagement/` — Project configuration root (`settings.py`, `urls.py`).
*   `event/` — Core Django app folder containing database models, views, tests, and utility exports.
*   `templates/` — HTML template directories organized by feature sets:
    *   `templates/dashboard/` — Dashboard widgets and insights.
    *   `templates/event/` — Event schedules, detail banners, and share modals.
    *   `templates/base/` — Sidebar layouts, navbar items, and Help & FAQ accordions.
*   `documentation_participant.md` — Detailed guide for participant logins.
*   `documentation_admin.md` — Detailed guide for administrative tools.

---

## 📥 Setup & Execution Instructions

#### 1. Activate Virtual Environment
*   **Windows (PowerShell):**
    ```powershell
    python -m venv .venv
    .venv\Scripts\Activate.ps1
    ```
*   **macOS / Linux:**
    ```bash
    python3 -m venv .venv
    source .venv/bin/activate
    ```

#### 2. Install Requirements
```bash
pip install -r requirements.txt
```

#### 3. Setup Configuration Key
Create a `.env` file in the root folder and add your Gemini API key:
```env
GEMINI_API_KEY=your_google_ai_studio_api_key
```

#### 4. Run Migrations & Start Server
```bash
python manage.py migrate
python manage.py runserver
```
Visit **[http://127.0.0.1:8000/](http://127.0.0.1:8000/)** in your browser.
