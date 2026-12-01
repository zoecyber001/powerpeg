"""Who is calling: the platform's identity, not the caller's claim.

The platform hands a function, per invocation, the business it is running for,
a one-call token for the Tables API, and — on saves — the person who saved
(``context["staff"]``). This module turns that into a hotel role:

* the signed-in email comes from the platform's context, never the payload;
* the role comes from this business's ``staff_members`` row for that email;
* a failure to establish either is refused, not defaulted to owner.

The one exception is ``workpeg function test``, whose envelope carries
:data:`TEST_TOKEN`. The platform refuses that token on every route, so an
offline test may name its own role in the payload; a real invocation cannot.

Nothing here is cached across calls: a role removed from the staff list is
gone on the next action, and one invocation's rows never leak into another's.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Dict, Tuple

#: ``workpeg.function_envelopes.TEST_TOKEN`` — the offline test envelope's
#: token. The platform rejects it, so it is safe to treat as "not real".
TEST_TOKEN = "test-token"

#: The Tables API, overridable for a local runtime (compose, sandbox).
API_BASE = os.environ.get("PEGPOWER_API_BASE", "https://api.workpeg.com").rstrip("/")

#: Seconds to wait on the Tables API before refusing the action.
TIMEOUT = 5.0


def _context(context: Any) -> Dict[str, Any]:
    return context if isinstance(context, dict) else {}


def staff_email(context: Any) -> str:
    """The signed-in person's email, as the platform named them."""
    staff = _context(context).get("staff")
    if isinstance(staff, dict):
        return str(staff.get("email") or "").strip().lower()
    return ""


def _get_json(path: str, token: str) -> Any:
    """GET a Tables API path with the platform's per-call token."""
    request = urllib.request.Request(
        API_BASE + path,
        headers={"Authorization": "Bearer " + token, "Accept": "application/json"},
        method="GET",
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return json.loads(response.read().decode("utf-8"))


def _staff_table_uuid(business: str, token: str) -> str:
    """The uuid of this business's ``staff_members`` table, or ""."""
    tables = _get_json("/v1/businesses/" + business + "/tables/", token)
    for table in tables or []:
        name = str(table.get("name") or "")
        namespace = str(table.get("namespace") or "")
        if name == "staff_members" or namespace == "staff_members":
            return str(table.get("uuid") or "")
    return ""


def resolve_role(context: Any, data: Any = None) -> Tuple[str, str]:
    """The caller's role and where it came from — or "" and why not.

    The payload is consulted only for the offline test envelope; every real
    call is answered from Workpeg's identity and this business's staff list.
    """
    ctx = _context(context)
    token = str(ctx.get("token") or "")
    business = str(ctx.get("business") or "")

    if token == TEST_TOKEN:
        stated = data.get("actor_role") if isinstance(data, dict) else None
        return str(stated or ""), "offline test envelope"

    if token == "" or business == "":
        return "", "the call carries no platform identity"

    email = staff_email(ctx)
    if email == "":
        return "", "the platform did not name the signed-in person"

    try:
        table_uuid = _staff_table_uuid(business, token)
        if table_uuid == "":
            return "", "this business has no staff list yet"
        rows = _get_json(
            "/v1/businesses/" + business + "/tables/" + table_uuid + "/rows/?limit=200",
            token,
        )
    except (urllib.error.URLError, urllib.error.HTTPError, ValueError, OSError):
        return "", "the staff list could not be read"

    for row in rows or []:
        entry = row.get("data") or {}
        if str(entry.get("email") or "").strip().lower() == email:
            role = str(entry.get("role") or "")
            if str(entry.get("status") or "").strip().lower() in ("inactive", "disabled", "removed"):
                return "", "this staff member is no longer active"
            return role, "staff_members row for " + email

    return "guest", "signed in but not on this hotel's staff list"
