"""Roles: who holds which role, and what each role may do.

Access control here is explicit and ordinary: this business's `staff_members`
rows name a role per person, and the role catalog says what each role may do.
The signed-in user's own row — matched on the session's email, then name —
is the banner at the top, so the page never leaves you guessing whose
permissions you are looking through.

A person not on the staff list has no staff role. The page says so and offers
the one honest way onto the list at a desk: a clearly-labelled demo row, with
the demo label travelling with it. Managing the list itself needs the owner
or manager role.
"""
from workpeg.ui import (
    App, State, Padding, Column, Row, Text, Button, Table, TableHeader,
    TableCell, TableRow, Tag, TextInput, Input, Select, Container, Divider,
    Icon, Spacer, set_title, store, workpeg, user, toast, dates,
)

from components import EmptyState, ErrorState, LoadingState, PageHeader


class RolesPage(App):
    loading = State(True)
    error = State("")
    busy = State(False)
    action_error = State("")
    action_note = State("")
    my_role = State("")
    my_name = State("")
    on_staff = State(False)
    staff = State([])
    roles = State([])
    new_name = State("")
    new_email = State("")
    new_role = State("Front desk")

    async def on_mount(self):
        if store.page_title != "Roles":
            store.page_title = "Roles"
        set_title("Roles")
        await self.load()

    async def load(self):
        store.rows = {}
        self.loading = True
        self.error = ""
        try:
            self.roles = self.catalog()
            table = await self.table("staff_members")
            rows = []
            if table is not None:
                rows = await self.read_rows(table["uuid"], 200)
            lines = []
            email = str(user.email or "").lower()
            name = str(user.name or "")
            role = ""
            for row in rows[::-1]:
                data = row.get("data") or {}
                line = {
                    "staff_member_id": data.get("staff_member_id") or "",
                    "name": data.get("name") or "—",
                    "email": data.get("email") or "—",
                    "role": data.get("role") or "",
                    "status": data.get("status") or "active",
                    "demo": str(data.get("staff_member_id") or "")[0:10]
                    == "STAFF-DEMO",
                }
                lines.append(line)
                row_email = str(data.get("email") or "").lower()
                row_name = str(data.get("name") or "")
                if role == "":
                    if email and row_email and email == row_email:
                        role = line["role"]
                    elif name and row_name and name == row_name:
                        role = line["role"]
            self.staff = lines
            self.my_name = name
            self.my_role = role
            self.on_staff = role != ""
        except Exception as e:
            self.error = str(e)
        self.loading = False

    def catalog(self):
        """The role catalog, as the function's matrix spells it.

        Inlined here because the browser cannot call the function: this
        page's catalog and the function's must agree, and the tests check
        the function's side.
        """
        return [
            {"role": "owner", "label": "Hotel owner",
             "description": "Full access to this hotel, including staff.",
             "permissions": ["bookings.write", "payments.record",
                             "identity.record", "checkin.approve",
                             "checkout.run", "devices.command",
                             "tasks.manage", "finance.read",
                             "security.read", "settings.manage",
                             "staff.manage"]},
            {"role": "hotel_admin", "label": "Hotel administrator",
             "description": "Hotel configuration and staff management.",
             "permissions": ["bookings.write", "payments.record",
                             "identity.record", "checkin.approve",
                             "checkout.run", "devices.command",
                             "tasks.manage", "finance.read",
                             "security.read", "settings.manage",
                             "staff.manage"]},
            {"role": "manager", "label": "General manager",
             "description": "Operations and reporting; not the staff list.",
             "permissions": ["bookings.write", "payments.record",
                             "identity.record", "checkin.approve",
                             "checkout.run", "devices.command",
                             "tasks.manage", "finance.read",
                             "security.read", "settings.manage"]},
            {"role": "front_desk", "label": "Front desk",
             "description": "Arrivals, check-ins, check-outs and guest desk.",
             "permissions": ["bookings.write", "payments.record",
                             "identity.record", "checkin.approve",
                             "checkout.run"]},
            {"role": "reservations", "label": "Reservations",
             "description": "Bookings, availability and pricing.",
             "permissions": ["bookings.write", "payments.record"]},
            {"role": "housekeeping", "label": "Housekeeping",
             "description": "Cleaning tasks and room readiness.",
             "permissions": ["tasks.manage"]},
            {"role": "maintenance", "label": "Maintenance",
             "description": "Maintenance work and relevant devices.",
             "permissions": ["tasks.manage", "devices.command"]},
            {"role": "security", "label": "Security",
             "description": "Access events and security information.",
             "permissions": ["security.read", "identity.record"]},
            {"role": "finance", "label": "Finance",
             "description": "Payment and financial records.",
             "permissions": ["finance.read", "payments.record"]},
            {"role": "guest", "label": "Guest",
             "description": "Own reservation and stay only.",
             "permissions": []},
            {"role": "platform_admin", "label": "Platform administrator",
             "description": "PegPower platform screens — not hotel private data.",
             "permissions": ["platform.admin", "settings.manage"]},
        ]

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

    def pos(self):
        ms = dates.to_epoch(dates.now("Africa/Lagos", True))
        if ms is not None and ms > 0:
            sec = int(ms / 1000)
            if sec > 0 and sec < 2000000000:
                return sec
        return 1000

    def set_new_name(self, value):
        self.new_name = value

    def set_new_email(self, value):
        self.new_email = value

    def set_new_role(self, value):
        self.new_role = value

    def role_labels(self):
        labels = []
        for entry in self.roles:
            labels.append(entry["label"])
        return labels

    def role_key(self, label):
        for entry in self.roles:
            if entry["label"] == label:
                return entry["role"]
        return "front_desk"

    def role_label(self, key):
        for entry in self.roles:
            if entry["role"] == key:
                return entry["label"]
        if not key:
            return "none"
        return key

    async def invite(self):
        await self.add_member(self.role_key(self.new_role))

    async def add_me_demo(self):
        """Put the signed-in user on the list as owner, labelled demo.

        A person not on the staff list is locked out of everything, and the
        desk needs an owner to break the deadlock — so the seed writes one
        clearly-labelled demo row for the signed-in user rather than
        pretending they were already the owner.
        """
        self.busy = True
        self.action_error = ""
        self.action_note = ""
        name = str(user.name or "")
        email = str(user.email or "")
        if not name:
            self.action_error = ("The signed-in user's name is not on the"
                                 " session, so there is nobody to add.")
            self.busy = False
            return
        try:
            table = await self.table("staff_members")
            if table is None:
                self.action_error = "The staff table could not be provisioned."
                self.busy = False
                return
            store.rows = {}
            await workpeg.add_row(table["uuid"], {
                "data": {
                    "staff_member_id": "STAFF-DEMO-me",
                    "name": name,
                    "email": email,
                    "role": "owner",
                    "status": "active",
                    "created_at": self.now_iso(),
                    "updated_at": self.now_iso(),
                },
                "position": self.pos(),
            })
            self.action_note = (name + " is on the staff list as Owner, by"
                                " a demo row — the row is labelled demo in"
                                " the register.")
            toast("Demo owner row added")
            await self.load()
        except Exception as e:
            self.action_error = str(e)
        self.busy = False

    async def add_member(self, role):
        self.busy = True
        self.action_error = ""
        self.action_note = ""
        if self.my_role not in ["owner", "hotel_admin"]:
            self.action_error = ("Managing the staff list needs the owner"
                                 " or hotel admin role; your role is"
                                 " '" + (self.my_role or "none") + "'.")
            self.busy = False
            return
        name = str(self.new_name or "").strip()
        email = str(self.new_email or "").strip()
        if not name:
            self.action_error = "Add the person's name first."
            self.busy = False
            return
        try:
            table = await self.table("staff_members")
            if table is None:
                self.action_error = "The staff table could not be provisioned."
                self.busy = False
                return
            marker = ("STAFF-" + name.lower().strip())[0:40]
            store.rows = {}
            await workpeg.add_row(table["uuid"], {
                "data": {
                    "staff_member_id": marker,
                    "name": name,
                    "email": email,
                    "role": role,
                    "status": "active",
                    "created_at": self.now_iso(),
                    "updated_at": self.now_iso(),
                },
                "position": self.pos(),
            })
            self.action_note = (name + " is on the staff list as " + role
                                + ".")
            toast("Staff member added")
            self.new_name = ""
            self.new_email = ""
            await self.load()
        except Exception as e:
            self.action_error = str(e)
        self.busy = False

    async def retry(self):
        self.loading = True
        await self.load()

    # ── rendering ────────────────────────────────────────────────────────

    def build(self):
        return Padding(
            Column(
                PageHeader(
                    "Roles",
                    "Who holds which role, and what each role may do.",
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
            return LoadingState("Reading the staff list...")
        elif self.error != "":
            return ErrorState(
                self.error,
                Button("Try again", variant="outline-gray", icon="refresh",
                       on_click=self.retry),
            )
        else:
            return Column(
                self.viewer_banner(),
                self.action_banner(),
                self.roles_catalog(),
                self.staff_section(),
                self.invite_form(),
                gap=20, align="stretch",
            )

    def viewer_banner(self):
        if self.on_staff:
            return Container(
                Row(
                    Icon("shield-check", size=18),
                    Column(
                        Row(Text("You are signed in as " + self.my_name,
                                 weight="medium"),
                            Tag(self.role_label(self.my_role), tone="success", dot=True),
                            gap=8, align="center"),
                        Text("Your permissions are the ones this role holds"
                             " below; the desk's actions check the same"
                             " list.", variant="muted"),
                        gap=4, align="start",
                    ),
                    gap=12, align="start",
                ),
                variant="card", padding=18,
            )
        return Container(
            Row(
                Icon("shield", size=18),
                Column(
                    Text("You are not on the staff list", weight="medium"),
                    Text("The signed-in user is " + (self.my_name or "known"
                         " to the platform") + ", but no staff row matches,"
                         " so you hold no role and the desk's gated actions"
                         " are closed to you.", variant="muted"),
                    gap=4, align="start",
                ),
                gap=12, align="start",
            ),
            variant="card", padding=18,
        )

    def action_banner(self):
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

    def roles_catalog(self):
        return Container(
            Column(
                Text("Roles", weight="semibold"),
                Text("Each role decides what a person may do on this"
                     " property.", variant="caption"),
                Divider(),
                Column(*[self.role_line(entry) for entry in self.roles],
                       gap=0, align="stretch"),
                gap=6, align="stretch",
            ),
            variant="card", padding=18,
        )

    def role_line(self, entry):
        return Container(
            Column(
                Row(
                    Text(entry["label"], weight="medium"),
                    Spacer(),
                    Text(str(len(entry["permissions"])) + " permissions",
                         variant="caption"),
                    gap=10, align="center",
                ),
                Text(entry["description"], variant="caption"),
                gap=2, align="stretch",
            ),
            style={
                "padding": "8px 0",
                "border-bottom": "1px solid #f2ede7",
            },
        )

    def staff_section(self):
        if len(self.staff) == 0:
            return Column(
                Container(
                    Column(
                        Row(Icon("shield-lock", size=18, weight="thin"),
                            Text("No staff on the list yet", weight="medium"),
                            gap=8, align="center"),
                        Text("This business has no staff rows, so nobody"
                             " holds a role and the desk's gated actions"
                             " are closed.", variant="muted"),
                        self.demo_seed_row(),
                        gap=10, align="start",
                    ),
                    variant="card", padding=24,
                ),
                gap=12, align="stretch",
            )
        return Column(
            Row(Text("Staff list", weight="semibold"),
                Text(str(len(self.staff)) + " on the list",
                     variant="caption"),
                gap=8, align="center"),
            Table(
                TableHeader(
                    TableCell(title="Name"),
                    TableCell(title="Email"),
                    TableCell(title="Role"),
                    TableCell(title="Status"),
                ),
                *[TableRow(
                    TableCell(Text(s["name"], weight="medium")),
                    TableCell(Text(s["email"], variant="muted")),
                    TableCell(self.role_cell(s)),
                    TableCell(Tag(s["status"], dot=True)),
                ) for s in self.staff],
                search="Search staff",
            ),
            gap=10, align="stretch",
        )

    def can_manage(self):
        return self.my_role in ["owner", "hotel_admin"]

    def demo_seed_row(self):
        if self.on_staff:
            return Spacer()
        return Row(
            Button("Add me as Owner (demo)", variant="outline-gray",
                   icon="shield-check", on_click=self.add_me_demo),
            Text("writes a staff row labelled demo for the signed-in user",
                 variant="caption"),
            gap=10, align="center",
        )

    def role_cell(self, s):
        if s["demo"]:
            return Row(Tag(self.role_label(s["role"]), tone="warning",
                           dot=True), Tag("demo", size="sm"),
                       gap=6, align="center")
        return Tag(self.role_label(s["role"]))

    def invite_form(self):
        if not self.can_manage():
            return Container(
                Row(Icon("shield-lock", size=16),
                    Text("Inviting staff needs the owner or hotel admin role.",
                         variant="muted"),
                    gap=10, align="center"),
                variant="card", padding=16,
            )
        return Container(
            Column(
                Row(Icon("shield-check", size=16),
                    Text("Invite a staff member", weight="semibold"),
                    gap=8, align="center"),
                Text("They join the staff list with the role you choose.",
                     variant="caption"),
                Row(
                    Input(TextInput(value=self.new_name,
                          on_change=self.set_new_name,
                          placeholder="Full name"), label="Full name"),
                    Input(TextInput(value=self.new_email,
                          on_change=self.set_new_email,
                          placeholder="Work email"), label="Work email"),
                    gap=12, align="center",
                ),
                Row(
                    Input(Select(options=self.role_labels(),
                          value=self.new_role,
                          on_change=self.set_new_role, size="md"),
                          label="Role"),
                    Spacer(),
                    Button("Send invite", variant="primary",
                           on_click=self.invite),
                    gap=12, align="center",
                ),
                gap=10, align="stretch",
            ),
            variant="card", padding=18,
        )
