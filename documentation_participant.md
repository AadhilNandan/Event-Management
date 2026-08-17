# EventOS: Participant Portal Documentation
### Technical System Documentation & User Guide for Student/Participant Accounts

---

## 1. Overview
The **Participant Portal** on EventOS is designed to provide students and general attendees with a seamless, intuitive, and modern interface for browsing campus events, registering, tracking memberships, managing check-ins, and getting real-time support. It has been strictly isolated from organizer operations to ensure system integrity, speed, and privacy.

---

## 2. Key Features

### 2.1 Dynamic Attendee Dashboard
*   **Active Event Schedule:** Real-time visibility into current and upcoming campus events.
*   **Role-Filtered AI Insights:** Displays customized platform summaries (such as event schedules, category counts, and popularity diagnostics). Administrative budget calculations and vendor/contract metrics are completely hidden.
*   **Engagement Tracking:** Live totals of categories, active events, and registered memberships.

### 2.2 Event Exploration & Sharing
*   **Category Filtering:** Interactive filters to browse events by category (e.g., Tech, Social, Sports).
*   **Event Details:** Rich detail pages featuring schedules, location venues, coordinate guides, and host descriptions.
*   **Interactive QR Share Modal:** A built-in modal that renders event URLs client-side as high-contrast QR Codes. Attendees can copy the link or download the code as a PNG to share with peers.

### 2.3 Ticket & Check-in System
*   **My Tickets Directory:** Lists all active and historical registered tickets.
*   **QR Tickets:** Individual ticket views containing a secure, verified QR code containing a unique token UUID.
*   **PDF Ticket Download:** One-click PDF download for tickets, styled cleanly for printing.

### 2.4 Personalization & Accessibility
*   **HSL-swatch Theme Customizer:** Allows participants to toggle Dark Mode, select custom accent colors, change body fonts, toggle animations, and enable compact viewport adjustments.
*   **Profile Management:** Update bio, phone, display name, and avatar images.

### 2.5 EventOS AI Assistant
*   **Real-time Helper:** A floating bubble assistant that acts as a personalized guide, fetching active registrations, recommending events, and formatting platform navigation links.

---

## 3. Libraries & Modules Used

The participant portal interfaces with several backend and frontend libraries:

### 3.1 Backend Dependencies (Python)
*   **Django Core (v6.0.7):** Core MTV routing, session management, and template rendering.
*   **ReportLab:** Generates high-fidelity ticket PDFs dynamically with vector layout bands, page numbers, and custom canvas parameters.
*   **django-crispy-forms & crispy-bootstrap5:** Formats profile update forms with unified style attributes.

### 3.2 Frontend Dependencies (HTML/CSS/JS)
*   **Bootstrap 5 (CSS/JS):** Layout, cards, accordions, modals, and spacing utilities.
*   **Bootstrap Icons (v1.11.1):** Dashboard, navigation, sidebar, and status indicator icons.
*   **QRious.js (v4.0.2):** High-speed canvas-based QR Code generator library used in the share modal.
*   **Marked.js:** Compiles and renders markdown event descriptions in real time.

---

## 4. UI/UX & Layout Design

The participant interface uses modern, premium glassmorphism elements:
*   **GPU-Accelerated Chatbot Transitions:** Smooth slide-and-scale toggles for the AI Chatbot window (`transform: translateY(25px) scale(0.95); opacity: 0` transitioning to `scale(1)`).
*   **Pulsing Green Online Dot:** Keyframe breathing animation surrounding the chatbot online indicator.
*   **Soft Color Indicators:** AI Insights utilize soft pastel boxes mapped by urgency level (`#FFFBEB` for amber warnings, `#ECFDF5` for green success alerts).

---

## 5. Security & Access Rules
Participants are locked out of all administrative, financial, and warehouse logistics operations:
*   **Menu Redaction:** Sidebar links to Categories, Members, Venues, Resources, Vendors, Contracts, and Budgets are hidden.
*   **Direct URL Blocks:** The backend checks `if not request.user.is_staff: raise PermissionDenied` on all administrative views. Entering administrative URLs directly redirects to a `403 Forbidden` page.
*   **Action Filters:** All editing dropdowns, event creation buttons, and financial drawer links are completely removed from participant templates.
