"""Premium design system for the PegPower Workpeg UI.

Every shared building block composes Workpeg primitives into the shapes the
app uses repeatedly — metric cards, status pills, forms, empty states — and
stays honest about loading, empty and error states.

Visual identity: warm orange primary (#f2660b), clean white surfaces, soft
warm-grey backgrounds, subtle borders, rounded corners. Orange is used
sparingly — primary buttons, active states, key accents — never everywhere.

All `build()` methods are declarative: only `if`/`elif`/`else` and `return`.
Conditional parts are composed inline with ternaries.
"""
from workpeg.ui import (
    Component, Column, Container, Divider, Icon, Progress, Row, Spacer,
    Spinner, Tag, Text,
)

# ── Design tokens ────────────────────────────────────────────────────────

PRIMARY = "#f2660b"
SURFACE = "#ffffff"
PAGE = "#f7f5f0"
INK = "#1f1b18"
MUTED = "#7a7268"
BORDER = "#e8e2d9"
CARD_RADIUS = 16


# ── Page header ──────────────────────────────────────────────────────────

class PageHeader(Component):
    """A page's title, subtitle, and a single supporting action row."""

    def __init__(self, title, subtitle, action=None):
        self.title = title
        self.subtitle = subtitle
        self.action = action

    def build(self):
        if self.action is None:
            return Row(
                Column(
                    Text(self.title, weight="semibold",
                         style={"font-size": "26px", "letter-spacing": "-0.02em",
                                "font-weight": "700", "color": "#1f1b18"}),
                    Text(self.subtitle, variant="muted",
                         style={"font-size": "14px"}),
                    gap=4,
                ),
                align="center", gap=16,
            )
        return Row(
            Column(
                Text(self.title, weight="semibold",
                     style={"font-size": "26px", "letter-spacing": "-0.02em",
                            "font-weight": "700", "color": "#1f1b18"}),
                Text(self.subtitle, variant="muted",
                     style={"font-size": "14px"}),
                gap=4,
            ),
            Spacer(),
            self.action,
            align="center", gap=16,
        )


# ── KPI cards ────────────────────────────────────────────────────────────

class KpiCard(Component):
    """One metric: big number, label, optional trend chip and detail."""

    def __init__(self, label, value, detail=None, trend=None, icon=None):
        self.label = label
        self.value = value
        self.detail = detail
        self.trend = trend
        self.icon = icon

    def build(self):
        if self.detail is not None:
            return Container(
                Column(
                    Row(
                        self.icon_node(),
                        Text(self.label, variant="caption"),
                        Spacer(),
                        align="center", gap=8,
                    ),
                    Row(
                        Text(self.value, weight="semibold"),
                        self.trend_node(),
                        align="center", gap=8,
                    ),
                    Text(self.detail, variant="muted"),
                    gap=6, align="start",
                ),
                variant="card", padding=18, radius=CARD_RADIUS,
                style={
                    "box-shadow": "0 1px 2px rgba(31,27,24,0.04)",
                    "transition": "transform 180ms cubic-bezier(0.2,0.7,0.3,1), box-shadow 180ms ease, border-color 180ms ease",
                    ":hover": {
                        "transform": "translateY(-3px)",
                        "box-shadow": "0 20px 38px -26px rgba(31,27,24,0.5)",
                        "border-color": "#f0cfae",
                    },
                },
            )
        return Container(
            Column(
                Row(
                    Text("") if self.icon is None else self.icon,
                    Text(self.label, variant="caption"),
                    Spacer(),
                    align="center", gap=8,
                ),
                Row(
                    Text(self.value, weight="semibold"),
                    self.trend_node(),
                    align="center", gap=8,
                ),
                gap=6, align="start",
            ),
            variant="card", padding=18, radius=CARD_RADIUS,
            style={
                "box-shadow": "0 1px 2px rgba(31,27,24,0.04)",
                "transition": "transform 180ms cubic-bezier(0.2,0.7,0.3,1), box-shadow 180ms ease, border-color 180ms ease",
                ":hover": {
                    "transform": "translateY(-3px)",
                    "box-shadow": "0 20px 38px -26px rgba(31,27,24,0.5)",
                    "border-color": "#f0cfae",
                },
            },
        )

    def icon_node(self):
        if self.icon is None:
            return Text("")
        return Container(self.icon)

    def trend_node(self):
        if self.trend is None:
            return Text("")
        if str(self.trend)[0:1] == "+":
            return Tag(self.trend, tone="success", size="sm", dot=False)
        if str(self.trend)[0:1] == "0":
            return Tag(self.trend, tone="success", size="sm", dot=False)
        return Tag(self.trend, tone="warning", size="sm", dot=False)


class StatCard(Component):
    """Compact single-metric card (kept for backwards compat)."""

    def __init__(self, label, value, detail):
        self.label = label
        self.value = value
        self.detail = detail

    def build(self):
        return Container(
            Column(
                Text(self.label, variant="caption"),
                Text(self.value, weight="semibold"),
                Text(self.detail, variant="muted"),
                gap=4, align="start",
            ),
            variant="card", padding=16, radius=CARD_RADIUS,
        )


# ── Layout helpers ───────────────────────────────────────────────────────

class SectionHeader(Component):
    """Section heading with a subtitle and optional action."""

    def __init__(self, title, subtitle=None, action=None):
        self.title = title
        self.subtitle = subtitle
        self.action = action

    def build(self):
        if self.action is None:
            return Row(
                Column(
                    Text(self.title, weight="semibold"),
                    Text(self.subtitle or "", variant="muted"),
                    gap=4,
                ),
                align="center", gap=12,
            )
        return Row(
            Column(
                Text(self.title, weight="semibold"),
                Text(self.subtitle or "", variant="muted"),
                gap=4,
            ),
            Spacer(),
            self.action,
            align="center", gap=12,
        )


class FieldRow(Component):
    """A label + value row for profile/detail pages."""

    def __init__(self, label, value, ruled=True):
        self.label = label
        self.value = value
        self.ruled = ruled

    def build(self):
        if self.ruled:
            return Column(
                Divider(),
                Row(
                    Text(self.label, variant="caption"),
                    Spacer(),
                    self.value_node(),
                    align="center", gap=12,
                ),
                gap=8, align="stretch",
            )
        return Row(
            Text(self.label, variant="caption"),
            Spacer(),
            self.value_node(),
            align="center", gap=12,
        )

    def value_node(self):
        if self.value == str(self.value):
            return Text(self.value)
        return Container(self.value)


# ── Forms ────────────────────────────────────────────────────────────────

class FormCard(Component):
    """A card wrapping one or more form fields."""

    def __init__(self, title, children):
        self.title = title
        self.children = children

    def build(self):
        return Container(
            Column(
                Column(Text(self.title, weight="semibold"), gap=0),
                Divider(),
                Column(*self.children, gap=14, align="stretch"),
                gap=14, align="stretch",
            ),
            variant="card", padding=20, radius=CARD_RADIUS,
        )


class FactRow(Component):
    """A labelled fact row for profile/detail pages."""

    def __init__(self, label, value, ruled=True):
        self.label = label
        self.value = value
        self.ruled = ruled

    def build(self):
        if self.ruled:
            return Column(
                Divider(),
                Row(Text(self.label, variant="muted"), Spacer(),
                    self.value_node(), align="center", gap=16),
                gap=8, align="stretch",
            )
        return Row(Text(self.label, variant="muted"), Spacer(),
                   self.value_node(), align="center", gap=16)

    def value_node(self):
        if self.value == str(self.value):
            return Text(self.value)
        return Container(self.value)


# ── Status tags ──────────────────────────────────────────────────────────

class RecordTag(Component):
    """A stored status, toned by what it means."""

    def __init__(self, status):
        self.status = status

    def build(self):
        if self.status == "" or self.status is None:
            return Tag("Unset", tone="neutral", dot=True)
        if self.is_success():
            return Tag(self.status, tone="success", dot=True)
        if self.is_critical():
            return Tag(self.status, tone="critical", dot=True)
        if self.is_warning():
            return Tag(self.status, tone="warning", dot=True)
        return Tag(self.status, tone="neutral", dot=True)

    def is_success(self):
        s = str(self.status or "").lower()
        return s in [
            "active", "available", "confirmed", "published", "checked_in",
            "in house", "approved", "verified", "fulfilled", "inspected",
            "ready", "online", "granted", "completed", "done", "resolved",
            "paid", "on", "acknowledged",
        ]

    def is_critical(self):
        s = str(self.status or "").lower()
        return s in [
            "revoked", "cancelled", "declined", "failed", "error",
            "dirty", "offline", "unauthorised", "unauthorized",
        ]

    def is_warning(self):
        s = str(self.status or "").lower()
        return s in [
            "pending", "arriving", "awaiting", "unpaid", "hold",
            "review_required", "in_progress", "requested", "open",
            "cleaning", "not started",
        ]


class StatusTag(Component):
    """One word reading of a record's state."""

    def __init__(self, status):
        self.status = status

    def build(self):
        return RecordTag(self.status)


class PowerTag(Component):
    """Relay state: ON (orange) / OFF (neutral)."""

    def __init__(self, state):
        self.state = state

    def build(self):
        if str(self.state).lower() in ["on", "active"]:
            return Tag("Power on", tone="success", dot=True)
        return Tag("Power off", tone="neutral", dot=True)


# ── Empty / error / loading ──────────────────────────────────────────────

class EmptyState(Component):
    """Nothing here yet: what is missing, and the one way forward."""

    def __init__(self, icon, title, detail, action=None):
        self.icon = icon
        self.title = title
        self.detail = detail
        self.action = action

    def build(self):
        if self.action is None:
            return Container(
                Column(
                    Row(
                        Icon(self.icon, size=20, weight="thin"),
                        Text(self.title, weight="semibold"),
                        gap=10, align="center",
                    ),
                    Text(self.detail, variant="muted"),
                    gap=12, align="center",
                ),
                variant="card", padding=28, radius=CARD_RADIUS,
            )
        return Container(
            Column(
                Row(
                    Icon(self.icon, size=20, weight="thin"),
                    Text(self.title, weight="semibold"),
                    gap=10, align="center",
                ),
                Text(self.detail, variant="muted"),
                Row(self.action, align="center"),
                gap=12, align="center",
            ),
            variant="card", padding=28, radius=CARD_RADIUS,
        )


class ErrorState(Component):
    """A read failed: say what went wrong and offer a way on."""

    def __init__(self, message, action=None):
        self.message = message
        self.action = action

    def build(self):
        if self.action is None:
            return Container(
                Column(
                    Row(
                        Icon("alert-triangle", size=20, weight="thin"),
                        Text("Something went wrong", weight="semibold"),
                        gap=10, align="center",
                    ),
                    Text(self.message, variant="muted"),
                    gap=12, align="center",
                ),
                variant="card", padding=20, radius=CARD_RADIUS,
                style={"border-left": "4px solid #f2660b"},
            )
        return Container(
            Column(
                Row(
                    Icon("alert-triangle", size=20, weight="thin"),
                    Text("Something went wrong", weight="semibold"),
                    gap=10, align="center",
                ),
                Text(self.message, variant="muted"),
                Row(self.action, align="center"),
                gap=12, align="center",
            ),
            variant="card", padding=20, radius=CARD_RADIUS,
            style={"border-left": "4px solid #f2660b"},
        )


class LoadingState(Component):
    """While a page waits for its first answer."""

    def __init__(self, label):
        self.label = label

    def build(self):
        return Column(
            Progress(),
            Row(Spinner(size=16), Text(self.label, variant="muted"),
                gap=10, align="center"),
            self.skeleton(),
            self.skeleton(),
            self.skeleton(),
            gap=12, align="stretch",
        )

    def skeleton(self):
        return Container(
            Column(
                Container(style={
                    "height": "10px", "width": "34%",
                    "background": "linear-gradient(90deg, #f1ebe3, #fbf7f2)",
                    "border-radius": "6px",
                }),
                Container(style={
                    "height": "10px", "width": "62%",
                    "background": "linear-gradient(90deg, #f5efe7, #fdfaf6)",
                    "border-radius": "6px",
                }),
                gap=8, align="stretch",
            ),
            variant="card", padding=16,
        )


# ── Trademark accents ────────────────────────────────────────────────────

def accent_line():
    """A thin orange accent rule, used sparingly."""
    return Divider(style={"border-top": "2px solid #f2660b"})
