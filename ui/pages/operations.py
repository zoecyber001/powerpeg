"""Guest Experience & Operations: Housekeeping, Maintenance, and Guest Service Requests.

Provides visual operational task boards and status queues:
- Housekeeping Task Board: Clean, Dirty, In Progress, Inspected.
  Checkout-generated housekeeping tasks are prominently badged.
- Maintenance & Engineering Queue: Room repairs, AC & thermostat checks, IoT device issues.
- Guest Service Requests: Room service, extra towels, concierge assistance.
- Staff Task Assignment: Live assignment to team members with real-time status transitions.
"""
from workpeg.ui import (
    App, State, Padding, Column, Row, Container, Text, Button, Tag, ListTile,
    Divider, Icon, Spacer, Expanded, Table, TableRow, TableHeader, TableCell,
    TextInput, Input, Select, dates, biz_url, navigate, set_title, store,
    workpeg, user, toast, on_table_change,
)

from components import (
    EmptyState, ErrorState, LoadingState, PageHeader, KpiCard, RecordTag, FactRow,
)


class OperationsPage(App):
    MODULE = "guesthub"

    loading = State(True)
    error = State("")
    busy = State(False)
    active_tab = State("housekeeping") # housekeeping, maintenance, guest_requests, staff_tasks

    # ── Task Creation Form State ───────────────────────────────────────
    show_new_task = State(False)
    new_task_room = State("101")
    new_task_kind = State("Housekeeping")
    new_task_detail = State("")
    new_task_assignee = State("Amina Bello")

    # ── Counters & Data ────────────────────────────────────────────────
    dirty_count = State(0)
    in_progress_count = State(0)
    inspected_count = State(0)
    maintenance_count = State(0)
    request_count = State(0)

    tasks_list = State([])
    hk_tasks = State([])
    maint_tasks = State([])
    requests_list = State([])
    staff_list = State([])
    dirty_items = State([])
    progress_items = State([])
    ready_items = State([])

    async def on_mount(self):
        if store.page_title != "Operations & Tasks":
            store.page_title = "Operations & Tasks"
        set_title("Operations & Tasks")
        on_table_change(self.on_live_change)
        await self.load()

    async def on_live_change(self, event):
        if not self.busy and not self.loading:
            await self.read_all()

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
        defs["staff_tasks"] = [
            {"id": "task_id", "name": "task_id", "type": "text", "position": 1000, "required": True},
            {"id": "business_id", "name": "business_id", "type": "text", "position": 2000, "required": True},
            {"id": "kind", "name": "kind", "type": "text", "position": 3000, "required": True},
            {"id": "room_code", "name": "room_code", "type": "text", "position": 4000, "required": True},
            {"id": "detail", "name": "detail", "type": "text", "position": 5000, "required": True},
            {"id": "status", "name": "status", "type": "text", "position": 6000},
            {"id": "assigned_to", "name": "assigned_to", "type": "text", "position": 7000},
            {"id": "created_at", "name": "created_at", "type": "datetime", "position": 8000},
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
        defs["staff_members"] = [
            {"id": "staff_member_id", "name": "staff_member_id", "type": "text", "position": 1000, "required": True},
            {"id": "name", "name": "name", "type": "text", "position": 2000, "required": True},
            {"id": "email", "name": "email", "type": "text", "position": 3000},
            {"id": "role", "name": "role", "type": "text", "position": 4000},
            {"id": "status", "name": "status", "type": "text", "position": 5000},
            {"id": "created_at", "name": "created_at", "type": "datetime", "position": 6000},
            {"id": "updated_at", "name": "updated_at", "type": "datetime", "position": 7000},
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

    def now_iso(self):
        return str(dates.now("Africa/Lagos", True) or "2026-11-14T12:00:00")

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
        # 1. Read Staff Tasks
        t_tasks = await self.table("staff_tasks")
        t_rows = []
        if t_tasks is not None:
            t_rows = await self.read_rows(t_tasks["uuid"], 200)

        task_items = []
        hk_items = []
        maint_items = []
        m_open = 0
        for tr in t_rows[::-1]:
            td = tr.get("data") or {}
            k = str(td.get("kind") or "Housekeeping")
            st = str(td.get("status") or "open")
            item = {
                "row_uuid": str(tr.get("uuid") or tr.get("id") or ""),
                "id": td.get("task_id") or "",
                "room": td.get("room_code") or "—",
                "kind": k,
                "detail": td.get("detail") or "Cleaning",
                "status": st,
                "assignee": td.get("assigned_to") or "Unassigned",
                "is_checkout": "checkout" in str(td.get("detail") or "").lower()
                or "checked out" in str(td.get("detail") or "").lower(),
            }
            task_items.append(item)
            if k.lower() == "maintenance":
                maint_items.append(item)
                if st.lower() not in ["completed", "done", "resolved"]:
                    m_open += 1
            else:
                if st.lower() not in ["completed", "done", "resolved"]:
                    hk_items.append(item)

        # 2. Read Service Requests
        t_req = await self.table("service_requests")
        r_rows = []
        if t_req is not None:
            r_rows = await self.read_rows(t_req["uuid"], 200)
        req_items = []
        open_reqs = 0
        for rq in r_rows[::-1]:
            rd = rq.get("data") or {}
            rst = str(rd.get("status") or "requested")
            cat = str(rd.get("category") or "Room Service")
            if rst.lower() not in ["completed", "fulfilled", "done"]:
                open_reqs += 1
                if "maintenance" in cat.lower():
                    m_open += 1
            req_items.append({
                "row_uuid": str(rq.get("uuid") or rq.get("id") or ""),
                "id": rd.get("request_id") or "",
                "room": rd.get("room_code") or "—",
                "guest": rd.get("guest_label") or "Guest",
                "category": cat,
                "detail": rd.get("detail") or "",
                "status": rst,
            })

        # 3. Read Staff
        t_staff = await self.table("staff_members")
        s_rows = []
        if t_staff is not None:
            s_rows = await self.read_rows(t_staff["uuid"], 50)
        st_items = []
        for stf in s_rows:
            sd = stf.get("data") or {}
            st_items.append({
                "name": sd.get("name") or "Staff",
                "role": sd.get("role") or "team",
            })

        t_rooms = await self.table("rooms")
        room_rows = []
        if t_rooms is not None:
            room_rows = await self.read_rows(t_rooms["uuid"], 200)
        dirty_items = []
        progress_items = []
        ready_items = []
        for rr in room_rows:
            rd = rr.get("data") or {}
            rst = rd.get("status") or "available"
            item = {}
            item["code"] = rd.get("room_code") or "—"
            item["name"] = rd.get("display_name") or "Room"
            item["kind"] = rd.get("room_type") or "Standard"
            item["status"] = rst
            if rst == "dirty":
                dirty_items.append(item)
            elif rst == "cleaning":
                progress_items.append(item)
            else:
                ready_items.append(item)

        self.dirty_items = dirty_items
        self.progress_items = progress_items
        self.ready_items = ready_items
        self.dirty_count = len(dirty_items)
        self.in_progress_count = len(progress_items)
        self.inspected_count = len(ready_items)
        self.maintenance_count = m_open
        self.request_count = open_reqs
        self.tasks_list = task_items
        self.hk_tasks = hk_items
        self.maint_tasks = maint_items
        self.requests_list = req_items
        self.staff_list = st_items

    async def retry(self):
        self.loading = True
        await self.load()

    # ── Navigation / Tabs ──────────────────────────────────────────────
    def set_tab_hk(self):
        self.active_tab = "housekeeping"

    def set_tab_maint(self):
        self.active_tab = "maintenance"

    def set_tab_reqs(self):
        self.active_tab = "guest_requests"

    def toggle_new_task_form(self):
        self.show_new_task = not self.show_new_task

    def set_task_room(self, val):
        self.new_task_room = val

    def set_task_kind(self, val):
        self.new_task_kind = val

    def set_task_assignee(self, val):
        self.new_task_assignee = val

    def set_task_detail(self, val):
        self.new_task_detail = val

    # ── Task Operations ────────────────────────────────────────────────
    async def create_task(self):
        if self.busy:
            return
        if str(self.new_task_detail or "").strip() == "":
            toast("Please enter a task description", kind="danger")
            return
        self.busy = True
        try:
            t_tasks = await self.table("staff_tasks")
            if t_tasks is not None:
                now = self.now_iso()
                biz_id = str(store.business or "current")
                tid = "TASK-" + str(now)[11:13] + str(now)[14:16] + str(now)[17:19]
                pos_val = 1000
                ms = dates.to_epoch(now)
                if ms is not None and ms > 0:
                    sec = int(ms / 1000)
                    if sec > 0 and sec < 2000000000:
                        pos_val = sec
                store.rows = {}
                await workpeg.add_row(t_tasks["uuid"], {
                    "data": {
                        "task_id": tid,
                        "business_id": biz_id,
                        "kind": self.new_task_kind,
                        "room_code": str(self.new_task_room or "").strip(),
                        "detail": self.new_task_detail.strip(),
                        "status": "pending",
                        "assigned_to": str(self.new_task_assignee or "Team").strip(),
                        "created_at": now,
                    },
                    "position": int(pos_val),
                })
                toast("Task assigned to " + str(self.new_task_assignee or "team"))
                self.new_task_detail = ""
                self.show_new_task = False
                await self.read_all()
        except Exception as e:
            self.error = str(e)
        self.busy = False

    async def update_task_status(self, task_uuid, new_status):
        if self.busy or task_uuid == "":
            return
        self.busy = True
        try:
            t_tasks = await self.table("staff_tasks")
            if t_tasks is not None:
                rows = await self.read_rows(t_tasks["uuid"], 200)
                target = None
                for row in rows:
                    if row.get("uuid") == task_uuid or row.get("id") == task_uuid:
                        target = row
                if target is not None:
                    data = target.get("data") or {}
                    data["status"] = new_status
                    store.rows = {}
                    await workpeg.update_row(
                        t_tasks["uuid"],
                        target.get("uuid") or target.get("id"),
                        {"data": data},
                    )
                    toast("Task updated to " + new_status)
                    await self.read_all()
        except Exception as e:
            toast(str(e), kind="danger")
        self.busy = False

    async def update_request_status(self, req_uuid, new_status):
        if self.busy or req_uuid == "":
            return
        self.busy = True
        try:
            t_req = await self.table("service_requests")
            if t_req is not None:
                rows = await self.read_rows(t_req["uuid"], 200)
                target = None
                for row in rows:
                    if row.get("uuid") == req_uuid or row.get("id") == req_uuid:
                        target = row
                if target is not None:
                    data = target.get("data") or {}
                    data["status"] = new_status
                    data["updated_at"] = self.now_iso()
                    store.rows = {}
                    await workpeg.update_row(
                        t_req["uuid"],
                        target.get("uuid") or target.get("id"),
                        {"data": data},
                    )
                    toast("Request marked " + new_status)
                    await self.read_all()
        except Exception as e:
            toast(str(e), kind="danger")
        self.busy = False

    # ── Build & Rendering ──────────────────────────────────────────────
    def header(self):
        return PageHeader(
            "Guest Experience & Operations",
            "Housekeeping queue, maintenance tasks, and guest service request fulfillment.",
            Row(
                Button("Assign New Task", variant="primary", icon="plus", on_click=self.toggle_new_task_form),
                Button("Refresh", variant="outline-gray", icon="refresh", on_click=self.retry),
                gap=8, align="center",
            ),
        )

    def build(self):
        return Padding(
            Column(
                self.header(),
                self.metrics_banner(),
                self.new_task_modal_section(),
                self.tab_navigation_bar(),
                self.body(),
                gap=24,
            ),
            all=24,
        )

    def metrics_banner(self):
        return Row(
            Expanded(
                KpiCard("Dirty rooms", str(self.dirty_count),
                        "Awaiting housekeeping cleaning",
                        icon=Icon("bed", size=16, weight="thin")),
            ),
            Expanded(
                KpiCard("In progress", str(self.in_progress_count),
                        "Currently being serviced",
                        icon=Icon("refresh", size=16, weight="thin")),
            ),
            Expanded(
                KpiCard("Ready rooms", str(self.inspected_count),
                        "Inspected & guest-ready",
                        icon=Icon("circle-check", size=16, weight="thin")),
            ),
            Expanded(
                KpiCard("Open maintenance", str(self.maintenance_count),
                        str(self.request_count) + " open guest requests",
                        icon=Icon("tool", size=16, weight="thin")),
            ),
            gap=16,
        )

    def new_task_modal_section(self):
        if not self.show_new_task:
            return Text("")
        return Container(
            Column(
                Row(
                    Icon("clipboard-check", size=18, weight="thin"),
                    Text("Assign Operational Task", variant="title"),
                    Spacer(),
                    Button("Close", variant="ghost", icon="x", on_click=self.toggle_new_task_form),
                    gap=8, align="center",
                ),
                Divider(),
                Row(
                    Expanded(
                        Input(
                            TextInput(value=self.new_task_room, on_change=self.set_task_room,
                                      placeholder="101, 102, 204"),
                            label="Room Number",
                        ),
                    ),
                    Expanded(
                        Input(
                            Select(
                                options=["Housekeeping", "Maintenance"],
                                value=self.new_task_kind,
                                on_change=self.set_task_kind,
                            ),
                            label="Task Department",
                        ),
                    ),
                    Expanded(
                        Input(
                            TextInput(value=self.new_task_assignee, on_change=self.set_task_assignee,
                                      placeholder="Amina Bello / Emeka Okafor"),
                            label="Assignee Staff Member",
                        ),
                    ),
                    gap=16,
                ),
                Input(
                    TextInput(value=self.new_task_detail, on_change=self.set_task_detail,
                              placeholder="e.g. Full linen change and bathroom sanitization after checkout"),
                    label="Task Instructions & Scope",
                ),
                Divider(),
                Row(
                    Spacer(),
                    Button("Assign Task to Team", variant="primary", icon="check", on_click=self.create_task),
                    align="center",
                ),
                gap=14,
            ),
            variant="card", padding=20,
        )

    def hk_tab_btn(self):
        if self.active_tab == "housekeeping":
            return Button("Housekeeping Board", variant="primary", icon="clipboard-check", on_click=self.set_tab_hk)
        return Button("Housekeeping Board", variant="outline-gray", icon="clipboard-check", on_click=self.set_tab_hk)

    def maint_tab_btn(self):
        if self.active_tab == "maintenance":
            return Button("Maintenance Queue", variant="primary", icon="tool", on_click=self.set_tab_maint)
        return Button("Maintenance Queue", variant="outline-gray", icon="tool", on_click=self.set_tab_maint)

    def reqs_tab_btn(self):
        if self.active_tab == "guest_requests":
            return Button("Guest Requests (" + str(self.request_count) + ")", variant="primary", icon="bell", on_click=self.set_tab_reqs)
        return Button("Guest Requests (" + str(self.request_count) + ")", variant="outline-gray", icon="bell", on_click=self.set_tab_reqs)

    def tab_navigation_bar(self):
        return Container(
            Row(
                self.hk_tab_btn(),
                self.maint_tab_btn(),
                self.reqs_tab_btn(),
                Spacer(),
                Tag("Operations Sync Live", tone="success", dot=True),
                gap=12, align="center",
            ),
            variant="card", padding=12,
        )

    def body(self):
        if self.loading:
            return LoadingState("Reading operational queues...")
        elif self.error != "":
            return ErrorState(self.error, Button("Try again", variant="outline-gray", icon="refresh", on_click=self.retry))
        elif self.active_tab == "housekeeping":
            return self.housekeeping_board()
        elif self.active_tab == "maintenance":
            return self.maintenance_board()
        else:
            return self.guest_requests_board()

    # ── Housekeeping Board ─────────────────────────────────────────────
    def housekeeping_board(self):
        if len(self.hk_tasks) == 0:
            return Row(
                Expanded(self.board_column("Dirty / needs cleaning", "accent",
                                           self.dirty_items, "Start cleaning",
                                           self.start_cleaning)),
                Expanded(self.board_column("In progress", "warning",
                                           self.progress_items, "Mark ready",
                                           self.mark_ready)),
                Expanded(self.board_column("Inspected & ready", "success",
                                           self.ready_items, "Mark dirty",
                                           self.mark_dirty)),
                gap=14, align="start",
            )
        return Column(
            Container(
                Column(
                    Row(
                        Icon("clipboard-check", size=18, weight="thin"),
                        Text("Checkout & Assigned Housekeeping Tasks", weight="semibold"),
                        Spacer(),
                        Tag(str(len(self.hk_tasks)) + " open", tone="accent", dot=True),
                        gap=8, align="center",
                    ),
                    Divider(),
                    *[self.hk_queue_row(t) for t in self.hk_tasks],
                    gap=10, align="stretch",
                ),
                variant="card", padding=16,
            ),
            Row(
                Expanded(self.board_column("Dirty / needs cleaning", "accent",
                                           self.dirty_items, "Start cleaning",
                                           self.start_cleaning)),
                Expanded(self.board_column("In progress", "warning",
                                           self.progress_items, "Mark ready",
                                           self.mark_ready)),
                Expanded(self.board_column("Inspected & ready", "success",
                                           self.ready_items, "Mark dirty",
                                           self.mark_dirty)),
                gap=14, align="start",
            ),
            gap=16, align="stretch",
        )

    def hk_queue_row(self, task):
        return Row(
            Container(Text(task["room"], weight="semibold"), variant="card", padding=8),
            Expanded(
                Column(
                    Row(
                        Text(task["detail"], weight="medium"),
                        Tag("Checkout", tone="accent", dot=True) if task["is_checkout"] else Text(""),
                        gap=8, align="center",
                    ),
                    Text("Assigned: " + task["assignee"], variant="caption"),
                    gap=2,
                ),
            ),
            RecordTag(task["status"]),
            Button("Mark done", variant="outline-gray", size="sm", icon="check",
                   on_click=lambda: self.update_task_status(task["row_uuid"], "completed")),
            gap=12, align="center",
        )

    def board_column(self, title, tone, items, action_label, handler):
        return Container(
            Column(
                Row(
                    Text(title, weight="semibold",
                         style={"font-size": "14px"}),
                    Spacer(),
                    Tag(str(len(items)), tone=tone),
                    gap=8, align="center",
                ),
                Divider(),
                self.board_body(items, action_label, handler),
                gap=10, align="stretch",
            ),
            variant="card", padding=14,
        )

    def board_body(self, items, action_label, handler):
        if len(items) == 0:
            return Text("Nothing here right now.", variant="caption",
                        style={"padding": "8px 2px"})
        return Column(*[self.room_tile(i, action_label, handler)
                        for i in items], gap=8, align="stretch")

    def room_tile(self, item, action_label, handler):
        return Container(
            Column(
                Row(
                    Text(item["code"], weight="semibold"),
                    Spacer(),
                    Tag(item["kind"], tone="neutral", dot=False),
                    gap=6, align="center",
                ),
                Text(item["name"], variant="caption",
                     style={"line-height": "1.45"}),
                Row(
                    Spacer(),
                    Button(action_label, variant="outline-gray", size="sm",
                           on_click=lambda: handler(item["code"])),
                    align="center",
                ),
                gap=6, align="stretch",
            ),
            style={
                "background": "#ffffff",
                "border": "1px solid #ece6de",
                "border-radius": "12px",
                "padding": "10px 12px",
                "transition": "box-shadow 160ms ease, border-color 160ms ease",
                ":hover": {
                    "border-color": "#f0cfae",
                    "box-shadow": "0 10px 20px -16px rgba(31,27,24,0.45)",
                },
            },
        )

    async def start_cleaning(self, room_code):
        await self.set_room_status(room_code, "cleaning")

    async def mark_ready(self, room_code):
        await self.set_room_status(room_code, "available")

    async def mark_dirty(self, room_code):
        await self.set_room_status(room_code, "dirty")

    async def set_room_status(self, room_code, status):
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
        data["status"] = status
        await workpeg.update_row(rooms["uuid"], target["uuid"], {
            "data": data,
        })
        store.rows = {}
        await self.load()
        toast(room_code + " is now " + status)


    # ── Maintenance Board ──────────────────────────────────────────────
    def maintenance_board(self):
        if len(self.maint_tasks) == 0:
            return EmptyState(
                "tool",
                "No maintenance tasks",
                "Use Assign New Task above to log a repair or hardware check.",
            )
        return Container(
            Column(
                Row(
                    Icon("tool", size=18, weight="thin"),
                    Text("Maintenance & Engineering Tasks", variant="title"),
                    Spacer(),
                    Tag(str(self.maintenance_count) + " Open Issues", tone="warning", dot=True),
                    gap=8, align="center",
                ),
                Text("Equipment repairs, smart room gateway checks, and hardware inspections.", variant="muted"),
                Divider(),
                *[self.maint_row(t) for t in self.maint_tasks],
                gap=12, align="stretch",
            ),
            variant="card", padding=20,
        )

    def maint_row(self, t):
        if str(t["status"]).lower() in ["completed", "done", "resolved"]:
            return Row(
                Container(Text(t["room"], weight="semibold"), variant="card", padding=8),
                Expanded(
                    Column(
                        Text(t["detail"], weight="medium"),
                        Text(t["kind"] + " · Assigned to " + t["assignee"], variant="caption"),
                        gap=2,
                    ),
                ),
                RecordTag(t["status"]),
                gap=14, align="center",
            )
        return Row(
            Container(Text(t["room"], weight="semibold"), variant="card", padding=8),
            Expanded(
                Column(
                    Text(t["detail"], weight="medium"),
                    Text(t["kind"] + " · Assigned to " + t["assignee"], variant="caption"),
                    gap=2,
                ),
            ),
            RecordTag(t["status"]),
            Button("Resolve", variant="outline-gray", size="sm", icon="check",
                   on_click=lambda: self.update_task_status(t["row_uuid"], "completed")),
            gap=14, align="center",
        )

    # ── Guest Requests Board ───────────────────────────────────────────
    def guest_requests_board(self):
        if len(self.requests_list) == 0:
            return EmptyState(
                "bell",
                "No guest service requests yet",
                "Requests sent by guests from the Guest Hub appear here in real time.",
            )
        return Container(
            Column(
                Row(
                    Icon("bell", size=18, weight="thin"),
                    Text("Guest Hub Service Requests", variant="title"),
                    Spacer(),
                    Tag(str(self.request_count) + " Open", tone="accent", dot=True),
                    gap=8, align="center",
                ),
                Text("Real-time orders and requests submitted by in-house guests via Guest Hub.", variant="muted"),
                Divider(),
                *[self.guest_request_card(r) for r in self.requests_list],
                gap=12, align="stretch",
            ),
            variant="card", padding=20,
        )

    def guest_request_card(self, r):
        if str(r["status"]).lower() in ["completed", "fulfilled", "done"]:
            return Row(
                Container(Text(r["room"], variant="caption"), variant="card", padding=8),
                Expanded(
                    Column(
                        Text(r["detail"], weight="medium"),
                        Text(r["guest"] + " · " + r["category"], variant="caption"),
                        gap=2,
                    ),
                ),
                RecordTag(r["status"]),
                gap=14, align="center",
            )
        return Row(
            Container(Text(r["room"], variant="caption"), variant="card", padding=8),
            Expanded(
                Column(
                    Text(r["detail"], weight="medium"),
                    Text(r["guest"] + " · " + r["category"], variant="caption"),
                    gap=2,
                ),
            ),
            RecordTag(r["status"]),
            Button("Start", variant="outline-gray", size="sm",
                   on_click=lambda: self.update_request_status(r["row_uuid"], "in_progress"))
            if str(r["status"]).lower() != "in_progress" else Text(""),
            Button("Fulfill", variant="primary", size="sm", icon="check",
                   on_click=lambda: self.update_request_status(r["row_uuid"], "completed")),
            gap=10, align="center",
        )
