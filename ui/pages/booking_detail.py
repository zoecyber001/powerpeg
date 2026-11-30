"""One reservation: the booking row, its payment and its check-in record.

Read from the platform's tables by booking id. This is state, not a pipeline
the UI invents: each fact shown is a stored field on a real row.
"""
from workpeg.ui import (
    App, State, Padding, Column, Row, Text, Button, Divider, Tag, biz_url,
    navigate, route, set_title, store, workpeg,
)

from components import EmptyState, ErrorState, LoadingState, PageHeader




class BookingDetailPage(App):
    loading = State(True)
    error = State("")
    found = State(False)
    enabled = State(True)
    booking = State({})
    payment = State({})
    check_in = State({})

    async def on_mount(self):
        if store.page_title != "Booking":
            store.page_title = "Booking"
        set_title("Booking")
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
            booking_id = route.booking_id
            self.booking = {}
            self.payment = {}
            self.check_in = {}
            self.enabled = await self.module_on()
            if not booking_id:
                self.found = False
            else:
                rows = await self.read("bookings")
                for row in rows:
                    data = row.get("data") or {}
                    if data.get("booking_id") == booking_id:
                        data["start_display"] = self.stamp(
                            data.get("start_at"))
                        data["end_display"] = self.stamp(data.get("end_at"))
                        self.booking = data
                        self.found = True
                payment_rows = await self.read("payments")
                for row in payment_rows:
                    data = row.get("data") or {}
                    if data.get("booking_id") == booking_id:
                        self.payment = data
                check_in_rows = await self.read("check_ins")
                for row in check_in_rows:
                    data = row.get("data") or {}
                    if data.get("booking_id") == booking_id:
                        data["verified_display"] = self.stamp(
                            data.get("verified_at"))
                        data["approved_display"] = self.stamp(
                            data.get("approved_at"))
                        data["activated_display"] = self.stamp(
                            data.get("activated_at"))
                        self.check_in = data
        except Exception as e:
            self.error = str(e)
        self.loading = False

    async def module_on(self):
        """The bookings module must be on to read this business's bookings."""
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

    async def read(self, name):
        table = await self.table(name)
        if table is None:
            return []
        return await self.read_rows(table["uuid"], 500)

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

    def open_bookings(self):
        navigate(biz_url("/bookings"))

    def open_guest_hub(self):
        booking_id = self.booking.get("booking_id") or route.booking_id or ""
        if booking_id:
            navigate(biz_url("/guest/" + booking_id))

    def build(self):
        return Padding(
            Column(
                PageHeader(
                    "Booking",
                    "The stored record for this reservation.",
                    Row(
                        Button("Guest hub", variant="primary", icon="user",
                               on_click=self.open_guest_hub),
                        Button("All bookings", variant="outline-gray",
                               icon="arrow-left", on_click=self.open_bookings),
                        gap=10, align="center",
                    ),
                ),
                self.body(),
                gap=24,
            ),
            all=24,
        )

    def body(self):
        if self.loading:
            return LoadingState("Reading this booking...")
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
                "This business has switched the module off, so this"
                " reservation is not shown here.",
                Button("Open the overview", variant="outline-gray",
                       icon="home", on_click=self.open_overview),
            )
        elif not self.found:
            return EmptyState(
                "calendar",
                "Booking not found",
                "No booking with that id exists in this business's bookings"
                " table.",
                Button("All bookings", variant="outline-gray",
                       icon="arrow-left", on_click=self.open_bookings),
            )
        else:
            return Column(
                Column(
                    Text("Reservation", weight="semibold"),
                    Row(
                        Text("Booking id", variant="muted"),
                        Tag(self.booking.get("booking_id", "")),
                        align="center", gap=10,
                    ),
                    Row(
                        Text("Guest", variant="muted"),
                        Tag(self.booking.get("guest_label", "")),
                        align="center", gap=10,
                    ),
                    Row(
                        Text("Room", variant="muted"),
                        Tag(self.booking.get("room_code", "")),
                        align="center", gap=10,
                    ),
                    Row(
                        Text("Start", variant="muted"),
                        Tag(self.booking.get("start_display", "")),
                        align="center", gap=10,
                    ),
                    Row(
                        Text("End", variant="muted"),
                        Tag(self.booking.get("end_display", "")),
                        align="center", gap=10,
                    ),
                    Row(
                        Text("Status", variant="muted"),
                        Tag(self.booking.get("booking_status", "")),
                        align="center", gap=10,
                    ),
                    gap=8, align="stretch",
                ),
                Divider(),
                Column(
                    Text("Payment", weight="semibold"),
                    Row(
                        Text("Payment id", variant="muted"),
                        Tag(self.payment.get("payment_id") or "—"),
                        align="center", gap=10,
                    ),
                    Row(
                        Text("Status", variant="muted"),
                        Tag(self.payment.get("payment_status") or "none"),
                        align="center", gap=10,
                    ),
                    Row(
                        Text("Amount", variant="muted"),
                        Tag(str(self.payment.get("amount") or "—")),
                        align="center", gap=10,
                    ),
                    gap=8, align="stretch",
                ),
                Divider(),
                Column(
                    Text("Check-in", weight="semibold"),
                    Row(
                        Text("Check-in id", variant="muted"),
                        Tag(self.check_in.get("check_in_id") or "—"),
                        align="center", gap=10,
                    ),
                    Row(
                        Text("Verified", variant="muted"),
                        Tag(self.check_in.get("verified_display") or "not yet"),
                        align="center", gap=10,
                    ),
                    Row(
                        Text("Approved", variant="muted"),
                        Tag(self.check_in.get("approved_display") or "not yet"),
                        align="center", gap=10,
                    ),
                    Row(
                        Text("Activated", variant="muted"),
                        Tag(self.check_in.get("activated_display") or "not yet"),
                        align="center", gap=10,
                    ),
                    Row(
                        Text("State", variant="muted"),
                        Tag(self.check_in.get("check_in_status") or "—"),
                        align="center", gap=10,
                    ),
                    gap=8, align="stretch",
                ),
                gap=20, align="stretch",
            )
