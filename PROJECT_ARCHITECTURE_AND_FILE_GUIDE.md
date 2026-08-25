# 🌐 EventOS — Complete Project Architecture & Codebase File Guide

This document provides a comprehensive, exhaustive walkthrough of every file, module, folder, and directory within the **EventOS (Event Management System)** repository. It outlines the architectural purpose, data flow, responsibilities, and interactions of every component in the codebase.

---

## 📑 Table of Contents
1. [High-Level System Architecture](#1-high-level-system-architecture)
2. [Complete Directory & File Tree](#2-complete-directory--file-tree)
3. [Root Configuration & Deployment Files](#3-root-configuration--deployment-files)
4. [Django Project Configuration Module (`EventManagement/`)](#4-django-project-configuration-module-eventmanagement)
5. [Core Application Module (`event/`)](#5-core-application-module-event)
   - [5.1 Models & Database Schema (`models.py`)](#51-models--database-schema-modelspy)
   - [5.2 Views & Business Logic (`views.py`)](#52-views--business-logic-viewspy)
   - [5.3 RBAC Access Control Decorators (`decorators.py`)](#53-rbac-access-control-decorators-decoratorspy)
   - [5.4 Database Signals & Lifecycle Hooks (`signals.py`)](#54-database-signals--lifecycle-hooks-signalspy)
   - [5.5 Form Validation & Crispy Forms (`forms.py`)](#55-form-validation--crispy-forms-formspy)
   - [5.6 URL Routing Table (`urls.py`)](#56-url-routing-table-urlspy)
   - [5.7 Global Context Processors (`context_processors.py`)](#57-global-context-processors-context_processorspy)
   - [5.8 Admin Portal Customization (`admin.py`)](#58-admin-portal-customization-adminpy)
   - [5.9 Application Initialization (`apps.py`)](#59-application-initialization-appspy)
   - [5.10 Celery Asynchronous Workers (`tasks.py`)](#510-celery-asynchronous-workers-taskspy)
   - [5.11 REST API ViewSets & Serializers (`api_views.py`, `serializers.py`)](#511-rest-api-viewsets--serializers-api_viewspy-serializerspy)
   - [5.12 Utility Helpers & Generators (`utils.py`)](#512-utility-helpers--generators-utilspy)
   - [5.13 Comprehensive Automated Test Suite (`tests.py`)](#513-comprehensive-automated-test-suite-testspy)
   - [5.14 Database Migration Pipeline (`migrations/`)](#514-database-migration-pipeline-migrations)
6. [Frontend Presentation Layer (`templates/`)](#6-frontend-presentation-layer-templates)
7. [Static Assets & Styling Layer (`static/`)](#7-static-assets--styling-layer-static)
8. [Media Storage (`media/`)](#8-media-storage-media)
9. [Role-Based Access Control (RBAC) Permissions Matrix](#9-role-based-access-control-rbac-permissions-matrix)
10. [End-to-End Request & Data Flow](#10-end-to-end-request--data-flow)

---

## 1. High-Level System Architecture

EventOS is built on the **Django MTV (Model-Template-View)** pattern, augmented with modern real-time AI, asynchronous background queues, and a RESTful API layer:

```
                  +----------------------------------------------+
                  |               Web Browser / Client           |
                  +----------------------------------------------+
                                       |   ^
                    HTTP(S) Requests   |   |   HTML + JSON Responses
                                       v   |
                  +----------------------------------------------+
                  |         Nginx / WhiteNoise / Django WSGI     |
                  +----------------------------------------------+
                                       |
                  +----------------------------------------------+
                  |                  MIDDLEWARE                  |
                  |  Security, Sessions, CSRF, Auth, X-Frame     |
                  +----------------------------------------------+
                                       |
                  +----------------------------------------------+
                  |                  URL ROUTER                  |
                  |           (EventManagement/urls.py)          |
                  +----------------------------------------------+
                                       |
                  +----------------------------------------------+
                  |            RBAC DECORATORS & VIEWS           |
                  |         (event/decorators.py, views.py)      |
                  +----------------------------------------------+
                       /              |             \          \
                      /               |              \          \
                     v                v               v          v
         +---------------+    +---------------+  +----------+  +-------------------+
         |  ORM / Models |    | AI Assistant  |  | Celery   |  | Template Engine   |
         | (PostgreSQL / |    | (Google GenAI |  | (Redis / |  | (Django DTL +     |
         |    SQLite)    |    | Gemini Flash) |  | Workers) |  |  Glassmorphic UI) |
         +---------------+    +---------------+  +----------+  +-------------------+
```

---

## 2. Complete Directory & File Tree

```text
Event-Management/
├── .env.example                               # Safe template for environment variables
├── .gitignore                                 # Git rules for ignoring credentials, db, media & cache
├── Dockerfile                                 # Multi-stage production container definition
├── docker-compose.yml                         # Orchestration for Django, PostgreSQL & Redis Celery
├── entrypoint.sh                              # Docker runtime initialization & migration script
├── manage.py                                  # Django CLI management executable
├── requirements.txt                           # Pinned Python package dependencies
├── LICENSE                                    # MIT Open Source License
├── README.md                                  # Repository overview and onboarding guide
├── Software_Project_Documentation.md          # Technical SRS & system design specification
├── documentation_admin.md                     # Administrator & Manager operations manual
├── documentation_participant.md               # Attendee & Participant user guide
│
├── EventManagement/                           # Core Django Project Module
│   ├── __init__.py                            # Celery app export initialization
│   ├── asgi.py                                # ASGI asynchronous gateway entry point
│   ├── celery.py                              # Celery worker configuration & autodiscovery
│   ├── settings.py                            # Central application settings & environment bindings
│   ├── urls.py                                # Root URL router linking app routes & admin
│   └── wsgi.py                                # WSGI production server gateway
│
├── event/                                     # Main Business Application Module
│   ├── __init__.py                            # App package initializer
│   ├── admin.py                               # Django Admin dashboard registrations
│   ├── api_views.py                           # Django REST Framework (DRF) API endpoints
│   ├── apps.py                                # App configuration & signal registration
│   ├── context_processors.py                  # Global template variables (unread msgs, theme, etc.)
│   ├── decorators.py                          # RBAC permission decorators (@role_required, etc.)
│   ├── forms.py                               # Form definitions with Crispy-Bootstrap5 layouts
│   ├── models.py                              # Full database schema (17 interconnected models)
│   ├── serializers.py                         # DRF model serializers for JSON responses
│   ├── signals.py                             # Automated profile creation & change audit signals
│   ├── tasks.py                               # Celery asynchronous jobs (ticketing, emails)
│   ├── tests.py                               # Comprehensive automated test suite (65+ tests)
│   ├── urls.py                                # Complete app routing table (70+ URL patterns)
│   ├── utils.py                               # Helper utilities (QR generator, PDF exports)
│   ├── views.py                               # Business logic & controller views (2800+ lines)
│   │
│   ├── templatetags/                          # Custom Django Template Tag Library
│   │   ├── __init__.py
│   │   └── custom_tags.py                     # Custom template filters & formatting helpers
│   │
│   └── migrations/                            # Schema Version History & Data Migrations
│       ├── 0001_initial.py                    # Base event, category, member tables
│       ├── 0002_alter_member_year.py          # Member year field validation update
│       ├── 0003_message.py                    # Direct messaging system
│       ├── 0004_alter_message_options_and_more.py
│       ├── 0005_member_user.py                # User ForeignKey association on Member
│       ├── 0006_resource_sponsor_venue_and_more.py
│       ├── 0007_vendor_ticket_contract.py     # Ticketing & Vendor management
│       ├── 0008_budget_expense.py             # Financial tracking models
│       ├── 0009_add_userprofile.py            # RBAC UserProfile model introduction
│       ├── 0010_sponsor_contact_person_sponsor_description_and_more.py
│       ├── 0011_budget_created_by_budget_is_active_budget_updated_at_and_more.py
│       ├── 0012_alter_event_status_alter_event_visibility.py
│       ├── 0013_remove_ticket_checked_in_at_and_more.py
│       ├── 0014_alter_contract_vendor_alter_event_category_and_more.py
│       ├── 0015_announcement.py               # Real-time announcement broadcasts
│       ├── 0016_add_user_fk_to_contact.py     # Contact queries linked to auth Users
│       ├── 0017_add_image_to_resource.py      # Resource inventory image upload support
│       ├── 0018_update_roles_and_add_changelog.py # Enhanced 4-tier RBAC & RoleChangeLog audit
│       └── 0019_migrate_viewer_roles_to_participant.py # Legacy role migration
│
├── static/                                    # Static Frontend Assets
│   ├── css/
│   │   ├── style.css                          # Primary UI design system, tokens & layout rules
│   │   ├── dark-mode.css                      # Complete dark mode palette & token overrides
│   │   ├── dashboard.css                      # KPI cards, metrics grids & chart containers
│   │   ├── forms.css                          # Custom form inputs, floating labels & validation
│   │   ├── tables.css                         # Data table styling, badges & responsive wrappers
│   │   └── chat.css                           # Direct & event chat bubble interfaces
│   ├── js/
│   │   └── main.js                            # Dynamic client-side scripts, CSRF & UI triggers
│   └── images/
│       ├── banner.jpg                         # Default hero banner
│       ├── default-user.jpg                   # Default user profile avatar
│       ├── logo.png                           # EventOS brand logo
│       └── dashboard_preview.png              # UI preview badge
│
├── templates/                                 # HTML5 / Django Template Engine Views
│   ├── base/                                  # Global Base Wrappers
│   │   ├── base.html                          # Master HTML shell (Head, Nav, Sidebar, Footer, Modals)
│   │   ├── navbar.html                        # Top navigation bar with user dropdown & search
│   │   ├── sidebar.html                       # Collapsible side navigation with RBAC menu locks
│   │   ├── footer.html                        # Standardized portal footer
│   │   └── messages.html                      # Toast / Alert flash message components
│   ├── home/
│   │   └── index.html                         # Public landing page with features & hero section
│   ├── authentication/                        # Auth & Identity Flows
│   │   ├── login.html                         # User sign-in with lockout notifications
│   │   ├── register.html                      # New user self-registration
│   │   ├── profile.html                       # User profile editor, preferences & security
│   │   ├── password_reset.html                # Password reset request form
│   │   ├── password_reset_done.html           # Reset email sent confirmation
│   │   ├── password_reset_confirm.html        # New password entry form
│   │   └── password_reset_complete.html       # Reset successful notification
│   ├── dashboard/
│   │   └── dashboard.html                     # Central command center with KPIs & AI Insights
│   ├── roles/
│   │   └── role_management.html               # RBAC permission matrix & user role assignment table
│   ├── event/                                 # Event Planning & Operations
│   │   ├── event-list.html                    # Paginated event directory with filters
│   │   ├── event-details.html                 # Comprehensive event overview & action tabs
│   │   ├── create-event.html                  # Multi-step event creation form
│   │   ├── edit-event.html                    # Event modification form
│   │   ├── delete-event.html                  # Event cancellation confirmation modal
│   │   ├── event-calendar.html                # Interactive FullCalendar event schedule
│   │   ├── self-register.html                 # Participant public event enrollment
│   │   ├── registration-success.html          # Registration confirmation with QR ticket
│   │   ├── waiting-list.html                  # Overflow capacity waiting queue
│   │   ├── qr-scanner.html                    # WebRTC camera attendee check-in scanner
│   │   └── partials/                          # Modular Sub-Components for Event Details
│   │       ├── event-banner.html              # Hero image header & countdown timer
│   │       ├── event-info.html                # Key event metadata (location, time, host)
│   │       ├── event-stats.html               # Live attendance & capacity metrics
│   │       ├── participant-list.html          # Enrolled member roster
│   │       ├── timeline.html                  # Agenda timeline agenda schedule
│   │       ├── gallery.html                   # Event photo gallery grid
│   │       ├── resources.html                 # Allocated equipment & rooms
│   │       ├── sponsor-card.html              # Brand partner badges
│   │       └── budget-summary.html            # Financial overview widget
│   ├── member/                                # Member & User Operations
│   │   ├── member-list.html                   # Registered attendees & staff directory
│   │   ├── member-details.html                # Individual member profile & event history
│   │   ├── add-member.html                    # Staff member onboarding form
│   │   ├── edit-member.html                   # Member details modification form
│   │   ├── joined-events.html                 # Events the user is actively participating in
│   │   └── completed-events.html              # Past event attendance record
│   ├── resource/                              # Resource & Inventory Management
│   │   ├── resource_list.html                 # Inventory catalogue with live stock badges & photos
│   │   ├── create_resource.html               # Add equipment/room with image upload
│   │   ├── edit_resource.html                 # Update inventory details
│   │   ├── delete_resource.html               # Remove resource confirmation
│   │   └── allocate_resource.html             # Assign resource quantities to specific events
│   ├── category/                              # Event Classification
│   │   ├── category-list.html                 # Category management table
│   │   ├── category-details.html              # Category overview & assigned events
│   │   ├── create-category.html               # Category creation form
│   │   ├── edit-category.html                 # Category edit form
│   │   └── delete-category.html               # Category deletion confirmation
│   ├── venue/                                 # Venue & Location Management
│   │   ├── venue_list.html                    # List of available event venues
│   │   ├── venue_details.html                 # Venue floor plans, capacity & booking schedule
│   │   ├── create_venue.html                  # Add venue form
│   │   ├── edit_venue.html                    # Modify venue details
│   │   └── delete_venue.html                  # Remove venue confirmation
│   ├── vendor/                                # Vendor & Supplier Directory
│   │   ├── vendor_list.html                   # Vendor directory & service categories
│   │   ├── create_vendor.html                 # Register new supplier
│   │   ├── edit_vendor.html                   # Edit supplier details
│   │   └── delete_vendor.html                 # Remove supplier confirmation
│   ├── sponsor/                               # Sponsor Partnerships
│   │   ├── sponsor_list.html                  # Partner showcase & contribution tiers
│   │   ├── create_sponsor.html                # Onboard sponsor form
│   │   └── edit_sponsor.html                  # Update sponsor details
│   ├── contract/                              # Legal & Vendor Contracts
│   │   ├── contract_list.html                 # Contract registry with status filters
│   │   ├── create_contract.html               # Draft contract form
│   │   └── edit_contract.html                 # Modify contract terms
│   ├── budget/                                # Financial & Expense Tracking
│   │   ├── budget_list.html                   # Event budgets overview
│   │   ├── budget_details.html                # Detailed expense breakdown vs allocated cap
│   │   ├── create_budget.html                 # Allocate budget to an event
│   │   └── create_expense.html                # Log receipt/expenditure against budget
│   ├── ticket/                                # Ticketing & Access Passes
│   │   ├── ticket-list.html                   # Ticket roster & scan status
│   │   ├── ticket-details.html                # Digital ticket pass with QR code
│   │   ├── ticket_details.html                # Alternate ticket view
│   │   └── checkin_scanner.html               # Dedicated ticket validation terminal
│   ├── announcement/                          # Broadcast Announcements
│   │   ├── announcement_list.html             # Broadcast feed & priority filters
│   │   ├── announcement_details.html          # Full announcement view
│   │   ├── create_announcement.html           # Publish new broadcast form
│   │   ├── edit_announcement.html             # Update broadcast
│   │   └── delete_announcement.html           # Remove broadcast confirmation
│   ├── chat/                                  # Real-time Communication
│   │   ├── chat_dashboard.html                # Central messaging hub
│   │   ├── chat_sidebar.html                  # Conversation list & active chats
│   │   ├── direct_chat.html                   # One-on-one user messaging
│   │   └── event_chat.html                    # Event-specific group discussion room
│   ├── contact/
│   │   └── contact.html                       # Support & inquiries ticket submission
│   ├── attendance/
│   │   └── attendance-list.html               # Historical check-in audit logs
│   └── errors/                                # HTTP Error Handlers
│       ├── 400.html                           # Bad Request page
│       ├── 403.html                           # Forbidden / Unauthorized page
│       ├── 404.html                           # Page Not Found
│       └── 500.html                           # Internal Server Error page
│
└── media/                                     # Dynamic User Uploads (Excluded from Git)
    ├── event_images/                          # Uploaded event banners
    ├── resource_images/                       # Resource/equipment photos
    ├── profile_pics/                          # User avatars
    └── ticket_qrs/                            # Generated QR code image files
```

---

## 3. Root Configuration & Deployment Files

### `manage.py`
- **Purpose**: The primary command-line tool for the Django project.
- **Responsibilities**:
  - Sets the `DJANGO_SETTINGS_MODULE` environment variable to `EventManagement.settings`.
  - Executes administrative commands like `runserver`, `migrate`, `makemigrations`, `createsuperuser`, `collectstatic`, and `test`.

### `requirements.txt`
- **Purpose**: Lists all third-party Python dependencies with fixed or compatible versions.
- **Key Packages**:
  - `Django>=5.2,<6.0`: Web framework.
  - `django-crispy-forms` & `crispy-bootstrap5`: Form rendering with Bootstrap 5.
  - `djangorestframework`: REST API serialisation and viewsets.
  - `google-genai`: Official Google Gemini SDK for AI chatbot and automated event insights.
  - `qrcode` & `Pillow`: QR code generation and image processing.
  - `whitenoise`: Static file serving directly from Python/WSGI in production.
  - `psycopg2-binary`: PostgreSQL database driver.
  - `celery` & `redis`: Asynchronous background task workers and message broker.
  - `python-dotenv`: Environment variable loader from `.env`.

### `Dockerfile`
- **Purpose**: Defines the container image for running EventOS in containerized environments (Docker / Kubernetes).
- **Structure**:
  - Base image: `python:3.11-slim`.
  - Installs OS-level dependencies (`libpq-dev`, `gcc`).
  - Sets working directory to `/app`.
  - Installs Python dependencies via `pip install -r requirements.txt`.
  - Copies source code into container.
  - Sets executable permissions on `entrypoint.sh`.
  - Exposes port `8000`.

### `docker-compose.yml`
- **Purpose**: Orchestrates multi-container local and production deployment.
- **Services Defined**:
  1. `db`: PostgreSQL 15 Alpine database with persistent volume `postgres_data`.
  2. `redis`: Redis 7 Alpine cache and message broker on port `6379`.
  3. `web`: Django WSGI web application on port `8000`.
  4. `celery_worker`: Celery background worker process executing background queues.

### `entrypoint.sh`
- **Purpose**: Automated runtime initialization script executed inside Docker containers.
- **Responsibilities**:
  - Waits for PostgreSQL database socket availability before starting.
  - Automatically runs `python manage.py migrate` to ensure database schema is up-to-date.
  - Runs `python manage.py collectstatic --no-input` to compile static assets.
  - Boots Gunicorn WSGI server in production mode or Celery worker depending on passed arguments.

### `.env.example`
- **Purpose**: Template of environment variables for development and production setup.
- **Content**: Demonstrates variable keys without sensitive values:
  - `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`
  - `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`
  - `GEMINI_API_KEY`
  - `DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_PORT`
  - `CELERY_BROKER_URL`

### `.gitignore`
- **Purpose**: Prevents secrets, environment files, runtime databases, user media, logs, and caches from being committed to Git.
- **Ignored paths**: `.env`, `db.sqlite3`, `media/`, `staticfiles/`, `logs/`, `*.log`, `__pycache__/`, `venv/`, `.venv/`, `.vscode/`.

### `LICENSE`
- **Purpose**: Specifies legal licensing terms under the MIT Open Source License.

### Documentation Files
- `README.md`: High-level presentation, tech stack, quickstart guide, and feature highlights.
- `Software_Project_Documentation.md`: Comprehensive engineering documentation covering functional requirements, system architecture, database ER diagrams, and user flows.
- `documentation_admin.md`: Administrative manual detailing event approvals, user role assignments, budget allocations, and resource tracking.
- `documentation_participant.md`: End-user guide for event discovery, self-registration, ticket downloads, and QR check-in.

---

## 4. Django Project Configuration Module (`EventManagement/`)

### `EventManagement/__init__.py`
- Exposes the `celery_app` instance so `@shared_task` decorators across apps bind automatically on application startup.

### `EventManagement/settings.py`
- **Purpose**: The central configuration file for the entire Django instance.
- **Key Configurations**:
  - **Environment Variables**: Uses `python-dotenv` to load `.env`.
  - **Security**: Sets `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `CSRF_COOKIE_SECURE`, `SESSION_COOKIE_SECURE`, `SECURE_HSTS_SECONDS`.
  - **Apps**: Registers Django core apps, `crispy_forms`, `crispy_bootstrap5`, `rest_framework`, and `event`.
  - **Middleware**: WhiteNoise for static files, CSRF validation, Authentication, Session management, and Clickjacking protection.
  - **Templates**: Configures Django template backend with global context processors (`unread_messages_processor`, `user_preferences`, `announcements_processor`).
  - **Database Routing**: Dynamically toggles between PostgreSQL (when `DB_HOST` is provided) and local SQLite (`db.sqlite3`).
  - **Static & Media**: Sets `STATIC_URL`, `STATICFILES_DIRS`, `STATIC_ROOT`, `MEDIA_URL`, and `MEDIA_ROOT`.
  - **Email**: Uses console backend during local `DEBUG=True` and production SMTP when `DEBUG=False`.
  - **Celery**: Configures `CELERY_BROKER_URL`, serializers, and synchronous fallback via `CELERY_TASK_ALWAYS_EAGER`.
  - **Logging**: Rotating file logger (`logs/ems.log`) capped at 5MB with 5 backup rotations, alongside console logging.

### `EventManagement/urls.py`
- **Purpose**: Root URL configuration routing requests to sub-modules.
- **Endpoints**:
  - `/admin/`: Django built-in Administration Portal.
  - `""`: Included routes from `event.urls`.
  - Serves static and media files during local development.

### `EventManagement/wsgi.py`
- **Purpose**: WSGI entry point for synchronous web servers (e.g., Gunicorn, uWSGI).

### `EventManagement/asgi.py`
- **Purpose**: ASGI entry point for asynchronous protocol servers (e.g., Daphne, Uvicorn).

### `EventManagement/celery.py`
- **Purpose**: Configures the Celery distributed task queue application.
- **Setup**: Binds settings from Django `settings.py` with namespace `CELERY` and automatically discovers tasks across installed applications.

---

## 5. Core Application Module (`event/`)

### 5.1 Models & Database Schema (`models.py`)

`event/models.py` defines 17 interconnected relational database models:

| Model Name | Description & Key Fields | Relationships |
| :--- | :--- | :--- |
| **`UserProfile`** | Extends Django `User` with 4-tier RBAC (`Superadmin`, `Admin`, `Event Manager`, `Participant`), bio, avatar, phone, dark mode preference, and failed login attempt trackers. | `OneToOneField(User)` |
| **`RoleChangeLog`** | Security audit trail recording who modified a user's role, previous role, new role, timestamp, and optional reason. | `ForeignKey(User)` for changed user and changer |
| **`Category`** | Classifies events (e.g., Tech, Workshop, Cultural, Sports) with slug and descriptions. | Parent to `Event` |
| **`Venue`** | Event locations with capacity, address, contact information, amenities, and hourly rental rates. | Referenced by `Event` |
| **`Event`** | Central entity with title, category, venue, dates, capacity, status (`Draft`, `Published`, `Ongoing`, `Completed`, `Cancelled`), visibility (`Public`, `Private`), registration deadlines, and banner image. | `ForeignKey(Category)`, `ForeignKey(Venue)`, `ForeignKey(User, host)` |
| **`Member`** | Represents registered attendees enrolled in an event, with custom fields for department, academic year, and status (`Registered`, `Attended`, `Cancelled`). | `ForeignKey(Event)`, `ForeignKey(User)` |
| **`Resource`** | Inventory items (Projectors, Audio Systems, Microphones, Chairs) with total stock, available units, resource type, and catalog image. | Assigned via `ResourceAllocation` |
| **`ResourceAllocation`** | Intermediary mapping specific quantities of a `Resource` to an `Event` during a specific time block. | `ForeignKey(Event)`, `ForeignKey(Resource)` |
| **`Vendor`** | External suppliers (Catering, Stage Lighting, Security) with services provided and contact details. | Linked via `Contract` |
| **`Contract`** | Legal and financial agreements between an `Event` and a `Vendor` with contract value, signing date, and status (`Draft`, `Signed`, `Terminated`). | `ForeignKey(Event)`, `ForeignKey(Vendor)` |
| **`Sponsor`** | Brand partners with sponsorship tier (`Platinum`, `Gold`, `Silver`, `Bronze`), monetary contributions, logo, and website link. | `ForeignKey(Event)` |
| **`Ticket`** | Unique attendee access passes with QR code data hash, ticket number (`TKT-...`), seat number, price, and validation status (`Active`, `Used`, `Cancelled`). | `ForeignKey(Event)`, `ForeignKey(User)` |
| **`Budget`** | Financial planning envelope for an event with allocated total cap. | `OneToOneField(Event)` |
| **`Expense`** | Granular receipt logged against a `Budget` with amount, category, invoice attachment, and payment status. | `ForeignKey(Budget)` |
| **`Announcement`** | Platform-wide or event-specific notifications with priority levels (`Low`, `Medium`, `High`, `Urgent`). | `ForeignKey(Event, optional)` |
| **`Message`** | Communication system supporting direct 1-on-1 messages between users and event group chats. | `ForeignKey(User, sender)`, `ForeignKey(User, recipient)`, `ForeignKey(Event, group)` |
| **`Contact`** | Inbound helpdesk queries submitted by users or site visitors with subject, message, and resolution status. | `ForeignKey(User, optional)` |

---

### 5.2 Views & Business Logic (`views.py`)

`event/views.py` contains all controller handlers and business logic:

1. **Authentication & Identity**:
   - `login_view()`: Handles credential authentication, account lockout after 5 consecutive failed attempts, and role-based redirects.
   - `register_view()`: Onboards new users and creates an associated `UserProfile` defaulting to `Participant`.
   - `logout_view()`: Terminates active user session.
   - `profile_view()`: Enables users to update profile details, bio, avatar, change password, and toggle dark mode preference.

2. **Dashboard & Analytics**:
   - `dashboard()`: Comprehensive control room aggregating active events, participant counts, budget spending percentages, upcoming timelines, and dynamic AI Insights.

3. **Artificial Intelligence Engine**:
   - `ai_insights_view()`: Leverages Google Gemini Flash (`gemini-3.6-flash` / `gemini-1.5-flash`) to generate natural language strategic summaries, capacity alerts, and budget health checks. Features instant local rule-based fallback if offline.
   - `ai_chat_assistant()`: Real-time conversational AI endpoint answering user queries regarding scheduled events, ticket statuses, room availability, and general FAQs.

4. **Event Operations & Management**:
   - `event_list()`: Searchable, filterable event catalogue.
   - `event_details()`: Aggregated overview with tabs for timeline, sponsors, gallery, budget, and roster.
   - `create_event()`, `edit_event()`, `delete_event()`: Protected CRUD actions guarded by role permissions.
   - `event_calendar()`: FullCalendar JSON feed and visual calendar.
   - `export_events_csv()`: Generates CSV export of scheduled events.

5. **Ticketing & QR Check-In**:
   - `self_register_event()`: Allows participants to enroll and automatically issues a QR ticket.
   - `ticket_details()`: Displays printable ticket pass with scannable QR code.
   - `qr_scanner_view()` & `api_validate_ticket()`: Camera-based live scanner endpoint that validates ticket hashes and checks in attendees in real time.

6. **Role Management (RBAC)**:
   - `role_management()`: Dedicated interface for Superadmins and Admins to inspect user tiers, promote/demote accounts, and review `RoleChangeLog` audit records.

7. **Inventory & Resources**:
   - `resource_list()`, `create_resource()`, `edit_resource()`, `delete_resource()`: Equipment inventory management with image uploads.
   - `allocate_resource()`: Assigns quantities to events and decrements available pool.

8. **Finances & Budgeting**:
   - `budget_list()`, `budget_details()`, `create_budget()`, `create_expense()`: Real-time expense calculation against allocated limits.

9. **Messaging & Broadcasts**:
   - `chat_dashboard()`, `direct_chat()`, `event_chat()`, `send_direct_message()`, `send_event_message()`: Real-time communication system.
   - `announcement_list()`, `create_announcement()`, `edit_announcement()`, `delete_announcement()`: Platform broadcasts.

---

### 5.3 RBAC Access Control Decorators (`decorators.py`)

`event/decorators.py` enforces server-side security at the view layer:

- **`@role_required(allowed_roles)`**: Base decorator verifying that `request.user.userprofile.role` matches one of the permitted role strings. Automatically redirects unauthorized users to `403.html` with an explanatory message.
- **`@superadmin_required`**: Restricts access exclusively to `Superadmin` or `is_superuser=True`.
- **`@admin_or_superadmin_required`**: Allows access to `Superadmin` and `Admin`.
- **`@manager_or_higher_required`**: Allows access to `Superadmin`, `Admin`, and `Event Manager`.
- **`@participant_or_higher_required`**: Standard authenticated level for all active members.

---

### 5.4 Database Signals & Lifecycle Hooks (`signals.py`)

`event/signals.py` hooks into Django's ORM lifecycle:

- **`post_save` on `User` (`create_or_save_user_profile`)**: Automatically instantiates a corresponding `UserProfile` with default `Participant` role whenever a new Django `User` is created.
- **`pre_save` on `UserProfile` (`log_role_changes`)**: Detects role modifications and records a persistent entry into `RoleChangeLog` noting the actor, target, timestamp, and role transition.

---

### 5.5 Form Validation & Crispy Forms (`forms.py`)

`event/forms.py` defines form validation and Bootstrap 5 layouts:

- `EventForm`: Event creation with category selector, venue binding, date-time pickers, and banner upload.
- `UserProfileForm`: Profile avatar, bio, and contact information.
- `ResourceForm`: Inventory creation including image upload field (`image`).
- `ResourceAllocationForm`: Resource assignment with quantity constraints.
- `BudgetForm` & `ExpenseForm`: Financial allocation and receipt attachments.
- `TicketForm`: Seat assignment and price fields.
- `ContractForm`: Vendor legal contract parameters.
- `AnnouncementForm`: Priority selection and target event filtering.
- `ContactForm`: Public contact and helpdesk query submission.

---

### 5.6 URL Routing Table (`urls.py`)

`event/urls.py` defines all application route endpoints:

- **Auth**: `/login/`, `/register/`, `/logout/`, `/profile/`, `/password-reset/`
- **Dashboard**: `/dashboard/`, `/api/ai-insights/`, `/api/ai-chat/`
- **RBAC**: `/roles/manage/`
- **Events**: `/events/`, `/events/create/`, `/events/<id>/`, `/events/<id>/edit/`, `/events/<id>/delete/`, `/events/calendar/`, `/events/<id>/register/`, `/events/export/csv/`
- **Tickets**: `/tickets/`, `/tickets/<id>/`, `/tickets/scanner/`, `/api/tickets/validate/`
- **Resources**: `/resources/`, `/resources/create/`, `/resources/<id>/edit/`, `/resources/<id>/delete/`, `/resources/allocate/`
- **Venues**: `/venues/`, `/venues/create/`, `/venues/<id>/`, `/venues/<id>/edit/`, `/venues/<id>/delete/`
- **Vendors & Contracts**: `/vendors/`, `/contracts/`
- **Budgets & Expenses**: `/budgets/`, `/budgets/<id>/`, `/budgets/create/`, `/budgets/<id>/expense/create/`
- **Announcements**: `/announcements/`, `/announcements/create/`
- **Chat**: `/chat/`, `/chat/direct/<user_id>/`, `/chat/event/<event_id>/`
- **API**: `/api/v1/...` (REST endpoints)

---

### 5.7 Global Context Processors (`context_processors.py`)

Injected into every template render cycle:

- `unread_messages_processor(request)`: Computes unread direct and event message counts for the active user to display badge indicators in the top navbar.
- `user_preferences(request)`: Injects theme preferences (dark mode vs light mode) based on the user's `UserProfile.dark_mode`.
- `announcements_processor(request)`: Queries high-priority active announcements to render alert banners across pages.

---

### 5.8 Admin Portal Customization (`admin.py`)

`event/admin.py` registers all 17 models into the Django Administration site with search fields, list filters, ordering, and inline editing for models like `UserProfile`, `Event`, `Member`, and `Ticket`.

---

### 5.9 Application Initialization (`apps.py`)

`event/apps.py` configures the application name `event` and overrides `ready()` to import `event.signals`, ensuring database lifecycle hooks connect on startup.

---

### 5.10 Celery Asynchronous Workers (`tasks.py`)

`event/tasks.py` defines asynchronous background worker jobs:

- `send_event_reminder_email_task(event_id)`: Asynchronously emails registered participants 24 hours prior to event commencement.
- `generate_ticket_qr_task(ticket_id)`: Background generation and storage of high-resolution QR codes for issued tickets.
- `cleanup_expired_drafts_task()`: Periodic maintenance job removing abandoned draft events.

---

### 5.11 REST API ViewSets & Serializers (`api_views.py`, `serializers.py`)

- `serializers.py`: Serializes Django models (`Event`, `Category`, `Venue`, `Member`, `Ticket`, `Resource`) into JSON with nested relationship data and field validations.
- `api_views.py`: DRF `ModelViewSet` and `APIView` endpoints supporting programmatic data exchange and mobile integrations with token/session authentication.

---

### 5.12 Utility Helpers & Generators (`utils.py`)

- `generate_qr_code(data_string)`: Utilizes `qrcode` to generate PNG QR codes saved into `media/ticket_qrs/`.
- `render_to_pdf(template_src, context_dict)`: Converts HTML templates into PDF documents for ticket passes and expense summaries.
- `send_html_email(subject, template, context, recipient_list)`: Helper for dispatching formatted multipart HTML notification emails.

---

### 5.13 Comprehensive Automated Test Suite (`tests.py`)

`event/tests.py` contains over 1,000 lines of automated unit and integration tests:

- **Authentication & RBAC Tests**: Verifies role permissions, unauthorized access prevention (403), login lockouts, and profile signal creation.
- **Event Workflow Tests**: Covers event creation, capacity limits, waiting list overflow, and cancellation workflows.
- **Ticketing & Scanner Tests**: Tests QR hash generation, double-checkin prevention, and invalid ticket rejections.
- **Resource Allocation Tests**: Asserts that available stock correctly decrements upon allocation and returns on release.
- **Budget & Financial Tests**: Verifies expense aggregation and budget overflow warnings.
- **API Endpoint Tests**: Validates DRF JSON responses, status codes, and payload formats.

---

### 5.14 Database Migration Pipeline (`migrations/`)

The `event/migrations/` directory tracks the complete evolutionary history of the database schema:

- `0001_initial` to `0008_budget_expense`: Incremental foundation of events, members, chat, venues, vendors, and budgets.
- `0009_add_userprofile`: Introduction of the `UserProfile` RBAC model.
- `0015_announcement`: Added broadcast notification model.
- `0016_add_user_fk_to_contact`: Attached registered user accounts to contact submissions.
- `0017_add_image_to_resource`: Added catalog image field to `Resource`.
- `0018_update_roles_and_add_changelog`: Standardized the 4-tier RBAC (`Superadmin`, `Admin`, `Event Manager`, `Participant`) and introduced `RoleChangeLog`.
- `0019_migrate_viewer_roles_to_participant`: Data migration converting legacy roles to `Participant`.

---

## 6. Frontend Presentation Layer (`templates/`)

All views are built with semantic HTML5, Django Template Language (DTL), and responsive Bootstrap 5:

- **`templates/base/`**:
  - `base.html`: Master layout template including CDN libraries (Bootstrap 5, Bootstrap Icons, Chart.js, FullCalendar), CSRF header handling, and interactive AI chat modal.
  - `navbar.html`: Top bar with brand logo, search bar, live unread message counters, theme switcher, and profile dropdown.
  - `sidebar.html`: Left navigation menu with dynamic permission badges and role-based visibility locks.
  - `footer.html`: Global portal footer with links and versioning.
  - `messages.html`: Auto-dismissing alerts for success, warning, and error flash messages.

- **`templates/dashboard/dashboard.html`**:
  - Central operational dashboard featuring KPI summary cards, animated attendance progress bars, upcoming schedule list, and the real-time AI Insights generator card.

- **`templates/roles/role_management.html`**:
  - User role assignment table allowing Superadmins and Admins to modify user permissions, view account creation dates, and inspect the chronological `RoleChangeLog` audit history.

- **`templates/resource/`**:
  - `resource_list.html`: Displays inventory cards featuring equipment thumbnail images, available stock badges, and allocation controls.
  - `create_resource.html` & `edit_resource.html`: Form layouts supporting file uploads for equipment images.

- **`templates/event/` & `templates/event/partials/`**:
  - Modular sub-templates (`event-banner.html`, `event-info.html`, `event-stats.html`, `participant-list.html`, `timeline.html`, `gallery.html`, `resources.html`, `sponsor-card.html`, `budget-summary.html`) keeping event detail views maintainable and clean.
  - `qr-scanner.html` & `templates/ticket/checkin_scanner.html`: Interactive WebRTC camera scanner for high-speed barcode validation at check-in desks.

---

## 7. Static Assets & Styling Layer (`static/`)

- **`static/css/style.css`**: The core design system defining CSS custom properties (color palettes, shadows, border radii, glassmorphism filters, typography, and card transitions).
- **`static/css/dark-mode.css`**: Dark theme palette overrides applied when `data-theme="dark"` is active on the `<html>` root element.
- **`static/css/dashboard.css`**: Layout grids, KPI metric cards, and responsive chart containers.
- **`static/css/chat.css`**: Messaging interface styling for direct and event group chat bubble layouts.
- **`static/css/forms.css`**: Custom styled form inputs, floating labels, select dropdowns, and file upload dropzones.
- **`static/css/tables.css`**: Data table styling, hover states, pill badges, and pagination controls.
- **`static/js/main.js`**: Core client-side JavaScript providing:
  - Global `getCsrfToken()` helper for AJAX requests.
  - Theme toggler persistence in `localStorage` and backend profile sync.
  - Modal initialization and dynamic form validation handlers.
  - Live AI chatbot message exchange.

---

## 8. Media Storage (`media/`)

The `media/` directory stores dynamic user-uploaded content (excluded from version control via `.gitignore`):

- `event_images/`: Uploaded event cover photos and banner images.
- `resource_images/`: Uploaded equipment, room, and hardware catalog photos.
- `profile_pics/`: User profile avatars.
- `ticket_qrs/`: Generated PNG QR codes containing signed verification tokens.

---

## 9. Role-Based Access Control (RBAC) Permissions Matrix

EventOS implements a 4-tier Role-Based Access Control system:

```
+---------------------------------------------------------------------------------------+
|                                    PERMISSIONS MATRIX                                 |
+----------------------+----------------+------------+------------------+---------------+
| Feature / Action     |  Superadmin    |   Admin    |  Event Manager   |  Participant  |
+----------------------+----------------+------------+------------------+---------------+
| Manage User Roles    |       ✅       |     ✅     |        ❌        |      ❌       |
| View Audit Logs      |       ✅       |     ✅     |        ❌        |      ❌       |
| System Settings      |       ✅       |     ❌     |        ❌        |      ❌       |
| Create / Edit Events |       ✅       |     ✅     |        ✅        |      ❌       |
| Delete Events        |       ✅       |     ✅     |   ✅ (Own Only)  |      ❌       |
| Manage Resources     |       ✅       |     ✅     |        ✅        |      ❌       |
| Manage Budgets       |       ✅       |     ✅     |        ✅        |      ❌       |
| Scan Attendee QRs    |       ✅       |     ✅     |        ✅        |      ❌       |
| Publish Broadcasts   |       ✅       |     ✅     |        ✅        |      ❌       |
| Register for Events  |       ✅       |     ✅     |        ✅        |      ✅       |
| Download Own Tickets |       ✅       |     ✅     |        ✅        |      ✅       |
| Direct & Group Chat  |       ✅       |     ✅     |        ✅        |      ✅       |
| AI Assistant Access  |       ✅       |     ✅     |        ✅        |      ✅       |
+----------------------+----------------+------------+------------------+---------------+
```

---

## 10. End-to-End Request & Data Flow

### Example Flow: Participant Registers for an Event & Receives a QR Ticket

1. **User Action**: Participant clicks "Register" on `/events/4/register/`.
2. **Routing**: `EventManagement/urls.py` routes request to `event/urls.py` -> `views.self_register_event`.
3. **Permission Check**: `@login_required` verifies session identity.
4. **Business Logic Execution**:
   - `views.self_register_event` checks `Event.capacity` against registered `Member` count.
   - If capacity is available, a new `Member` record is created.
   - A `Ticket` record is generated with a unique ticket number (`TKT-4-XXXXXX`).
5. **Utility Execution**: `utils.generate_qr_code` generates a QR PNG containing ticket verification metadata and saves it to `media/ticket_qrs/`.
6. **Task Dispatch**: Celery task `send_event_reminder_email_task` is scheduled for 24 hours before event start.
7. **Response Render**: Participant is redirected to `templates/event/registration-success.html` displaying their digital ticket pass and downloadable QR code.

---

*Document generated for EventOS (Event Management System) — Comprehensive Codebase & Architecture Guide.*
