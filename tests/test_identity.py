"""The Function's access control derives the role from Workpeg identity.

No network: ``identity._get_json`` is replaced with a fake that serves this
business's tables and staff rows, so these checks exercise the real decision
path — context in, role out, matrix decides — without a live platform.
"""

from __future__ import annotations

import sys
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "function"))

import pytest  # noqa: E402

from app import identity, roles  # noqa: E402
from app.main import main  # noqa: E402

BUSINESS = "biz-1"


def fake_api(staff_rows, tables=None):
    """A stand-in for identity._get_json serving tables and staff rows."""
    tables = tables if tables is not None else [
        {"uuid": "t-staff", "name": "staff_members", "namespace": "staff_members"},
    ]

    def _get(path, token):
        if path.endswith("/tables/"):
            return tables
        if "/tables/t-staff/rows/" in path:
            return staff_rows
        raise AssertionError("unexpected path " + path)

    return _get


def context_for(email, token="real-token", business=BUSINESS):
    return {"business": business, "token": token, "staff": {"email": email}}


def staff_row(email, role, status="active"):
    return {"uuid": "r-" + email, "data": {"email": email, "role": role, "status": status}}


def test_payload_role_is_ignored_on_a_real_call(monkeypatch):
    monkeypatch.setattr(identity, "_get_json", fake_api([staff_row("desk@hotel.test", "housekeeping")]))
    result = main(
        context_for("desk@hotel.test"),
        {"action": "staff_add", "data": {"actor_role": "owner", "name": "X"}},
    )
    assert result["ok"] is False
    assert result["refused"] is True
    assert result["role"] == "housekeeping"


def test_staff_row_decides_the_permission(monkeypatch):
    monkeypatch.setattr(identity, "_get_json", fake_api([staff_row("owner@hotel.test", "owner")]))
    result = main(
        context_for("owner@hotel.test"),
        {"action": "dev_initialize_business", "data": {"actor_role": "guest"}},
    )
    # The role came from the staff row, so the action is allowed despite the
    # payload claiming to be a guest.
    assert result.get("refused") is not True


def test_non_staff_is_a_guest_and_is_refused(monkeypatch):
    monkeypatch.setattr(identity, "_get_json", fake_api([staff_row("owner@hotel.test", "owner")]))
    role, source = identity.resolve_role(context_for("stranger@example.com"))
    assert role == "guest"
    assert "not on this hotel's staff list" in source
    result = main(
        context_for("stranger@example.com"),
        {"action": "staff_add", "data": {"actor_role": "owner", "name": "X"}},
    )
    assert result["refused"] is True
    assert result["role"] == "guest"


def test_missing_platform_identity_fails_closed():
    role, source = identity.resolve_role(None)
    assert role == ""
    assert "no platform identity" in source
    result = main(None, {"action": "staff_add", "data": {"actor_role": "owner", "name": "X"}})
    assert result["refused"] is True


def test_no_named_person_fails_closed():
    role, source = identity.resolve_role({"business": BUSINESS, "token": "real-token"})
    assert role == ""
    assert "did not name the signed-in person" in source


def test_unreadable_staff_list_fails_closed(monkeypatch):
    def boom(path, token):
        raise urllib.error.URLError("offline")

    monkeypatch.setattr(identity, "_get_json", boom)
    role, source = identity.resolve_role(context_for("owner@hotel.test"))
    assert role == ""
    assert "could not be read" in source


def test_inactive_staff_member_has_no_role(monkeypatch):
    monkeypatch.setattr(
        identity, "_get_json",
        fake_api([staff_row("gone@hotel.test", "owner", status="inactive")]),
    )
    role, source = identity.resolve_role(context_for("gone@hotel.test"))
    assert role == ""
    assert "no longer active" in source


def test_offline_test_token_may_name_its_role():
    role, source = identity.resolve_role(
        {"token": identity.TEST_TOKEN}, {"actor_role": "owner"})
    assert role == "owner"
    assert "offline test envelope" in source


def test_role_matrix_still_refuses_what_it_should():
    assert roles.role_may("housekeeping", "staff.manage") is False
    assert roles.role_may("owner", "staff.manage") is True
    assert roles.role_may("", "staff.manage") is False
