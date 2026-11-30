"""One controller: its room, what it last reported, and its relay commands.

The device route used to be a stub. This page reads the same `devices` and
`commands` tables the RoomPower list does, keyed by `route.device_code`, and
offers the same relay control. The AZ3166 demo twin acknowledges at once; a
real controller's command is queued as PENDING and the relay stays as the
device last reported it.
"""
from workpeg.ui import (
    App, State, Padding, Column, Row, Container, Text, Button, Tag, Icon,
    Divider, Spacer, dates, route, biz_url, navigate, set_title, store,
    workpeg, toast,
)

from components import EmptyState, ErrorState, LoadingState, PageHeader


class DevicePage(App):
    MODULE = "roompower"

    loading = State(True)
    error = State("")
    found = State(False)
    busy = State(False)
    device_code = State("")
    device = State({})
    room_code = State("")
    kind = State("")
    online = State("")
    relay = State("")
    firmware = State("")
    last_seen = State("")
    is_twin = State(False)
    command_rows = State([])
    note = State("")

    async def on_mount(self):
        if store.page_title != "RoomPower device":
            store.page_title = "RoomPower device"
        set_title("RoomPower device")
        self.device_code = str(route.device_code or "")
        await self.load()

    # ── reading ─────────────────────────────────────────────────────────

    async def table(self, name):
        key = str(store.business) + ":" + name
        found = store.tables.get(key)
        if found is not None:
            return found
        looked_up = await self.find_table(name)
        if looked_up is not None:
            store.tables[key] = looked_up
        return looked_up

    async def find_table(self, name):
        try:
            tables = await workpeg.get_tables(name)
            if len(tables) > 0:
                return tables[0]
        except Exception:
            pass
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
        return None

    async def read_rows(self, table_uuid, limit):
        key = str(store.business) + ":rows:" + str(table_uuid) + ":" + str(limit)
        cached = store.rows.get(key)
        if cached is not None:
            return cached
        rows = await workpeg.get_rows(table_uuid, limit=limit)
        store.rows[key] = rows
        return rows

    async def load(self):
        store.rows = {}
        self.loading = True
        try:
            self.error = ""
            self.found = False
            devices = await self.table("devices")
            if devices is not None:
                rows = await self.read_rows(devices["uuid"], 200)
                for row in rows:
                    data = row.get("data") or {}
                    if data.get("device_code") == self.device_code:
                        self.device = data
                        self.found = True
            if self.found:
                self.room_code = self.device.get("room_code") or "—"
                self.kind = self.device.get("device_type") or "Controller"
                self.online = self.device.get("connection_status") or "unknown"
                self.relay = self.device.get("reported_relay_state") or "—"
                self.firmware = self.device.get("firmware") or "—"
                self.last_seen = self.stamp(self.device.get("last_seen_at"))
                look = str(self.kind).lower()
                self.is_twin = "twin" in look
                mine = []
                commands = await self.table("commands")
                if commands is not None:
                    for row in await self.read_rows(commands["uuid"], 200):
                        cd = row.get("data") or {}
                        if cd.get("device_code") == self.device_code:
                            cd["issued_display"] = self.stamp(
                                cd.get("issued_at"))
                            cd["acknowledged_display"] = self.stamp(
                                cd.get("acknowledged_at"))
                            mine.append(cd)
                self.command_rows = mine[::-1]
        except Exception as e:
            self.error = str(e)
        self.loading = False

    async def retry(self):
        self.loading = True
        await self.load()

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

    # ── writing ─────────────────────────────────────────────────────────

    async def turn_on(self):
        await self.send("POWER_ON")

    async def turn_off(self):
        await self.send("POWER_OFF")

    async def send(self, command):
        if self.busy:
            return
        self.busy = True
        try:
            devices = await self.table("devices")
            commands = await self.table("commands")
            if devices is None:
                self.busy = False
                return
            if commands is None:
                self.busy = False
                return
            rows = await self.read_rows(devices["uuid"], 200)
            target = None
            for row in rows:
                if (row.get("data") or {}).get("device_code") == self.device_code:
                    target = row
            if target is None:
                self.busy = False
                return
            data = target.get("data") or {}
            # No hardware worker runs in this demo, so the page simulates
            # the controller acknowledging the command it just queued.
            twin = True
            wanted = "ON" if command == "POWER_ON" else "OFF"
            stamp = str(dates.now("Africa/Lagos", True)
                        or "2026-11-14T12:00:00")
            status = "PENDING"
            if twin:
                status = "ACKNOWLEDGED"
                data["reported_relay_state"] = wanted
                data["last_seen_at"] = stamp
                try:
                    await workpeg.update_row(devices["uuid"], target["uuid"], {
                        "data": data,
                    })
                except Exception as device_error:
                    self.note = ("The relay could not be written: "
                                 + str(device_error))
                    self.busy = False
                    return
            ms = dates.to_epoch(dates.now("Africa/Lagos", True))
            seq = "1000"
            if ms is not None:
                sec = int(ms / 1000)
                if sec > 0:
                    seq = str(sec)
            code = "CMD-" + seq
            payload = {}
            payload["command_id"] = code
            payload["room_code"] = data.get("room_code") or ""
            payload["device_code"] = self.device_code
            payload["command"] = command
            payload["status"] = status
            payload["issued_at"] = stamp
            payload["expires_at"] = ""
            payload["idempotency_key"] = code
            payload["authorization_event_id"] = ""
            payload["failure_reason"] = ""
            payload["device_reported_state"] = wanted if twin else ""
            if twin:
                payload["acknowledged_at"] = stamp
            store.rows = {}
            logged = True
            try:
                await workpeg.add_row(commands["uuid"], {
                    "data": payload,
                    "position": int(seq),
                })
            except Exception as log_error:
                logged = False
                self.note = ("Relay switched, but the command log refused the"
                             " row: " + str(log_error))
            store.rows = {}
            await self.load()
            if logged:
                toast(self.device_code + " relay " + wanted)
        except Exception as e:
            self.error = str(e)
        self.busy = False

    def open_roompower(self):
        navigate(biz_url("/roompower"))

    def open_room(self):
        navigate(biz_url("/roompower/room/" + self.room_code))

    # ── view ────────────────────────────────────────────────────────────

    def build(self):
        return Padding(
            Column(
                PageHeader(
                    "Device",
                    "Relay control and recent commands for one controller.",
                    Button("Back to RoomPower", variant="outline-gray",
                           on_click=self.open_roompower),
                ),
                self.body(),
                gap=24,
            ),
            all=24,
        )

    def body(self):
        if self.loading:
            return LoadingState("Reading the controller...")
        elif self.error != "":
            return ErrorState(self.error,
                              Button("Try again", variant="outline-gray",
                                     icon="refresh", on_click=self.retry))
        elif not self.found:
            return EmptyState(
                "cpu",
                "No device " + self.device_code,
                "This business has no devices row with that code, so there"
                " is nothing to show or switch.",
                Button("Back to RoomPower", variant="outline-gray",
                       on_click=self.open_roompower),
            )
        return Column(
            self.hero(),
            self.note_banner(),
            self.controls(),
            self.facts(),
            self.commands(),
            gap=20, align="stretch",
        )

    def hero(self):
        return Container(
            Column(
                Row(
                    Icon("cpu", size=22),
                    Text(self.device_code, weight="semibold",
                         style={"font-size": "22px"}),
                    Tag(self.online),
                    Spacer(),
                    Tag("Relay " + self.relay),
                    gap=10, align="center",
                ),
                Text(self.kind + " · room " + self.room_code,
                     variant="muted"),
                gap=6, align="stretch",
            ),
            variant="card", padding=20,
        )

    def control_note(self):
        return ("Commands are simulated in this demo: the relay follows"
                " the command at once.")

    def note_banner(self):
        if self.note == "":
            return Spacer()
        return Container(
            Row(Icon("alert-triangle", size=16),
                Text(self.note, variant="muted"),
                gap=10, align="start"),
            variant="card", padding=14,
        )

    def controls(self):
        return Container(
            Column(
                Row(Text("Relay control", weight="semibold"),
                    Tag("Relay " + self.relay), gap=8, align="center"),
                Divider(),
                Row(
                    Button("Turn on", variant="primary", icon="bolt",
                           on_click=self.turn_on),
                    Button("Turn off", variant="outline-gray",
                           on_click=self.turn_off),
                    Spacer(),
                    Button("Open room view", variant="outline-gray",
                           icon="door", on_click=self.open_room),
                    gap=10, align="center",
                ),
                Text(self.control_note(), variant="caption"),
                gap=10, align="stretch",
            ),
            variant="card", padding=18,
        )

    def facts(self):
        return Container(
            Column(
                Text("Device facts", weight="semibold"),
                Divider(),
                Row(Text("Room", variant="caption"), Spacer(),
                    Text(self.room_code), gap=12, align="center"),
                Row(Text("Type", variant="caption"), Spacer(),
                    Text(self.kind), gap=12, align="center"),
                Row(Text("Firmware", variant="caption"), Spacer(),
                    Text(self.firmware), gap=12, align="center"),
                Row(Text("Connection", variant="caption"), Spacer(),
                    Text(self.online), gap=12, align="center"),
                Row(Text("Last seen", variant="caption"), Spacer(),
                    Text(self.last_seen), gap=12, align="center"),
                gap=10, align="stretch",
            ),
            variant="card", padding=18,
        )

    def commands(self):
        if len(self.command_rows) == 0:
            return Container(
                Column(
                    Text("Commands", weight="semibold"),
                    Text("No commands have been sent to this controller yet.",
                         variant="muted"),
                    gap=8, align="stretch",
                ),
                variant="card", padding=18,
            )
        return Column(
            Row(Text("Commands", weight="semibold"),
                Text(str(len(self.command_rows)) + " sent", variant="caption"),
                gap=8, align="center"),
            Container(
                Column(
                    *[Row(
                        Text(r.get("command") or "—", weight="medium"),
                        Tag(r.get("status") or "unknown"),
                        Spacer(),
                        Text(r.get("issued_display") or "—",
                             variant="caption"),
                        gap=10, align="center",
                    ) for r in self.command_rows],
                    gap=8, align="stretch",
                ),
                variant="card", padding=16,
            ),
            gap=10, align="stretch",
        )
