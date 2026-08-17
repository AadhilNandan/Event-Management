# EventOS: Organizer & Admin Portal Documentation
### Technical System Documentation & User Guide for Staff/Coordinator Accounts

---

## 1. Overview
The **Organizer & Admin Portal** on EventOS is the control center of the campus event management system. It provides campus coordinators and staff members with tools to schedule events, manage registrations, track vendor contracts, oversee logistic resources, review budgets, and perform ticket check-ins using scanner technologies.

---

## 2. Key Features

### 2.1 Complete Dashboard Analytics
*   **Administrative Stat Cards:** Displays real-time metrics for total active events, registered members, total categories, and completion counts. Includes quick-navigation arrow overlays.
*   **Comprehensive AI Insights:** Integrates live data contexts, analyzing registration limits and expense logs. Highlighted overruns and deficits are analyzed via Google Gemini in real-time.
*   **Financial Quick-Link:** Seamless redirect drawer to budgets and ledgers.

### 2.2 Event Creation & Cloning Pipeline
*   **Event Wizard:** Multi-field forms to schedule events, set participant caps, assign venues, and register categories.
*   **Cloning Tool:** Duplicate existing events (retaining schedules and categories) to streamline recurring meets.

### 2.3 Financial & Budget Audits
*   **Interactive Budgets:** Set total budget limits for individual events.
*   **Expense Tracker:** Log, categorize (Catering, AV, Decoration, etc.), and track invoices.
*   **Approval Queue:** Authorize logged expenses to dynamically update remaining balances.
*   **Unified Export Framework:** Extract financial audit records to CSV tables or ReportLab PDF ledgers.

### 2.4 Logistics & Warehouse Management
*   **Venues Directory:** Register venues, track physical address locations, and verify attendance capacities.
*   **Resource Inventories:** Log resources (projectors, stages, tables, etc.), specify quantities, and allocate them to events to prevent double-booking.

### 2.5 Third-Party Vendor Contracts
*   **Vendor Directory:** Store contact information, service categories, and phone/emails for external suppliers.
*   **Contract Tracker:** Draft contract costs, outline agreements, and monitor timelines.

### 2.6 QR Scanner & Ticket Check-In
*   **Webcam Scanner:** A browser-based check-in page that uses webcam access to scan attendee QR codes.
*   **Attendance Logging:** Validates and logs check-ins, marking tickets as `USED` and timestamping attendee entries.

---

## 3. Libraries & Modules Used

### 3.1 Backend Dependencies (Python)
*   **Django Core (v6.0.7):** Core MTV routing, CSRF protection, and SQLite ORM query manager.
*   **google-generativeai (Gemini 3.6 Flash):** Analyzes statistics contexts to output structured JSON dashboard insights.
*   **ReportLab:** Generates financial statements and attendee logs as formatted PDF sheets.

### 3.2 Frontend Dependencies (HTML/CSS/JS)
*   **Bootstrap 5 (CSS/JS) & Crispy Forms:** Renders administrative layouts, modals, forms, and custom widgets.
*   **Html5-Qrcode:** Lightweight library used to access camera streams and decode QR codes client-side.
*   **Chart.js:** Renders interactive category distribution graphs and status bar indicators.

---

## 4. Security & Authorization Rules
The admin portal implements strict role-based permission locks:
*   **Staff Guard Decorators:** Views check `request.user.is_staff` or organizer associations. Attempted bypasses by student/participant accounts raise `PermissionDenied` and return `403 Forbidden` status.
*   **CSRF Enforcement:** All form structures use Django CSRF tokens to block Cross-Site Request Forgery.
*   **Soft Deletes & Audits:** Key records (categories, venues, resources) use an `is_active` boolean field for soft deletes, preserving historical relations in SQLite.
