"""The PegPower platform shell (PegPower Core and its installable modules).

The bare "/" opens the person's last business, or their first. Every real page
sits under the /b/[business_id] shell, so it renders inside the Scaffold and
the platform tables are read for that business.

Module gating is two-sided: the rail only offers modules this business has
enabled, and every module route re-checks the same table, so a typed URL to a
disabled module answers with one honest sentence. The function re-gates every
action it serves; this UI is convenience, not the boundary.
"""
from workpeg.ui import (
    App, Router, Route, Shell, State, Store, Padding, Button, Authenticated,
    cookie, reload, navigate, workpeg, Theme, location,
)

from app_shell import AppShell
from components import EmptyState, ErrorState, LoadingState, PageHeader, StatCard, FactRow
from pages.not_found import NotFoundPage
from pages.overview import OverviewPage
from pages.activity import ActivityPage
from pages.onboarding import OnboardingPage
from pages.front_desk import FrontDeskPage
from pages.roles import RolesPage
from pages.operations import OperationsPage
from pages.platform_admin import PlatformAdminPage
from pages.module_page import ModulePage
from pages.quickpass import QuickPassPage
from pages.guest_hub import GuestHubPage
from pages.bookings import BookingsPage
from pages.booking_detail import BookingDetailPage
from pages.roompower import RoomPowerPage
from pages.room_view import RoomViewPage
from pages.device import DevicePage
from pages.customer_bookings import CustomerBookingsPage
# from pages.commerce import MarketplacePage, HotelDetailPage, BusinessReservationsPage
from pages.discover import DiscoverPage, StayDetailPage, BookStayPage, TripsPage


class Landing(App):
    """The bare "/": open the person's last business, or their first."""

    no_business = State(False)
    error = State("")

    async def on_mount(self):
        cached = cookie.get("cachedBusiness")
        if cached:
            navigate("/b/" + cached)
            return
        try:
            biz = await workpeg.first_business()
            if biz:
                navigate("/b/" + biz)
                return
            self.no_business = True
        except Exception as e:
            self.error = str(e)

    def again(self):
        reload()

    def build(self):
        return Authenticated(self.body())

    def body(self):
        if self.error != "":
            return Padding(
                ErrorState(
                    self.error,
                    Button("Try again", variant="outline-gray", icon="refresh",
                           on_click=self.again),
                ),
                all=24,
            )
        if self.no_business:
            return Padding(
                EmptyState(
                    "building",
                    "You are not in a business yet",
                    "Ask an owner to add you, then check again.",
                    Button("Check again", variant="outline-gray",
                           icon="refresh", on_click=self.again),
                ),
                all=24,
            )
        return Padding(LoadingState("Opening your workspace..."), all=24)


class BusinessRedirect(App):
    """A bare deep link: send it under the business shell.

    /activity, /discover and friends only exist under /b/[business_id]; this
    keeps a typed or shared link working instead of answering "not found".
    """

    error = State("")

    async def on_mount(self):
        path = str(location.pathname or "")
        cached = cookie.get("cachedBusiness")
        if cached:
            navigate("/b/" + cached + path)
            return
        try:
            biz = await workpeg.first_business()
            if biz:
                cookie.set("cachedBusiness", biz)
                navigate("/b/" + biz + path)
                return
        except Exception as e:
            self.error = str(e)

    def build(self):
        return Authenticated(self.body())

    def body(self):
        if self.error != "":
            return Padding(ErrorState(self.error), all=24)
        return Padding(LoadingState("Opening your workspace..."), all=24)


class Main(Router):
    store = Store(business="", page_title="", demo_role="", tables={}, rows={})
    theme = Theme(
        primary="#f2660b",
        primary_fg="#130a00",
        page="#f7f5f0",
        surface="#ffffff",
        fg="#1f1b18",
        muted="#7a7268",
        border="#e8e2d9",
        radius="14px",
    )
    routes = [
        Route("/", Landing),
        # Bare deep links resolve under the person's business shell.
        Route("/discover", BusinessRedirect),
        Route("/trips", BusinessRedirect),
        Route("/activity", BusinessRedirect),
        Route("/bookings", BusinessRedirect),
        Route("/bookings/[booking_id]", BusinessRedirect),
        Route("/front-desk", BusinessRedirect),
        Route("/roles", BusinessRedirect),
        Route("/operations", BusinessRedirect),
        Route("/quickpass", BusinessRedirect),
        Route("/roompower", BusinessRedirect),
        Route("/roompower/[device_code]", BusinessRedirect),
        Route("/roompower/room/[room_code]", BusinessRedirect),
        Route("/stay/[stay_id]", BusinessRedirect),
        Route("/book/[stay_id]", BusinessRedirect),
        Route("/marketplace", BusinessRedirect),
        Route("/marketplace/[stay_id]", BusinessRedirect),
        Route("/onboarding", BusinessRedirect),
        Route("/platform-admin", BusinessRedirect),
        # Every page under /b/[business_id] renders inside the AppShell's
        # Scaffold: the shell stays mounted while the Outlet swaps, so the
        # rail, the collapse control and Workpeg AI persist across
        # navigation instead of vanishing with each page.
        Shell(AppShell, "/b/[business_id]", [
            Route("/", OverviewPage),
            Route("/onboarding", OnboardingPage),
            Route("/front-desk", FrontDeskPage),
            Route("/roles", RolesPage),
            Route("/operations", OperationsPage),
            Route("/activity", ActivityPage),
            Route("/platform-admin", PlatformAdminPage),
            Route("/bookings", BookingsPage),
            Route("/bookings/[booking_id]", BookingDetailPage),
            Route("/roompower", RoomPowerPage),
            Route("/roompower/[device_code]", DevicePage),
            Route("/roompower/room/[room_code]", RoomViewPage),
            Route("/m/[module_id]", ModulePage),
            Route("/quickpass", QuickPassPage),
            Route("/guest/[booking_id]", GuestHubPage),
            Route("/customer/bookings", CustomerBookingsPage),
            Route("/discover", DiscoverPage),
            Route("/stay/[stay_id]", StayDetailPage),
            Route("/book/[stay_id]", BookStayPage),
            Route("/trips", TripsPage),
            Route("/marketplace", DiscoverPage),
            Route("/marketplace/[stay_id]", StayDetailPage),
            Route("/ecommerce/reservations", BookingsPage),
        ]),
    ]
    not_found = NotFoundPage
