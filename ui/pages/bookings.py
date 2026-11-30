"""Bookings & Inventory: the module's real rooms and reservations.

Two tables, both read from the platform's own table layer: the inventory the
business sells (`rooms`) and the reservations against it (`bookings`), with each
booking's payment status joined from `payments`.

The page gates itself on the `bookings` module first, from the same
`business_modules` rows the function gated on. It is a read view: creating,
allocating and cancelling are platform actions, and this peg's UI has no
function-invoke bridge, so it does not pretend to write.
"""
from workpeg.ui import (
    App, State, Padding, Column, Row, Text, Button, Table, TableHeader,
    TableCell, TableRow, Tag, Link, biz_url, navigate, set_title, store,
    workpeg, toast,
)

from components import EmptyState, ErrorState, LoadingState, PageHeader




class BookingsPage(App):
    MODULE = "bookings"

    loading = State(True)
    error = State("")
    enabled = State(True)
    rooms = State([])
    bookings = State([])
    payments = State({})
    inventory_rows = State(0)
    booking_rows = State(0)

    async def on_mount(self):
        if store.page_title != "Bookings":
            store.page_title = "Bookings"
        set_title("Bookings")
        await self.load()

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
        on first use, in the shape the Tables API expects: display
        name, namespace label, permission, and columns with ids,
        types and positions. Column ids are the manifest's column
        names, so every row write and read keeps its keys."""
        defs = {}
        defs["bookings"] = [
            {"id": "booking_id", "name": "booking_id", "type": "text", "position": 1000, "required": True},
            {"id": "room_code", "name": "room_code", "type": "text", "position": 2000, "required": True},
            {"id": "guest_label", "name": "guest_label", "type": "text", "position": 3000, "required": True},
            {"id": "start_at", "name": "start_at", "type": "datetime", "position": 4000, "required": True},
            {"id": "end_at", "name": "end_at", "type": "datetime", "position": 5000, "required": True},
            {"id": "booking_status", "name": "booking_status", "type": "text", "position": 6000},
        ]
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
        defs["payments"] = [
            {"id": "payment_id", "name": "payment_id", "type": "text", "position": 1000, "required": True},
            {"id": "booking_id", "name": "booking_id", "type": "text", "position": 2000, "required": True},
            {"id": "payment_status", "name": "payment_status", "type": "text", "position": 3000, "required": True},
            {"id": "amount", "name": "amount", "type": "number", "position": 4000},
            {"id": "is_simulated", "name": "is_simulated", "type": "boolean", "position": 5000},
            {"id": "updated_at", "name": "updated_at", "type": "datetime", "position": 6000},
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
        try:
            self.error = ""
            self.enabled = await self.module_on()
            self.rooms = []
            self.bookings = []
            self.payments = {}
            if self.enabled:
                rooms_table = await self.table("rooms")
                if rooms_table is not None:
                    self.rooms = await self.read_rows(
                        rooms_table["uuid"], 200)
                bookings_table = await self.table("bookings")
                if bookings_table is not None:
                    self.bookings = await self.read_rows(
                        bookings_table["uuid"], 200)
                    for row in self.bookings:
                        data = row.get("data") or {}
                        data["start_display"] = self.stamp(
                            data.get("start_at"))
                        data["end_display"] = self.stamp(data.get("end_at"))
                payments_table = await self.table("payments")
                if payments_table is not None:
                    paid = await self.read_rows(payments_table["uuid"], 500)
                    by_booking = {}
                    for row in paid:
                        data = row.get("data") or {}
                        by_booking[data.get("booking_id")] = data.get(
                            "payment_status")
                    self.payments = by_booking
            self.inventory_rows = len(self.rooms)
            self.booking_rows = len(self.bookings)
        except Exception as e:
            self.error = str(e)
        self.loading = False


    async def module_on(self):
        """Read the business's module rows; no rows means unconfigured."""
        table = await self.table("business_modules")
        if table is None:
            return True
        rows = await self.read_rows(table["uuid"], 100)
        if len(rows) == 0:
            return True
        for row in rows:
            data = row.get("data") or {}
            if data.get("module_id") == "bookings":
                if data.get("installed") and data.get("enabled"):
                    return True
                return False
        # No bookings module row at all means unconfigured, not switched off.
        return True

    def stamp(self, value):
        """A stored ISO timestamp as the desk reads it: 13 Nov 2026, 15:00."""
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

    async def retry(self):
        self.loading = True
        await self.load()

    def open_overview(self):
        navigate(biz_url("/"))

    def build(self):
        return Padding(
            Column(
                PageHeader(
                    "Bookings & Inventory",
                    "The rooms this business sells and the reservations"
                    " against them, read from the platform's tables.",
                    Button("Refresh", variant="outline-gray", icon="refresh",
                           on_click=self.retry),
                ),
                self.body(),
                gap=24,
            ),
            all=24,
        )

    def body(self):
        if self.loading:
            return LoadingState("Reading inventory and bookings...")
        elif self.error != "":
            return ErrorState(
                self.error,
                Button("Try again", variant="outline-gray", icon="refresh",
                       on_click=self.retry),
            )
        elif not self.enabled:
            return EmptyState(
                "toggle-left",
                "Bookings & Inventory is not enabled",
                "This business has switched the module off, so there is no"
                " inventory or booking list to read.",
                Button("Open the overview", variant="outline-gray",
                       icon="home", on_click=self.open_overview),
            )
        elif self.inventory_rows == 0 and self.booking_rows == 0:
            return EmptyState(
                "building",
                "No inventory yet",
                "This business has no rooms and no bookings recorded.",
                Button("Check again", variant="outline-gray", icon="refresh",
                       on_click=self.retry),
            )
        else:
            return Column(
                self.inventory(),
                self.bookings_table(),
                gap=24,
                align="stretch",
            )

    def inventory(self):
        return Column(
            Row(
                Text("Inventory", weight="semibold"),
                Text(str(self.inventory_rows) + " rooms", variant="caption"),
                align="center", gap=8,
            ),
            Table(
                TableHeader(
                    TableCell(title="Room"),
                    TableCell(title="Name"),
                    TableCell(title="Status"),
                    TableCell(title="Controller"),
                    TableCell(title="Authorised"),
                ),
                *[TableRow(
                    TableCell(Text(r["data"].get("room_code", ""),
                                   weight="medium")),
                    TableCell(Text(r["data"].get("display_name", ""),
                                   variant="muted")),
                    TableCell(Tag(r["data"].get("status", ""))),
                    TableCell(Text(r["data"].get("assigned_device_id") or "—",
                                   variant="muted")),
                    TableCell(Text("Yes" if r["data"].get("authorised")
                                   else "No", variant="muted")),
                ) for r in self.rooms],
                search="Search rooms",
                sortable=True,
            ),
            gap=10, align="stretch",
        )

    def action_cell(self, row):
        if row["data"].get("booking_status") == "pending":
            return TableCell(Button(
                "Confirm", variant="primary", icon="check",
                on_click=lambda: self.set_status(
                    row["data"].get("booking_id"), "confirmed")))
        if row["data"].get("booking_status") == "confirmed":
            return TableCell(Button(
                "Check in", variant="outline-gray", icon="building",
                on_click=lambda: self.set_status(
                    row["data"].get("booking_id"), "checked_in")))
        if row["data"].get("booking_status") == "checked_in":
            return TableCell(Button(
                "Complete", variant="outline-gray", icon="check",
                on_click=lambda: self.set_status(
                    row["data"].get("booking_id"), "completed")))
        return TableCell(Text("—", variant="caption"))

    async def set_status(self, booking_id, status):
        """Move one reservation along its workflow and refresh the room."""
        self.loading = True
        try:
            table = await self.table("bookings")
            rows = await self.read_rows(table["uuid"], 200)
            target = None
            for row in rows:
                if (row.get("data") or {}).get("booking_id") == booking_id:
                    target = row
            if target is None:
                self.error = "That reservation is no longer listed."
                self.loading = False
                return
            data = target.get("data") or {}
            data["booking_status"] = status
            await workpeg.update_row(table["uuid"], target["uuid"], {
                "data": data,
            })
            await self.sync_room(data.get("room_code"), status)
            store.rows = {}
            await self.load()
            toast(booking_id + " is now " + status)
        except Exception as e:
            self.error = str(e) or "The reservation could not be updated."
        self.loading = False

    async def sync_room(self, room_code, status):
        """Check-in occupies the room; completing the stay dirties it."""
        rooms = await self.table("rooms")
        if rooms is None:
            return
        rows = await self.read_rows(rooms["uuid"], 200)
        target = None
        for row in rows:
            if (row.get("data") or {}).get("room_code") == room_code:
                target = row
        if target is None:
            return
        data = target.get("data") or {}
        if status == "checked_in":
            data["status"] = "occupied"
            data["authorised"] = True
            data["authorised_reason"] = "Guests checked in"
        elif status == "completed":
            data["status"] = "dirty"
            data["authorised"] = False
            data["authorised_reason"] = ""
        else:
            return
        await workpeg.update_row(rooms["uuid"], target["uuid"], {
            "data": data,
        })

    def bookings_table(self):
        return Column(
            Row(
                Text("Reservations", weight="semibold"),
                Text(str(self.booking_rows) + " bookings", variant="caption"),
                align="center", gap=8,
            ),
            Table(
                TableHeader(
                    TableCell(title="Booking"),
                    TableCell(title="Guest"),
                    TableCell(title="Room"),
                    TableCell(title="Start"),
                    TableCell(title="End"),
                    TableCell(title="Status"),
                    TableCell(title="Payment"),
                    TableCell(title="Action"),
                    TableCell(title="Open"),
                ),
                *[TableRow(
                    TableCell(Text(r["data"].get("booking_id", ""),
                                   weight="medium")),
                    TableCell(Text(r["data"].get("guest_label", ""))),
                    TableCell(Text(r["data"].get("room_code", ""),
                                   variant="muted")),
                    TableCell(Text(r["data"].get("start_display", ""),
                                   variant="muted")),
                    TableCell(Text(r["data"].get("end_display", ""),
                                   variant="muted")),
                    TableCell(Tag(r["data"].get("booking_status", ""))),
                    TableCell(Tag(self.payments.get(
                        r["data"].get("booking_id")) or "unpaid")),
                    self.action_cell(r),
                    TableCell(Link("View", href=biz_url(
                        "/bookings/" + r["data"].get("booking_id", "")))),
                ) for r in self.bookings],
                search="Search bookings",
                sortable=True,
            ),
            gap=10, align="stretch",
        )
