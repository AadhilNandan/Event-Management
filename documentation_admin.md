# Smart Event Planning Platform with Resource Coordination System
### Organizer & Admin Portal Documentation
**Powered by EventOS | Comprehensive Operational & Technical User Guide**

---

## 1. Overview
The **Organizer & Admin Portal** for the **Smart Event Planning Platform with Resource Coordination System** (developed by **EventOS**) serves as the mission control center for campus event planning, logistics management, resource coordination, financial auditing, attendee verification, and team communications. Designed with enterprise-grade modularity and security, it empowers coordinators and administrators to manage complex institutional events from inception to post-event completion.

---

## 2. Role-Based Permissions & Administrative Tiers

The platform enforces a strict 4-tier Role-Based Access Control (RBAC) hierarchy backed by `event/decorators.py` and dynamic template filters:

```
                  +----------------------------------------------+
                  |                 Platform Admin               |
                  |  Full system governance, user roles, budgets |
                  +----------------------------------------------+
                                         |
                                         v
                  +----------------------------------------------+
                  |                   Organizer                  |
                  |  Event creation, venues, resources, chats    |
                  +----------------------------------------------+
                                         |
                                         v
                  +----------------------------------------------+
                  |                   Volunteer                  |
                  |  QR scanning, check-in, attendance logging   |
                  +----------------------------------------------+
                                         |
                                         v
                  +----------------------------------------------+
                  |                  Participant                 |
                  |  Self-registration, tickets, direct chats    |
                  +----------------------------------------------+
```

### Permission Matrix Summary
| Functional Area | Admin | Organizer | Volunteer | Participant |
|---|:---:|:---:|:---:|:---:|
| **Platform Settings & Role Management** | ✅ Full Control | ❌ | ❌ | ❌ |
| **View Audit Logs (`RoleChangeLog`)** | ✅ Full View | ❌ | ❌ | ❌ |
| **Create / Edit / Delete Any Event** | ✅ Full Access | ✅ (Assigned) | ❌ | ❌ |
| **Duplicate / Approve Events** | ✅ Full Access | ✅ Full Access | ❌ | ❌ |
| **Manage Categories, Venues & Sponsors** | ✅ Full Access | ✅ Full Access | ❌ (View Only) | ❌ |
| **Manage Resource Warehouse & Allocations** | ✅ Full Access | ✅ Full Access | ❌ | ❌ |
| **Manage Budgets & Approve Expenses** | ✅ Full Access | ✅ (View/Draft) | ❌ | ❌ |
| **Vendor Directory & Legal Contracts** | ✅ Full Access | ✅ Full Access | ❌ | ❌ |
| **Promote Waiting List Attendees** | ✅ Full Access | ✅ Full Access | ❌ | ❌ |
| **Webcam QR Scanner & Attendance Log** | ✅ Full Access | ✅ Full Access | ✅ Full Access | ❌ |
| **Publish Targeted Announcements** | ✅ Full Access | ✅ Full Access | ❌ | ❌ |
| **Event Group Chat & Direct Messaging** | ✅ Full Access | ✅ Full Access | ✅ Full Access | ✅ Full Access |

---

## 3. Detailed Operational Modules

### 3.1 📊 Dashboard & Contextual AI Intelligence
* **Live Operational Metrics:** High-level overview cards displaying active events, total registered members, categories, venues, and completion counts.
* **Contextual AI Insights Feed:** Continuously analyzes active database records to flag:
  * Over-capacity registrations and waitlist backlogs.
  * Budget exhaustion and pending unapproved expense spikes.
  * Venue scheduling conflicts and overlapping bookings.
* **Quick Navigation Drawers:** One-click shortcuts to pending expense approvals, upcoming registrations, and quick event creation.

### 3.2 🗓️ Event Lifecycle Management
* **Event Creation Wizard:** Schedule start/end dates, set capacity limits, select category, assign venues, upload high-resolution promotional banners, specify registration deadlines, and configure operational requirements.
* **Event Approval Workflow:** New events can be set to `Pending` and undergo administrative review before being marked `Active` for public registration.
* **One-Click Event Duplication:** Clone recurring events (workshops, annual festivals, weekly seminars) preserving category, schedule structure, and venues while generating fresh registration rosters.
* **Gallery & Media Management:** Upload multiple high-res event gallery images (`EventImage`) with custom captions, order priority, and cover photo designation.
* **Attachment Repository:** Attach downloadable documents, rulebooks, brochures, and schedules (`EventAttachment`) with automatic file size calculations.
* **Interactive Calendar View:** Unified calendar interface (`/event/calendar/`) backed by a dedicated JSON API (`/api/events/calendar/`) displaying scheduled, active, and completed events.

### 3.3 👥 Member Roster & Waiting List Automation
* **Attendee Directory:** Searchable and filterable roster of all registered participants, organizers, and volunteers across events.
* **Automated Registration Numbers:** Generates unique participant registration numbers and UUID identifiers.
* **Waiting List Management:** When an event reaches `max_participants`, subsequent registrants are automatically placed in a `Pending` waitlist queue.
* **One-Click Waitlist Promotion:** Organizers can promote waitlisted members to `Active` status when spots open up, automatically triggering ticket generation.

### 3.4 🎫 Ticketing, QR Verification & Webcam Check-In
* **Unique Ticket Generation:** Automatically generates secure alphanumeric ticket IDs (`TKT-XXXXXXXX`) and unique UUID keys for every confirmed registration.
* **Live Webcam QR Scanner (`/qr-scanner/`):**
  * Uses `html5-qrcode` to access laptop/desktop/mobile cameras.
  * Decodes scanned ticket QR payloads in real time.
  * Validates ticket existence and checks against duplicate entry attempts.
  * Automatically marks attendance as `Present`, sets check-in timestamp, and records the scanning device and verifying staff member.
* **Manual Attendance Roster:** Fallback interface to manually mark participants as `Present` or `Absent` and record custom check-out times.
* **Ticket Reset Utility:** Reset `USED` tickets back to `Active` in case of accidental scans or re-entry requirements.

### 3.5 💰 Financial Accounting, Budgets & Expense Approvals
* **Dedicated Event Budgets:** Define allocated expenditure ceilings per event.
* **Multi-Category Expense Ledger:** Log expenses under 5 standardized categories:
  * `Catering` — Food, refreshments, and banquets.
  * `AV` — Audio, lighting, staging, and projection equipment.
  * `Decoration` — Banners, stage styling, and floral arrangements.
  * `Marketing` — Digital ads, printing, and promotional merchandise.
  * `Others` — Incidental and miscellaneous operational expenses.
* **Invoice Upload & Verification:** Upload invoice documents/PDFs for every logged expense.
* **Expense Approval Queue:** Review and approve expenses to dynamically update remaining balance indicators and visual burn-rate charts.

### 3.6 🏢 Venues, Logistics & Warehouse Inventory
* **Venue Management:** Register campus halls, auditoriums, and labs with maximum capacity, address, operating hours (`available_from` / `available_to`), amenities list, and booking status.
* **Resource Warehouse & Coordination:** Catalog shared campus assets across 4 categories:
  * `Equipment` — Projectors, mics, sound consoles, cables.
  * `Transportation` — Campus shuttles, vans, logistics vehicles.
  * `Staff` — Security personnel, audio engineers, usher teams.
  * `Other` — Tables, chairs, barriers.
* **Resource Allocation Engine:** Allocate specific quantities of inventory items to events with automatic quantity validation to prevent resource over-allocation and scheduling conflicts.

### 3.7 🤝 Third-Party Vendors & Legal Contracts
* **Vendor Directory:** Maintain a database of external contractors, service categories, contact persons, phone numbers, email addresses, physical locations, and 5-star performance ratings.
* **Contract Management:** Draft legal contracts linked to events and vendors, tracking contract amounts, timelines (start/end dates), terms of service, agreement status (`Pending`, `Active`, `Completed`, `Terminated`), and uploaded signed PDF contracts.

### 3.8 👑 Platform Role Management & Audit Trail
* **User Role Administration (`/users/roles/`):** Administrators can view all registered platform users and dynamically change their role between `Admin`, `Organizer`, `Volunteer`, and `Participant`.
* **Permanent Audit Log (`RoleChangeLog`):** Every role modification is permanently logged with:
  * Target user name.
  * Previous role and new assigned role.
  * Staff member who authorized the change.
  * Exact timestamp.
  * Justification notes.

### 3.9 📢 Targeted Broadcast Announcements
* **Audience-Targeted Bulletins:** Publish announcements targeting specific operational tiers:
  * `All Users` — Visible across the entire platform.
  * `Admin Only` — Internal administrative directives.
  * `Organizer Only` — Coordinator scheduling notices.
  * `Volunteer Only` — Shift assignments and operational briefings.
  * `Viewer/Student Only` — General attendee updates.
* **Archive & Unarchive:** Soft-archive outdated bulletins while retaining audit history.

### 3.10 💬 Direct Messaging & Event Channels
* **Direct Messaging:** Communicate privately with any user on the platform with instant message history and read receipts.
* **Event Group Chats:** Dedicated channels for each event where organizers, volunteers, and participants can discuss schedules, answer queries, and coordinate logistics in real time.

---

## 4. API & Integration Endpoints

The system includes a full suite of Django REST Framework (DRF) endpoints for external integrations and frontend AJAX:

| Endpoint | Method | Purpose |
|---|:---:|---|
| `/api/categories/` | GET, POST, PUT, DELETE | CRUD operations for event categories |
| `/api/venues/` | GET, POST, PUT, DELETE | CRUD operations for campus venues |
| `/api/events/` | GET, POST, PUT, DELETE | Comprehensive event management API |
| `/api/events/calendar/` | GET | JSON feed for calendar scheduling widgets |
| `/api/members/` | GET, POST, PUT, DELETE | Member registrations and roster data |
| `/api/vendors/` | GET, POST, PUT, DELETE | Vendor directory and rating API |
| `/api/budgets/` | GET, POST, PUT, DELETE | Financial budgets and expense ledgers |
| `/api/checkin/` | POST | High-speed QR scanner ticket validation API |
| `/api/attendance/` | GET, POST | Real-time attendance logging and verification |
| `/api/chat-assistant/` | POST | Context-aware AI Assistant endpoint |
| `/search/` | GET | Instant autocomplete global search API |

---

## 5. Administrative Best Practices & Security

1. **Keep Secrets Protected:** Ensure `.env` is never committed to source control and `SECRET_KEY` remains secure.
2. **Review Expense Approvals Promptly:** Unapproved expenses do not reflect in remaining balance calculations until verified by an Administrator.
3. **Audit Role Changes Regularly:** Check the `/users/roles/` audit log periodically to ensure only authorized personnel have elevated privileges.
4. **Use Soft Deletes:** Critical entities use `is_active=False` soft deletion to preserve foreign key integrity and historical attendance records.
