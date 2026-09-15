# Smart Event Planning Platform with Resource Coordination System
### Technical Project Portal & Software Documentation
**Powered by EventOS | Infosys Springboard Virtual Internship Project**

---

## 🚀 1. Overview
The **Smart Event Planning Platform with Resource Coordination System** (developed by **EventOS**) is a comprehensive, production-ready campus and enterprise event management suite built on Python and Django. It equips academic coordinators, organizers, volunteers, and participants with an integrated platform to organize, discover, attend, and optimize event logistics, budgets, schedules, inventory resources, attendance check-ins, and direct communications.

---

## 🌟 2. System Walkthrough & Feature Highlights

### 🛡️ Role-Based Access Control (RBAC) & Audit Logging
The platform implements granular 4-tier role-based access control with built-in audit trails:
* **Admin:** Full governance over all platform modules, user role assignments, audit logs, budgets, vendor contracts, inventory, and system settings.
* **Organizer:** Manage assigned events, review registrations, track event-specific budgets and expenses, allocate resources, and communicate via event chats.
* **Volunteer:** Operate webcam QR scanners, verify attendee check-ins, log manual attendance, and view logistical instructions.
* **Participant / Student:** Browse public events, self-register, join waiting lists, download PDF tickets with QR codes, participate in event group chats, direct message peers/coordinators, and customize appearance settings.
* **Role Audit History:** Every role upgrade or downgrade is logged into `RoleChangeLog` with actor tracking, timestamps, and justification notes.

### 🤖 Hybrid AI Chatbot Assistant & Live Contextual Insights
* **Gemini 3.6 Flash Integration:** Real-time conversational AI capable of querying database statistics, user registrations, venue schedules, and active page context to assist users with event recommendations and operational questions.
* **Resilient Offline Local Fallback:** Zero-cost offline natural-language matching engine that handles queries seamlessly if the API key is absent or network connectivity drops.
* **Contextual AI Insights Feed:** Dynamic dashboard feed analyzing registration caps, budget deficits, and venue conflicts with role-aware privacy filters.

### 🎫 Automated Ticketing, QR Codes & Fast Check-In
* **Unique Ticket Generation:** Generates unique alphanumeric ticket IDs (`TKT-XXXXXXXX`) and UUID tokens for every confirmed registration.
* **High-Contrast QR Generation:** Instant client-side and server-side QR generation for tickets and promotional flyers (`QRious.js` & Python `qrcode`).
* **Webcam Scanner Check-In:** Dedicated browser-based QR scanner using `html5-qrcode` to verify attendee validity, mark attendance (`PRESENT`), record timestamps, and prevent duplicate check-ins.
* **Printable PDF Tickets:** Dynamic ReportLab PDF generation featuring branded layouts, barcodes, event details, venue maps, and entry guidelines.

### 💬 Direct Messaging & Event Group Chats
* **Direct Messaging (1-on-1):** Private direct messaging between registered platform users with unread badge counters and read-receipt timestamps.
* **Event Community Chat:** Real-time group chat channels scoped to specific events for attendees, organizers, and volunteers to collaborate.

### 💰 Financial Management & Vendor Contracts
* **Event Budgets:** Allocate dedicated financial budgets per event with visual burn-rate progress indicators.
* **Expense Ledger & Approval Queue:** Track expenses categorized across Catering, Audio/Visual, Decoration, Marketing, and Operations with invoice attachments and approval workflows.
* **Vendor & Contract Tracking:** Manage third-party vendors, rate vendor performance, draft contracts, track agreement milestones, and store signed legal documentation.

### 📦 Logistics & Resource Allocation
* **Venue Directory:** Manage campus venues with maximum physical capacity limits, booking schedules, and amenity tracking.
* **Resource Inventory:** Centralized warehouse inventory (AV equipment, staging, furniture, staff) with event allocation conflict prevention.

### 📢 Targeted Announcements & Global Search
* **Audience-Targeted Bulletins:** Publish announcements filtered by audience level (`All Users`, `Admin Only`, `Organizer Only`, `Volunteer Only`, `Participant Only`).
* **Instant Global Search:** Fast modal search across events, categories, members, venues, and announcements with keyboard navigation (`Ctrl+K` / `/`).

### 🎨 Theme Customization & Accessibility Suite
* **Theme Modes:** Light, Dark, and System Auto-Detection.
* **Tailored Accent Palettes:** 6 curated color schemes (`Indigo`, `Ocean Blue`, `Teal`, `Rose`, `Violet`, `Emerald`).
* **Typography Choices:** 4 modern Google Fonts (`Plus Jakarta Sans`, `Inter`, `Poppins`, `Outfit`).
* **Accessibility Settings:** Border radius adjustments, compact viewport mode, animation toggle, and reduced motion support.

---

## 🛠️ 3. Technology Stack

| Layer | Technologies Used |
|---|---|
| **Backend Framework** | Python 3.10+, Django 5.x / 6.x |
| **REST API** | Django REST Framework (DRF) with ViewSets & Serializers |
| **Database** | SQLite (Development) / PostgreSQL (Production ready) |
| **Frontend UI** | HTML5, CSS3 (Vanilla + Custom Design System), JavaScript (ES6+), Bootstrap 5 |
| **Forms & Styling** | `django-crispy-forms`, `crispy-bootstrap5` |
| **AI Engine** | Google Gemini API (`gemini-3.6-flash`) via `google-generativeai` + Local Fallback Rule Engine |
| **PDF Generation** | `ReportLab` |
| **QR Code Engine** | `qrcode[pil]` (Server-side), `QRious.js` (Client-side), `html5-qrcode` (Scanner) |
| **Charts & Visuals** | `Chart.js` |
| **DevOps & Containerization** | Docker, Docker Compose, WhiteNoise, Gunicorn / WSGI |

---

## 🗂️ 4. Directory & Module Structure

```text
Event Management/
├── EventManagement/               # Project Root Configuration
│   ├── settings.py                # App settings, DB, Auth & Static config
│   ├── urls.py                    # Root URL router
│   ├── wsgi.py                    # WSGI entry point for web servers
│   └── asgi.py                    # ASGI entry point for async operations
├── event/                         # Core Application Module
│   ├── models.py                  # 21 Database Models & RBAC schemas
│   ├── views.py                   # Business logic, dashboard & controller views
│   ├── api_views.py               # REST API ViewSets (DRF)
│   ├── serializers.py             # DRF Data Serializers
│   ├── forms.py                   # Crispy form definitions with validation
│   ├── urls.py                    # App URL routing table
│   ├── decorators.py              # Role-based access control decorators
│   ├── context_processors.py      # Global UI preferences & unread count processors
│   ├── signals.py                 # UserProfile creation & lifecycle signals
│   ├── utils.py                   # PDF generation, QR encoders & AI helpers
│   ├── admin.py                   # Django Admin customizations
│   └── tests.py                   # Unit & integration test suites
├── templates/                     # Presentation Layer (Django Templates)
│   ├── base/                      # Layout shell, sidebar, navbar, search & AI chatbot
│   ├── authentication/            # Login, register, profile & password reset
│   ├── dashboard/                 # Analytics dashboard & AI insight widgets
│   ├── event/                     # Event list, details, creation, calendar & sharing
│   ├── member/                    # Member management, joined events & waitlist
│   ├── ticket/                    # Ticket view, QR display & PDF export
│   ├── attendance/                # QR scanner & attendance tracking
│   ├── budget/                    # Budget allocation, expense ledger & approvals
│   ├── vendor/                    # Vendor directory & contract manager
│   ├── resource/                  # Inventory items & allocation forms
│   ├── venue/                     # Venue directory & booking details
│   ├── announcement/              # Broadcast announcements & filtering
│   ├── chat/                      # Direct chat & event group messaging
│   └── contact/                   # Support ticket & feedback forms
├── static/                        # Static Assets (CSS, JS, Icons, Images)
│   ├── css/                       # Design tokens, themes, dark mode & components
│   └── js/                        # AJAX handlers, QR scanner, AI chat & search
├── media/                         # User-Uploaded Media (Banners, QR codes, PDFs)
├── requirements.txt               # Pinned Python package dependencies
├── Dockerfile                     # Containerization build blueprint
├── docker-compose.yml             # Container orchestration
└── manage.py                      # Django CLI management script
```

---

## 📥 5. Installation & Local Setup

### Step 1: Clone Repository & Create Virtual Environment
```bash
# Clone the repository
git clone https://github.com/AadhilNandan/Event-Management.git
cd "Event Management"

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate
```

### Step 2: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Configure Environment Variables
Create a `.env` file in the project root:
```env
DEBUG=True
SECRET_KEY=your-django-secret-key-here
ALLOWED_HOSTS=localhost,127.0.0.1
GEMINI_API_KEY=your-google-gemini-api-key-optional
```

### Step 4: Run Migrations & Load Initial Data
```bash
python manage.py migrate
python manage.py createsuperuser
```

### Step 5: Start the Development Server
```bash
python manage.py runserver
```
Visit **[http://127.0.0.1:8000/](http://127.0.0.1:8000/)** in your browser.

---

## 🐳 6. Docker Deployment

To launch the platform in Docker containers:
```bash
# Build and run with docker-compose
docker-compose up --build -d

# Apply database migrations
docker-compose exec web python manage.py migrate
```
Access the application at **[http://localhost:8000](http://localhost:8000)**.

---

## 📖 7. Documentation Guides

* 📑 **[Software Project Documentation (SRS)](file:///c:/Users/Aadhil/INFOSYS/Event%20Management/Software_Project_Documentation.md)** — Comprehensive technical report and system requirements specification.
* 🏛️ **[Project Architecture & File Guide](file:///c:/Users/Aadhil/INFOSYS/Event%20Management/PROJECT_ARCHITECTURE_AND_FILE_GUIDE.md)** — In-depth architectural explanation and per-file documentation.
* 🛠️ **[Organizer & Admin Documentation](file:///c:/Users/Aadhil/INFOSYS/Event%20Management/documentation_admin.md)** — User guide for administrative staff, event planners, and coordinators.
* 🎓 **[Participant Portal Documentation](file:///c:/Users/Aadhil/INFOSYS/Event%20Management/documentation_participant.md)** — User guide for students, attendees, and general participants.

---

## 📄 8. License
This project is licensed under the MIT License — see the [LICENSE](file:///c:/Users/Aadhil/INFOSYS/Event%20Management/LICENSE) file for details.
