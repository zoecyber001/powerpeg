"""An address this peg does not serve."""
from workpeg.ui import (
    App, Padding, Center, Column, Row, Text, Link, Button, location,
    navigate, biz_url, cookie,
)


class NotFoundPage(App):
    def open_workspace(self):
        biz = str(cookie.get("cachedBusiness") or "")
        if biz:
            navigate("/b/" + biz + "/")
            return
        navigate(biz_url("/"))

    def build(self):
        return Padding(
            Center(
                Column(
                    Text("Page not found", variant="heading"),
                    Text(f"{location.pathname} is not part of this app.",
                         variant="muted"),
                    Row(
                        Button("Open the workspace", variant="primary",
                               on_click=self.open_workspace),
                        Link("Back to the start", href="/"),
                        gap=10, align="center",
                    ),
                    gap=10, align="center",
                ),
            ),
            all=48,
        )
