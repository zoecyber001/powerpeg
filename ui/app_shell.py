"""PegPower chrome: three experience areas, role-aware rail.

Hotel staff see hotel operations. Guests see the guest portal.
Platform administrators see platform admin. Onboarding is offered
until the hotel profile is complete — ordinary owners never see
module architecture or platform internals in the rail.
"""
from workpeg.ui import (
    Button, Column, Container, Icon, Outlet, Row, Select, Shell, Spacer, State, Text,
    biz_url, cookie, set_color_scheme, set_theme, store, Theme,
    color_scheme, workpeg, user,
)
from workpeg.ui.scaffold import NavFixed, NavItem, NavSection, Scaffold
from workpeg.ui import location, navigate, biz_url




class AppShell(Shell):
    role = State("")
    experience = State("hotel")
    view_mode = State("")
    onboarded = State(True)
    resolved = State(False)

    async def on_mount(self):
        # This product is light-first: warm white canvas, ink text, orange accent.
        set_color_scheme("light")
        set_theme(Theme(
            primary="#f2660b",
            primary_fg="#ffffff",
            page="#f7f5f0",
            surface="#ffffff",
            fg="#1f1b18",
            muted="#7a7268",
            border="#e8e2d9",
            radius="14px",
        ))
        self.view_mode = str(cookie.get("viewMode") or "")
        if self.view_mode in ["owner", "front_desk", "housekeeping", "maintenance", "guest"]:
            store.demo_role = self.view_mode
        elif self.view_mode == "platform":
            store.demo_role = "platform_admin"
        await self.resolve_experience()

    async def resolve_experience(self):
        """Derive rail from staff role + onboarding completion.

        Role comes from this business's staff_members table matched to
        the signed-in user. Platform admin is an explicit role, not a
        free pass into hotel private data.
        """
        role = ""
        onboarded = False
        has_staff = False
        try:
            all_tables = await workpeg.get_tables()
            t_staff = None
            t_profile = None
            for t in all_tables:
                t_name = t.get("name")
                t_ns = t.get("namespace")
                if t_name == "staff_members" or t_ns == "staff_members":
                    t_staff = t
                elif t_name == "hotel_profile" or t_ns == "hotel_profile":
                    t_profile = t

            if t_staff is not None:
                rows = await workpeg.get_rows(t_staff["uuid"], limit=200)
                has_staff = len(rows) > 0
                email = str(user.email or "").lower()
                name = str(user.name or "")
                if email == "" and name == "":
                    # The shell mounts before the scaffold's session lookup
                    # resolves, so read the signed-in user directly rather
                    # than mistaking an owner for a visitor (or vice versa).
                    try:
                        me = await workpeg.get_protected("/v1/users/me/")
                        email = str((me or {}).get("email") or "").lower()
                        name = str((me or {}).get("name") or "")
                    except Exception:
                        email = ""
                        name = ""
                for row in rows:
                    data = row.get("data") or {}
                    row_email = str(data.get("email") or "").lower()
                    if role == "" and email and row_email and email == row_email:
                        role = str(data.get("role") or "")
                for row in rows:
                    data = row.get("data") or {}
                    row_name = str(data.get("name") or "")
                    if role == "" and name and row_name and name == row_name:
                        role = str(data.get("role") or "")

            if t_profile is not None:
                prow = await workpeg.get_rows(t_profile["uuid"], limit=1)
                if len(prow) > 0:
                    flag = (prow[0].get("data") or {}).get("onboarding_complete")
                    if flag:
                        onboarded = True
        except Exception:
            role = ""
            onboarded = False

        self.onboarded = onboarded
        mode = self.view_mode
        if mode == "guest":
            self.role = "guest"
            self.experience = "guest"
            store.demo_role = "guest"
        elif mode == "platform":
            self.role = "platform_admin"
            self.experience = "platform"
            store.demo_role = "platform_admin"
        elif mode in ["owner", "front_desk", "housekeeping", "maintenance"]:
            self.role = mode
            self.experience = "hotel"
            store.demo_role = mode
        elif role == "platform_admin":
            self.role = role
            self.experience = "platform"
        elif role == "guest":
            self.role = role
            self.experience = "guest"
        elif role == "" and has_staff and email != "":
            # Signed in, on the business page, but not on its staff list: this
            # is a customer. Defaulting them to the hotel rail let a guest open
            # (and be enrolled into) hotel operations just by visiting /.
            self.role = "guest"
            self.experience = "guest"
        else:
            self.role = role
            self.experience = "hotel"
        self.resolved = True
        cookie.set("lastExperience", self.experience)

    def guess_experience(self):
        """The rail this session belongs to, readable before any table fetch."""
        mode = self.view_mode
        if mode == "":
            mode = str(cookie.get("viewMode") or "")
        if mode == "guest":
            return "guest"
        if mode == "platform":
            return "platform"
        if mode in ["owner", "front_desk", "housekeeping", "maintenance", "hotel"]:
            return "hotel"
        saved = str(cookie.get("lastExperience") or "")
        if saved in ["guest", "platform", "hotel"]:
            return saved
        return "hotel"

    def current_experience(self):
        if self.resolved:
            return self.experience
        return self.guess_experience()

    def active_role(self):
        mode = self.view_mode
        if mode == "":
            mode = str(cookie.get("viewMode") or "")
        if mode in ["owner", "front_desk", "housekeeping", "maintenance"]:
            return mode
        return self.role

    def mode_label(self):
        exp = self.current_experience()
        if exp == "guest":
            return "Guest Marketplace"
        if exp == "platform":
            return "Platform Admin"
        r = self.active_role()
        if r == "front_desk":
            return "Front Desk"
        if r == "housekeeping":
            return "Housekeeping"
        if r == "maintenance":
            return "Maintenance"
        return "Hotel (Owner)"

    def switch_mode(self, label):
        mapping = {
            "Hotel (Owner)": "owner",
            "Front Desk": "front_desk",
            "Housekeeping": "housekeeping",
            "Maintenance": "maintenance",
            "Guest Marketplace": "guest",
            "Platform Admin": "platform",
        }
        key = mapping.get(label) or "owner"
        cookie.set("viewMode", key)
        self.view_mode = key
        if key == "guest":
            self.experience = "guest"
            self.role = "guest"
            store.demo_role = "guest"
            cookie.set("lastExperience", "guest")
            navigate(biz_url("/discover"))
        elif key == "platform":
            self.experience = "platform"
            self.role = "platform_admin"
            store.demo_role = "platform_admin"
            cookie.set("lastExperience", "platform")
            navigate(biz_url("/platform-admin"))
        else:
            self.experience = "hotel"
            self.role = key
            store.demo_role = key
            cookie.set("lastExperience", "hotel")
            if key == "front_desk":
                navigate(biz_url("/front-desk"))
            elif key == "housekeeping":
                navigate(biz_url("/operations"))
            elif key == "maintenance":
                navigate(biz_url("/roompower"))
            else:
                navigate(biz_url("/"))

    def guest_tail(self):
        """The part of the URL after /b/<business_id>, e.g. /front-desk."""
        path = str(location.pathname or "")
        if path[:3] == "/b/":
            rest = path[3:]
        elif path[:1] == "/":
            rest = path[1:]
        else:
            rest = path
        if "/" not in rest:
            return "/"
        return rest[rest.index("/"):]

    def guest_route_allowed(self):
        """Guest routes only. The rail hides hotel pages, but a typed URL
        (or an old link) still reaches them, so the shell gates the outlet."""
        tail = self.guest_tail()
        if tail in ["/discover", "/marketplace", "/trips"]:
            return True
        head = tail[:6]
        if head == "/stay/" or head == "/book/":
            return True
        return tail[:7] == "/guest/"

    def open_discover(self):
        # The shell only repaints when the store changes, so set the title the
        # top bar reads: that rebuild re-evaluates the gate against the new
        # path instead of leaving this notice on screen.
        navigate(biz_url("/discover"))
        store.page_title = "Discover stays"

    def guest_blocked(self):
        return Container(
            Column(
                Text("This area is for hotel staff", variant="title"),
                Text("You're browsing as a guest, so hotel operations stay out of reach. "
                     "Discover stays and manage your trips from here."),
                Button("Discover stays", variant="primary", on_click=self.open_discover),
                gap=12,
                align="start",
            ),
            style={
                "display": "flex",
                "flex-direction": "column",
                "gap": "12px",
                "align-items": "flex-start",
                "max-width": "560px",
                "margin-top": "48px",
                "padding": "28px",
                "background": "#ffffff",
                "border": "1px solid #e8e2d9",
                "border-radius": "14px",
            },
        )

    def mode_button(self):
        return Select(
            options=[
                "Hotel (Owner)",
                "Front Desk",
                "Housekeeping",
                "Maintenance",
                "Guest Marketplace",
                "Platform Admin",
            ],
            value=self.mode_label(),
            on_change=self.switch_mode,
            size="md",
        )

    def build(self):
        # The rail comes from current_experience(), which reads the view-mode
        # cookie before any table fetch, so the right tabs paint first and
        # never flash the other area's navigation.
        if self.current_experience() == "platform":
            return Scaffold(
                NavSection(
                    "Platform",
                    NavItem("Platform Admin", biz_url("/platform-admin"), icon="activity"),
                    NavItem("Hotel Setup", biz_url("/onboarding"), icon="settings"),
                ),
                fixed=NavFixed(NavItem("Platform Admin", biz_url("/platform-admin"), icon="home")),
                top_nav=Row(
                    Text(store.page_title, weight="semibold"),
                    Spacer(),
                    self.mode_button(),
                    gap=10, align="center",
                ),
                main=Container(
                    Outlet(),
                    style={
                    # Zero intrinsic height so the box fills what the scaffold
                    # leaves below its bar, rather than measuring that bar.
                    # (Reading --pg-topbar-height here fed the scaffold's own
                    # ResizeObserver back into this layout.)
                    "contain": "size",
                    "flex": "1 1 auto",
                    "min-height": "0",
                    "overflow-y": "auto",
                    "overflow-x": "hidden",
                    "scrollbar-gutter": "stable",
                    "width": "100%",
                    "padding": "22px 28px 44px 28px",
                    "background": "radial-gradient(1100px 460px at 8% -12%, #fff4e8 0%, rgba(255,244,232,0) 62%), radial-gradient(900px 420px at 98% 0%, #eef4ff 0%, rgba(238,244,255,0) 55%), #f7f5f0",
                },
                ),
            )
        if self.current_experience() == "guest":
            return Scaffold(
                NavSection(
                    "Guest",
                    NavItem("Discover stays", biz_url("/discover"), icon="tag"),
                    NavItem("My trips", biz_url("/trips"), icon="calendar"),
                ),
                fixed=NavFixed(NavItem("Discover", biz_url("/discover"), icon="home")),
                top_nav=Row(
                    Text(store.page_title, weight="semibold"),
                    Spacer(),
                    self.mode_button(),
                    gap=10, align="center",
                ),
                main=Container(
                    Outlet() if self.guest_route_allowed() else self.guest_blocked(),
                    style={
                    # Zero intrinsic height so the box fills what the scaffold
                    # leaves below its bar, rather than measuring that bar.
                    # (Reading --pg-topbar-height here fed the scaffold's own
                    # ResizeObserver back into this layout.)
                    "contain": "size",
                    "flex": "1 1 auto",
                    "min-height": "0",
                    "overflow-y": "auto",
                    "overflow-x": "hidden",
                    "scrollbar-gutter": "stable",
                    "width": "100%",
                    "padding": "22px 28px 44px 28px",
                    "background": "radial-gradient(1100px 460px at 8% -12%, #fff4e8 0%, rgba(255,244,232,0) 62%), radial-gradient(900px 420px at 98% 0%, #eef4ff 0%, rgba(238,244,255,0) 55%), #f7f5f0",
                },
                ),
            )
        if self.current_experience() == "setup":
            return Scaffold(
                NavSection(
                    "Get started",
                    NavItem("Hotel Setup", biz_url("/onboarding"), icon="settings"),
                    NavItem("Overview", biz_url("/"), icon="layout-grid"),
                ),
                NavSection(
                    "Account",
                    NavItem("Staff & Roles", biz_url("/roles"), icon="shield-lock"),
                ),
                fixed=NavFixed(NavItem("Home", biz_url("/"), icon="home")),
                top_nav=Row(
                    Text(store.page_title, weight="semibold"),
                    Spacer(),
                    self.mode_button(),
                    gap=10, align="center",
                ),
                main=Container(
                    Outlet(),
                    style={
                    # Zero intrinsic height so the box fills what the scaffold
                    # leaves below its bar, rather than measuring that bar.
                    # (Reading --pg-topbar-height here fed the scaffold's own
                    # ResizeObserver back into this layout.)
                    "contain": "size",
                    "flex": "1 1 auto",
                    "min-height": "0",
                    "overflow-y": "auto",
                    "overflow-x": "hidden",
                    "scrollbar-gutter": "stable",
                    "width": "100%",
                    "padding": "22px 28px 44px 28px",
                    "background": "radial-gradient(1100px 460px at 8% -12%, #fff4e8 0%, rgba(255,244,232,0) 62%), radial-gradient(900px 420px at 98% 0%, #eef4ff 0%, rgba(238,244,255,0) 55%), #f7f5f0",
                },
                ),
            )
        if self.active_role() == "housekeeping":
            return Scaffold(
                NavSection(
                    "Hotel Operations",
                    NavItem("Overview", biz_url("/"), icon="layout-grid"),
                    NavItem("Operations & Tasks", biz_url("/operations"), icon="clipboard-check"),
                    NavItem("Activity log", biz_url("/activity"), icon="activity"),
                ),
                NavSection(
                    "My work",
                    NavItem("Staff & Roles", biz_url("/roles"), icon="shield-lock"),
                ),
                fixed=NavFixed(NavItem("Overview", biz_url("/"), icon="home")),
                top_nav=Row(
                    Text(store.page_title, weight="semibold"),
                    Spacer(),
                    self.mode_button(),
                    gap=10, align="center",
                ),
                main=Container(
                    Outlet(),
                    style={
                    # Zero intrinsic height so the box fills what the scaffold
                    # leaves below its bar, rather than measuring that bar.
                    # (Reading --pg-topbar-height here fed the scaffold's own
                    # ResizeObserver back into this layout.)
                    "contain": "size",
                    "flex": "1 1 auto",
                    "min-height": "0",
                    "overflow-y": "auto",
                    "overflow-x": "hidden",
                    "scrollbar-gutter": "stable",
                    "width": "100%",
                    "padding": "22px 28px 44px 28px",
                    "background": "radial-gradient(1100px 460px at 8% -12%, #fff4e8 0%, rgba(255,244,232,0) 62%), radial-gradient(900px 420px at 98% 0%, #eef4ff 0%, rgba(238,244,255,0) 55%), #f7f5f0",
                },
                ),
            )
        if self.active_role() == "maintenance":
            return Scaffold(
                NavSection(
                    "Hotel Operations",
                    NavItem("Overview", biz_url("/"), icon="layout-grid"),
                    NavItem("Operations & Tasks", biz_url("/operations"), icon="clipboard-check"),
                    NavItem("Activity log", biz_url("/activity"), icon="activity"),
                ),
                NavSection(
                    "My work",
                    NavItem("RoomPower & IoT", biz_url("/roompower"), icon="bolt"),
                    NavItem("Staff & Roles", biz_url("/roles"), icon="shield-lock"),
                ),
                fixed=NavFixed(NavItem("Overview", biz_url("/"), icon="home")),
                top_nav=Row(
                    Text(store.page_title, weight="semibold"),
                    Spacer(),
                    self.mode_button(),
                    gap=10, align="center",
                ),
                main=Container(
                    Outlet(),
                    style={
                    # Zero intrinsic height so the box fills what the scaffold
                    # leaves below its bar, rather than measuring that bar.
                    # (Reading --pg-topbar-height here fed the scaffold's own
                    # ResizeObserver back into this layout.)
                    "contain": "size",
                    "flex": "1 1 auto",
                    "min-height": "0",
                    "overflow-y": "auto",
                    "overflow-x": "hidden",
                    "scrollbar-gutter": "stable",
                    "width": "100%",
                    "padding": "22px 28px 44px 28px",
                    "background": "radial-gradient(1100px 460px at 8% -12%, #fff4e8 0%, rgba(255,244,232,0) 62%), radial-gradient(900px 420px at 98% 0%, #eef4ff 0%, rgba(238,244,255,0) 55%), #f7f5f0",
                },
                ),
            )
        if self.active_role() == "front_desk":
            return Scaffold(
                NavSection(
                    "Hotel Operations",
                    NavItem("Overview", biz_url("/"), icon="layout-grid"),
                    NavItem("Front Desk", biz_url("/front-desk"), icon="building"),
                    NavItem("Reservations", biz_url("/bookings"), icon="calendar"),
                ),
                NavSection(
                    "Desk tools",
                    NavItem("QuickPass Identity", biz_url("/quickpass"), icon="id-badge"),
                    NavItem("Staff & Roles", biz_url("/roles"), icon="shield-lock"),
                ),
                fixed=NavFixed(NavItem("Overview", biz_url("/"), icon="home")),
                top_nav=Row(
                    Text(store.page_title, weight="semibold"),
                    Spacer(),
                    self.mode_button(),
                    gap=10, align="center",
                ),
                main=Container(
                    Outlet(),
                    style={
                    # Zero intrinsic height so the box fills what the scaffold
                    # leaves below its bar, rather than measuring that bar.
                    # (Reading --pg-topbar-height here fed the scaffold's own
                    # ResizeObserver back into this layout.)
                    "contain": "size",
                    "flex": "1 1 auto",
                    "min-height": "0",
                    "overflow-y": "auto",
                    "overflow-x": "hidden",
                    "scrollbar-gutter": "stable",
                    "width": "100%",
                    "padding": "22px 28px 44px 28px",
                    "background": "radial-gradient(1100px 460px at 8% -12%, #fff4e8 0%, rgba(255,244,232,0) 62%), radial-gradient(900px 420px at 98% 0%, #eef4ff 0%, rgba(238,244,255,0) 55%), #f7f5f0",
                },
                ),
            )
        return Scaffold(
            NavSection(
                "Hotel Operations",
                NavItem("Overview", biz_url("/"), icon="layout-grid"),
                NavItem("Front Desk", biz_url("/front-desk"), icon="building"),
                NavItem("Reservations", biz_url("/bookings"), icon="calendar"),
                NavItem("Operations & Tasks", biz_url("/operations"), icon="clipboard-check"),
                NavItem("Activity log", biz_url("/activity"), icon="activity"),
            ),
            NavSection(
                "Modules & Tech",
                NavItem("RoomPower & IoT", biz_url("/roompower"), icon="bolt"),
                NavItem("QuickPass Identity", biz_url("/quickpass"), icon="id-badge"),
                NavItem("Staff & Roles", biz_url("/roles"), icon="shield-lock"),
            ),
            fixed=NavFixed(
                NavItem("Overview", biz_url("/"), icon="home"),
                NavItem("Hotel Setup", biz_url("/onboarding"), icon="settings"),
            ),
            top_nav=Row(
                Text(store.page_title, weight="semibold"),
                Spacer(),
                self.mode_button(),
                gap=10, align="center",
            ),
            main=Container(
                Outlet(),
                style={
                    # Zero intrinsic height so the box fills what the scaffold
                    # leaves below its bar, rather than measuring that bar.
                    # (Reading --pg-topbar-height here fed the scaffold's own
                    # ResizeObserver back into this layout.)
                    "contain": "size",
                    "flex": "1 1 auto",
                    "min-height": "0",
                    "overflow-y": "auto",
                    "overflow-x": "hidden",
                    "scrollbar-gutter": "stable",
                    "width": "100%",
                    "padding": "22px 28px 44px 28px",
                    "background": "radial-gradient(1100px 460px at 8% -12%, #fff4e8 0%, rgba(255,244,232,0) 62%), radial-gradient(900px 420px at 98% 0%, #eef4ff 0%, rgba(238,244,255,0) 55%), #f7f5f0",
                },
            ),
        )
