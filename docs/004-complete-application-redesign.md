# PegPower: Complete Workpeg Hospitality Operating System Redesign
**Document Reference:** `docs/004-complete-application-redesign.md`  
**Platform:** Workpeg  
**Peg Namespace:** `pegpower` (v1.0.2)  
**SDK Target:** Workpeg SDK `0.163.0`  
**Development URL:** `https://pegpower.dev.workpeg.com`

---

## 1. Executive Summary & Directional Pivot

PegPower has been transitioned from an isolated table-browser into a **complete hospitality operating platform** authored entirely in Python using Workpeg's native UI compiler and serverless Functions.

The application serves three distinct user groups inside the same Workpeg Peg:
1. **Hotel Management Workspace:** Complete operational dashboard for hotel owners, general managers, front desk staff, housekeeping, and maintenance teams.
2. **Guest / Customer Portal:** Restricted guest-facing experience for hotel discovery, reservation booking, Didit KYC verification, digital guest passes, and service requests.
3. **PegPower Platform Administration:** Platform-level overview of multi-property onboarding, canonical module adoption, gateway integrations, and global audit logging.

---

## 2. Page & Route Hierarchy

All business-scoped routes mount inside Workpeg's native `Scaffold` under `Shell(AppShell, "/b/[business_id]", [...])`:

| URL Route | Page Class | Experience Area | Purpose |
|---|---|---|---|
| `/` | `Landing` | Entrypoint | Resolves active business context from cookies/membership. |
| `/b/[business_id]/` | `OverviewPage` | Hotel Workspace | Executive hotel operations dashboard (occupancy, arrivals, rack, tasks). |
| `/b/[business_id]/onboarding` | `OnboardingPage` | Hotel Workspace | 7-step guided hotel onboarding wizard. |
| `/b/[business_id]/front-desk` | `FrontDeskPage` | Hotel Workspace | Arrivals desk, KYC review, receptionist approval, active stays, checkout. |
| `/b/[business_id]/bookings` | `BookingsPage` | Hotel Workspace | Reservations list, availability, pricing, and room allocation. |
| `/b/[business_id]/bookings/[booking_id]` | `BookingDetailPage` | Hotel Workspace | Booking deep inspection and cancellation workflow. |
| `/b/[business_id]/operations` | `OperationsPage` | Hotel Workspace | Housekeeping board, maintenance queue, guest service fulfillment. |
| `/b/[business_id]/roompower` | `RoomPowerPage` | Hotel Workspace | IoT controller twins, relay state, commands, and energy telemetry. |
| `/b/[business_id]/roompower/[device_code]` | `RoomPowerDevicePage` | Hotel Workspace | Hardware controller diagnostics and command ack tracing. |
| `/b/[business_id]/roompower/room/[room_code]` | `RoomViewPage` | Hotel Workspace | Room-level IoT digital twin & appliance simulator (AC, lights, TV). |
| `/b/[business_id]/quickpass` | `QuickPassPage` | Hotel Workspace | Identity verification audit log & Didit webhook verification trace. |
| `/b/[business_id]/ecommerce/reservations` | `BusinessReservationsPage`| Hotel Workspace | Commerce, rate management, marketplace, and discount campaigns. |
| `/b/[business_id]/roles` | `RolesPage` | Hotel Workspace | Staff team roster and role-based access control (RBAC). |
| `/b/[business_id]/platform-admin` | `PlatformAdminPage` | Platform Admin | Multi-tenant portfolio, module catalogue, integration diagnostics. |
| `/b/[business_id]/marketplace` | `MarketplacePage` | Guest Portal | Hotel discovery and available room category browsing. |
| `/b/[business_id]/marketplace/[stay_id]` | `HotelDetailPage` | Guest Portal | Property detail view and guest reservation flow. |
| `/b/[business_id]/guest/[booking_id]` | `GuestHubPage` | Guest Portal | Stay confirmation, digital pass QR, service requests, self checkout. |
| `/b/[business_id]/customer/bookings` | `CustomerBookingsPage` | Guest Portal | Customer personal reservations directory. |
| `/b/[business_id]/m/[module_id]` | `ModulePage` | Diagnostic | Diagnostic inspector for individual canonical modules. |

---

## 3. Seven-Step Hotel Onboarding Workflow

For newly onboarded hotels, PegPower guides the operator through a hotel-specific setup wizard:

* **Step 1 — Welcome & Hotel Profile:** Official property name, logo/photo, street address, city/location area, front-desk phone/email, check-in time (14:00), check-out time (11:00), and overview description.
* **Step 2 — Rooms & Inventory:** Room code/number, category (Suite, Deluxe, Standard, Penthouse), max occupancy, nightly price in NGN, amenities (WiFi, AC, smart relay), and floor location. Supports multi-room creation and custom penthouse additions.
* **Step 3 — Hotel Services & Operations:** Configures guest-facing services including 24h room service, daily housekeeping queue, maintenance engineering, laundry/dry cleaning, and restaurant dining.
* **Step 4 — Marketplace & Promotions:** Marketplace listing toggle, optional promotional discount campaigns (percentage/fixed amount), campaign dates, and booking conditions.
* **Step 5 — Room Access & Security:** Configures access credentials (Digital Guest Pass, QR codes, traditional keys, and verified RFID/NFC with MXChip AZ3166 hardware).
* **Step 6 — Staff & Responsibilities:** Team roster with assigned roles (Owner, General Manager, Front Desk, Housekeeping, Maintenance) using Workpeg accounts.
* **Step 7 — Review & Launch:** Atomic launch action that provisions:
  1. All 4 canonical modules (`deals`, `quickpass`, `guesthub`, `roompower`) in `business_modules`.
  2. Configured room inventory in `rooms`.
  3. IoT gateway mappings (`AZ3166-01` and virtual twin) in `devices`.
  4. Team roster in `staff_members`.
  5. Takes the owner directly to the live Hotel Management Dashboard.

---

## 4. Role-Based Access Control (RBAC) Matrix

| Application Role | Operational Permissions & Boundaries | Sensitive Boundary Protection |
|---|---|---|
| **Platform Admin** | Platform-wide portfolio health, module catalogue, gateway integrations. | Isolated to authorised administrative views; synthetic demo tenants used. |
| **Hotel Owner** | Full operational, financial, and configuration authority over hotel. | Gated by active business context. |
| **Hotel Admin / GM** | Hotel-wide operational management, staff assignment, room inventory. | Full operational visibility within business. |
| **Front Desk** | Arrivals, expected guests, identity review, check-in approval, checkout. | Explicit receptionist click required before Core issues room power grant. |
| **Reservations** | Room inventory, nightly pricing, marketplace settings, discounts. | Restricted from IoT controller overrides and audit settings. |
| **Housekeeping** | Housekeeping queue, room cleaning status, task completion. | **Zero access** to guest payment information or identity credentials. |
| **Maintenance** | Maintenance queue, equipment repairs, room controller diagnostics. | **Zero access** to guest identity documents or financial records. |
| **Security** | Guest access credentials, authorization grants, device alert logs. | Gated to security events and authorization grants. |
| **Finance** | Payments settled, transaction history, financial reporting. | Restrictive table permissions on `payments`. |
| **Guest** | Own reservation, digital pass, service requests, self checkout. | Strictly restricted to guest's own booking ID; no hotel-wide data exposed. |

---

## 5. The Four Canonical Modules

PegPower is structured around four canonical modules activated on launch:

1. **Commerce (`deals`):** Marketplace distribution, reservations, nightly rates, promotional discounts.
2. **QuickPass (`quickpass`):** Guest identity verification via Didit KYC API, webhook ingestion, receptionist approval.
3. **Guest Experience & Ops (`guesthub`):** Guest Hub portal, digital QR pass, housekeeping & maintenance task queues.
4. **RoomPower (`roompower`):** MXChip AZ3166 IoT controller twins, relay actuation, telemetry, and dual-anomaly rogue load detection.

---

## 6. Verification & Quality Assurance

* **Workpeg UI Compiler:** Clean build (`Built to ui/dist`) with exit code `0`.
* **Security & Non-Negotiables:**
  - `innerHTML`, `outerHTML`, `eval`, `new Function`, `javascript:`, `unsafe-inline`, `unsafe-eval`: **0 occurrences**.
  - `data-chrome`: **0 occurrences**.
  - Valid Tabler icons: **48 of 48 icons verified** against packaged `icons.css`.
* **Automated Test Suite:** **90 of 90 tests passing** in `0.08s` (`pytest tests/`).
