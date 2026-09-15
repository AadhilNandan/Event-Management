# 🌐 Smart Event Planning Platform with Resource Coordination System
### Complete Project Architecture & Codebase File Guide
**Powered by EventOS | Infosys Springboard Virtual Internship Project**

This document provides a comprehensive, exhaustive walkthrough of every file, module, folder, and directory within the **Smart Event Planning Platform with Resource Coordination System (EventOS)** repository. It outlines the architectural purpose, data flow, responsibilities, and interactions of every component in the codebase.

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

The **Smart Event Planning Platform with Resource Coordination System** is built on the **Django MTV (Model-Template-View)** pattern, augmented with real-time AI intelligence, camera-based QR scanner verification, resource allocation engines, and a RESTful API layer:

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
         |  ORM / Models |    | AI Assistant  |  | REST API |  | Template Engine   |
         | (PostgreSQL / |    | (Google GenAI |  | (DRF     |  | (Django DTL +     |
         |    SQLite)    |    | Gemini Flash) |  | Routers) |  |  Custom Themes)   |
         +---------------+    +---------------+  +----------+  +-------------------+
```

---

## 2. Complete Directory & File Tree

```text
Event Management/
├── .env.example                               # Safe template for environment variables
├── .gitignore                                 # Git rules for ignoring credentials, db, media & cache
├── Dockerfile                                 # Multi-stage production container definition
├── docker-compose.yml                         # Orchestration for Django, PostgreSQL & Redis
├── entrypoint.sh                              # Docker runtime initialization & migration script
├── manage.py                                  # Django CLI management executable
├── requirements.txt                           # Pinned Python package dependencies
├── LICENSE                                    # MIT Open Source License
├── README.md                                  # Repository overview and onboarding guide
├── Software_Project_Documentation.md          # Technical SRS & system design specification
├── documentation_admin.md                     # Administrator & Coordinator operations manual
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
│   ├── models.py                              # Full database schema (21 interconnected models)
│   ├── serializers.py                         # DRF model serializers for JSON responses
│   ├── signals.py                             # Automated profile creation & change audit signals
│   ├── tasks.py                               # Background task jobs (emails, reminders)
│   ├── tests.py                               # Comprehensive automated test suite
│   ├── urls.py                                # Complete app routing table (70+ URL patterns)
│   ├── utils.py                               # Helper utilities (QR generator, PDF exports, AI logic)
│   ├── views.py                               # Business logic & controller views
│   │
│   ├── templatetags/                          # Custom Django Template Tag Library
│   │   ├── __init__.py
│   │   └── custom_tags.py                     # Custom template filters & formatting helpers
│   │
│   └── migrations/                            # Schema Version History & Data Migrations
│       ├── 0001_initial.py                    # Base event, category, member tables
│       ├── ...                                # Evolutionary schema migrations
│       ├── 0018_update_roles_and_add_changelog.py # Standardized 4-tier RBAC & RoleChangeLog audit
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
│       └── logo.png                           # EventOS brand logo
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
│   │   ├── login.html                         # User sign-in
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
│   │   ├── create-event.html                  # Event creation form
│   │   ├── edit-event.html                    # Event modification form
│   │   ├── delete-event.html                  # Event cancellation confirmation modal
│   │   ├── event-calendar.html                # Interactive event schedule
│   │   ├── self-register.html                 # Participant public event enrollment
│   │   ├── registration-success.html          # Registration confirmation with QR ticket
│   │   ├── waiting-list.html                  # Overflow capacity waiting queue
│   │   ├── qr-scanner.html                    # Webcam attendee check-in scanner
│   │   └── partials/                          # Modular Sub-Components for Event Details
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
│   │   ├── edit_sponsor.html                  # Update sponsor details
│   │   └── delete_sponsor.html                # Delete sponsor confirmation
│   ├── contract/                              # Legal & Vendor Contracts
│   │   ├── contract_list.html                 # Contract registry with status filters
│   │   ├── create_contract.html               # Draft contract form
│   │   ├── edit_contract.html                 # Modify contract terms
│   │   └── delete_contract.html               # Remove contract confirmation
│   ├── budget/                                # Financial & Expense Tracking
│   │   ├── budget_list.html                   # Event budgets overview
│   │   ├── budget_details.html                # Detailed expense breakdown vs allocated cap
│   │   ├── create_budget.html                 # Allocate budget to an event
│   │   └── create_expense.html                # Log receipt/expenditure against budget
│   ├── ticket/                                # Ticketing & Access Passes
│   │   ├── ticket-list.html                   # Ticket roster & scan status
│   │   ├── ticket-details.html                # Digital ticket pass with QR code
│   │   └── ticket_details.html                # Alternate ticket view
│   ├── announcement/                          # Broadcast Announcements
│   │   ├── announcement_list.html             # Broadcast feed & audience filters
│   │   ├── announcement_details.html          # Full announcement view
│   │   ├── create_announcement.html           # Publish new broadcast form
│   │   └── edit_announcement.html             # Update broadcast
│   ├── chat/                                  # Real-time Communication
│   │   ├── chat_dashboard.html                # Central messaging hub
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
    ├── profile_photos/                        # User avatars
    ├── ticket_qrs/                            # Generated QR code image files
    └── ticket_pdfs/                           # Generated PDF ticket downloads
```

---

## 3. Root Configuration & Deployment Files

### `manage.py`
- **Purpose**: The primary CLI entry point for Django management commands (`runserver`, `migrate`, `makemigrations`, `createsuperuser`, `collectstatic`, `test`).

### `requirements.txt`
- **Key Packages**:
  - `Django`: Core web application framework.
  - `django-crispy-forms` & `crispy-bootstrap5`: Form rendering with unified Bootstrap 5 styles.
  - `djangorestframework`: REST API serialisation, ViewSets, and API routing.
  - `google-generativeai`: Official Google Gemini SDK for conversational AI chatbot and contextual insights.
  - `qrcode` & `Pillow`: High-resolution QR code generation and image processing.
  - `ReportLab`: Programmatic generation of branded PDF tickets and financial audit sheets.
  - `whitenoise`: Efficient static asset delivery.
  - `psycopg2-binary`: PostgreSQL production database adapter.
  - `python-dotenv`: Automated `.env` environment variable loader.

### Containerization & Deployment Files
- `Dockerfile`: Multi-stage Python 3.11-slim container specification.
- `docker-compose.yml`: Multi-service orchestration for web app and database services.
- `entrypoint.sh`: Automated migration executor, static asset compiler, and WSGI launcher.
- `.env.example`: Secure template for environment variable configuration.

---

## 4. Django Project Configuration Module (`EventManagement/`)

- **`settings.py`**: Central configuration file managing installed apps, middleware, template context processors, database routing (PostgreSQL/SQLite), authentication backends, and static/media roots.
- **`urls.py`**: Root URL routing table linking the Django administration panel (`/admin/`), app endpoints, and static/media handling.
- **`wsgi.py` / `asgi.py`**: Web server gateway interfaces for production deployment.
- **`celery.py`**: Distributed background worker configuration.

---

## 5. Core Application Module (`event/`)

### 5.1 Models & Database Schema (`models.py`)

`event/models.py` defines 21 relational database models rooted in a robust `BaseModel` architecture:

| Model Name | Description & Key Fields | Relationships |
| :--- | :--- | :--- |
| **`BaseModel`** (Abstract) | Provides standard auditing fields: `created_at`, `updated_at`, `created_by`, `updated_by`, `is_active`. | Base for all core models |
| **`UserProfile`** | Extends Django `User` with 4-tier RBAC (`Admin`, `Organizer`, `Volunteer`, `Participant`), bio, phone, theme preferences (`light`, `dark`, `system`), 6 accent colors, 4 typography fonts, border radius, compact mode, animations, timezone, and language. | `OneToOneField(User)` |
| **`RoleChangeLog`** | Permanent security audit trail recording user role transitions (`old_role` -> `new_role`), actor (`changed_by`), timestamp, and justification notes. | `ForeignKey(User)` |
| **`Category`** | Event classifications with name, unique code, description, image thumbnail, priority (`High`, `Medium`, `Low`), and status (`Active`, `Inactive`). | Referenced by `Event` |
| **`Venue`** | Campus venues with name, capacity, location, amenities, description, operational hours (`available_from`, `available_to`), image, and bookable status. | Referenced by `Event` |
| **`Sponsor`** | Brand partners with name, corporate logo, website URL, contact person, email, phone, and description. | Many-to-Many with `Event` |
| **`Event`** | Central operational entity with title, category, venue, start/end dates and times, capacity limit, registration deadline, banner, rich descriptions, operational requirements, status (`Active`, `Pending`, `Completed`, `Cancelled`), visibility (`Public`, `Private`), and waiting list toggle. | `ForeignKey(Category)`, `ForeignKey(Venue)`, `ManyToMany(Sponsor)`, `ManyToMany(User, organizers)` |
| **`Member`** | Enrolled attendee or staff record with participant name, email, phone, department, academic year (1st–4th, PG), role (`Participant`, `Volunteer`, `Organizer`), registration number, UUID, emergency contact, check-in/out timestamps, and payment status. | `ForeignKey(Event)`, `ForeignKey(User)` |
| **`Contact`** | Helpdesk and inquiry submissions with name, email, subject, message, submission timestamp, and optional link to authenticated user. | `ForeignKey(User, optional)` |
| **`Message`** | Communication system supporting direct private messaging (1-on-1) and event-specific community chat channels with read receipts (`is_read`). | `ForeignKey(User, sender)`, `ForeignKey(User, recipient)`, `ForeignKey(Event)` |
| **`Resource`** | Inventory assets (Equipment, Transportation, Staff, Other) with asset name, total stock quantity, description, and catalog photo. | Assigned via `ResourceAllocation` |
| **`ResourceAllocation`** | Resource assignment mapping quantities of a `Resource` to a specific `Event`. | `ForeignKey(Event)`, `ForeignKey(Resource)` |
| **`Ticket`** | Attendee access passes with UUID, ticket number (`TKT-XXXXXXXX`), QR code image, PDF file, issue/expiry dates, and status (`Active`, `Used`, `Cancelled`). | `ForeignKey(Member)`, `ForeignKey(Event)` |
| **`Attendance`** | Verifiable entry log with check-in/out timestamps, status (`Present`, `Absent`), verifying staff user, and verification device info. | `ForeignKey(Event)`, `ForeignKey(Member)`, `ForeignKey(User, verified_by)` |
| **`Vendor`** | External contractors with service category, contact person, email, phone, physical address, and 5-star performance rating. | Linked via `Contract` |
| **`Contract`** | Commercial agreements between an `Event` and a `Vendor` with contract amount, agreement terms, start/end dates, status (`Pending`, `Active`, `Completed`, `Terminated`), and uploaded signed document. | `ForeignKey(Event)`, `ForeignKey(Vendor)` |
| **`Budget`** | Financial budget allocation envelope assigned to an event. | `OneToOneField(Event)` |
| **`Expense`** | Granular receipt logged against a `Budget` under Catering, AV, Decoration, Marketing, or Others, with invoice attachment and approval status (`approved`). | `ForeignKey(Budget)` |
| **`EventImage`** | Multi-photo gallery images linked to an event with caption, display order, and cover photo flag. | `ForeignKey(Event)` |
| **`EventAttachment`** | Downloadable files (PDFs, docs, brochures) attached to an event with auto-recorded file size and type. | `ForeignKey(Event)` |
| **`Announcement`** | Targeted platform broadcasts with title, content, audience filter (`All`, `Admin`, `Organizer`, `Volunteer`, `Viewer`), and optional event link. | `ForeignKey(Event, optional)` |

---

## 5.2 Views & Business Logic (`views.py`)

`event/views.py` orchestrates business logic across distinct domains:
* **Authentication**: Login with role redirection, registration, profile editor, and password reset flows.
* **Dashboard & AI Insights**: KPI aggregation, AI-driven contextual alerts, and registration status summaries.
* **Resource Coordination**: Logistics asset catalogue and conflict-free allocation checks.
* **Event Operations**: Full CRUD, one-click cloning (`duplicate_event`), administrative review (`approve_event`), interactive calendar API feed, and public self-registration (`event_self_register`).
* **Ticketing & QR Verification**: Ticket wallet, PDF generation via ReportLab, live camera scanner (`qr_scanner_view`), and ticket validation API (`api_checkin`).
* **Finances**: Budget initialization, expense logging, invoice uploads, and approval workflow (`approve_expense`).
* **Vendor & Contract Relations**: Supplier directory, contract drafting, and performance rating updates.
* **RBAC & User Administration**: User role assignments (`update_user_role`) and audit logging.
* **Targeted Announcements & Messaging**: Audience-filtered bulletin publishing, 1-on-1 direct chat, and event group chatrooms.
* **Global Search**: High-speed JSON autocomplete endpoint searching across all entities.

---

## 5.3 RBAC Access Control Decorators (`decorators.py`)

- **`@role_required(allowed_roles)`**: Verifies that `request.user.profile.role` matches allowed roles before permitting view execution. Unauthorized requests return `403 Forbidden`.
- **`@admin_required`**: Restricts access exclusively to platform `Admin` users.
- **`@organizer_required`**: Allows access to `Admin` and `Organizer` users.
- **`@volunteer_required`**: Allows access to `Admin`, `Organizer`, and `Volunteer` users.

---

## 5.4 Database Signals (`signals.py`)

- **`create_user_profile` (`post_save` on `User`)**: Automatically initializes a `UserProfile` defaulting to `participant` whenever a new user registers.
- **`log_role_change` (`pre_save` on `UserProfile`)**: Detects role modifications and creates a permanent entry in `RoleChangeLog`.

---

## 5.5 URL Routing Table (`urls.py`)

Comprehensive URL routing structure:
* **Public & Auth**: `/`, `/contact/`, `/login/`, `/logout/`, `/register/`, `/password-reset/`, `/profile/`
* **Dashboard & Search**: `/dashboard/`, `/search/`, `/api/chat-assistant/`, `/api/profile/preferences/`
* **Events**: `/event/`, `/event/create/`, `/event/<id>/`, `/event/<id>/edit/`, `/event/<id>/delete/`, `/event/<id>/duplicate/`, `/event/<id>/approve/`, `/event/<id>/register/`, `/event/calendar/`, `/api/events/calendar/`
* **Members & Waitlist**: `/member/`, `/member/add/`, `/member/<id>/`, `/member/<id>/edit/`, `/member/<id>/delete/`, `/joined-events/`, `/completed-events/`, `/event/<id>/waiting-list/`, `/event/<id>/waiting-list/promote/<member_id>/`
* **Tickets & Scanner**: `/tickets/`, `/tickets/<uuid>/`, `/tickets/<uuid>/pdf/`, `/tickets/<uuid>/reset/`, `/qr-scanner/`, `/attendance/`, `/api/checkin/`, `/api/attendance/`
* **Venues & Logistics**: `/venue/`, `/venue/create/`, `/venue/<id>/`, `/venue/<id>/edit/`, `/venue/<id>/delete/`, `/resource/`, `/resource/create/`, `/resource/<id>/edit/`, `/resource/<id>/delete/`, `/resource/allocate/`, `/resource/allocation/<id>/delete/`
* **Vendors & Contracts**: `/vendor/`, `/vendor/create/`, `/vendor/<id>/edit/`, `/vendor/<id>/delete/`, `/contract/`, `/contract/create/`, `/contract/<id>/edit/`, `/contract/<id>/delete/`
* **Budgets & Expenses**: `/budget/`, `/budget/create/`, `/budget/<id>/`, `/budget/<id>/delete/`, `/expense/create/`, `/expense/<id>/approve/`, `/expense/<id>/delete/`
* **Announcements**: `/announcement/`, `/announcement/create/`, `/announcement/<id>/`, `/announcement/<id>/edit/`, `/announcement/<id>/delete/`, `/announcement/<id>/unarchive/`
* **Chat**: `/messages/`, `/messages/direct/<user_id>/`, `/messages/direct/<user_id>/send/`, `/events/<id>/chat/`, `/events/<id>/chat/send/`, `/events/<id>/chat/messages/`, `/messages/mark-read/<user_id>/`
* **Role Governance**: `/users/roles/`, `/users/roles/<user_id>/update/`
* **REST API**: `/api/categories/`, `/api/venues/`, `/api/events/`, `/api/members/`, `/api/vendors/`, `/api/budgets/`

---

## 6. Frontend Presentation Layer (`templates/`)

All views are built with semantic HTML5, Django Template Language (DTL), and responsive Bootstrap 5:
- **`templates/base/`**: Master shell (`base.html`), navigation (`navbar.html`), sidebar with RBAC visibility locks (`sidebar.html`), footer (`footer.html`), global search modal, and AI chat widget.
- **`templates/dashboard/`**: Central command center with metric cards, AI Insights feed, and activity feeds.
- **`templates/roles/`**: Role assignment matrix and audit history log.
- **`templates/event/`**: Event directory, detail tabs, creation forms, calendar schedule, waitlist queue, and camera QR scanner.
- **`templates/ticket/`**: Digital ticket cards, QR displays, and attendance verification screens.
- **`templates/budget/` & `templates/vendor/`**: Financial ledgers, expense approval forms, supplier cards, and contract archives.
- **`templates/chat/`**: Direct 1-on-1 chatrooms and event group messaging interfaces.

---

## 7. Static Assets & Styling Layer (`static/`)

- **`static/css/style.css`**: Core design system with CSS custom properties (colors, typography, glassmorphism tokens, card elevations).
- **`static/css/dark-mode.css`**: Dark mode theme variables and high-contrast dark overrides.
- **`static/css/dashboard.css`**, **`forms.css`**, **`tables.css`**, **`chat.css`**: Component-specific modular stylesheets.
- **`static/js/main.js`**: Dynamic client-side logic (CSRF helpers, theme switcher persistence, global search modal triggers, AI chat communications, and modal handlers).

---

## 8. Role-Based Access Control (RBAC) Permissions Matrix

```
+---------------------------------------------------------------------------------------+
|                                    PERMISSIONS MATRIX                                 |
+----------------------+----------------+------------+------------------+---------------+
| Feature / Action     |     Admin      | Organizer  |    Volunteer     |  Participant  |
+----------------------+----------------+------------+------------------+---------------+
| Manage User Roles    |       ✅       |     ❌     |        ❌        |      ❌       |
| View Audit Logs      |       ✅       |     ❌     |        ❌        |      ❌       |
| Create / Edit Events |       ✅       |     ✅     |        ❌        |      ❌       |
| Duplicate / Approve  |       ✅       |     ✅     |        ❌        |      ❌       |
| Resource Allocations |       ✅       |     ✅     |        ❌        |      ❌       |
| Manage Budgets       |       ✅       |     ✅     |        ❌        |      ❌       |
| Approve Expenses     |       ✅       |     ❌     |        ❌        |      ❌       |
| Manage Vendors       |       ✅       |     ✅     |        ❌        |      ❌       |
| Scan Attendee QRs    |       ✅       |     ✅     |        ✅        |      ❌       |
| Publish Broadcasts   |       ✅       |     ✅     |        ❌        |      ❌       |
| Self-Register Events |       ✅       |     ✅     |        ✅        |      ✅       |
| Download PDF Tickets |       ✅       |     ✅     |        ✅        |      ✅       |
| Direct & Group Chat  |       ✅       |     ✅     |        ✅        |      ✅       |
| AI Assistant Access  |       ✅       |     ✅     |        ✅        |      ✅       |
| Custom Styling Suite |       ✅       |     ✅     |        ✅        |      ✅       |
+----------------------+----------------+------------+------------------+---------------+
```

---

## 9. End-to-End Request & Data Flow

### Example Flow: Participant Self-Registers for an Event & Receives a QR Ticket
1. **User Action**: Participant browses public event catalogue and clicks "Register" on `/event/3/register/`.
2. **Routing**: Request is routed through `EventManagement/urls.py` -> `event/urls.py` -> `views.event_self_register`.
3. **Authentication & Validation**: `@login_required` verifies active user session. Form validates academic year and contact details.
4. **Capacity & Waitlist Check**:
   - If event is at capacity (`members.count() >= max_participants`), member is enrolled with `status='Pending'` in the waiting list.
   - If spots remain, member is enrolled with `status='Active'`.
5. **Ticket Generation**: An `Active` member triggers automated creation of a `Ticket` record with a unique `ticket_number` (`TKT-XXXXXXXX`) and UUID token.
6. **QR Code Encoding**: System generates a scannable QR code storing the ticket validation UUID.
7. **Response & PDF Access**: User is redirected to `/registration-success/<uuid>/` where they can view their ticket pass or download a formatted PDF ticket generated via ReportLab.
8. **Check-In Verification**: At event entrance, a Volunteer scans the ticket QR using `/qr-scanner/`, which calls `/api/checkin/`, validates the token, marks ticket status as `Used`, and logs an `Attendance` record with timestamp.

---

*Document generated for Smart Event Planning Platform with Resource Coordination System (EventOS) — Comprehensive Architecture & Codebase Guide.*
