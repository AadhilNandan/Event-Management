# Smart Event Planning Platform with Resource Coordination System
### Participant & Student Portal Documentation
**Powered by EventOS | Comprehensive User Guide for Students & Attendees**

---

## 1. Overview
Welcome to the **Participant Portal** for the **Smart Event Planning Platform with Resource Coordination System** (developed by **EventOS**)! This portal is specifically designed to provide students, guests, and campus attendees with a modern, responsive, and seamless experience for discovering exciting campus events, registering with a single click, accessing secure QR-enabled digital tickets, interacting with peers in event chatrooms, and personalizing their workspace.

---

## 2. Key Features & How to Use Them

### 2.1 🔍 Event Discovery & Exploration
* **Public Showcase & Search:** Browse active campus events categorized across Technology, Cultural Arts, Sports, Academic Seminars, and Workshops.
* **Instant Global Search (`Ctrl+K` or `/`):** Press the shortcut key anywhere to open the search modal and quickly find events, categories, and announcements.
* **Category Filtering:** Filter events by technical domains, cultural clubs, or high-priority tags.
* **Event Detail Banners:** View comprehensive schedules, exact venue locations, capacity meters, organizer profiles, partner sponsors, downloadable attachments, and full event descriptions.

### 2.2 ✍️ Self-Registration & Waiting List Handling
* **One-Click Registration:** Navigate to any active event and click **"Register Now"**. Fill in your department, academic year (1st, 2nd, 3rd, 4th Year, or Postgraduate), phone number, and emergency contact.
* **Instant Ticket Issuance:** Once registered, a unique ticket ID (`TKT-XXXXXXXX`) is instantly assigned to your account with a verifiable digital QR code.
* **Automatic Waiting List:** If an event has reached its maximum participant limit, you will be automatically enrolled in the **Waiting List** (`Pending` status). If a spot opens up and an organizer promotes your registration, you will receive confirmed status and ticket access immediately.

### 2.3 🎫 "My Tickets" & High-Definition PDF Downloads
* **My Tickets Portal (`/tickets/`):** Access all your confirmed event tickets in one central dashboard.
* **High-Resolution QR Code:** Each ticket features a tamper-proof digital QR code containing a secure verification UUID. Present this QR code on your mobile phone or printout at the event registration desk.
* **Printable PDF Ticket (`/tickets/<uuid>/pdf/`):** Download a branded, beautifully formatted PDF ticket containing:
  * Event title, dates, and venue location.
  * Participant name, department, and academic year.
  * Unique registration number and ticket ID.
  * Embedded high-contrast verification QR code.
  * Entry instructions and campus guidelines.

### 2.4 🗓️ "Joined Events" & Activity History
* **Joined Events View (`/joined-events/`):** View a streamlined list of all events you are actively participating in, organizing, or volunteering for.
* **Event Group Chat Shortcut:** Jump directly into the live community chatroom for any event you are registered in.
* **Event Status Indicators:** Track whether an event is `Upcoming`, `In Progress`, or `Completed`.

### 2.5 💬 Direct Messaging & Community Event Chats
* **Direct Messaging (1-on-1):** Message fellow students, event coordinators, or volunteers privately. View real-time message feeds and read receipts.
* **Event Group Chats:** Join the live chatroom for your registered events to ask questions to organizers, collaborate on team activities, and receive live announcements.

### 2.6 📢 Shareable QR Flyers & Social Promotion
* **Interactive QR Share Modal:** Found on every event details page.
* **Instant QR Generation:** Generates a high-contrast QR code pointing directly to the event's registration page.
* **One-Click Flyer Download:** Download the QR code as a PNG image to share on WhatsApp groups, Instagram stories, or print as promotional flyers.
* **Copy Link:** Easily copy the shareable event URL to your clipboard.

### 2.7 🤖 EventOS AI Assistant
* **Floating AI Companion:** Located in the bottom-right corner of every page.
* **Context-Aware Assistance:** Ask the AI assistant about:
  * *"What events am I registered for?"*
  * *"Where is the AI Hackathon taking place?"*
  * *"Are there any cultural events this weekend?"*
  * *"How do I download my ticket?"*
* **Smart Navigation Links:** The AI formats response links so you can click directly to open event pages or your ticket wallet.
* **Resilient Offline Mode:** Continues to answer system questions accurately even if internet connectivity drops.

### 2.8 🎨 Personalization & Accessibility Suite
Customize the appearance of the platform to match your personal style and comfort by navigating to **Profile (`/profile/`)**:

* **🌓 Color Mode:**
  * `Light Mode` — Clean, crisp high-contrast layout.
  * `Dark Mode` — Sleek, eye-friendly dark glassmorphism.
  * `System Default` — Automatically syncs with your operating system theme.
* **🎨 6 Vibrant Accent Colors:**
  * 🟣 `Indigo` (Default)
  * 🌊 `Ocean Blue`
  * 🌿 `Teal`
  * 🌸 `Rose`
  * 🔮 `Violet`
  * 🍃 `Emerald`
* **🔤 Modern Typography Fonts:**
  * `Plus Jakarta Sans`
  * `Inter`
  * `Poppins`
  * `Outfit`
* **📐 Border Radius Choices:**
  * `Sharp (0px)`
  * `Rounded (8px)`
  * `Extra Rounded (16px)`
* **⚡ Accessibility Controls:**
  * `Compact Mode` — Denser information layout for desktop power users.
  * `Animations Enabled` — Smooth UI transitions and micro-interactions.
  * `Reduced Motion` — Disables rapid animations for improved visual comfort.

### 2.9 📬 Contact & Support Ticket Desk
* **Submit Inquiries (`/contact/`):** Submit questions, issue reports, or suggestions directly to campus administrators.
* **Authenticated Tracking:** Inquiries submitted while logged in are automatically linked to your student account for faster resolution.

---

## 3. Privacy, Isolation & Security

Your privacy and data security are strictly enforced:
* **Administrative Isolation:** Financial ledgers, vendor contracts, internal budget allocations, and backend server configurations are completely restricted and hidden from participant views.
* **Protected URLs:** Direct access attempts to administrative URLs automatically return a secure `403 Forbidden` response.
* **Secure Authentication:** Passwords are encrypted using industry-standard PBKDF2 hashing algorithms with SHA256 hashes.
* **CSRF Protection:** All form submissions are protected by Django CSRF validation tokens.

---

## 4. Quick Tips for Participants

> [!TIP]
> **Save Your PDF Ticket Offline:** Download your ticket PDF to your phone beforehand so you can present your QR code at the entrance even without mobile data.

> [!TIP]
> **Check Event Announcements:** Organizers frequently post room updates and schedule adjustments in the Announcements section or Event Chat.
