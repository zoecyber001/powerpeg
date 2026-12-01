"""Staff roles: who may do what, as one explicit catalog.

Access control in PegPower is a product feature, not a platform afterthought:
hospitality roles, named permissions, and one matrix. ``main()`` consults the
matrix before every mutating action it serves, and refuses under-privileged
and unidentified callers loudly.

How the caller's role is established
------------------------------------
``main()`` asks :mod:`app.identity`, which reads the person the platform names
on the call context and matches them to this business's ``staff_members`` row.
A payload may not name its own role: ``actor_role`` in the data is ignored,
because the caller controls it. A missing identity, an unreadable staff list
or a person who is not on it is refused — never promoted.

The workspace UI derives its copy of the role from the same table for what it
paints; it is a convenience, not the control.

Hooks are the platform's own saves: they carry no actor by design and are not
gated here.
"""
from __future__ import annotations

from typing import Any

PERMISSIONS: dict[str, str] = {
    "bookings.write": "Create, allocate and cancel reservations",
    "payments.record": "Record and confirm payments",
    "identity.record": "Start and record identity checks",
    "checkin.approve": "Approve a check-in",
    "checkout.run": "Run the checkout and close the stay",
    "devices.command": "Queue device commands and room activation",
    "tasks.manage": "Housekeeping and maintenance task boards",
    "finance.read": "View payment and financial records",
    "security.read": "View access events and security information",
    "settings.manage": "Install and configure modules, policies and webhooks",
    "staff.manage": "Manage the staff list and who holds which role",
    "platform.admin": "PegPower platform administration (not hotel private data)",
}

ROLES: dict[str, dict[str, Any]] = {
    "platform_admin": {
        "label": "Platform administrator",
        "description": "PegPower operator: platform overview and module catalogue."
        " Does not unlock private hotel guest or payment records.",
        "permissions": ["platform.admin", "settings.manage"],
    },
    "owner": {
        "label": "Hotel owner",
        "description": "The business's principal: everything for this hotel,"
        " including who else holds which role.",
        "permissions": sorted(set(PERMISSIONS) - {"platform.admin"}),
    },
    "hotel_admin": {
        "label": "Hotel administrator",
        "description": "Hotel configuration and staff management for this"
        " property only.",
        "permissions": [
            "bookings.write", "payments.record", "identity.record",
            "checkin.approve", "checkout.run", "devices.command",
            "tasks.manage", "finance.read", "security.read",
            "settings.manage", "staff.manage",
        ],
    },
    "manager": {
        "label": "General manager",
        "description": "Hotel operations and reporting; does not manage the"
        " staff list itself.",
        "permissions": [
            "bookings.write", "payments.record", "identity.record",
            "checkin.approve", "checkout.run", "devices.command",
            "tasks.manage", "finance.read", "security.read",
            "settings.manage",
        ],
    },
    "front_desk": {
        "label": "Front desk",
        "description": "Arrivals, check-ins, check-outs and guest information"
        " necessary for those tasks.",
        "permissions": [
            "bookings.write", "payments.record", "identity.record",
            "checkin.approve", "checkout.run",
        ],
    },
    "reservations": {
        "label": "Reservations",
        "description": "Bookings, room availability and pricing.",
        "permissions": ["bookings.write", "payments.record"],
    },
    "housekeeping": {
        "label": "Housekeeping",
        "description": "Assigned cleaning tasks and room status.",
        "permissions": ["tasks.manage"],
    },
    "maintenance": {
        "label": "Maintenance",
        "description": "Assigned maintenance work and relevant device"
        " information.",
        "permissions": ["tasks.manage", "devices.command"],
    },
    "security": {
        "label": "Security",
        "description": "Access events and security information.",
        "permissions": ["security.read", "identity.record"],
    },
    "finance": {
        "label": "Finance",
        "description": "Payment and financial records.",
        "permissions": ["finance.read", "payments.record"],
    },
    "guest": {
        "label": "Guest",
        "description": "Only their own authorised reservation and stay"
        " information.",
        "permissions": [],
    },
}

#: Back-compat alias used by older UI copy.
ROLES["general_manager"] = ROLES["manager"]

ACTION_PERMISSIONS: dict[str, str] = {
    "booking_create": "bookings.write",
    "create_booking": "bookings.write",
    "cancel_booking": "bookings.write",
    "allocate_room": "bookings.write",
    "inventory_add": "bookings.write",
    "booking_flow": "bookings.write",
    "confirm_payment": "payments.record",
    "check_in_create": "identity.record",
    "check_in_verify": "identity.record",
    "check_in_approve": "checkin.approve",
    "checkin_approve": "checkin.approve",
    "check_in_activate": "checkin.approve",
    "dispatch_activation": "checkin.approve",
    "check_in_check_out": "checkout.run",
    "checkout_plan": "checkout.run",
    "dispatch_checkout": "checkout.run",
    "revoke_room_activation": "checkout.run",
    "authorize_room_activation": "devices.command",
    "queue_command": "devices.command",
    "command_cancel": "devices.command",
    "command_expire": "devices.command",
    "override_power": "devices.command",
    "module_install": "settings.manage",
    "module_enable": "settings.manage",
    "module_disable": "settings.manage",
    "checkout_policy_set": "settings.manage",
    "quickpass_webhook_config": "settings.manage",
    "dev_initialize_business": "settings.manage",
    "staff_add": "staff.manage",
    "staff_remove": "staff.manage",
    "task_complete": "tasks.manage",
    "task_assign": "tasks.manage",
}


def normalize_role(value: Any) -> str:
    """A role name as the catalog spells it, or "" for no role at all."""
    role = str(value or "").strip().lower().replace(" ", "_").replace("-", "_")
    aliases = {
        "frontdesk": "front_desk",
        "desk": "front_desk",
        "reception": "front_desk",
        "receptionist": "front_desk",
        "housekeeper": "housekeeping",
        "engineer": "maintenance",
        "admin": "hotel_admin",
        "hoteladmin": "hotel_admin",
        "gm": "manager",
        "general_manager": "manager",
        "platform": "platform_admin",
        "platformadmin": "platform_admin",
        "operator": "platform_admin",
    }
    return aliases.get(role, role)


def permissions_for(role: Any) -> list[str]:
    """The permission set a role holds; the empty list for no role."""
    entry = ROLES.get(normalize_role(role))
    return list(entry["permissions"]) if entry else []


def role_may(role: Any, permission: str) -> bool:
    """May this role run actions that need this permission?

    An unidentified caller ("") may not: access control that defaults to
    yes is decoration, not a control.
    """
    return permission in permissions_for(role)


def permission_for_action(action: str) -> str | None:
    """The permission an action requires, or None for an open (read) one."""
    return ACTION_PERMISSIONS.get(str(action or ""))


def refuse(action: str, role: Any, source: str = "") -> dict[str, Any]:
    """The loud refusal main() returns for a privileged action.

    *source* says where the role came from (or why there was none), so a
    refusal in the logs explains itself instead of looking like a bug.
    """
    permission = permission_for_action(action) or "unknown"
    named = normalize_role(role)
    if not named:
        reason = source or "the caller could not be identified"
    else:
        reason = (f"the role '{named}' does not hold the"
                  f" '{permission}' permission")
        if source:
            reason = reason + f" (role from {source})"
    return {
        "ok": False,
        "refused": True,
        "error": f"access control: {action!r} needs '{permission}'; {reason}",
        "role": named,
        "permission": permission,
        "action": action,
        "identity": source,
    }


def catalog() -> dict[str, Any]:
    """The whole model in one dict, for the roles action and the tests."""
    # Exclude alias keys from the published catalog.
    published = {k: v for k, v in ROLES.items() if k != "general_manager"}
    return {"roles": published, "permissions": PERMISSIONS,
            "actions": ACTION_PERMISSIONS}
