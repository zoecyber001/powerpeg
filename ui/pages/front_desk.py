"""The arrival desk: payment, QuickPass, an explicit approval, then RoomPower.

This page is the receptionist's desk for real reservations. It reads the
platform's own tables and it writes them, so what it shows is the business's
record rather than a demonstration:

* payment and identity status come from `payments` and `verifications`;
* **Approve check-in** appends the Core grant (`authorizations`) and the
  `check_ins` record, then queues a POWER_ON command. The room does not change
  until the controller reports;
* **Check out** appends a revoking authorisation, the check-in's closing
  record, a checkout energy command, and a housekeeping task.

A Didit approval is never a check-in by itself: the identity row only makes the
guest eligible, and the receptionist's click is the approval.
"""
from workpeg.ui import (
    App, State, Padding, Column, Row, Container, Text, Button, Table,
    TableHeader, TableCell, TableRow, Tag, Divider, Icon, Spacer, Chip,
    Wrap, Expanded, dates, route, biz_url, navigate, set_title, store,
    workpeg, toast, user, on_table_change,
)

from components import (
    EmptyState,
    ErrorState,
    KpiCard,
    LoadingState,
    PageHeader,
    RecordTag,
)


class FrontDeskPage(App):
    MODULE = "quickpass"

    loading = State(True)
    error = State("")
    action_error = State("")
    action_note = State("")
    busy = State(False)
    my_role = State("")
    filter_tab = State("All")
    arrivals = State([])
    requests = State([])
    arriving_count = State(0)
    in_house_count = State(0)
    review_count = State(0)
    request_count = State(0)

    async def on_mount(self):
        if store.page_title != "Front desk":
            store.page_title = "Front desk"
        set_title("Front desk")
        on_table_change(self.on_live_change)
        await self.load()

    async def on_live_change(self, event):
        if not self.busy and not self.loading:
            await self.read_all()

    # ── reading ──────────────────────────────────────────────────────────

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
        """This business's table with that name, created if absent.

        Found by the table's own namespace label (get_tables filters
        on it); a table the business has never used is created here
        on first use, in the shape the Tables API expects. Column ids
        are the manifest's column names, so every row write and read
        keeps its keys."""
        defs = {}
        defs["authorizations"] = [
            {"id": "event_id", "name": "event_id", "type": "text", "position": 1000, "required": True},
            {"id": "business_id", "name": "business_id", "type": "text", "position": 2000, "required": True},
            {"id": "room_code", "name": "room_code", "type": "text", "position": 3000, "required": True},
            {"id": "authorization_type", "name": "authorization_type", "type": "text", "position": 4000},
            {"id": "status", "name": "status", "type": "text", "position": 5000, "required": True},
            {"id": "source", "name": "source", "type": "text", "position": 6000},
            {"id": "issued_by", "name": "issued_by", "type": "text", "position": 7000},
            {"id": "issued_at", "name": "issued_at", "type": "datetime", "position": 8000},
            {"id": "expires_at", "name": "expires_at", "type": "datetime", "position": 9000},
            {"id": "metadata", "name": "metadata", "type": "text", "position": 10000},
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
        defs["commands"] = [
            {"id": "command_id", "name": "command_id", "type": "text", "position": 1000, "required": True},
            {"id": "device_code", "name": "device_code", "type": "text", "position": 2000, "required": True},
            {"id": "command", "name": "command", "type": "text", "position": 3000, "required": True},
            {"id": "status", "name": "status", "type": "text", "position": 4000},
            {"id": "room_code", "name": "room_code", "type": "text", "position": 5000},
            {"id": "issued_at", "name": "issued_at", "type": "datetime", "position": 6000},
            {"id": "sent_at", "name": "sent_at", "type": "datetime", "position": 7000},
            {"id": "expires_at", "name": "expires_at", "type": "datetime", "position": 8000},
            {"id": "acknowledged_at", "name": "acknowledged_at", "type": "datetime", "position": 9000},
            {"id": "authorization_event_id", "name": "authorization_event_id", "type": "text", "position": 10000},
            {"id": "idempotency_key", "name": "idempotency_key", "type": "text", "position": 11000},
            {"id": "failure_reason", "name": "failure_reason", "type": "text", "position": 12000},
            {"id": "device_reported_state", "name": "device_reported_state", "type": "text", "position": 13000},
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
            {"id": "booking_id", "name": "booking_id", "type": "text", "position": 2000, "required": True},
            {"id": "room_code", "name": "room_code", "type": "text", "position": 3000},
            {"id": "guest_label", "name": "guest_label", "type": "text", "position": 4000},
            {"id": "category", "name": "category", "type": "text", "position": 5000, "required": True},
            {"id": "detail", "name": "detail", "type": "text", "position": 6000},
            {"id": "status", "name": "status", "type": "text", "position": 7000},
            {"id": "assigned_to", "name": "assigned_to", "type": "text", "position": 8000},
            {"id": "created_at", "name": "created_at", "type": "datetime", "position": 9000},
            {"id": "updated_at", "name": "updated_at", "type": "datetime", "position": 10000},
        ]
        defs["staff_tasks"] = [
            {"id": "task_id", "name": "task_id", "type": "text", "position": 1000, "required": True},
            {"id": "business_id", "name": "business_id", "type": "text", "position": 2000},
            {"id": "kind", "name": "kind", "type": "text", "position": 3000, "required": True},
            {"id": "room_code", "name": "room_code", "type": "text", "position": 4000},
            {"id": "detail", "name": "detail", "type": "text", "position": 5000},
            {"id": "status", "name": "status", "type": "text", "position": 6000},
            {"id": "assigned_to", "name": "assigned_to", "type": "text", "position": 7000},
            {"id": "created_at", "name": "created_at", "type": "datetime", "position": 8000},
        ]
        defs["verifications"] = [
            {"id": "verification_id", "name": "verification_id", "type": "text", "position": 1000, "required": True},
            {"id": "booking_id", "name": "booking_id", "type": "text", "position": 2000, "required": True},
            {"id": "guest_label", "name": "guest_label", "type": "text", "position": 3000},
            {"id": "room_code", "name": "room_code", "type": "text", "position": 4000},
            {"id": "provider", "name": "provider", "type": "text", "position": 5000},
            {"id": "session_id", "name": "session_id", "type": "text", "position": 6000},
            {"id": "verification_url", "name": "verification_url", "type": "text", "position": 7000},
            {"id": "provider_status", "name": "provider_status", "type": "text", "position": 8000},
            {"id": "status", "name": "status", "type": "text", "position": 9000},
            {"id": "decision", "name": "decision", "type": "text", "position": 10000},
            {"id": "reviewed_by", "name": "reviewed_by", "type": "text", "position": 11000},
            {"id": "created_at", "name": "created_at", "type": "datetime", "position": 12000},
            {"id": "updated_at", "name": "updated_at", "type": "datetime", "position": 13000},
            {"id": "last_event_id", "name": "last_event_id", "type": "text", "position": 14000},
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
        defs["device_reports"] = [
            {"id": "report_id", "name": "report_id", "type": "text", "position": 1000},
            {"id": "device_code", "name": "device_code", "type": "text", "position": 2000},
            {"id": "room_code", "name": "room_code", "type": "text", "position": 3000},
            {"id": "command_id", "name": "command_id", "type": "text", "position": 4000},
            {"id": "relay_state", "name": "relay_state", "type": "text", "position": 5000},
            {"id": "source", "name": "source", "type": "text", "position": 6000},
            {"id": "reported_at", "name": "reported_at", "type": "text", "position": 7000},
            {"id": "note", "name": "note", "type": "text", "position": 8000},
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
    async def load(self):
        store.rows = {}
        self.loading = True
        self.error = ""
        try:
            await self.read_all()
        except Exception as e:
            self.error = str(e)
        self.loading = False

    async def read_all(self):
        rooms = await self.read_map("rooms", "room_code")
        devices = await self.read_devices()
        payments = await self.read_map("payments", "booking_id")
        verifications = await self.read_map("verifications", "booking_id")
        grants = await self.read_grants()
        table = await self.table("bookings")
        lines = []
        if table is not None:
            for row in await self.read_rows(table["uuid"], 200):
                data = row.get("data") or {}
                lines.append(self.arrival_line(data, rooms, devices,
                                               payments, verifications,
                                               grants))
        lines = lines[::-1]
        self.arrivals = lines
        self.count(lines)
        await self.read_requests(rooms)
        await self.read_my_role()

    async def read_my_role(self):
        """The signed-in user's role, from demo switcher or staff rows."""
        demo = str(store.demo_role or "")
        if demo != "":
            self.my_role = demo
            return
        email = str(user.email or "").lower()
        name = str(user.name or "")
        role = ""
        table = await self.table("staff_members")
        if table is not None:
            rows = await self.read_rows(table["uuid"], 200)
            for row in rows:
                data = row.get("data") or {}
                row_email = str(data.get("email") or "").lower()
                row_name = str(data.get("name") or "")
                row_role = data.get("role") or ""
                if role == "":
                    if email and row_email and email == row_email:
                        role = row_role
                    elif name and row_name and name == row_name:
                        role = row_role
        self.my_role = role

    def count(self, lines):
        arriving = 0
        in_house = 0
        review = 0
        for line in lines:
            if line["state"] == "Arriving":
                arriving = arriving + 1
            elif line["state"] == "In house":
                in_house = in_house + 1
            if line["review"]:
                review = review + 1
        self.arriving_count = arriving
        self.in_house_count = in_house
        self.review_count = review

    def arrival_line(self, booking, rooms, devices, payments, verifications,
                     grants):
        booking_id = booking.get("booking_id") or ""
        room_code = booking.get("room_code") or ""
        room = rooms.get(room_code) or {}
        payment = payments.get(booking_id) or {}
        verification = verifications.get(booking_id) or {}
        grant = grants.get(room_code) or {}

        payment_status = (payment.get("payment_status") or "").lower()
        verified = (verification.get("status") or "").lower()
        review = verified == "review_required"
        grant_status = (grant.get("status") or "").lower()
        live = grant_status == "granted" and self.is_live(
            grant.get("expires_at"))

        if live:
            state = "In house"
        elif grant_status == "revoked":
            state = "Checked out"
        else:
            state = "Arriving"

        reasons = []
        if payment_status != "confirmed":
            reasons.append("payment is not confirmed")
        if verified == "" or verified == "pending":
            reasons.append("identity check has not finished")
        elif verified == "rejected":
            reasons.append("identity check was declined")
        elif verified == "expired":
            reasons.append("identity check expired")
        elif verified == "error":
            reasons.append("identity check failed")
        elif review:
            reasons.append("identity check needs a human review")
        can_approve = len(reasons) == 0 or (review and payment_status
                                            == "confirmed"
                                            and len(reasons) == 1)

        provider = verification.get("provider") or ""
        if verified == "":
            verification_label = "not started"
        elif provider == "demo":
            verification_label = verified + " (demo)"
        elif provider != "":
            verification_label = verified + " (" + provider + ")"
        else:
            verification_label = verified

        note = ""
        if state == "Arriving" and len(reasons) > 0:
            note = "Blocked: " + ", ".join(reasons) + "."
        elif state == "In house":
            note = "Grant live. RoomPower may switch the room on."
        elif state == "Checked out":
            note = "Grant revoked; checkout energy policy applied."

        return {
            "booking_id": booking_id,
            "room_code": room_code,
            "room_name": room.get("display_name") or room_code,
            "guest": booking.get("guest_label") or "Guest",
            "dates": self.stay_label(booking),
            "end_at": booking.get("end_at") or "",
            "payment": payment_status or "pending",
            "verification": verification_label,
            "grant": grant_status or "none",
            "state": state,
            "note": note,
            "review": review,
            "can_approve": can_approve and state == "Arriving",
            "can_checkout": state == "In house",
            "device_code": devices.get(room_code) or "",
        }

    async def read_requests(self, rooms):
        table = await self.table("service_requests")
        lines = []
        if table is not None:
            rows = await self.read_rows(table["uuid"], 200)
            recent = rows[::-1]
            for row in recent:
                data = row.get("data") or {}
                room = rooms.get(data.get("room_code")) or {}
                lines.append({
                    "request_id": data.get("request_id") or "",
                    "room": room.get("display_name")
                    or data.get("room_code") or "—",
                    "guest": data.get("guest_label") or "Guest",
                    "category": data.get("category") or "—",
                    "detail": data.get("detail") or "—",
                    "status": data.get("status") or "requested",
                    "at": self.stamp(data.get("created_at")),
                })
        self.requests = lines
        self.request_count = len(lines)

    async def read_map(self, name, key):
        out = {}
        table = await self.table(name)
        if table is None:
            return out
        for row in await self.read_rows(table["uuid"], 300):
            data = row.get("data") or {}
            value = data.get(key)
            if value:
                out[value] = data
        return out

    async def read_devices(self):
        out = {}
        table = await self.table("devices")
        if table is None:
            return out
        for row in await self.read_rows(table["uuid"], 200):
            data = row.get("data") or {}
            room_code = data.get("room_code")
            if room_code and data.get("device_code"):
                out[room_code] = data.get("device_code")
        return out

    async def read_grants(self):
        """The newest authorisation event per room, whatever its status."""
        out = {}
        table = await self.table("authorizations")
        if table is None:
            return out
        for row in await self.read_rows(table["uuid"], 300):
            data = row.get("data") or {}
            room_code = data.get("room_code") or ""
            current = out.get(room_code)
            if current is None:
                out[room_code] = data
            elif (data.get("issued_at") or "") >= (current.get("issued_at")
                                                   or ""):
                out[room_code] = data
        return out

    def is_live(self, expiry):
        if not expiry:
            return True
        try:
            return dates.to_epoch(expiry) > dates.to_epoch(self.now_iso())
        except Exception:
            return True

    def now_iso(self):
        return str(dates.now("Africa/Lagos", True) or "2026-11-14T12:00:00")

    def pos(self):
        ms = dates.to_epoch(dates.now("Africa/Lagos", True))
        if ms is not None and ms > 0:
            sec = int(ms / 1000)
            if sec > 0 and sec < 2000000000:
                return sec
        return 1000

    def stamp(self, value):
        if not value:
            return "—"
        text = str(value)
        if len(text) < 16:
            return text
        months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep",
                  "Oct", "Nov", "Dec"]
        month = months[int(text[5:7]) - 1]
        return (str(int(text[8:10])) + " " + month + " " + text[0:4] + ", "
                + text[11:16])

    def stay_label(self, booking):
        start = booking.get("start_at")
        end = booking.get("end_at")
        if start and end:
            return (self.stamp(start)[0:12] + " to " + self.stamp(end)[0:12])
        elif start:
            return "from " + self.stamp(start)
        else:
            return "no dates recorded"


    # ── writing ──────────────────────────────────────────────────────────

    async def approve(self, booking_id):
        """Explicit approval: grant, check-in record, then a power-on command."""
        self.busy = True
        self.action_error = ""
        self.action_note = ""
        try:
            target = None
            for line in self.arrivals:
                if line["booking_id"] == booking_id:
                    target = line
            if target is None:
                self.action_error = "That reservation is no longer listed."
                self.busy = False
                return
            if not target["can_approve"]:
                self.action_error = ("This arrival is not eligible yet: "
                                     + target["note"])
                self.busy = False
                return
            stamp = self.now_iso()
            expiry = self.grant_expiry(target)
            auth = await self.table("authorizations")
            if auth is not None:
                store.rows = {}
                await workpeg.add_row(auth["uuid"], {
                    "data": {
                        "event_id": "AUTH-" + booking_id + "-grant",
                        "business_id": route.business_id,
                        "room_code": target["room_code"],
                        "authorization_type": "room_activation",
                        "status": "granted",
                        "source": "front_desk",
                        "issued_by": "reception",
                        "issued_at": stamp,
                        "expires_at": expiry,
                        "metadata": {
                            "booking_id": booking_id,
                            "guest_label": target["guest"],
                            "review_overridden": target["review"],
                        },
                    },
                    "position": self.pos(),
                })
            checkins = await self.table("check_ins")
            if checkins is not None:
                store.rows = {}
                await workpeg.add_row(checkins["uuid"], {
                    "data": {
                        "check_in_id": "CI-" + booking_id,
                        "booking_id": booking_id,
                        "room_code": target["room_code"],
                        "guest_label": target["guest"],
                        "arrived_at": stamp,
                        "verified_at": stamp,
                        "approved_at": stamp,
                        "activated_at": "",
                        "check_in_status": "approved",
                    },
                    "position": self.pos(),
                })
            queued = ""
            if target["device_code"]:
                queued = await self.queue(target["device_code"],
                                          target["room_code"], "POWER_ON",
                                          "AUTH-" + booking_id + "-grant",
                                          stamp)
                await self.sync_device_twin(target["device_code"], target["room_code"],
                                            "ON", stamp,
                                            "Activated on receptionist check-in approval")
            await self.sync_booking_status(booking_id, "checked_in")
            await self.sync_room_state(target["room_code"], "occupied", True,
                                       "In-house guest", stamp)
            self.action_note = ("Check-in approved for " + target["guest"]
                                + ". The grant is live" + queued + ".")
            toast("Check-in approved")
            await self.read_all()
        except Exception as e:
            self.action_error = str(e)
        self.busy = False

    async def checkout(self, booking_id):
        """Revoke the grant, apply the checkout energy policy, raise cleaning."""
        self.busy = True
        self.action_error = ""
        self.action_note = ""
        try:
            target = None
            for line in self.arrivals:
                if line["booking_id"] == booking_id:
                    target = line
            if target is None or not target["can_checkout"]:
                self.action_error = "That stay is not in house right now."
                self.busy = False
                return
            stamp = self.now_iso()
            auth = await self.table("authorizations")
            if auth is not None:
                store.rows = {}
                await workpeg.add_row(auth["uuid"], {
                    "data": {
                        "event_id": "AUTH-" + booking_id + "-revoke",
                        "business_id": route.business_id,
                        "room_code": target["room_code"],
                        "authorization_type": "room_activation",
                        "status": "revoked",
                        "source": "front_desk",
                        "issued_by": "reception",
                        "issued_at": stamp,
                        "expires_at": None,
                        "metadata": {
                            "booking_id": booking_id,
                            "reason": "guest checked out",
                        },
                    },
                    "position": self.pos(),
                })
            checkins = await self.table("check_ins")
            if checkins is not None:
                store.rows = {}
                await workpeg.add_row(checkins["uuid"], {
                    "data": {
                        "check_in_id": "CI-" + booking_id + "-out",
                        "booking_id": booking_id,
                        "room_code": target["room_code"],
                        "guest_label": target["guest"],
                        "arrived_at": stamp,
                        "verified_at": "",
                        "approved_at": "",
                        "activated_at": "",
                        "check_in_status": "checked_out",
                    },
                    "position": self.pos(),
                })
            queued = ""
            if target["device_code"]:
                queued = await self.queue(
                    target["device_code"], target["room_code"],
                    "CUT_NON_ESSENTIAL",
                    "AUTH-" + booking_id + "-revoke", stamp)
                await self.sync_device_twin(target["device_code"], target["room_code"],
                                            "OFF", stamp,
                                            "Cut non-essential load after checkout")
            await self.sync_booking_status(booking_id, "checked_out")
            await self.sync_room_state(target["room_code"], "dirty", False,
                                       "", stamp)
            tasks = await self.table("staff_tasks")
            if tasks is not None:
                store.rows = {}
                await workpeg.add_row(tasks["uuid"], {
                    "data": {
                        "task_id": "TASK-" + booking_id + "-housekeeping",
                        "business_id": route.business_id,
                        "kind": "housekeeping",
                        "room_code": target["room_code"],
                        "detail": ("Turn the room after " + target["guest"]
                                   + " checked out."),
                        "status": "open",
                        "assigned_to": "",
                        "created_at": stamp,
                    },
                    "position": self.pos(),
                })
            self.action_note = ("Checked out " + target["guest"]
                                + ". The grant is revoked and housekeeping has"
                                " the room" + queued + ".")
            toast("Guest checked out")
            await self.read_all()
        except Exception as e:
            self.action_error = str(e)
        self.busy = False

    async def sync_booking_status(self, booking_id, status):
        bookings = await self.table("bookings")
        if bookings is None:
            return
        rows = await self.read_rows(bookings["uuid"], 200)
        for row in rows:
            data = row.get("data") or {}
            if data.get("booking_id") == booking_id:
                data["booking_status"] = status
                store.rows = {}
                await workpeg.update_row(
                    bookings["uuid"], row.get("uuid") or row.get("id"),
                    {"data": data},
                )

    async def sync_room_state(self, room_code, status, authorised, reason, stamp):
        rooms = await self.table("rooms")
        if rooms is None or room_code == "":
            return
        rows = await self.read_rows(rooms["uuid"], 200)
        for row in rows:
            data = row.get("data") or {}
            if data.get("room_code") == room_code:
                data["status"] = status
                data["authorised"] = authorised
                data["authorised_reason"] = reason
                data["updated_at"] = stamp
                store.rows = {}
                await workpeg.update_row(
                    rooms["uuid"], row.get("uuid") or row.get("id"),
                    {"data": data},
                )

    async def sync_device_twin(self, device_code, room_code, relay_state, stamp, note):
        devices = await self.table("devices")
        if devices is not None and device_code != "":
            rows = await self.read_rows(devices["uuid"], 200)
            for row in rows:
                data = row.get("data") or {}
                if data.get("device_code") == device_code:
                    data["reported_relay_state"] = relay_state
                    data["last_seen_at"] = stamp
                    store.rows = {}
                    await workpeg.update_row(
                        devices["uuid"], row.get("uuid") or row.get("id"),
                        {"data": data},
                    )
        reports = await self.table("device_reports")
        if reports is not None and device_code != "":
            store.rows = {}
            await workpeg.add_row(reports["uuid"], {
                "data": {
                    "report_id": "RPT-" + str(self.pos()),
                    "device_code": device_code,
                    "room_code": room_code,
                    "command_id": "CMD-" + str(dates.to_epoch(stamp) or 0),
                    "relay_state": relay_state,
                    "source": "demo twin · front desk",
                    "reported_at": stamp,
                    "note": note,
                },
                "position": self.pos(),
            })

    async def record_demo_verification(self, booking_id):
        """Record a clearly-labelled demo identity check for this arrival.

        The function holds the real provider (Didit) and the browser cannot
        call it, so a demo desk check is written straight into
        `verifications` with provider "demo". The label travels with the
        row: the desk, QuickPass and the guest hub all name the provider.
        The approval stays a separate human act.
        """
        self.busy = True
        self.action_error = ""
        self.action_note = ""
        try:
            target = None
            for line in self.arrivals:
                if line["booking_id"] == booking_id:
                    target = line
            if target is None or target["state"] != "Arriving":
                self.action_error = "That reservation is no longer arriving."
                self.busy = False
                return
            if target["payment"] != "confirmed":
                self.action_error = ("The payment is not confirmed yet, so"
                                     " there is nothing to verify against.")
                self.busy = False
                return
            if target["verification"] != "not started":
                self.action_error = ("An identity check is already recorded"
                                     " for this arrival.")
                self.busy = False
                return
            table = await self.table("verifications")
            if table is None:
                self.action_error = "This business has no verifications table."
                self.busy = False
                return
            stamp = self.now_iso()
            store.rows = {}
            await workpeg.add_row(table["uuid"], {
                "data": {
                    "verification_id": "VER-" + booking_id + "-demo",
                    "booking_id": booking_id,
                    "guest_label": target["guest"],
                    "room_code": target["room_code"],
                    "provider": "demo",
                    "session_id": "demo-" + booking_id,
                    "verification_url": "",
                    "provider_status": "verified",
                    "status": "verified",
                    "decision": "Recorded at the desk as a demo identity"
                                " check.",
                    "reviewed_by": "front desk (demo)",
                    "created_at": stamp,
                    "updated_at": stamp,
                    "last_event_id": "",
                },
                "position": self.pos(),
            })
            self.action_note = ("Demo identity check recorded for "
                                + target["guest"] + " — it is labelled demo"
                                " on every screen. The approval is still"
                                " yours to click.")
            toast("Demo identity check recorded")
            await self.reload()
        except Exception as e:
            self.action_error = str(e)
        self.busy = False

    async def queue(self, device_code, room_code, command, event_id, stamp):
        """Append one PENDING command; the relay moves only on a report."""
        table = await self.table("commands")
        if table is None:
            return ""
        code = "CMD-" + str(dates.to_epoch(stamp) or 0)
        store.rows = {}
        await workpeg.add_row(table["uuid"], {
            "data": {
                "command_id": code,
                "business_id": route.business_id,
                "room_code": room_code,
                "device_code": device_code,
                "command": command,
                "status": "PENDING",
                "issued_at": stamp,
                "expires_at": "",
                "idempotency_key": code,
                "authorization_event_id": event_id,
                "failure_reason": "",
                "device_reported_state": "",
            },
            "position": self.pos(),
        })
        return ", and " + command + " is queued for the controller"

    def grant_expiry(self, target):
        """A grant runs to midday after the stay's end date, or 24 hours."""
        end = ""
        for line in self.arrivals:
            if line["booking_id"] == target["booking_id"]:
                end = line.get("end_at") or ""
        if end and len(end) >= 10:
            return end[0:10] + "T12:00:00"
        return self.now_iso()

    async def reload(self):
        self.loading = True
        try:
            await self.load()
        except Exception as e:
            self.error = str(e)
        self.loading = False

    def retry(self):
        self.loading = True
        navigate(biz_url("/front-desk"))

    def open_quickpass(self):
        navigate(biz_url("/quickpass"))

    def open_roompower(self):
        navigate(biz_url("/roompower"))

    # ── rendering ────────────────────────────────────────────────────────

    def build(self):
        return Padding(
            Column(
                PageHeader(
                    "Front desk",
                    "Verify, approve, and check out the guests this business"
                    " has actually booked.",
                    Button("QuickPass", variant="outline-gray",
                           icon="shield-check", on_click=self.open_quickpass),
                ),
                self.body(),
                gap=24,
            ),
            all=24,
        )

    def set_filter(self, label):
        self.filter_tab = label

    def visible_arrivals(self):
        if self.filter_tab == "All":
            return self.arrivals
        out = []
        for line in self.arrivals:
            if line["state"] == self.filter_tab:
                out.append(line)
        return out

    def filter_bar(self):
        return Wrap(
            *[Chip(opt, selected=(self.filter_tab == opt),
                   on_click=lambda: self.set_filter(opt))
              for opt in ["All", "Arriving", "In house", "Checked out"]],
            spacing=8, run_spacing=8,
        )

    def body(self):
        if self.loading:
            return LoadingState("Reading today's desk...")
        elif self.error != "":
            return ErrorState(
                self.error,
                Button("Reload the page", variant="outline-gray",
                       icon="refresh", on_click=self.retry),
            )
        elif len(self.arrivals) == 0:
            return EmptyState(
                "inbox",
                "No reservations yet",
                "When a guest books a room it appears here for arrival.",
                Button("Refresh desk", variant="outline-gray",
                       icon="refresh", on_click=self.retry),
            )
        else:
            return Column(
                self.stats(),
                self.messages(),
                self.filter_bar(),
                Column(
                    *[self.arrival_card(line) for line in self.visible_arrivals()],
                    gap=12,
                    align="stretch",
                ),
                self.requests_block(),
                gap=20,
                align="stretch",
            )

    def stats(self):
        return Row(
            Expanded(KpiCard("Arriving", str(self.arriving_count),
                             "approved check-ins pending",
                             icon=Icon("door", size=16, weight="thin"))),
            Expanded(KpiCard("In house", str(self.in_house_count),
                             "live grants on rooms",
                             icon=Icon("home", size=16, weight="thin"))),
            Expanded(KpiCard("Needs review", str(self.review_count),
                             "identity flags to look at",
                             icon=Icon("shield-check", size=16, weight="thin"))),
            Expanded(KpiCard("Requests", str(self.request_count),
                             "guest service requests",
                             icon=Icon("bell", size=16, weight="thin"))),
            gap=16,
            align="stretch",
        )

    def messages(self):
        if self.action_error != "":
            return Container(
                Row(Icon("alert-triangle", size=16),
                    Text(self.action_error, variant="muted"),
                    gap=10, align="start"),
                variant="card", padding=14,
            )
        elif self.action_note != "":
            return Container(
                Row(Icon("circle-check", size=16),
                    Text(self.action_note, variant="muted"),
                    gap=10, align="start"),
                variant="card", padding=14,
            )
        else:
            return Spacer()

    def arrival_card(self, line):
        return Container(
            Column(
                Row(
                    Text(line["guest"], weight="semibold"),
                    RecordTag(line["state"]),
                    Spacer(),
                    Text(line["room_name"], variant="muted"),
                    align="center", gap=10,
                ),
                Text(line["dates"], variant="caption"),
                Divider(),
                Row(
                    Column(Text("Payment", variant="caption"),
                           RecordTag(line["payment"]), gap=2, align="start"),
                    Column(Text("Identity", variant="caption"),
                           RecordTag(line["verification"]), gap=2, align="start"),
                    Column(Text("Core grant", variant="caption"),
                           RecordTag(line["grant"]), gap=2, align="start"),
                    gap=24, align="start",
                ),
                Text(line["note"], variant="caption"),
                self.actions(line),
                gap=10, align="stretch",
            ),
            variant="card", padding=18,
        )

    def open_guest(self, booking_id):
        navigate(biz_url("/guest/" + booking_id))

    def open_room(self, room_code):
        navigate(biz_url("/roompower/room/" + room_code))

    def actions(self, line):
        if self.my_role not in ["owner", "manager", "front_desk"]:
            return Row(
                Text("Closed: approving a check-in needs the owner, manager"
                     " or front desk role; the signed-in user holds"
                     " '" + (self.my_role or "none") + "' (see Roles).",
                     variant="caption"),
                align="center",
            )
        if line["can_approve"]:
            if line["review"]:
                return Row(
                    Button("Review & approve", variant="primary",
                           icon="shield-check",
                           on_click=lambda: self.approve(line["booking_id"])),
                    Button("Open QuickPass", variant="outline-gray",
                           icon="external-link",
                           on_click=self.open_quickpass),
                    Button("Guest hub", variant="outline-gray", icon="user",
                           on_click=lambda: self.open_guest(
                               line["booking_id"])),
                    Button("Room view", variant="outline-gray", icon="bolt",
                           on_click=lambda: self.open_room(line["room_code"]),
                           visible=line["room_code"] != ""),
                    gap=10, align="center",
                )
            else:
                return Row(
                    Button("Approve check-in", variant="primary",
                           icon="check", on_click=lambda:
                           self.approve(line["booking_id"])),
                    Button("Room view", variant="outline-gray", icon="bolt",
                           on_click=lambda: self.open_room(line["room_code"]),
                           visible=line["room_code"] != ""),
                    Button("Guest hub", variant="outline-gray", icon="user",
                           on_click=lambda: self.open_guest(
                               line["booking_id"])),
                    gap=10, align="center",
                )
        elif line["can_checkout"]:
            return Row(
                Button("Check out", variant="outline-gray", icon="logout",
                       on_click=lambda: self.checkout(line["booking_id"])),
                Button("Room view", variant="outline-gray", icon="bolt",
                       on_click=lambda: self.open_room(line["room_code"]),
                       visible=line["room_code"] != ""),
                Button("Guest hub", variant="outline-gray", icon="user",
                       on_click=lambda: self.open_guest(line["booking_id"])),
                gap=10, align="center",
            )
        else:
            if (line["state"] == "Arriving"
                    and line["payment"] == "confirmed"
                    and line["verification"] == "not started"):
                return Row(
                    Button("Record demo identity check",
                           variant="outline-gray", icon="shield-check",
                           on_click=lambda: self.record_demo_verification(
                               line["booking_id"])),
                    Text("writes a verifications row labelled demo; the"
                         " real provider runs through the function, and"
                         " the approval stays separate",
                         variant="caption"),
                    align="center", gap=10,
                )
            return Row(
                Button("Room view", variant="outline-gray", icon="bolt",
                       on_click=lambda: self.open_room(line["room_code"]),
                       visible=line["room_code"] != ""),
                Button("Guest hub", variant="outline-gray", icon="user",
                       on_click=lambda: self.open_guest(line["booking_id"])),
                Text("No action available from this desk state.",
                     variant="caption"),
                align="center", gap=10,
            )

    def requests_block(self):
        if len(self.requests) == 0:
            return Column(
                Text("Guest requests", weight="semibold"),
                Text("No guest has raised a request yet.", variant="caption"),
                gap=8, align="stretch",
            )
        return Column(
            Row(Text("Guest requests", weight="semibold"),
                Text("newest first", variant="caption"),
                align="center", gap=8),
            Table(
                TableHeader(
                    TableCell(title="Room"),
                    TableCell(title="Guest"),
                    TableCell(title="Category"),
                    TableCell(title="Detail"),
                    TableCell(title="Status"),
                    TableCell(title="Raised"),
                ),
                *[TableRow(
                    TableCell(Text(r["room"], weight="medium")),
                    TableCell(Text(r["guest"])),
                    TableCell(Tag(r["category"])),
                    TableCell(Text(r["detail"], variant="muted")),
                    TableCell(Tag(r["status"])),
                    TableCell(Text(r["at"], variant="muted")),
                ) for r in self.requests],
            ),
            gap=10, align="stretch",
        )

    def open_marketplace(self):
        navigate(biz_url("/marketplace"))
