"""Activity log: one feed of what has happened on this property.

Bookings, relay commands and guest requests are read from the tables the
desk already writes, merged newest-first, and shown as one timeline. It is
a view over real rows — it does not invent an audit table.
"""
from workpeg.ui import (
    App, State, Padding, Column, Row, Container, Text, Button, Tag, Icon,
    Divider, Spacer, dates, set_title, store, workpeg,
)

from components import EmptyState, ErrorState, LoadingState, PageHeader


class ActivityPage(App):
    loading = State(True)
    error = State("")
    bookings_feed = State([])
    commands_feed = State([])
    requests_feed = State([])

    async def on_mount(self):
        if store.page_title != "Activity log":
            store.page_title = "Activity log"
        set_title("Activity log")
        await self.load()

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

    async def load(self):
        store.rows = {}
        self.loading = True
        self.error = ""
        try:
            bookings_feed = []
            commands_feed = []
            requests_feed = []
            bookings = await self.table("bookings")
            if bookings is not None:
                for row in await self.read_rows(bookings["uuid"], 200):
                    data = row.get("data") or {}
                    item = {}
                    item["when"] = str(data.get("start_at") or "")
                    item["kind"] = "Booking"
                    item["tone"] = "accent"
                    item["icon"] = "calendar"
                    item["title"] = (data.get("guest_label") or "Guest")
                    item["detail"] = ("Room " + str(data.get("room_code") or "—")
                                      + " · " + str(data.get("booking_status")
                                                    or "pending"))
                    bookings_feed.append(item)
            commands = await self.table("commands")
            if commands is not None:
                for row in await self.read_rows(commands["uuid"], 200):
                    data = row.get("data") or {}
                    item = {}
                    item["when"] = str(data.get("issued_at") or "")
                    item["kind"] = "Relay"
                    item["tone"] = "warning"
                    item["icon"] = "bolt"
                    item["title"] = (str(data.get("command") or "command")
                                     + " · " + str(data.get("device_code") or ""))
                    item["detail"] = ("Room "
                                      + str(data.get("room_code") or "—")
                                      + " · " + str(data.get("status") or "queued"))
                    commands_feed.append(item)
            requests = await self.table("service_requests")
            if requests is not None:
                for row in await self.read_rows(requests["uuid"], 200):
                    data = row.get("data") or {}
                    item = {}
                    item["when"] = str(data.get("created_at") or "")
                    item["kind"] = "Request"
                    item["tone"] = "info"
                    item["icon"] = "bell"
                    item["title"] = (data.get("category") or "Request")
                    item["detail"] = ("Room " + str(data.get("room_code") or "—")
                                      + " · " + str(data.get("detail") or ""))
                    requests_feed.append(item)
            self.bookings_feed = bookings_feed[::-1]
            self.commands_feed = commands_feed[::-1]
            self.requests_feed = requests_feed[::-1]
        except Exception as e:
            self.error = str(e)
        self.loading = False

    async def retry(self):
        self.loading = True
        await self.load()

    def build(self):
        return Padding(
            Column(
                PageHeader(
                    "Activity log",
                    "Bookings, relay commands and guest requests, newest first.",
                    Button("Refresh", variant="outline-gray", icon="refresh",
                           on_click=self.retry),
                ),
                self.body(),
                gap=20,
            ),
            all=24,
        )

    def body(self):
        if self.loading:
            return LoadingState("Reading recent activity...")
        elif self.error != "":
            return ErrorState(
                self.error,
                Button("Try again", variant="outline-gray", icon="refresh",
                       on_click=self.retry),
            )
        elif (len(self.bookings_feed) == 0
              and len(self.commands_feed) == 0
              and len(self.requests_feed) == 0):
            return EmptyState(
                "activity",
                "Nothing has happened yet",
                "Bookings, relay commands and guest requests will appear"
                " here as the desk and the rooms act.",
            )
        return Column(
            self.section("Relay commands", "The newest commands first.",
                         self.commands_feed),
            self.section("Bookings", "Requests taken on the marketplace"
                                     " and at the desk.", self.bookings_feed),
            self.section("Guest requests", "What guests have asked the desk"
                                           " for.", self.requests_feed),
            gap=18, align="stretch",
        )

    def section(self, title, note, items):
        if len(items) == 0:
            return Spacer()
        return Column(
            Row(Text(title, weight="semibold"),
                Text(note, variant="caption"),
                gap=8, align="center"),
            Container(
                Column(
                    *[self.entry(item) for item in items],
                    gap=0, align="stretch",
                ),
                variant="card", padding=18,
            ),
            gap=10, align="stretch",
        )

    def entry(self, item):
        return Column(
            Row(
                Container(
                    Icon("activity", size=16),
                    style={
                        "width": "34px", "height": "34px",
                        "border-radius": "10px",
                        "background": "#fff4ea",
                        "display": "flex",
                        "align-items": "center",
                        "justify-content": "center",
                    },
                ),
                Column(
                    Row(Text(item["title"], weight="medium"),
                        Tag(item["kind"], tone="info", dot=False),
                        gap=8, align="center"),
                    Text(item["detail"], variant="caption"),
                    gap=2, align="start",
                ),
                Spacer(),
                Text(self.stamp(item["when"]), variant="caption"),
                gap=12, align="center",
            ),
            Divider(),
            gap=10, align="stretch",
        )
