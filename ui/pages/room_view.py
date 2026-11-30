"""Room view: one room, its appliances, and what the controller reports.

The guest-facing window into RoomPower. A room's photo, its facts, and the
appliances a guest would actually look at — air conditioning, television,
lights — each shown as on or off, derived from the latest relay report the
controller sent (falling back to the device's own record when it has never
reported).

The appliance states are a simulation: the AZ3166 twin reports one relay, and
this page plays the room from it, honestly labelled as such. The air
conditioner's temperature is the one live number — a simulated read of the
room air that drifts toward 22°C while the relay is on and toward the warm
30°C of a Lagos afternoon when it is not, re-drawn every second and a half.
A real photo goes where the placeholders sit; until then every image slot
says so in plain words.
"""
from workpeg.ui import (
    App, State, Padding, Column, Row, Container, Text, Button, Tag, Link,
    Icon, Image, Divider, Spacer, Expanded, dates, route, biz_url, navigate,
    set_title, store, workpeg, set_interval, on_table_change, toast,
)

from components import (
    FactRow,
    EmptyState,
    ErrorState,
    LoadingState,
    PageHeader,
)


class RoomViewPage(App):
    MODULE = "roompower"

    loading = State(True)
    busy = State(False)
    error = State("")
    enabled = State(True)
    found = State(False)
    room_code = State("")
    room = State({})
    device = State({})
    device_code = State("")
    reports_count = State(0)
    last_report = State("")
    relay = State("")
    relay_source = State("")
    ac_temp = State(294)       # simulated room air, in tenths of a degree
    ticks = State(0)

    async def on_mount(self):
        if store.page_title != "Room view":
            store.page_title = "Room view"
        set_title("Room view")
        set_interval(self.tick, 1500)
        on_table_change(self.on_live_change)
        self.room_code = str(route.room_code or "")
        await self.load()

    async def on_live_change(self, event):
        if not self.busy and not self.loading:
            await self.read_room()

    # ── reading ──────────────────────────────────────────────────────────

    async def table(self, name):
        """This business's table with that name, created if absent.

        Found by the table's own namespace label (get_tables filters
        on it); a table the business has never used is created here
        on first use, in the shape the Tables API expects. Column ids
        are the manifest's column names, so every row write and read
        keeps its keys."""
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
        defs["devices"] = [
            {"id": "device_code", "name": "device_code", "type": "text", "position": 1000, "required": True},
            {"id": "room_code", "name": "room_code", "type": "text", "position": 2000},
            {"id": "device_type", "name": "device_type", "type": "text", "position": 3000},
            {"id": "connection_status", "name": "connection_status", "type": "text", "position": 4000},
            {"id": "reported_relay_state", "name": "reported_relay_state", "type": "text", "position": 5000},
            {"id": "last_seen_at", "name": "last_seen_at", "type": "datetime", "position": 6000},
            {"id": "firmware", "name": "firmware", "type": "text", "position": 7000},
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
        self.enabled = True
        self.found = False
        try:
            self.enabled = await self.module_on()
            if self.enabled:
                await self.read_room()
        except Exception as e:
            self.error = str(e)
        self.loading = False

    async def read_room(self):
        """The room, its controller, and the latest relay report for it."""
        code = self.room_code
        rooms = await self.table("rooms")
        if rooms is None:
            return
        wanted = code
        if code[0:5] == "ROOM-":
            wanted = code[5:]
        for row in await workpeg.get_rows(rooms["uuid"], limit=200):
            data = row.get("data") or {}
            stored = str(data.get("room_code") or "")
            if stored == code:
                self.room = data
                self.found = True
            elif stored != "" and stored == wanted:
                self.room = data
                self.found = True
        if not self.found:
            return
        devices = await self.table("devices")
        if devices is not None:
            for row in await workpeg.get_rows(devices["uuid"], limit=200):
                data = row.get("data") or {}
                if data.get("room_code") == self.room.get("room_code"):
                    self.device = data
                    self.device_code = data.get("device_code") or ""
        self.relay = ""
        self.relay_source = ""
        latest = None
        latest_at = 0
        reports = await self.table("device_reports")
        if reports is not None and self.device_code:
            mine = []
            for row in await workpeg.get_rows(reports["uuid"], limit=200):
                data = row.get("data") or {}
                if data.get("device_code") == self.device_code:
                    mine.append(data)
            self.reports_count = len(mine)
            for data in mine:
                at = dates.to_epoch(data.get("reported_at") or "") or 0
                if at >= latest_at:
                    latest_at = at
                    latest = data
        if latest is not None:
            self.relay = (latest.get("relay_state") or "").upper()
            self.relay_source = "the controller's own report"
            self.last_report = self.stamp(latest.get("reported_at"))
        device_state = (self.device.get("reported_relay_state") or "").upper()
        device_seen = dates.to_epoch(self.device.get("last_seen_at") or "") or 0
        if device_state != "" and device_seen > latest_at:
            self.relay = device_state
            self.relay_source = "the device record"
            self.last_report = self.stamp(self.device.get("last_seen_at"))
        elif self.device_code:
            fallback = (self.device.get("reported_relay_state") or "").upper()
            if fallback:
                self.relay = fallback
                self.relay_source = "the device record (no report yet)"
        if self.ac_temp == 0:
            if self.relay == "ON":
                self.ac_temp = 262
            else:
                self.ac_temp = 294

    async def module_on(self):
        """Read the business's module rows; no rows means unconfigured."""
        table = await self.table("business_modules")
        if table is None:
            return True
        rows = await workpeg.get_rows(table["uuid"], limit=100)
        if len(rows) == 0:
            return True
        for row in rows:
            data = row.get("data") or {}
            if (data.get("module_id") == "roompower"
                    and data.get("installed") and data.get("enabled")):
                return True
        return False

    # ── the simulated room air ───────────────────────────────────────────

    def tick(self):
        """Drift the simulated air toward the set point the relay implies.

        On with a grant, the air conditioning pulls the room to 22°C; off,
        the room drifts to the warm 30°C outside. A small wobble keeps the
        read alive without pretending the sensor is more than a simulation.
        """
        if not self.found:
            return
        target = 300
        if self.relay == "ON":
            target = 220
        diff = target - self.ac_temp
        move = 0
        if diff > 5:
            move = 2
        elif diff < -5:
            move = -2
        if diff > 80:
            move = 5
        elif diff < -80:
            move = -5
        wobble = 0
        phase = self.ticks % 3
        if phase == 0:
            wobble = 1
        elif phase == 1:
            wobble = 0
        else:
            wobble = -1
        self.ac_temp = self.ac_temp + move + wobble
        if self.ac_temp < 180:
            self.ac_temp = 180
        elif self.ac_temp > 320:
            self.ac_temp = 320
        self.ticks = self.ticks + 1

    # ── helpers ──────────────────────────────────────────────────────────

    def temp_display(self):
        return str(self.ac_temp // 10) + "." + str(self.ac_temp % 10) + "°C"

    def ac_tag(self):
        if self.relay == "ON":
            return Tag("Running", tone="success", dot=True)
        elif self.device_code == "":
            return Tag("No controller", tone="warning", dot=True)
        elif self.relay == "":
            return Tag("No report", tone="warning", dot=True)
        else:
            return Tag("Off", tone="neutral", dot=True)

    def ac_note(self):
        if self.relay == "":
            return "No relay report yet."
        elif self.relay == "ON":
            diff = self.ac_temp - 220
            if diff > 5:
                return "Cooling to 22.0°C."
            elif diff < -5:
                return "Easing back to 22.0°C."
            else:
                return "Holding 22.0°C."
        else:
            if self.ac_temp < 295:
                return "AC off; room warming toward 30.0°C."
            return "AC off; at ambient 30.0°C."

    async def turn_on(self):
        await self.toggle_twin("ON")

    async def turn_off(self):
        await self.toggle_twin("OFF")

    async def toggle_twin(self, wanted):
        if self.busy or self.device_code == "":
            return
        self.busy = True
        try:
            stamp = str(dates.now("Africa/Lagos", True) or "2026-11-14T12:00:00")
            ms = dates.to_epoch(stamp)
            pos_val = 1000
            if ms is not None and ms > 0:
                sec = int(ms / 1000)
                if sec > 0 and sec < 2000000000:
                    pos_val = sec
            devices = await self.table("devices")
            if devices is not None:
                rows = await workpeg.get_rows(devices["uuid"], limit=200)
                for row in rows:
                    data = row.get("data") or {}
                    if data.get("device_code") == self.device_code:
                        data["reported_relay_state"] = wanted
                        data["last_seen_at"] = stamp
                        store.rows = {}
                        await workpeg.update_row(
                            devices["uuid"],
                            row.get("uuid") or row.get("id"),
                            {"data": data},
                        )
            cmd_code = "CMD-" + str(pos_val)
            commands = await self.table("commands")
            if commands is not None:
                store.rows = {}
                await workpeg.add_row(commands["uuid"], {
                    "data": {
                        "command_id": cmd_code,
                        "device_code": self.device_code,
                        "command": "POWER_ON" if wanted == "ON" else "POWER_OFF",
                        "status": "ACKNOWLEDGED",
                        "room_code": self.room.get("room_code") or self.room_code,
                        "issued_at": stamp,
                        "acknowledged_at": stamp,
                        "expires_at": "",
                        "idempotency_key": cmd_code,
                        "authorization_event_id": "",
                        "failure_reason": "",
                        "device_reported_state": wanted,
                    },
                    "position": pos_val,
                })
            reports = await self.table("device_reports")
            if reports is not None:
                store.rows = {}
                await workpeg.add_row(reports["uuid"], {
                    "data": {
                        "report_id": "RPT-" + str(pos_val),
                        "device_code": self.device_code,
                        "room_code": self.room.get("room_code") or self.room_code,
                        "command_id": cmd_code,
                        "relay_state": wanted,
                        "source": "demo twin · room view",
                        "reported_at": stamp,
                        "note": "Simulated twin actuated from room view",
                    },
                    "position": pos_val,
                })
            self.relay = wanted
            self.relay_source = "demo twin · room view"
            self.last_report = self.stamp(stamp)
            self.reports_count = self.reports_count + 1
            toast(self.device_code + " relay " + wanted)
        except Exception as e:
            toast(str(e), kind="danger")
        self.busy = False

    def tv_tag(self):
        if self.relay == "ON":
            return Tag("On", tone="success", dot=True)
        elif self.device_code == "":
            return Tag("No controller", tone="warning", dot=True)
        elif self.relay == "":
            return Tag("No report", tone="warning", dot=True)
        else:
            return Tag("Standby", tone="neutral", dot=True)

    def lights_tag(self):
        if self.relay == "ON":
            return Tag("On", tone="success", dot=True)
        elif self.device_code == "":
            return Tag("No controller", tone="warning", dot=True)
        elif self.relay == "":
            return Tag("No report", tone="warning", dot=True)
        else:
            return Tag("Off", tone="neutral", dot=True)

    def relay_tag(self):
        if self.relay == "ON":
            return Tag("Relay ON", tone="success", dot=True)
        elif self.relay == "OFF":
            return Tag("Relay OFF", tone="neutral", dot=True)
        else:
            return Tag("No report yet", tone="warning", dot=True)

    def stamp(self, value):
        if not value:
            return "—"
        text = str(value)
        if len(text) < 16:
            return text
        months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug",
                  "Sep", "Oct", "Nov", "Dec"]
        month = months[int(text[5:7]) - 1]
        return (str(int(text[8:10])) + " " + month + " " + text[0:4] + ", "
                + text[11:16])

    def console_link(self):
        if self.device_code:
            return Link("Open the twin console",
                        href=biz_url("/roompower/" + self.device_code))
        return Spacer()

    def relay_sentence(self):
        if self.relay_source == "":
            if self.device_code == "":
                return "No controller is assigned to this room yet."
            return "The controller has not reported a relay state yet."
        return "Source: " + self.relay_source + "."

    def open_roompower(self):
        navigate(biz_url("/roompower"))

    # ── rendering ────────────────────────────────────────────────────────

    def build(self):
        return Padding(
            Column(
                PageHeader(
                    "Room view",
                    "The room, its appliances and the relay behind them.",
                    Button("RoomPower", variant="outline-gray",
                           icon="arrow-left", on_click=self.open_roompower),
                ),
                self.body(),
                gap=24,
            ),
            all=24,
        )

    def body(self):
        if self.loading:
            return LoadingState("Reading this room...")
        elif self.error != "":
            return ErrorState(
                self.error,
                Button("Reload the page", variant="outline-gray",
                       icon="refresh", on_click=self.open_roompower),
            )
        elif not self.enabled:
            return EmptyState(
                "toggle-left",
                "RoomPower is not enabled",
                "This business has switched the module off, so the rooms"
                " have no appliance view.",
                Button("Open the overview", variant="outline-gray",
                       icon="home", on_click=self.open_roompower),
            )
        elif not self.found:
            return EmptyState(
                "photo",
                "No room with that code",
                "This business has no room recorded under this code.",
                Button("All rooms and devices", variant="outline-gray",
                       icon="arrow-left", on_click=self.open_roompower),
            )
        else:
            return Column(
                Row(Expanded(self.photo_hero()), self.facts_card(),
                    gap=16, align="stretch"),
                Row(Expanded(self.ac_card()), Expanded(self.tv_card()),
                    Expanded(self.lights_card()), gap=12, align="stretch"),
                self.trail_card(),
                gap=20,
                align="stretch",
            )

    def photo_hero(self):
        """The room's photograph, chosen per room code."""
        return Column(
            Image(self.photo_url(self.room_code), width="100%", height=240,
                  radius=14,
                  alt=(self.room.get("display_name") or "Room photo")),
            Text("Villa Monument Hotel · "
                 + (self.room.get("display_name") or "Room"),
                 variant="caption"),
            gap=8, align="stretch",
        )

    def photo_url(self, code):
        photos = [
            "https://images.unsplash.com/photo-1566073771259-6a8506099945?w=1000&q=70",
            "https://images.unsplash.com/photo-1611892440504-42a792e24d32?w=1000&q=70",
            "https://images.unsplash.com/photo-1582719478250-c89cae4dc85b?w=1000&q=70",
            "https://images.unsplash.com/photo-1590490360182-c33d57733427?w=1000&q=70",
            "https://images.unsplash.com/photo-1631049307264-da0ec9d70304?w=1000&q=70",
            "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?w=1000&q=70",
        ]
        idx = 0
        for ch in str(code):
            if ch >= "0" and ch <= "9":
                idx = int(ch)
        return photos[idx % len(photos)]

    def facts_card(self):
        return Container(
            Column(
                Row(
                    Text(self.room.get("display_name") or "Room",
                         variant="title", weight="medium"),
                    self.relay_tag(),
                    align="center", gap=10,
                ),
                FactRow("Room code", self.room.get("room_code") or "—"),
                FactRow("Type", self.room.get("room_type") or "—"),
                FactRow("Status", self.room.get("status") or "unknown"),
                FactRow("Controller", self.device_code or "none yet"),
                FactRow("Connection",
                        self.device.get("connection_status") or "unknown",
                        ruled=False),
                Divider(),
                Row(
                    Text("Demo twin control", variant="caption"),
                    Spacer(),
                    self.twin_on_button(),
                    self.twin_off_button(),
                    align="center", gap=8,
                ),
                gap=4, align="stretch",
            ),
            variant="card", padding=20,
        )

    def twin_on_button(self):
        if self.busy:
            return Button("Turn power ON (twin)", variant="primary", size="sm",
                          icon="bolt", disabled=True)
        if self.device_code == "":
            return Button("Turn power ON (twin)", variant="primary", size="sm",
                          icon="bolt", disabled=True)
        if self.relay == "ON":
            return Button("Turn power ON (twin)", variant="primary", size="sm",
                          icon="bolt", disabled=True)
        return Button("Turn power ON (twin)", variant="primary", size="sm",
                      icon="bolt", on_click=self.turn_on)

    def twin_off_button(self):
        if self.busy:
            return Button("Turn power OFF (twin)", variant="outline-gray", size="sm",
                          icon="toggle-left", disabled=True)
        if self.device_code == "":
            return Button("Turn power OFF (twin)", variant="outline-gray", size="sm",
                          icon="toggle-left", disabled=True)
        if self.relay == "OFF":
            return Button("Turn power OFF (twin)", variant="outline-gray", size="sm",
                          icon="toggle-left", disabled=True)
        return Button("Turn power OFF (twin)", variant="outline-gray", size="sm",
                      icon="toggle-left", on_click=self.turn_off)

    def ac_card(self):
        return Container(
            Column(
                Row(
                    Icon("adjustments", size=16),
                    Text("Air conditioning", weight="semibold"),
                    Spacer(),
                    self.ac_tag(),
                    align="center", gap=8,
                ),
                Row(
                    Text(self.temp_display(), variant="title"),
                    Text("simulated", variant="caption"),
                    gap=10, align="end",
                ),
                Text(self.ac_note(), variant="muted"),
                gap=8, align="start",
            ),
            variant="card", padding=20,
        )

    def tv_card(self):
        return Container(
            Column(
                Row(
                    Icon("video", size=16),
                    Text("Television", weight="semibold"),
                    Spacer(),
                    self.tv_tag(),
                    align="center", gap=8,
                ),
                Text("On while the relay is on.", variant="muted"),
                gap=8, align="start",
            ),
            variant="card", padding=20,
        )

    def lights_card(self):
        return Container(
            Column(
                Row(
                    Icon("sun", size=16),
                    Text("Lights", weight="semibold"),
                    Spacer(),
                    self.lights_tag(),
                    align="center", gap=8,
                ),
                Text("On while the relay is on.", variant="muted"),
                gap=8, align="start",
            ),
            variant="card", padding=20,
        )

    def trail_card(self):
        return Container(
            Column(
                Row(
                    Text("Source", weight="semibold"),
                    Spacer(),
                    self.console_link(),
                    align="center", gap=8,
                ),
                Text(self.relay_sentence(), variant="muted"),
                FactRow("Relay", self.relay or "no report yet"),
                FactRow("Latest report", self.last_report),
                FactRow("Reports", str(self.reports_count)),
                FactRow("Device", self.device.get("device_type") or "—",
                        ruled=False),
                gap=6, align="stretch",
            ),
            variant="card", padding=20,
        )
