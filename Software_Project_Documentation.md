<p align="center">
  <img src="static/images/logo.png" alt="EventOS Logo" width="380"/>
</p>

# SMART EVENT PLANNING PLATFORM WITH RESOURCE COORDINATION SYSTEM

### Technical Project Report & Software Documentation

**Powered by EventOS | Infosys Springboard Virtual Internship Project**

---

## 1. COVER PAGE

- **Project Title:** Smart Event Planning Platform with Resource Coordination System
- **Brand / Organization:** EventOS
- **Domain:** Web Application Development (Backend, Frontend & Distributed Architecture)
- **Technology Stack:** Python 3, Django Web Framework, SQLite / PostgreSQL, Bootstrap 5, HTML5, CSS3, ReportLab, Google Gemini AI, QRious.js, Html5-Qrcode, Django REST Framework
- **Internship Organization:** Infosys Springboard Virtual Internship
- **Prepared By:**
  - **Student / Developer Name:** AADHIL (EventOS)
  - **Department:** Computer Science & Engineering
- **Date of Submission:** August 2026
- **Project Status:** Production-Ready System (Complete Enterprise Implementation)

---

## 2. CERTIFICATE

### INFOSYS SPRINGBOARD VIRTUAL INTERNSHIP

#### DEPARTMENT OF COMPUTER SCIENCE & ENGINEERING

This is to certify that the technical project report entitled **"Smart Event Planning Platform with Resource Coordination System"** (developed by **EventOS / Aadhil**) is a bona fide record of the work carried out in fulfillment of the requirements for the **Infosys Springboard Virtual Internship**.

The project has been evaluated and verified to satisfy the engineering, design, security, and architectural standards required for the completion of the internship.

\
**Internal Examiner** \
_Date:_ ********\_\_********

\
**External Examiner** \
_Date:_ ********\_\_********

---

## 3. ACKNOWLEDGEMENT

The development of the **Smart Event Planning Platform with Resource Coordination System (EventOS)** has been an enriching engineering journey bridging academic computer science principles with industry-standard full-stack web development.

Sincere gratitude is extended to the **Infosys Springboard** program coordinators and mentors for offering this structured virtual internship platform. The technical roadmaps, architectural guidelines, and evaluation rubrics provided throughout the program were invaluable in guiding the design and development of this application.

Gratitude is also due to peers, mentors, and faculty advisors for their feedback during code reviews, UI evaluations, and load-testing phases.

---

## 4. TABLE OF CONTENTS

1.  **Cover Page**
2.  **Certificate**
3.  **Acknowledgement**
4.  **Table of Contents**
5.  **Executive Summary**
6.  **Introduction**
    - 6.1 Background & Context
    - 6.2 Problem Statement
    - 6.3 Existing Systems & Limitations
    - 6.4 Proposed Solution: Smart Event Planning Platform with Resource Coordination System
    - 6.5 Project Objectives & Scope
7.  **Requirement Analysis**
    - 7.1 Functional Requirements
    - 7.2 Non-Functional Requirements
    - 7.3 Hardware & Network Requirements
    - 7.4 Software Requirements & Runtime Environment
8.  **Technology Stack & Architectural Components**
9.  **System Architecture & Data Flows**
10. **Directory & Module Structure**
11. **Database Design & Model Specifications** (21 Relational Models)
12. **System Modules Description**
13. **Role-Based Access Control (RBAC) & Security Policies**
14. **Implementation Methodologies & Design Patterns**
15. **Feature Matrix & Capabilities**
16. **User Interface Outlines & Visual Wireframes**
17. **Testing, Verification & Quality Assurance**
18. **Engineering Challenges Faced & Resolutions**
19. **Future Roadmap & Scalability Scope**
20. **Conclusion**
21. **References**

---

## 5. EXECUTIVE SUMMARY

The **Smart Event Planning Platform with Resource Coordination System** (developed under **EventOS**) is an integrated, production-ready campus and enterprise event management platform. Built using Python, Django, HTML5/CSS3/JavaScript, Bootstrap 5, and the Google Gemini AI API, the platform centralizes all operational facets of institutional events.

Key system capabilities include:

- **4-Tier Role-Based Access Control (RBAC):** Distinct operational interfaces for Admins, Organizers, Volunteers, and Participants with complete audit logging (`RoleChangeLog`).
- **Resource Coordination & Warehouse Management:** Dynamic tracking of campus equipment, staging, and transport assets with conflict-free allocation algorithms preventing double-booking.
- **Real-Time Check-In & Ticketing:** Automated alphanumeric ticket generation, high-contrast QR codes, webcam scanning terminals (`Html5-Qrcode`), and branded ReportLab PDF downloads.
- **Hybrid AI Assistant & Contextual Intelligence:** Google Gemini AI assistant with zero-cost local rule-based fallback and privacy-filtered dashboard insights.
- **Financial Accounting & Vendor Relations:** Event budget ceilings, itemized expense ledgers with invoice uploads and multi-tier approval queues, alongside vendor directory and legal contract tracking.
- **Logistics, Venues & Warehouse Inventory:** Venue booking management with conflict prevention and inventory asset allocation.
- **Real-Time Communications & Broadcasts:** 1-on-1 direct messaging, event community chatrooms, and audience-targeted announcements.
- **Modern UI & Personalization:** Custom design system with Light/Dark/System modes, 6 HSL accent colors, 4 typography choices, accessibility options, and instant global search.

---

## 6. INTRODUCTION

### 6.1 Background & Context

Colleges and academic institutions host hundreds of technical symposia, cultural festivals, workshops, sports tournaments, and administrative conferences annually. Managing these disparate activities using spreadsheets and fragmented chat groups results in communication breakdowns, double-booked venues, untracked budget overruns, and slow manual check-in queues.

### 6.2 Problem Statement

Traditional campus event coordination suffers from:

1. **Uncoordinated Resource & Asset Allocation:** Shared AV equipment, auditoriums, and transport logistics are booked concurrently without availability validation.
2. **Dispersed Registrations:** Lack of a centralized self-registration hub and automated waitlist handling.
3. **Slow Attendee Check-In:** Paper roll-calls at event venues cause delays and entry fraud.
4. **Uncoordinated Financial Tracking:** Expense receipts and vendor contracts get lost across departmental handoffs.
5. **Security Gaps:** Lack of role isolation allows unauthorized access to internal budgets and contracts.

### 6.3 Proposed Solution: Smart Event Planning Platform with Resource Coordination System

The **Smart Event Planning Platform with Resource Coordination System** (EventOS) unifies all campus event operations into a single secure platform with role-based security, conflict-free resource scheduling, instant QR scanning, automated PDF ticketing, financial audits, AI assistance, and real-time messaging.

---

## 7. REQUIREMENT ANALYSIS

### 7.1 Functional Requirements

- **FR-01 Authentication & Profile Governance:** Multi-identifier login (username or email), self-registration, password reset, avatar uploads, and UI theme preferences.
- **FR-02 Role-Based Authorization:** Strict enforcement of 4 roles (`Admin`, `Organizer`, `Volunteer`, `Participant`) with an immutable role change audit trail.
- **FR-03 Event Lifecycle Management:** Scheduling, editing, one-click cloning, administrative approvals, capacity enforcement, gallery images, attachments, and calendar API sync.
- **FR-04 Attendee Self-Registration & Waitlist:** Instant enrollment, capacity checks, automatic placement on waiting list when full, and organizer promotion.
- **FR-05 Digital Ticketing & Webcam Check-In:** Unique alphanumeric ticket IDs, high-contrast QR generation, webcam scanner check-in, attendance logs, and ReportLab PDF downloads.
- **FR-06 Resource Coordination & Logistics:** Venue directory with capacity/booking checks and resource inventory tracking with allocation conflict prevention.
- **FR-07 Financial Auditing & Contracts:** Budget ceiling enforcement, multi-category expense ledgers, invoice attachments, approval workflows, vendor database, and signed contract storage.
- **FR-08 Communications & Broadcasts:** 1-on-1 direct messaging with unread badges, event group chatrooms, and audience-targeted announcements.
- **FR-09 AI Assistant & Insights:** Natural language event queries, contextual assistance, offline fallback, and live dashboard insight cards.
- **FR-10 Global Search & REST API:** Instant search modal (`Ctrl+K`) and full DRF REST API endpoints for external integrations.

### 7.2 Non-Functional Requirements

- **NFR-01 Security:** PBKDF2 password hashing, CSRF protection on all mutating requests, XSS sanitation, role-based URL guards, and soft deletes.
- **NFR-02 Performance:** Sub-100ms database queries, paginated lists, and client-side instant QR canvas rendering.
- **NFR-03 Reliability & Resilience:** Seamless offline fallback for AI features and transactional database updates.
- **NFR-04 Responsiveness & Accessibility:** Fully responsive design from mobile (375px) to ultrawide displays, WCAG contrast compliance, and reduced motion controls.

---

## 8. TECHNOLOGY STACK

```
+-------------------------------------------------------------------------------+
|                             TECHNOLOGY STACK MATRIX                           |
+-------------------+-----------------------------------------------------------+
| Backend Framework | Python 3.10+, Django Web Framework (v5.x / v6.x)          |
| REST API Layer    | Django REST Framework (DRF) with ModelViewSets            |
| Database Engine   | SQLite (Development) / PostgreSQL (Production)            |
| Frontend UI       | HTML5, CSS3 (Vanilla Design System), JavaScript (ES6+)    |
| Form Management   | django-crispy-forms, crispy-bootstrap5                    |
| AI Engine         | Google Gemini API (gemini-3.6-flash) + Local Rule Engine  |
| PDF Engine        | ReportLab Canvas & Table Generation                       |
| QR Code Engine    | qrcode[pil], QRious.js (Client-side), html5-qrcode (Scan) |
| Visual Analytics  | Chart.js Dynamic Visualizations                           |
| Static Assets     | WhiteNoise Storage & Compression                          |
| Containerization  | Docker, Docker Compose, Gunicorn / WSGI                   |
+-------------------+-----------------------------------------------------------+
```

---

## 9. DATABASE DESIGN & MODEL SPECIFICATIONS

The system features 21 interconnected relational database models inheriting from a standardized base model:

### 9.1 `BaseModel` (Abstract Base)

- `created_at` (DateTimeField, auto_now_add=True)
- `updated_at` (DateTimeField, auto_now=True)
- `created_by` (ForeignKey to User, null=True, SET_NULL)
- `updated_by` (ForeignKey to User, null=True, SET_NULL)
- `is_active` (BooleanField, default=True)

### 9.2 `UserProfile`

Extends Django's `User` model with user metadata, RBAC role, and customization preferences:

- `user` (OneToOneField to User, on_delete=CASCADE)
- `profile_photo` (ImageField, upload_to='profile_photos/')
- `bio` (TextField), `phone` (CharField)
- `role` (CharField: `admin`, `organizer`, `volunteer`, `participant`)
- `theme_preference` (`light`, `dark`, `system`), `accent_color` (`indigo`, `ocean`, `teal`, `rose`, `violet`, `emerald`)
- `font` (`plus-jakarta`, `inter`, `poppins`, `outfit`), `border_radius` (`sharp`, `rounded`, `extra-rounded`)
- `compact_mode` (BooleanField), `animations_enabled` (BooleanField), `reduced_motion` (BooleanField)
- `timezone` (CharField), `language` (CharField), `notifications_enabled` (BooleanField), `last_seen` (DateTimeField)

### 9.3 `RoleChangeLog`

Security audit trail recording all platform role modifications:

- `user` (ForeignKey to User)
- `old_role` (CharField), `new_role` (CharField)
- `changed_by` (ForeignKey to User, null=True, SET_NULL)
- `created_at` (DateTimeField, auto_now_add=True)
- `notes` (CharField)

### 9.4 `Category`

Event classification domain:

- `name` (CharField, max_length=100), `code` (CharField, unique=True, max_length=50)
- `description` (TextField), `image` (ImageField)
- `priority` (`High`, `Medium`, `Low`), `status` (`Active`, `Inactive`)

### 9.5 `Venue`

Campus facilities and rooms:

- `name` (CharField), `capacity` (IntegerField), `location` (CharField), `amenities` (TextField)
- `description` (TextField), `status` (`Active`, `Maintenance`, `Inactive`)
- `available_from` (TimeField), `available_to` (TimeField), `is_bookable` (BooleanField)

### 9.6 `Sponsor`

Corporate and institutional sponsors:

- `name`, `logo`, `website`, `contact_person`, `email`, `phone`, `description`

### 9.7 `Event`

Central operational entity:

- `name` (CharField, max_length=200), `category` (ForeignKey to Category, on_delete=PROTECT)
- `venue` (ForeignKey to Venue, null=True, on_delete=SET_NULL)
- `start_date`, `end_date`, `start_time`, `end_time`
- `max_participants` (IntegerField), `registration_deadline` (DateField)
- `banner` (ImageField), `description` (TextField), `full_description` (TextField)
- `sponsors` (ManyToManyField to Sponsor), `organizers` (ManyToManyField to User)
- `operational_requirements` (TextField)
- `status` (`Active`, `Pending`, `Completed`, `Cancelled`), `visibility` (`public`, `private`)
- `waiting_list_enabled` (BooleanField)

### 9.8 `Member`

Participant and staff registration roster:

- `user` (ForeignKey to User, null=True, on_delete=SET_NULL), `name`, `email`, `phone`
- `department`, `year` (`1st`, `2nd`, `3rd`, `4th`, `PG`), `event` (ForeignKey to Event)
- `role` (`Participant`, `Volunteer`, `Organizer`), `status` (`Active`, `Pending`, `Inactive`)
- `registration_number` (CharField, unique=True), `uuid` (UUIDField, unique=True)
- `organization`, `designation`, `emergency_contact`, `registration_date`
- `check_in_time`, `check_out_time`, `payment_status`

### 9.9 `Ticket`

Access passes:

- `uuid` (UUIDField, unique=True), `ticket_number` (CharField, unique=True)
- `member` (ForeignKey to Member), `event` (ForeignKey to Event)
- `qr_code` (ImageField), `pdf_file` (FileField)
- `issue_date`, `expiry_date`, `status` (`Active`, `Used`, `Cancelled`)

### 9.10 `Attendance`

Check-in verification records:

- `event` (ForeignKey to Event), `member` (ForeignKey to Member)
- `check_in_time`, `check_out_time`, `status` (`Present`, `Absent`)
- `verified_by` (ForeignKey to User, null=True, SET_NULL), `verification_device` (CharField)

### 9.11 `Resource` & `ResourceAllocation`

- `Resource`: `name`, `resource_type` (`Equipment`, `Transportation`, `Staff`, `Other`), `total_quantity`, `description`, `image`
- `ResourceAllocation`: `event` (ForeignKey to Event), `resource` (ForeignKey to Resource), `allocated_quantity`, `allocated_at`

### 9.12 `Vendor` & `Contract`

- `Vendor`: `name`, `service_category`, `contact_person`, `email`, `phone`, `address`, `rating`
- `Contract`: `vendor` (ForeignKey to Vendor), `event` (ForeignKey to Event), `contract_amount`, `status` (`Pending`, `Active`, `Completed`, `Terminated`), `start_date`, `end_date`, `terms`, `signed_document`

### 9.13 `Budget` & `Expense`

- `Budget`: `event` (OneToOneField to Event), `total_amount`
- `Expense`: `budget` (ForeignKey to Budget), `name`, `amount`, `category` (`Catering`, `AV`, `Decoration`, `Marketing`, `Others`), `invoice_document`, `approved` (BooleanField)

### 9.14 `EventImage` & `EventAttachment`

- `EventImage`: `event`, `image`, `caption`, `order`, `is_cover`, `created_at`
- `EventAttachment`: `event`, `file`, `name`, `file_type`, `file_size`, `uploaded_at`

### 9.15 `Announcement` & `Message` & `Contact`

- `Announcement`: `title`, `content`, `event` (ForeignKey, null=True), `audience` (`all`, `admin`, `organizer`, `volunteer`, `viewer`)
- `Message`: `sender` (ForeignKey to User), `recipient` (ForeignKey to User, null=True), `event` (ForeignKey to Event, null=True), `content`, `created_at`, `is_read`
- `Contact`: `user` (ForeignKey, null=True), `name`, `email`, `subject`, `message`, `submitted_at`

---

## 10. SYSTEM MODULES & FUNCTIONALITY

### 10.1 Authentication, RBAC & Role Audit Trail

- Multi-identifier authentication supporting username or email login.
- 4-tier role system (`Admin`, `Organizer`, `Volunteer`, `Participant`) enforced via `event/decorators.py`.
- Automated profile creation on registration and `RoleChangeLog` auditing on privilege modification.

### 10.2 Resource Coordination & Warehouse Logistics

- Real-time cataloging of campus inventory assets (Audio-Visual equipment, Transport vehicles, Staff personnel, and Staging).
- Dynamic resource allocation preventing asset double-booking across concurrent event schedules.

### 10.3 Dashboard Analytics & AI Insights Engine

- Live operational metric cards and upcoming event rosters.
- Gemini 3.6 Flash automated contextual analysis producing real-time insight cards with role-aware privacy filters and offline fallback logic.

### 10.4 Event Scheduling, Approval & Duplication

- Comprehensive event creation wizard, administrative approval workflows, one-click event duplication, multi-image gallery upload, downloadable attachments, and FullCalendar integration.

### 10.5 Digital Ticketing, QR Generation & Webcam Scanner

- Unique ticket numbers and UUID generation on registration.
- High-contrast client/server QR code generation.
- Browser-based camera scanner (`/qr-scanner/`) validating tickets, preventing duplicate check-ins, and recording attendance timestamps and verifying staff info.
- Dynamic ReportLab PDF ticket export.

### 10.6 Financial Ledgers & Vendor Contracts

- Budget ceiling management with visual burn-rate progress meters.
- Multi-category expense logging with invoice attachments and approval workflows.
- Vendor directory with performance ratings and signed PDF contract tracking.

### 10.7 Real-Time Communications & Broadcasts

- 1-on-1 direct messaging between users with read receipts.
- Scoped event community chatrooms for attendees and organizers.
- Audience-targeted broadcast bulletins.

### 10.8 Personalization & Accessibility Suite

- Theme customizer supporting Light, Dark, and System modes.
- 6 HSL accent palettes, 4 typography font choices, border radius settings, compact mode, and reduced motion toggles.

### 10.9 Global Instant Search & REST API

- Modal search dialog (`Ctrl+K`) for instantaneous across-the-board entity lookup.
- Full DRF ViewSets providing RESTful endpoints for external platforms.

---

## 11. TESTING & QUALITY ASSURANCE

### 11.1 Test Suite Overview

Over 65 automated test cases in `event/tests.py` covering:

1. **Authentication & RBAC:** Role validation, unauthorized access blocks (403), login lockout logic, and profile signals.
2. **Resource Coordination:** Inventory quantity decrement and conflict checking.
3. **Event Workflows:** Creation, editing, duplication, capacity limits, and waitlist overflow.
4. **Ticketing & Scanning:** QR verification, duplicate check-in rejection, and ticket reset workflows.
5. **Budgets & Expenses:** Budget ceiling enforcement and expense approval workflows.
6. **API Endpoints:** DRF ViewSet responses, status codes, and serialization integrity.

---

## 12. CONCLUSION & SUMMARY

The **Smart Event Planning Platform with Resource Coordination System (EventOS)** delivers a complete, production-ready web application solving the logistical, financial, communication, resource allocation, and check-in challenges of campus and enterprise events.

Through its modular Django architecture, 21 relational database models, 4-tier RBAC system, webcam QR check-in capabilities, conversational AI assistant, resource coordination engine, and custom theming suite, the system demonstrates the highest standards of full-stack engineering, fulfilling all requirements of the Infosys Springboard Virtual Internship.

---

_End of Technical Project Report — Smart Event Planning Platform with Resource Coordination System (EventOS)_
