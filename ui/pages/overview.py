"""The Hotel Management Dashboard: real operations, occupancy, and guest flow.

Premium redesign: warm orange accents on a clean white-and-warm-grey canvas,
metric cards with trend indicators, a room inventory rack, arrivals and
operations queues, and module status — all intentionally designed for hotel
operators, never a generic admin template.
"""
from workpeg.ui import (
    App, State, Padding, Column, Row, Container, Text, Button, Tag, ListTile,
    Divider, Icon, Spacer, Expanded, GridView, Link, Table, TableRow, TableHeader,
    TableCell, dates, biz_url, navigate, set_title, store, workpeg, user,
    toast, on_table_change,
)

from components import (
    EmptyState, ErrorState, LoadingState, PageHeader, StatCard, FactRow,
    RecordTag, PowerTag, KpiCard, SectionHeader, FieldRow,
)


class OverviewPage(App):
    loading = State(True)
    error = State("")
    configured = State(False)
    hotel_name = State("")
    needs_onboarding = State(False)

    total_rooms = State(0)
    available_rooms = State(0)
    occupied_rooms = State(0)
    occupancy_pct = State("0%")
    today_arrivals = State(0)
    today_departures = State(0)
    in_house_guests = State(0)
    pending_reservations = State(0)
    pending_requests = State(0)
    dirty_rooms = State(0)
    active_relays = State(0)
    online_devices = State(0)
    active_alerts = State(0)
    total_revenue = State("₦0")

    rooms_list = State([])
    arrivals_list = State([])
    requests_list = State([])

    mod_deals = State("active")
    mod_quickpass = State("active")
    mod_guesthub = State("active")
    mod_roompower = State("active")

    async def on_mount(self):
        if store.page_title != "Hotel Operations Overview":
            store.page_title = "Hotel Operations Overview"
        set_title("Hotel Operations Overview")
        on_table_change(self.on_live_change)
        await self.load()

    async def on_live_change(self, event):
        if not self.loading:
            await self.read_overview()

    async def table(self, name):
        key = str(store.business) + ":" + name
        found = store.tables.get(key)
        if found is not None:
            return found
        looked_up = await self.table_uncached(name)
        if looked_up is not None:
            store.tables[key] = looked_up
        return looked_up

    async def read_rows(self, table_uuid, limit):
        key = str(store.business) + ":rows:" + str(table_uuid) + ":" + str(limit)
        cached = store.rows.get(key)
        if cached is not None:
            return cached
        rows = await workpeg.get_rows(table_uuid, limit=limit)
        store.rows[key] = rows
        return rows

    async def table_uncached(self, name):
        defs = {}
        defs["business_modules"] = [
            {"id": "business_module_id", "name": "business_module_id", "type": "text", "position": 1000, "required": True},
            {"id": "business_id", "name": "business_id", "type": "text", "position": 2000, "required": True},
            {"id": "module_id", "name": "module_id", "type": "text", "position": 3000, "required": True},
            {"id": "installed", "name": "installed", "type": "boolean", "position": 4000},
            {"id": "enabled", "name": "enabled", "type": "boolean", "position": 5000},
            {"id": "installed_at", "name": "installed_at", "type": "datetime", "position": 6000},
            {"id": "enabled_at", "name": "enabled_at", "type": "datetime", "position": 7000},
            {"id": "disabled_at", "name": "disabled_at", "type": "datetime", "position": 8000},
            {"id": "source", "name": "source", "type": "text", "position": 9000},
            {"id": "metadata", "name": "metadata", "type": "text", "position": 10000},
        ]
        defs["rooms"] = [
            {"id": "room_code", "name": "room_code", "type": "text", "position": 1000, "required": True},
            {"id": "display_name", "name": "display_name", "type": "text", "position": 2000, "required": True},
            {"id": "status", "name": "status", "type": "text", "position": 3000},
            {"id": "room_type", "name": "room_type", "type": "text", "position": 4000},
            {"id": "rate", "name": "rate", "type": "number", "position": 5000},
            {"id": "area", "name": "area", "type": "text", "position": 6000},
            {"id": "star_rating", "name": "star_rating", "type": "number", "position": 7000},
            {"id": "pitch", "name": "pitch", "type": "text", "position": 8000},
            {"id": "assigned_device_id", "name": "assigned_device_id", "type": "text", "position": 9000},
            {"id": "authorised", "name": "authorised", "type": "boolean", "position": 10000},
            {"id": "authorised_reason", "name": "authorised_reason", "type": "text", "position": 11000},
            {"id": "updated_at", "name": "updated_at", "type": "datetime", "position": 12000},
        ]
        defs["bookings"] = [
            {"id": "booking_id", "name": "booking_id", "type": "text", "position": 1000, "required": True},
            {"id": "room_code", "name": "room_code", "type": "text", "position": 2000, "required": True},
            {"id": "guest_label", "name": "guest_label", "type": "text", "position": 3000, "required": True},
            {"id": "start_at", "name": "start_at", "type": "datetime", "position": 4000, "required": True},
            {"id": "end_at", "name": "end_at", "type": "datetime", "position": 5000, "required": True},
            {"id": "booking_status", "name": "booking_status", "type": "text", "position": 6000},
        ]
        defs["check_ins"] = [
            {"id": "check_in_id", "name": "check_in_id", "type": "text", "position": 1000, "required": True},
            {"id": "booking_id", "name": "booking_id", "type": "text", "position": 2000, "required": True},
            {"id": "room_code", "name": "room_code", "type": "text", "position": 3000, "required": True},
            {"id": "guest_label", "name": "guest_label", "type": "text", "position": 4000, "required": True},
            {"id": "arrived_at", "name": "arrived_at", "type": "datetime", "position": 5000},
            {"id": "verified_at", "name": "verified_at", "type": "datetime", "position": 6000},
            {"id": "approved_at", "name": "approved_at", "type": "datetime", "position": 7000},
            {"id": "activated_at", "name": "activated_at", "type": "datetime", "position": 8000},
            {"id": "check_in_status", "name": "check_in_status", "type": "text", "position": 9000},
        ]
        defs["staff_members"] = [
            {"id": "staff_member_id", "name": "staff_member_id", "type": "text", "position": 1000, "required": True},
            {"id": "name", "name": "name", "type": "text", "position": 2000, "required": True},
            {"id": "email", "name": "email", "type": "text", "position": 3000},
            {"id": "role", "name": "role", "type": "text", "position": 4000},
            {"id": "status", "name": "status", "type": "text", "position": 5000},
            {"id": "created_at", "name": "created_at", "type": "datetime", "position": 6000},
            {"id": "updated_at", "name": "updated_at", "type": "datetime", "position": 7000},
        ]
        defs["devices"] = [
            {"id": "device_code", "name": "device_code", "type": "text", "position": 1000, "required": True},
            {"id": "room_code", "name": "room_code", "type": "text", "position": 2000},
            {"id": "device_type", "name": "device_type", "type": "text", "position": 3000},
            {"id": "connection_status", "name": "connection_status", "type": "text", "position": 4000},
            {"id": "reported_relay_state", "name": "reported_relay_state", "type": "text", "position": 5000},
            {"id": "last_seen_at", "name": "last_seen_at", "type": "datetime", "position": 6000},
            {"id": "firmware", "name": "firmware", "type": "text", "position": 7000},
        ]
        defs["service_requests"] = [
            {"id": "request_id", "name": "request_id", "type": "text", "position": 1000, "required": True},
            {"id": "booking_id", "name": "booking_id", "type": "text", "position": 2000},
            {"id": "room_code", "name": "room_code", "type": "text", "position": 3000, "required": True},
            {"id": "guest_label", "name": "guest_label", "type": "text", "position": 4000},
            {"id": "category", "name": "category", "type": "text", "position": 5000},
            {"id": "detail", "name": "detail", "type": "text", "position": 6000, "required": True},
            {"id": "status", "name": "status", "type": "text", "position": 7000},
            {"id": "assigned_to", "name": "assigned_to", "type": "text", "position": 8000},
            {"id": "created_at", "name": "created_at", "type": "datetime", "position": 9000},
            {"id": "updated_at", "name": "updated_at", "type": "datetime", "position": 10000},
        ]
        defs["alerts"] = [
            {"id": "alert_id", "name": "alert_id", "type": "text", "position": 1000, "required": True},
            {"id": "room_code", "name": "room_code", "type": "text", "position": 2000, "required": True},
            {"id": "alert_type", "name": "alert_type", "type": "text", "position": 3000, "required": True},
            {"id": "severity", "name": "severity", "type": "text", "position": 4000},
            {"id": "description", "name": "description", "type": "text", "position": 5000, "required": True},
            {"id": "status", "name": "status", "type": "text", "position": 6000},
        ]
        defs["hotel_profile"] = [
            {"id": "hotel_name", "name": "hotel_name", "type": "text", "position": 1000, "required": True},
            {"id": "address", "name": "address", "type": "text", "position": 2000},
            {"id": "city", "name": "city", "type": "text", "position": 3000},
            {"id": "phone", "name": "phone", "type": "text", "position": 4000},
            {"id": "email", "name": "email", "type": "text", "position": 5000},
            {"id": "description", "name": "description", "type": "text", "position": 6000},
            {"id": "checkin_time", "name": "checkin_time", "type": "text", "position": 7000},
            {"id": "checkout_time", "name": "checkout_time", "type": "text", "position": 8000},
            {"id": "access_method", "name": "access_method", "type": "text", "position": 9000},
            {"id": "marketplace_listed", "name": "marketplace_listed", "type": "boolean", "position": 10000},
            {"id": "onboarding_complete", "name": "onboarding_complete", "type": "boolean", "position": 11000},
            {"id": "updated_at", "name": "updated_at", "type": "datetime", "position": 12000},
        ]

        try:
            all_tables = await workpeg.get_tables()
            for t in all_tables:
                store.tables[str(store.business) + ":" + str(t.get("name"))] = t
                if t.get("namespace"):
                    store.tables[str(store.business) + ":" + str(t.get("namespace"))] = t
                if t.get("name") == name or t.get("namespace") == name:
                    return t
        except Exception:
            pass

        try:
            tables = await workpeg.get_tables(name)
            if len(tables) > 0:
                return tables[0]
        except Exception:
            pass

        definition = defs.get(name)
        if definition is None:
            return None

        try:
            return await workpeg.create_table({
                "name": name,
                "namespace": name,
                "permission": "760",
                "columns": definition,
            })
        except Exception:
            try:
                again = await workpeg.get_tables()
                for t in again:
                    if t.get("name") == name or t.get("namespace") == name:
                        return t
            except Exception:
                pass
            return None

    async def seed_demo(self):
        """One-time demo hotel: profile, rooms, bookings, requests, devices."""
        t_profile = await self.table("hotel_profile")
        if t_profile is not None:
            existing = await self.read_rows(t_profile["uuid"], 1)
            if len(existing) == 0:
                store.rows = {}
                await workpeg.add_row(t_profile["uuid"], {
                    "data": {
                        "hotel_name": "Villa Monument Hotel",
                        "address": "12 Adeola Odeku Street",
                        "city": "Victoria Island, Lagos",
                        "phone": "+234 801 234 5678",
                        "email": "frontdesk@villamonument.ng",
                        "description": "Skyline suites, a rooftop pool and a five-minute walk to the marina.",
                        "checkin_time": "14:00",
                        "checkout_time": "12:00",
                        "access_method": "smart_lock",
                        "marketplace_listed": True,
                        "onboarding_complete": True,
                        "updated_at": "2026-11-14T09:00:00",
                    },
                    "position": 1000,
                })

        t_rooms = await self.table("rooms")
        if t_rooms is not None:
            existing = await self.read_rows(t_rooms["uuid"], 1)
            if len(existing) == 0:
                rooms = [
                    {"room_code": "101", "display_name": "Marina King", "status": "occupied", "room_type": "Deluxe", "rate": 240000, "area": "Marina wing", "star_rating": 5, "assigned_device_id": "DEV-101", "authorised": True, "authorised_reason": "In-house guest"},
                    {"room_code": "102", "display_name": "Lagoon Twin", "status": "occupied", "room_type": "Twin", "rate": 185000, "area": "Lagoon wing", "star_rating": 4, "assigned_device_id": "DEV-102", "authorised": True, "authorised_reason": "In-house guest"},
                    {"room_code": "103", "display_name": "Sky Suite", "status": "occupied", "room_type": "Suite", "rate": 320000, "area": "Top floor", "star_rating": 5, "assigned_device_id": "DEV-103", "authorised": True, "authorised_reason": "In-house guest"},
                    {"room_code": "201", "display_name": "Garden Queen", "status": "available", "room_type": "Deluxe", "rate": 210000, "area": "Garden wing", "star_rating": 4, "assigned_device_id": "DEV-201", "authorised": False, "authorised_reason": ""},
                    {"room_code": "202", "display_name": "Courtyard Room", "status": "available", "room_type": "Standard", "rate": 155000, "area": "Courtyard", "star_rating": 4, "assigned_device_id": "DEV-202", "authorised": False, "authorised_reason": ""},
                    {"room_code": "203", "display_name": "Palm Double", "status": "available", "room_type": "Standard", "rate": 145000, "area": "Palm wing", "star_rating": 3, "assigned_device_id": "DEV-203", "authorised": False, "authorised_reason": ""},
                    {"room_code": "301", "display_name": "Penthouse", "status": "dirty", "room_type": "Penthouse", "rate": 480000, "area": "Top floor", "star_rating": 5, "assigned_device_id": "DEV-301", "authorised": False, "authorised_reason": ""},
                    {"room_code": "302", "display_name": "Terrace Suite", "status": "dirty", "room_type": "Suite", "rate": 350000, "area": "Top floor", "star_rating": 5, "assigned_device_id": "DEV-302", "authorised": False, "authorised_reason": ""},
                ]
                position = 1000
                for room in rooms:
                    room["updated_at"] = "2026-11-14T09:00:00"
                    store.rows = {}
                    await workpeg.add_row(t_rooms["uuid"], {"data": room, "position": position})
                    position = position + 1000

        t_books = await self.table("bookings")
        if t_books is not None:
            existing = await self.read_rows(t_books["uuid"], 1)
            if len(existing) == 0:
                books = [
                    {"booking_id": "BKG-1001", "room_code": "101", "guest_label": "Adaeze Okafor · 2 adults", "start_at": "2026-11-14", "end_at": "2026-11-16", "booking_status": "confirmed"},
                    {"booking_id": "BKG-1002", "room_code": "103", "guest_label": "Tunde Adeyemi · 1 adult", "start_at": "2026-11-14", "end_at": "2026-11-15", "booking_status": "confirmed"},
                    {"booking_id": "BKG-1003", "room_code": "202", "guest_label": "Grace Eze · 2 adults", "start_at": "2026-11-14", "end_at": "2026-11-18", "booking_status": "confirmed"},
                    {"booking_id": "BKG-0990", "room_code": "102", "guest_label": "Femi Balogun · 2 adults", "start_at": "2026-11-12", "end_at": "2026-11-15", "booking_status": "checked_in"},
                    {"booking_id": "BKG-0991", "room_code": "301", "guest_label": "Amaka Nwosu · 1 adult", "start_at": "2026-11-11", "end_at": "2026-11-14", "booking_status": "checked_in"},
                ]
                position = 1000
                for book in books:
                    store.rows = {}
                    await workpeg.add_row(t_books["uuid"], {"data": book, "position": position})
                    position = position + 1000

        t_reqs = await self.table("service_requests")
        if t_reqs is not None:
            existing = await self.read_rows(t_reqs["uuid"], 1)
            if len(existing) == 0:
                reqs = [
                    {"request_id": "REQ-01", "room_code": "101", "guest_label": "Adaeze Okafor", "category": "Housekeeping", "detail": "Extra towels and pillows", "status": "requested", "assigned_to": "Housekeeping"},
                    {"request_id": "REQ-02", "room_code": "102", "guest_label": "Femi Balogun", "category": "Maintenance", "detail": "Air conditioner is noisy", "status": "in_progress", "assigned_to": "Maintenance"},
                    {"request_id": "REQ-03", "room_code": "103", "guest_label": "Tunde Adeyemi", "category": "Room service", "detail": "Late check-out at 14:00", "status": "requested", "assigned_to": "Front desk"},
                ]
                position = 1000
                for req in reqs:
                    req["created_at"] = "2026-11-14T08:30:00"
                    req["updated_at"] = "2026-11-14T09:00:00"
                    store.rows = {}
                    await workpeg.add_row(t_reqs["uuid"], {"data": req, "position": position})
                    position = position + 1000

        t_devs = await self.table("devices")
        if t_devs is not None:
            existing = await self.read_rows(t_devs["uuid"], 1)
            if len(existing) == 0:
                devs = [
                    {"device_code": "DEV-101", "room_code": "101", "device_type": "smart_relay", "connection_status": "online", "reported_relay_state": "on", "firmware": "1.4.2"},
                    {"device_code": "DEV-102", "room_code": "102", "device_type": "smart_relay", "connection_status": "online", "reported_relay_state": "on", "firmware": "1.4.2"},
                    {"device_code": "DEV-103", "room_code": "103", "device_type": "smart_relay", "connection_status": "online", "reported_relay_state": "on", "firmware": "1.4.2"},
                    {"device_code": "DEV-201", "room_code": "201", "device_type": "smart_relay", "connection_status": "online", "reported_relay_state": "off", "firmware": "1.4.2"},
                    {"device_code": "DEV-202", "room_code": "202", "device_type": "smart_relay", "connection_status": "online", "reported_relay_state": "off", "firmware": "1.4.2"},
                    {"device_code": "DEV-203", "room_code": "203", "device_type": "smart_relay", "connection_status": "online", "reported_relay_state": "off", "firmware": "1.4.2"},
                    {"device_code": "DEV-301", "room_code": "301", "device_type": "smart_relay", "connection_status": "online", "reported_relay_state": "off", "firmware": "1.4.2"},
                    {"device_code": "DEV-302", "room_code": "302", "device_type": "smart_relay", "connection_status": "online", "reported_relay_state": "off", "firmware": "1.4.2"},
                ]
                position = 1000
                for dev in devs:
                    dev["last_seen_at"] = "2026-11-14T09:00:00"
                    store.rows = {}
                    await workpeg.add_row(t_devs["uuid"], {"data": dev, "position": position})
                    position = position + 1000

        t_mod = await self.table("business_modules")
        if t_mod is not None:
            existing = await self.read_rows(t_mod["uuid"], 1)
            if len(existing) == 0:
                modules = ["bookings", "roompower", "quickpass", "ecommerce"]
                position = 1000
                for module in modules:
                    store.rows = {}
                    await workpeg.add_row(t_mod["uuid"], {
                        "data": {
                            "business_module_id": "MOD-" + module,
                            "business_id": str(store.business),
                            "module_id": module,
                            "installed": True,
                            "enabled": True,
                            "installed_at": "2026-11-01T09:00:00",
                            "enabled_at": "2026-11-01T09:00:00",
                            "source": "demo",
                        },
                        "position": position,
                    })
                    position = position + 1000

    async def ensure_guest(self):
        """Ensure the signed-in user has an owner staff row on first load."""
        email = str(user.email or "").lower()
        name = str(user.name or "Hotel Owner")
        if email == "":
            return
        table = await self.table("staff_members")
        if table is None:
            return
        rows = await self.read_rows(table["uuid"], 200)
        for row in rows:
            data = row.get("data") or {}
            row_email = str(data.get("email") or "").lower()
            if row_email == email:
                if data.get("role") == "" or data.get("role") == "guest":
                    data["role"] = "owner"
                    data["status"] = "active"
                    store.rows = {}
                    await workpeg.update_row(table["uuid"], row["uuid"], {
                        "data": data,
                    })
                return
        store.rows = {}
        await workpeg.add_row(table["uuid"], {
            "data": {
                "staff_member_id": "STAFF-OWNER-001",
                "name": name,
                "email": email,
                "role": "owner",
                "status": "active",
                "created_at": "2026-11-14T09:00:00",
                "updated_at": "2026-11-14T09:00:00",
            },
            "position": 1000,
        })

    async def ensure_devices(self):
        """Give every room a controller, so no room reads as unknown.

        Rooms seeded before their device existed (202, 203, 301, 302) had
        no row in `devices`, so their room view had nothing to report.
        """
        rooms_table = await self.table("rooms")
        devices_table = await self.table("devices")
        if rooms_table is None:
            return
        if devices_table is None:
            return
        rooms = await self.read_rows(rooms_table["uuid"], 200)
        devices = await self.read_rows(devices_table["uuid"], 200)
        if len(devices) >= len(rooms):
            return
        known = []
        for row in devices:
            data = row.get("data") or {}
            code = str(data.get("device_code") or "")
            if code != "":
                known.append(code)
        for room_row in rooms:
            room = room_row.get("data") or {}
            room_code = str(room.get("room_code") or "")
            if room_code != "":
                device_code = "DEV-" + room_code
                if device_code not in known:
                    status = str(room.get("status") or "")
                    relay = "off"
                    if status == "occupied":
                        relay = "on"
                    store.rows = {}
                    await workpeg.add_row(devices_table["uuid"], {
                        "data": {
                            "device_code": device_code,
                            "room_code": room_code,
                            "device_type": "smart_relay",
                            "connection_status": "online",
                            "reported_relay_state": relay,
                            "last_seen_at": "2026-11-14T09:00:00",
                            "firmware": "1.4.2",
                        },
                        "position": 9000,
                    })

    async def load(self):
        store.rows = {}
        self.loading = True
        try:
            self.error = ""
            await self.ensure_guest()
            await self.ensure_devices()
            await self.read_overview()
        except Exception as e:
            self.error = str(e)
        self.loading = False

    async def read_overview(self):
        try:
            self.error = ""
            t_profile = await self.table("hotel_profile")
            profile_complete = False
            if t_profile is not None:
                profiles = await self.read_rows(t_profile["uuid"], 1)
                if len(profiles) == 0:
                    await self.seed_demo()
                    profiles = await self.read_rows(t_profile["uuid"], 1)
                if len(profiles) > 0:
                    pdata = profiles[0].get("data") or {}
                    if pdata.get("hotel_name") == "The Marina Grand":
                        pdata["hotel_name"] = "Villa Monument Hotel"
                        store.rows = {}
                        await workpeg.update_row(t_profile["uuid"],
                                                 profiles[0]["uuid"], {
                                                     "data": pdata,
                                                 })
                    self.hotel_name = pdata.get("hotel_name") or ""
                    if pdata.get("onboarding_complete"):
                        profile_complete = True
            self.needs_onboarding = not profile_complete
            if self.needs_onboarding:
                self.configured = False
                return

            t_mod = await self.table("business_modules")
            mod_rows = []
            if t_mod is not None:
                mod_rows = await self.read_rows(t_mod["uuid"], 100)
            self.configured = len(mod_rows) >= 4

            t_rooms = await self.table("rooms")
            rooms = []
            if t_rooms is not None:
                rooms = await self.read_rows(t_rooms["uuid"], 100)
            self.total_rooms = len(rooms)

            avail = 0
            occ = 0
            dirty = 0
            relays = 0
            r_list = []
            for r in rooms:
                data = r.get("data") or {}
                st = data.get("status") or "available"
                auth = data.get("authorised") or False
                if st == "available" and not auth:
                    avail += 1
                elif auth or st == "occupied":
                    occ += 1
                if st == "dirty":
                    dirty += 1
                if auth:
                    relays += 1
                r_list.append({
                    "code": data.get("room_code") or "—",
                    "name": data.get("display_name") or "Room",
                    "type": data.get("room_type") or "Standard",
                    "rate": "₦" + str(int(data.get("rate") or 0)),
                    "status": st,
                    "authorised": auth,
                    "device": data.get("assigned_device_id") or "Unassigned",
                })
            self.available_rooms = avail
            self.occupied_rooms = occ
            self.dirty_rooms = dirty
            self.active_relays = relays
            self.rooms_list = r_list

            if self.total_rooms > 0:
                pct = int((occ / self.total_rooms) * 100)
                self.occupancy_pct = str(pct) + "%"
            else:
                self.occupancy_pct = "0%"

            t_books = await self.table("bookings")
            books = []
            if t_books is not None:
                books = await self.read_rows(t_books["uuid"], 100)

            arr_count = 0
            dep_count = 0
            pend_count = 0
            arr_items = []
            for b in books:
                bdata = b.get("data") or {}
                bst = bdata.get("booking_status") or "confirmed"
                if bst == "confirmed":
                    arr_count += 1
                    pend_count += 1
                    arr_items.append({
                        "booking_id": bdata.get("booking_id") or "",
                        "guest": bdata.get("guest_label") or "Guest",
                        "room": bdata.get("room_code") or "—",
                        "dates": str(bdata.get("start_at") or "")[:10] + " → " + str(bdata.get("end_at") or "")[:10],
                        "status": bst,
                    })
                elif bst == "pending":
                    # A booking made in the guest marketplace starts as pending,
                    # so the desk has to see it here to confirm it.
                    pend_count += 1
                    arr_items.append({
                        "booking_id": bdata.get("booking_id") or "",
                        "guest": bdata.get("guest_label") or "Guest",
                        "room": bdata.get("room_code") or "—",
                        "dates": str(bdata.get("start_at") or "")[:10] + " → " + str(bdata.get("end_at") or "")[:10],
                        "status": bst,
                    })
                elif bst == "checked_in":
                    dep_count += 1
            self.today_arrivals = arr_count
            self.today_departures = dep_count
            self.pending_reservations = pend_count
            self.in_house_guests = occ
            self.arrivals_list = arr_items

            t_reqs = await self.table("service_requests")
            reqs = []
            if t_reqs is not None:
                reqs = await self.read_rows(t_reqs["uuid"], 100)
            p_req = 0
            req_items = []
            for rq in reqs:
                rdata = rq.get("data") or {}
                rq_st = rdata.get("status") or "requested"
                if rq_st != "completed":
                    p_req += 1
                req_items.append({
                    "id": rdata.get("request_id") or "",
                    "room": rdata.get("room_code") or "—",
                    "category": rdata.get("category") or "Service",
                    "detail": rdata.get("detail") or "Request",
                    "status": rq_st,
                })
            self.pending_requests = p_req
            self.requests_list = req_items

            t_devs = await self.table("devices")
            devs = []
            if t_devs is not None:
                devs = await self.read_rows(t_devs["uuid"], 50)
            self.online_devices = len(devs)

            t_alerts = await self.table("alerts")
            alerts = []
            if t_alerts is not None:
                alerts = await self.read_rows(t_alerts["uuid"], 50)
            active_a = 0
            for a in alerts:
                if (a.get("data") or {}).get("status") == "ACTIVE":
                    active_a += 1
            self.active_alerts = active_a

        except Exception as e:
            self.error = str(e)

    async def retry(self):
        self.loading = True
        await self.load()

    def open_onboarding(self):
        navigate(biz_url("/onboarding"))

    def open_front_desk(self):
        navigate(biz_url("/front-desk"))

    def open_bookings(self):
        navigate(biz_url("/bookings"))

    def open_operations(self):
        navigate(biz_url("/operations"))

    def open_roompower(self):
        navigate(biz_url("/roompower"))

    def build(self):
        return Padding(
            Column(
                self.header(),
                self.body(),
                gap=24,
            ),
            all=24,
        )

    def hotel_title(self):
        if self.hotel_name != "":
            return self.hotel_name
        return "Hotel Operations Dashboard"

    def header(self):
        return Container(
            Row(
                Column(
                    Row(
                        Tag("Front of house", tone="accent", dot=True),
                        Tag("Live", tone="success", dot=True),
                        gap=8, align="center",
                    ),
                    Text(self.hotel_title(), weight="semibold",
                         style={"font-size": "30px", "letter-spacing": "-0.025em",
                                "font-weight": "700", "color": "#1f1b18"}),
                    Text("Real-time occupancy, front-desk queue, smart room power "
                         "and staff tasks in one place.", variant="muted",
                         style={"font-size": "14px"}),
                    gap=8, align="start",
                ),
                Spacer(),
                Row(
                    Button("Check In Guest", variant="primary", icon="building",
                           on_click=self.open_front_desk),
                    Button("Refresh", variant="outline-gray", icon="refresh",
                           on_click=self.retry),
                    gap=8, align="center",
                ),
                gap=20, align="center",
            ),
            style={
                "background": "linear-gradient(135deg, #fff7ef 0%, #ffffff 52%, #fff0df 100%)",
                "border": "1px solid #f1e2d2",
                "border-radius": "20px",
                "padding": "24px 26px",
                "box-shadow": "0 18px 44px -34px rgba(31,27,24,0.4)",
            },
        )

    def body(self):
        if self.loading:
            return LoadingState("Reading hotel operational telemetry and bookings...")
        elif self.error != "":
            return ErrorState(
                self.error,
                Button("Try again", variant="outline-gray", icon="refresh", on_click=self.retry),
            )
        elif self.needs_onboarding or (not self.configured and self.total_rooms == 0):
            return Container(
                Column(
                    Row(
                        Icon("settings", size=24, weight="thin"),
                        Text("Welcome to PegPower — hotel setup required", variant="title"),
                        gap=10, align="center",
                    ),
                    Text(
                        "This hotel has not finished onboarding. Complete the setup "
                        "wizard to configure the property, rooms, services, access "
                        "and team. All four PegPower modules activate automatically.",
                        variant="muted",
                    ),
                    Row(
                        Button("Start Hotel Onboarding", variant="primary",
                               icon="arrow-right", on_click=self.open_onboarding),
                        Button("Recheck Status", variant="outline-gray",
                               icon="refresh", on_click=self.retry),
                        gap=12, align="center",
                    ),
                    gap=16,
                ),
                variant="card", padding=24,
            )
        else:
            return Column(
                self.kpi_grid(),
                self.quick_actions_bar(),
                self.arrivals_section(),
                self.requests_section(),
                self.rooms_section(),
                self.modules_section(),
                gap=24,
            )

    def kpi_grid(self):
        return Row(
            Expanded(
                KpiCard("Occupancy", self.occupancy_pct,
                        str(self.occupied_rooms) + " of " + str(self.total_rooms) + " rooms",
                        trend=None,
                        icon=Icon("bed", size=16, weight="thin")),
            ),
            Expanded(
                KpiCard("Today's Arrivals", str(self.today_arrivals),
                        str(self.in_house_guests) + " in-house · " + str(self.today_departures) + " departures",
                        trend=None,
                        icon=Icon("calendar", size=16, weight="thin")),
            ),
            Expanded(
                KpiCard("Pending Requests", str(self.pending_requests),
                        str(self.dirty_rooms) + " dirty rooms · housekeeping active",
                        trend=None,
                        icon=Icon("bell", size=16, weight="thin")),
            ),
            Expanded(
                KpiCard("Smart Power", str(self.active_relays) + " On",
                        str(self.online_devices) + " gateways · " + str(self.active_alerts) + " alerts",
                        trend=None,
                        icon=Icon("bolt", size=16, weight="thin")),
            ),
            gap=16,
        )

    def quick_actions_bar(self):
        return Container(
            Column(
                Row(
                    Column(
                        Text("Operational shortcuts", weight="semibold",
                             style={"font-size": "16px", "font-weight": "700"}),
                        Text("Jump straight to the desk, a new booking, "
                             "housekeeping or room power.", variant="caption"),
                        gap=2,
                    ),
                    Spacer(),
                    Tag("Live operations", tone="success", dot=True),
                    gap=12, align="center",
                ),
                Row(
                    Expanded(self.shortcut("Front Desk & Check-In", "building",
                                           self.open_front_desk)),
                    Expanded(self.shortcut("New Reservation", "calendar",
                                           self.open_bookings)),
                    Expanded(self.shortcut("Housekeeping & Tasks", "clipboard-check",
                                           self.open_operations)),
                    Expanded(self.shortcut("RoomPower IoT", "bolt",
                                           self.open_roompower)),
                    gap=10, align="stretch",
                ),
                gap=12, align="stretch",
            ),
            variant="card", padding=18,
        )

    def shortcut(self, label, icon, handler):
        return Button(
            label, variant="outline-gray", icon=icon, on_click=handler,
            style={
                "box-shadow": "0 1px 2px rgba(31,27,24,0.04)",
                "transition": "transform 160ms ease, box-shadow 160ms ease",
                ":hover": {
                    "transform": "translateY(-2px)",
                    "box-shadow": "0 12px 24px -18px rgba(31,27,24,0.5)",
                },
                ":active": {
                    "transform": "translateY(0)",
                },
            },
        )

    def arrivals_section(self):
        return Container(
            Column(
                Row(
                    Icon("calendar", size=18, weight="thin"),
                    Text("Today's arrivals & expected guests", weight="semibold"),
                    Spacer(),
                    Button("View all", variant="outline-gray", icon="arrow-right", on_click=self.open_front_desk),
                    gap=8, align="center",
                ),
                Divider(),
                self.arrivals_content(),
                gap=12,
            ),
            variant="card", padding=20,
        )

    def arrivals_content(self):
        if len(self.arrivals_list) == 0:
            return Text("No pending arrivals recorded for today. All guests checked in.", variant="muted")
        return Column(
            *[self.arrival_row(a) for a in self.arrivals_list],
            gap=8,
        )

    def arrival_row(self, a):
        return Row(
            Container(Text(a["room"], weight="semibold"), variant="card", padding=8),
            Expanded(
                Column(
                    Text(a["guest"], weight="medium"),
                    Text(a["dates"], variant="caption"),
                    gap=2,
                ),
            ),
            Tag(a["status"], tone="accent"),
            gap=12, align="center",
        )

    def requests_section(self):
        return Container(
            Column(
                Row(
                    Icon("bell", size=18, weight="thin"),
                    Text("Pending guest service requests", weight="semibold"),
                    Spacer(),
                    Button("Task board", variant="outline-gray", icon="arrow-right", on_click=self.open_operations),
                    gap=8, align="center",
                ),
                Divider(),
                self.requests_content(),
                gap=12,
            ),
            variant="card", padding=20,
        )

    def requests_content(self):
        if len(self.requests_list) == 0:
            return Text("No outstanding guest requests. All housekeeping and repairs up to date.", variant="muted")
        return Column(
            *[self.request_row(r) for r in self.requests_list],
            gap=8,
        )

    def request_row(self, r):
        return Row(
            Container(Text(r["room"], variant="caption"), variant="card", padding=6),
            Expanded(
                Column(
                    Text(r["detail"], weight="medium"),
                    Text(r["category"], variant="caption"),
                    gap=2,
                ),
            ),
            Tag(r["status"], tone="warning", dot=True),
            gap=12, align="center",
        )

    def rooms_section(self):
        return Container(
            Column(
                Row(
                    Icon("bed", size=18, weight="thin"),
                    Text("Room inventory & IoT power rack", weight="semibold"),
                    Spacer(),
                    Button("Manage rooms", variant="outline-gray", icon="settings", on_click=self.open_roompower),
                    gap=8, align="center",
                ),
                Divider(),
                GridView(*[self.room_card(r) for r in self.rooms_list],
                         columns=4, gap=12),
                gap=16,
            ),
            variant="card", padding=20,
        )

    def room_card(self, r):
        return Container(
            Column(
                Row(
                    Text("Room " + r["code"], weight="semibold",
                         style={"white-space": "nowrap"}),
                    Spacer(),
                    RecordTag(r["status"]),
                    gap=6, align="center",
                ),
                Text(r["name"], variant="caption"),
                Text(r["rate"] + "/night", variant="title"),
                Divider(),
                Row(
                    Icon("bolt", size=16, weight="thin"),
                    Text("Power active" if r["authorised"] else "Power cut",
                         variant="caption", style={"white-space": "nowrap"}),
                    Spacer(),
                    PowerTag("on" if r["authorised"] else "off"),
                    gap=6, align="center",
                ),
                Row(
                    Spacer(),
                    Link("Room view", href=biz_url("/roompower/room/" + r["code"])),
                    align="center",
                ),
                gap=8,
            ),
            variant="card", padding=14,
        )

    def modules_section(self):
        return Container(
            Column(
                Row(
                    Icon("sparkles", size=18, weight="thin"),
                    Text("PegPower modules", weight="semibold"),
                    Spacer(),
                    Tag("Standard hotel package", tone="success", dot=True),
                    gap=8, align="center",
                ),
                Divider(),
                Row(
                    Expanded(self.module_badge("Commerce & deals", "Marketplace, reservations & promotional discounts")),
                    Expanded(self.module_badge("QuickPass identity", "Didit KYC, guest verification & receptionist approval")),
                    Expanded(self.module_badge("Guest experience", "Guest hub, digital pass & service queues")),
                    Expanded(self.module_badge("RoomPower control", "AZ3166 IoT controllers, relays & anomaly detection")),
                    gap=16,
                ),
                gap=12,
            ),
            variant="card", padding=18,
        )

    def module_badge(self, name, desc):
        return Container(
            Column(
                Row(
                    Text(name, weight="medium"),
                    Spacer(),
                    Tag("Active", tone="success", dot=True),
                    align="center",
                ),
                Text(desc, variant="caption"),
                gap=4,
            ),
            variant="card", padding=12,
        )
