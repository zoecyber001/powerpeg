"""Hotel onboarding: seven steps to launch a complete hotel operation.

A newly onboarded hotel lands here first — not an empty dashboard.
All four canonical modules (deals, quickpass, guesthub, roompower) are
provisioned automatically. No business-type or module-picker questions.

Progress is saved to hotel_profile (and onboarding_progress) so an
interrupted setup can resume. Launch writes rooms, devices, staff and
modules using the Tables API row shape {"data": {...}, "position": n}.
"""
from workpeg.ui import (
    App, State, Padding, Column, Row, Container, Text, Button, Tag, Checkbox,
    Icon, Spacer, Expanded, Divider, TextInput, Input, Wrap, dates, biz_url,
    navigate, set_title, store, workpeg, toast, route,
)

from components import EmptyState, ErrorState, LoadingState, PageHeader, FactRow


class OnboardingPage(App):
    step = State(1)
    loading = State(True)
    busy = State(False)
    error = State("")
    note = State("")
    already = State(False)
    reviewing = State(False)
    profile_row_id = State("")
    progress_row_id = State("")

    # ── Step 1: Hotel Profile ──────────────────────────────────────────
    hotel_name = State("")
    hotel_address = State("")
    city_location = State("")
    contact_phone = State("")
    contact_email = State("")
    hotel_description = State("")
    check_in_time = State("14:00")
    check_out_time = State("11:00")

    # ── Step 2: Rooms & Inventory ──────────────────────────────────────
    room_101_name = State("Executive Suite 101")
    room_101_type = State("Executive Suite")
    room_101_rate = State("180000")
    room_102_name = State("Executive Suite 102")
    room_102_type = State("Executive Suite")
    room_102_rate = State("180000")
    room_201_name = State("Deluxe Room 201")
    room_201_type = State("Deluxe Room")
    room_201_rate = State("120000")
    room_204_name = State("Ocean View Suite 204")
    room_204_type = State("Deluxe Suite")
    room_204_rate = State("150000")
    custom_room_active = State(False)
    custom_room_code = State("301")
    custom_room_name = State("Penthouse 301")
    custom_room_type = State("Presidential Penthouse")
    custom_room_rate = State("350000")
    custom_room_floor = State("Floor 3")

    # ── Step 3: Hotel Services ─────────────────────────────────────────
    srv_room_service = State(True)
    srv_housekeeping = State(True)
    srv_maintenance = State(True)
    srv_laundry = State(True)
    srv_restaurant = State(True)
    srv_concierge = State(True)
    support_phone = State("")
    breakfast_hours = State("06:30 - 10:30")
    room_service_hours = State("24 Hours")

    # ── Step 4: Marketplace & Promotions ───────────────────────────────
    list_on_marketplace = State(True)
    enable_promotions = State(True)
    promo_name = State("Weekend Getaway Special")
    promo_discount_pct = State("15")
    promo_days = State("Fridays & Saturdays")
    promo_conditions = State("Minimum 2-night stay, non-refundable")

    # ── Step 5: Room Access ────────────────────────────────────────────
    access_method = State("digital_pass")
    primary_device_code = State("AZ3166-01")

    # ── Step 6: Staff ──────────────────────────────────────────────────
    staff_owner_name = State("")
    staff_owner_email = State("")
    staff_gm_name = State("")
    staff_gm_email = State("")
    staff_frontdesk_name = State("")
    staff_frontdesk_email = State("")
    staff_housekeeping_name = State("")
    staff_housekeeping_email = State("")
    staff_maintenance_name = State("")
    staff_maintenance_email = State("")

    async def on_mount(self):
        if store.page_title != "Hotel Onboarding":
            store.page_title = "Hotel Onboarding"
        set_title("Hotel Onboarding")
        await self.load()

    async def table(self, name):
        defs = {}
        defs["hotel_profile"] = [
            {"id": "hotel_name", "name": "hotel_name", "type": "text", "position": 1000, "required": True},
            {"id": "address", "name": "address", "type": "text", "position": 2000},
            {"id": "city", "name": "city", "type": "text", "position": 3000},
            {"id": "phone", "name": "phone", "type": "text", "position": 4000},
            {"id": "email", "name": "email", "type": "text", "position": 5000},
            {"id": "description", "name": "description", "type": "text", "position": 6000},
            {"id": "checkin_time", "name": "checkin_time", "type": "text", "position": 7000},
            {"id": "checkout_time", "name": "checkout_time", "type": "text", "position": 8000},
            {"id": "access_method", "name": "access_method", "type": "text", "position": 9000},
            {"id": "marketplace_listed", "name": "marketplace_listed", "type": "boolean", "position": 10000},
            {"id": "onboarding_complete", "name": "onboarding_complete", "type": "boolean", "position": 11000},
            {"id": "updated_at", "name": "updated_at", "type": "datetime", "position": 12000},
        ]
        defs["onboarding_progress"] = [
            {"id": "step", "name": "step", "type": "number", "position": 1000, "required": True},
            {"id": "status", "name": "status", "type": "text", "position": 2000},
            {"id": "updated_at", "name": "updated_at", "type": "datetime", "position": 3000},
        ]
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
        defs["devices"] = [
            {"id": "device_code", "name": "device_code", "type": "text", "position": 1000, "required": True},
            {"id": "room_code", "name": "room_code", "type": "text", "position": 2000},
            {"id": "device_type", "name": "device_type", "type": "text", "position": 3000},
            {"id": "connection_status", "name": "connection_status", "type": "text", "position": 4000},
            {"id": "reported_relay_state", "name": "reported_relay_state", "type": "text", "position": 5000},
            {"id": "last_seen_at", "name": "last_seen_at", "type": "datetime", "position": 6000},
            {"id": "firmware", "name": "firmware", "type": "text", "position": 7000},
        ]
        defs["module_config"] = [
            {"id": "business_config_id", "name": "business_config_id", "type": "text", "position": 1000, "required": True},
            {"id": "business_id", "name": "business_id", "type": "text", "position": 2000, "required": True},
            {"id": "module_id", "name": "module_id", "type": "text", "position": 3000, "required": True},
            {"id": "key", "name": "key", "type": "text", "position": 4000, "required": True},
            {"id": "value", "name": "value", "type": "text", "position": 5000},
            {"id": "updated_at", "name": "updated_at", "type": "datetime", "position": 6000},
        ]
        defs["hotel_services"] = [
            {"id": "service_key", "name": "service_key", "type": "text", "position": 1000, "required": True},
            {"id": "service_name", "name": "service_name", "type": "text", "position": 2000},
            {"id": "enabled", "name": "enabled", "type": "boolean", "position": 3000},
            {"id": "contact", "name": "contact", "type": "text", "position": 4000},
            {"id": "notes", "name": "notes", "type": "text", "position": 5000},
        ]
        defs["promotions"] = [
            {"id": "promo_name", "name": "promo_name", "type": "text", "position": 1000, "required": True},
            {"id": "discount_type", "name": "discount_type", "type": "text", "position": 2000},
            {"id": "discount_value", "name": "discount_value", "type": "number", "position": 3000},
            {"id": "valid_from", "name": "valid_from", "type": "datetime", "position": 4000},
            {"id": "valid_until", "name": "valid_until", "type": "datetime", "position": 5000},
            {"id": "eligible_rooms", "name": "eligible_rooms", "type": "text", "position": 6000},
            {"id": "max_redemptions", "name": "max_redemptions", "type": "number", "position": 7000},
            {"id": "active", "name": "active", "type": "boolean", "position": 8000},
            {"id": "terms", "name": "terms", "type": "text", "position": 9000},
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

    def dismiss_error(self):
        self.error = ""

    async def load(self):
        store.rows = {}
        self.loading = True
        self.error = ""
        try:
            t_profile = await self.table("hotel_profile")
            if t_profile is not None:
                rows = await workpeg.get_rows(t_profile["uuid"], limit=5)
                if len(rows) > 0:
                    row = rows[0]
                    data = row.get("data") or {}
                    self.profile_row_id = str(row.get("uuid") or row.get("id") or "")
                    if data.get("hotel_name"):
                        self.hotel_name = data.get("hotel_name") or ""
                    if data.get("address"):
                        self.hotel_address = data.get("address") or ""
                    if data.get("city"):
                        self.city_location = data.get("city") or ""
                    if data.get("phone"):
                        self.contact_phone = data.get("phone") or ""
                    if data.get("email"):
                        self.contact_email = data.get("email") or ""
                    if data.get("description"):
                        self.hotel_description = data.get("description") or ""
                    if data.get("checkin_time"):
                        self.check_in_time = data.get("checkin_time") or "14:00"
                    if data.get("checkout_time"):
                        self.check_out_time = data.get("checkout_time") or "11:00"
                    if data.get("access_method"):
                        self.access_method = data.get("access_method") or "digital_pass"
                    listed = data.get("marketplace_listed")
                    if listed is not None:
                        self.list_on_marketplace = True if listed else False
                    if data.get("onboarding_complete"):
                        self.already = True

            t_progress = await self.table("onboarding_progress")
            if t_progress is not None and not self.already:
                prow = await workpeg.get_rows(t_progress["uuid"], limit=5)
                if len(prow) > 0:
                    pdata = prow[0].get("data") or {}
                    self.progress_row_id = str(prow[0].get("uuid") or prow[0].get("id") or "")
                    saved = pdata.get("step") or 1
                    if saved >= 1 and saved <= 7:
                        self.step = saved
                        self.note = "Resumed from step " + str(saved) + "."
        except Exception as e:
            self.error = str(e)
        self.loading = False

    # ── Field setters ──────────────────────────────────────────────────
    def set_hotel_name(self, v): self.hotel_name = v
    def set_hotel_address(self, v): self.hotel_address = v
    def set_city_location(self, v): self.city_location = v
    def set_contact_phone(self, v): self.contact_phone = v
    def set_contact_email(self, v): self.contact_email = v
    def set_hotel_description(self, v): self.hotel_description = v
    def set_check_in_time(self, v): self.check_in_time = v
    def set_check_out_time(self, v): self.check_out_time = v
    def set_room_101_name(self, v): self.room_101_name = v
    def set_room_101_type(self, v): self.room_101_type = v
    def set_room_101_rate(self, v): self.room_101_rate = v
    def set_room_102_name(self, v): self.room_102_name = v
    def set_room_102_type(self, v): self.room_102_type = v
    def set_room_102_rate(self, v): self.room_102_rate = v
    def set_room_201_name(self, v): self.room_201_name = v
    def set_room_201_type(self, v): self.room_201_type = v
    def set_room_201_rate(self, v): self.room_201_rate = v
    def set_room_204_name(self, v): self.room_204_name = v
    def set_room_204_type(self, v): self.room_204_type = v
    def set_room_204_rate(self, v): self.room_204_rate = v
    def set_custom_room_name(self, v): self.custom_room_name = v
    def set_custom_room_type(self, v): self.custom_room_type = v
    def set_custom_room_rate(self, v): self.custom_room_rate = v
    def set_breakfast_hours(self, v): self.breakfast_hours = v
    def set_support_phone(self, v): self.support_phone = v
    def set_promo_name(self, v): self.promo_name = v
    def set_promo_discount_pct(self, v): self.promo_discount_pct = v
    def set_promo_days(self, v): self.promo_days = v
    def set_promo_conditions(self, v): self.promo_conditions = v
    def set_primary_device_code(self, v): self.primary_device_code = v
    def set_staff_owner_name(self, v): self.staff_owner_name = v
    def set_staff_owner_email(self, v): self.staff_owner_email = v
    def set_staff_gm_name(self, v): self.staff_gm_name = v
    def set_staff_gm_email(self, v): self.staff_gm_email = v
    def set_staff_frontdesk_name(self, v): self.staff_frontdesk_name = v
    def set_staff_frontdesk_email(self, v): self.staff_frontdesk_email = v
    def set_staff_housekeeping_name(self, v): self.staff_housekeeping_name = v
    def set_staff_housekeeping_email(self, v): self.staff_housekeeping_email = v
    def set_staff_maintenance_name(self, v): self.staff_maintenance_name = v
    def set_staff_maintenance_email(self, v): self.staff_maintenance_email = v

    def toggle_room_service(self, v): self.srv_room_service = v
    def toggle_housekeeping(self, v): self.srv_housekeeping = v
    def toggle_maintenance(self, v): self.srv_maintenance = v
    def toggle_laundry(self, v): self.srv_laundry = v
    def toggle_restaurant(self, v): self.srv_restaurant = v
    def toggle_concierge(self, v): self.srv_concierge = v
    def toggle_marketplace(self, v): self.list_on_marketplace = v
    def toggle_promotions(self, v): self.enable_promotions = v

    def set_access_digital(self): self.access_method = "digital_pass"
    def set_access_keys(self): self.access_method = "traditional_keys"
    def set_access_qr(self): self.access_method = "qr_code"
    def set_access_rfid(self): self.access_method = "rfid_nfc"

    def add_custom_room(self):
        self.custom_room_active = True
        toast("Custom room added to setup roster")

    def open_dashboard(self):
        navigate(biz_url("/"))

    def start_walkthrough(self):
        self.reviewing = True
        self.step = 1

    def jump_step(self, num):
        self.reviewing = True
        self.step = num

    async def save_progress(self, next_step):
        """Persist profile + current step so setup can resume."""
        if self.busy:
            return
        target_step = int(next_step) if next_step is not None else 1
        if target_step > 1 and str(self.hotel_name or "").strip() == "":
            self.error = "Enter the hotel name before continuing."
            return
        self.busy = True
        self.error = ""
        try:
            now = self.now_iso()
            t_profile = await self.table("hotel_profile")
            profile_data = {
                "hotel_name": str(self.hotel_name or "").strip(),
                "address": str(self.hotel_address or "").strip(),
                "city": str(self.city_location or "").strip(),
                "phone": str(self.contact_phone or "").strip(),
                "email": str(self.contact_email or "").strip(),
                "description": str(self.hotel_description or "").strip(),
                "checkin_time": str(self.check_in_time or "14:00").strip(),
                "checkout_time": str(self.check_out_time or "11:00").strip(),
                "access_method": str(self.access_method or "digital_pass"),
                "marketplace_listed": True if self.list_on_marketplace else False,
                "onboarding_complete": True if self.already else False,
                "updated_at": now,
            }
            if t_profile is not None:
                saved_profile = False
                if self.profile_row_id != "":
                    try:
                        await workpeg.update_row(t_profile["uuid"], self.profile_row_id, {
                            "data": profile_data,
                        })
                        saved_profile = True
                    except Exception:
                        saved_profile = False
                if not saved_profile:
                    res = await workpeg.add_row(t_profile["uuid"], {
                        "data": profile_data,
                        "position": self.pos(),
                    })
                    if res is not None and (res.get("uuid") or res.get("id")):
                        self.profile_row_id = str(res.get("uuid") or res.get("id") or "")
                    else:
                        rows = await workpeg.get_rows(t_profile["uuid"], limit=1)
                        if len(rows) > 0:
                            self.profile_row_id = str(rows[0].get("uuid") or rows[0].get("id") or "")

            t_progress = await self.table("onboarding_progress")
            progress_data = {
                "step": target_step,
                "status": "in_progress",
                "updated_at": now,
            }
            if t_progress is not None:
                saved_prog = False
                if self.progress_row_id != "":
                    try:
                        await workpeg.update_row(t_progress["uuid"], self.progress_row_id, {
                            "data": progress_data,
                        })
                        saved_prog = True
                    except Exception:
                        saved_prog = False
                if not saved_prog:
                    res_prog = await workpeg.add_row(t_progress["uuid"], {
                        "data": progress_data,
                        "position": self.pos() + 1000,
                    })
                    if res_prog is not None and (res_prog.get("uuid") or res_prog.get("id")):
                        self.progress_row_id = str(res_prog.get("uuid") or res_prog.get("id") or "")
                    else:
                        rows = await workpeg.get_rows(t_progress["uuid"], limit=1)
                        if len(rows) > 0:
                            self.progress_row_id = str(rows[0].get("uuid") or rows[0].get("id") or "")

            self.step = target_step
            self.note = "Progress saved."
            toast("Saved — continue when ready")
        except Exception as e:
            self.error = str(e)
            toast("Save issue: " + str(e), kind="danger")
        self.busy = False

    async def go_next(self):
        await self.save_progress(self.step + 1 if self.step < 7 else 7)

    async def go_prev(self):
        if self.step > 1:
            self.step -= 1

    async def launch_hotel(self):
        if self.busy:
            return
        if str(self.hotel_name or "").strip() == "":
            self.error = "Hotel name is required before launch."
            self.step = 1
            return
        self.busy = True
        self.error = ""
        now = self.now_iso()
        biz_id = str(route.business_id or store.business or "current")

        # 1. Canonical modules — always all four, no picker
        try:
            t_modules = await self.table("business_modules")
            if t_modules is not None:
                existing = await workpeg.get_rows(t_modules["uuid"], limit=50)
                have = {}
                for r in existing:
                    mid = (r.get("data") or {}).get("module_id") or ""
                    if mid:
                        have[mid] = True
                m_pos = 1000
                for mid in ["deals", "quickpass", "guesthub", "roompower"]:
                    if mid not in have:
                        await workpeg.add_row(t_modules["uuid"], {
                            "data": {
                                "business_module_id": "MOD-" + mid.upper() + "-" + biz_id[:8],
                                "business_id": biz_id,
                                "module_id": mid,
                                "installed": True,
                                "enabled": True,
                                "installed_at": now,
                                "enabled_at": now,
                                "source": "hotel_onboarding",
                            },
                            "position": m_pos,
                        })
                        m_pos += 1000
        except Exception as err:
            self.error = "Step 1 (business_modules): " + str(err)

        # 2. Rooms
        try:
            t_rooms = await self.table("rooms")
            if t_rooms is not None:
                existing_rooms = await workpeg.get_rows(t_rooms["uuid"], limit=50)
                have_rooms = len(existing_rooms) > 0
                if not have_rooms:
                    r101_rate = int(self.room_101_rate or 180000)
                    r102_rate = int(self.room_102_rate or 180000)
                    r201_rate = int(self.room_201_rate or 120000)
                    r204_rate = int(self.room_204_rate or 150000)
                    city_loc = str(self.city_location or "Lekki")
                    pitch_desc = str(self.hotel_description or "Executive suite with smart power.")
                    rooms_to_create = [
                        {
                            "room_code": "ROOM-101",
                            "display_name": str(self.room_101_name or "Suite 101"),
                            "room_type": str(self.room_101_type or "Executive Suite"),
                            "rate": r101_rate,
                            "status": "available",
                            "area": city_loc,
                            "star_rating": 5,
                            "pitch": pitch_desc,
                            "assigned_device_id": "VDEV-101",
                            "authorised": False,
                            "updated_at": now,
                        },
                        {
                            "room_code": "ROOM-102",
                            "display_name": str(self.room_102_name or "Suite 102"),
                            "room_type": str(self.room_102_type or "Executive Suite"),
                            "rate": r102_rate,
                            "status": "available",
                            "area": city_loc,
                            "star_rating": 5,
                            "pitch": "Spacious suite for extended stays.",
                            "assigned_device_id": "VDEV-102",
                            "authorised": False,
                            "updated_at": now,
                        },
                        {
                            "room_code": "ROOM-201",
                            "display_name": str(self.room_201_name or "Room 201"),
                            "room_type": str(self.room_201_type or "Deluxe Room"),
                            "rate": r201_rate,
                            "status": "available",
                            "area": city_loc,
                            "star_rating": 4,
                            "pitch": "Comfortable deluxe room.",
                            "assigned_device_id": "VDEV-201",
                            "authorised": False,
                            "updated_at": now,
                        },
                        {
                            "room_code": "ROOM-204",
                            "display_name": str(self.room_204_name or "Suite 204"),
                            "room_type": str(self.room_204_type or "Deluxe Suite"),
                            "rate": r204_rate,
                            "status": "available",
                            "area": city_loc,
                            "star_rating": 5,
                            "pitch": "Flagship suite linked to AZ3166 IoT controller (demo twin).",
                            "assigned_device_id": str(self.primary_device_code or "AZ3166-01"),
                            "authorised": False,
                            "updated_at": now,
                        },
                    ]
                    if self.custom_room_active:
                        rcust_rate = int(self.custom_room_rate or 350000)
                        rooms_to_create.append({
                            "room_code": "ROOM-" + str(self.custom_room_code or "301"),
                            "display_name": str(self.custom_room_name or "Penthouse"),
                            "room_type": str(self.custom_room_type or "Penthouse"),
                            "rate": rcust_rate,
                            "status": "available",
                            "area": city_loc,
                            "star_rating": 5,
                            "pitch": "Top-floor penthouse.",
                            "assigned_device_id": "VDEV-301",
                            "authorised": False,
                            "updated_at": now,
                        })
                    i = 0
                    for r in rooms_to_create:
                        i += 1
                        await workpeg.add_row(t_rooms["uuid"], {
                            "data": r,
                            "position": i * 1000,
                        })
        except Exception as err:
            self.error = "Step 2 (rooms): " + str(err)

        # 3. Devices (demo twin labelled)
        try:
            t_devices = await self.table("devices")
            if t_devices is not None:
                existing_devs = await workpeg.get_rows(t_devices["uuid"], limit=20)
                if len(existing_devs) == 0:
                    await workpeg.add_row(t_devices["uuid"], {
                        "data": {
                            "device_code": str(self.primary_device_code or "AZ3166-01"),
                            "room_code": "ROOM-204",
                            "device_type": "AZ3166",
                            "connection_status": "online",
                            "reported_relay_state": "OFF",
                            "last_seen_at": now,
                            "firmware": "az3166-pegpower-demo-twin",
                        },
                        "position": 1000,
                    })
                    await workpeg.add_row(t_devices["uuid"], {
                        "data": {
                            "device_code": "VDEV-101",
                            "room_code": "ROOM-101",
                            "device_type": "VirtualNode",
                            "connection_status": "online",
                            "reported_relay_state": "OFF",
                            "last_seen_at": now,
                            "firmware": "virtual-twin-v2",
                        },
                        "position": 2000,
                    })
        except Exception as err:
            self.error = "Step 3 (devices): " + str(err)

        # 4. Services
        try:
            t_services = await self.table("hotel_services")
            if t_services is not None:
                existing_svc = await workpeg.get_rows(t_services["uuid"], limit=20)
                if len(existing_svc) == 0:
                    services = [
                        {"service_key": "room_service", "service_name": "Room Service", "enabled": True if self.srv_room_service else False, "contact": str(self.support_phone or ""), "notes": str(self.room_service_hours or "")},
                        {"service_key": "housekeeping", "service_name": "Housekeeping", "enabled": True if self.srv_housekeeping else False, "contact": str(self.support_phone or ""), "notes": ""},
                        {"service_key": "maintenance", "service_name": "Maintenance", "enabled": True if self.srv_maintenance else False, "contact": str(self.support_phone or ""), "notes": ""},
                        {"service_key": "laundry", "service_name": "Laundry", "enabled": True if self.srv_laundry else False, "contact": str(self.support_phone or ""), "notes": ""},
                        {"service_key": "restaurant", "service_name": "Restaurant", "enabled": True if self.srv_restaurant else False, "contact": str(self.support_phone or ""), "notes": str(self.breakfast_hours or "")},
                        {"service_key": "concierge", "service_name": "Concierge", "enabled": True if self.srv_concierge else False, "contact": str(self.support_phone or ""), "notes": ""},
                    ]
                    si = 0
                    for s in services:
                        si += 1
                        await workpeg.add_row(t_services["uuid"], {
                            "data": s,
                            "position": si * 1000,
                        })
        except Exception as err:
            self.error = "Step 4 (services): " + str(err)

        # 5. Promotions
        if self.enable_promotions:
            try:
                t_promo = await self.table("promotions")
                if t_promo is not None:
                    existing_p = await workpeg.get_rows(t_promo["uuid"], limit=10)
                    if len(existing_p) == 0:
                        p_val = int(self.promo_discount_pct or 15)
                        await workpeg.add_row(t_promo["uuid"], {
                            "data": {
                                "promo_name": str(self.promo_name or "Opening Special"),
                                "discount_type": "percentage",
                                "discount_value": p_val,
                                "eligible_rooms": str(self.promo_days or "All rooms"),
                                "active": True,
                                "terms": str(self.promo_conditions or "Standard terms apply"),
                                "max_redemptions": 100,
                            },
                            "position": 1000,
                        })
            except Exception as err:
                self.error = "Step 5 (promotions): " + str(err)

        # 6. Staff
        try:
            t_staff = await self.table("staff_members")
            if t_staff is not None:
                existing_staff = await workpeg.get_rows(t_staff["uuid"], limit=20)
                if len(existing_staff) == 0:
                    staff_entries = [
                        {"staff_member_id": "STAFF-OWNER-01", "name": str(self.staff_owner_name or "Hotel Owner"), "email": str(self.staff_owner_email or ""), "role": "owner", "status": "active"},
                        {"staff_member_id": "STAFF-GM-01", "name": str(self.staff_gm_name or "General Manager"), "email": str(self.staff_gm_email or ""), "role": "manager", "status": "active"},
                        {"staff_member_id": "STAFF-FD-01", "name": str(self.staff_frontdesk_name or "Front Desk"), "email": str(self.staff_frontdesk_email or ""), "role": "front_desk", "status": "active"},
                        {"staff_member_id": "STAFF-HK-01", "name": str(self.staff_housekeeping_name or "Housekeeping"), "email": str(self.staff_housekeeping_email or ""), "role": "housekeeping", "status": "active"},
                        {"staff_member_id": "STAFF-ENG-01", "name": str(self.staff_maintenance_name or "Maintenance"), "email": str(self.staff_maintenance_email or ""), "role": "maintenance", "status": "active"},
                    ]
                    st_pos = 1000
                    for s in staff_entries:
                        s["created_at"] = now
                        s["updated_at"] = now
                        await workpeg.add_row(t_staff["uuid"], {
                            "data": s,
                            "position": st_pos,
                        })
                        st_pos += 1000
        except Exception as err:
            self.error = "Step 6 (staff): " + str(err)

        # 7. Mark profile complete + progress done
        try:
            t_profile = await self.table("hotel_profile")
            profile_data = {
                "hotel_name": str(self.hotel_name or "").strip(),
                "address": str(self.hotel_address or "").strip(),
                "city": str(self.city_location or "").strip(),
                "phone": str(self.contact_phone or "").strip(),
                "email": str(self.contact_email or "").strip(),
                "description": str(self.hotel_description or "").strip(),
                "checkin_time": str(self.check_in_time or "14:00").strip(),
                "checkout_time": str(self.check_out_time or "11:00").strip(),
                "access_method": str(self.access_method or "digital_pass"),
                "marketplace_listed": True if self.list_on_marketplace else False,
                "onboarding_complete": True,
                "updated_at": now,
            }
            if t_profile is not None:
                saved_prof = False
                if self.profile_row_id != "":
                    try:
                        await workpeg.update_row(t_profile["uuid"], self.profile_row_id, {
                            "data": profile_data,
                        })
                        saved_prof = True
                    except Exception:
                        saved_prof = False
                if not saved_prof:
                    try:
                        await workpeg.add_row(t_profile["uuid"], {
                            "data": profile_data,
                            "position": 1000,
                        })
                        saved_prof = True
                    except Exception as err:
                        self.error = "Step 7 (profile): " + str(err)

            t_progress = await self.table("onboarding_progress")
            if t_progress is not None:
                done = {"step": 7, "status": "complete", "updated_at": now}
                saved_done = False
                if self.progress_row_id != "":
                    try:
                        await workpeg.update_row(t_progress["uuid"], self.progress_row_id, {"data": done})
                        saved_done = True
                    except Exception:
                        saved_done = False
                if not saved_done:
                    try:
                        await workpeg.add_row(t_progress["uuid"], {"data": done, "position": 1000})
                    except Exception as err:
                        self.error = "Step 7 (progress): " + str(err)
        except Exception as err:
            self.error = "Step 7: " + str(err)

        if self.error == "":
            toast("Hotel launched — opening your dashboard")
            self.already = True
            navigate(biz_url("/"))
        else:
            toast("Launch completed with notices", kind="warning")
        self.busy = False

    # ── Rendering ──────────────────────────────────────────────────────
    def header(self):
        if self.already:
            return PageHeader(
                "Hotel Setup",
                "This property is already live. You can reopen settings or go to the dashboard.",
                Button("Open Dashboard", variant="primary", icon="layout-grid",
                       on_click=self.open_dashboard),
            )
        return PageHeader(
            "Set up your hotel",
            "Seven steps. All PegPower modules activate automatically — no technical choices.",
            Tag("Setup required", tone="accent", dot=True),
        )

    def error_banner(self):
        if self.error == "":
            return Text("")
        return Container(
            Row(
                Icon("alert-triangle", size=20, weight="thin"),
                Column(
                    Text("Setup Notice", variant="subtitle"),
                    Text(self.error, variant="muted"),
                    gap=2,
                ),
                Spacer(),
                Button("Dismiss", variant="ghost-gray", icon="x", on_click=self.dismiss_error),
                align="center", gap=12,
            ),
            variant="card", padding=14,
            style={"border-left": "4px solid var(--pg-danger, #ef4444)"},
        )

    def build(self):
        return Padding(
            Column(
                self.header(),
                self.stepper_bar(),
                self.error_banner(),
                self.body(),
                gap=24,
            ),
            all=24,
        )

    def stepper_bar(self):
        return Container(
            Wrap(
                self.step_chip(1, "Profile"),
                self.step_chip(2, "Rooms"),
                self.step_chip(3, "Services"),
                self.step_chip(4, "Marketplace"),
                self.step_chip(5, "Access"),
                self.step_chip(6, "Team"),
                self.step_chip(7, "Launch"),
                spacing=8, run_spacing=8,
            ),
            variant="card", padding=12,
        )

    def step_chip(self, num, label):
        if self.step == num:
            return Button(str(num) + ". " + label, variant="primary", size="sm",
                          on_click=lambda: self.jump_step(num))
        elif self.step > num:
            return Button(str(num) + ". " + label, variant="outline-gray", size="sm",
                          icon="circle-check", on_click=lambda: self.jump_step(num))
        return Button(str(num) + ". " + label, variant="outline-gray", size="sm",
                      on_click=lambda: self.jump_step(num))

    def nav_row(self, next_label):
        if self.busy:
            return Row(
                Button("Back", variant="outline-gray", disabled=True),
                Spacer(),
                Button("Saving…", variant="primary", disabled=True),
                align="center",
            )
        if self.step <= 1:
            return Row(
                Button("Back", variant="outline-gray", disabled=True),
                Spacer(),
                Button(next_label, variant="primary", icon="arrow-right",
                       on_click=self.go_next),
                align="center",
            )
        return Row(
            Button("Back", variant="outline-gray", on_click=self.go_prev),
            Spacer(),
            Button(next_label, variant="primary", icon="arrow-right",
                   on_click=self.go_next),
            align="center",
        )

    def body(self):
        if self.loading:
            return LoadingState("Checking hotel workspace setup...")
        if self.already and not self.reviewing and self.step == 1 and not self.busy:
            return Container(
                Column(
                    Row(
                        Icon("circle-check", size=20, weight="thin"),
                        Text("Hotel already onboarded", variant="title"),
                        gap=8, align="center",
                    ),
                    Text(
                        "This workspace already has a completed hotel profile, "
                        "rooms, staff roles, and the four standard modules.",
                        variant="muted",
                    ),
                    Row(
                        Button("Open Hotel Dashboard", variant="primary",
                               icon="layout-grid", on_click=self.open_dashboard),
                        Button("Walk through 7-step setup", variant="outline-gray",
                               icon="settings", on_click=self.start_walkthrough),
                        gap=12, align="center",
                    ),
                    gap=16,
                ),
                variant="card", padding=24,
            )
        if self.step == 1:
            return self.render_step_1()
        elif self.step == 2:
            return self.render_step_2()
        elif self.step == 3:
            return self.render_step_3()
        elif self.step == 4:
            return self.render_step_4()
        elif self.step == 5:
            return self.render_step_5()
        elif self.step == 6:
            return self.render_step_6()
        return self.render_step_7()

    def render_step_1(self):
        return Container(
            Column(
                Text("Step 1 · Hotel profile", variant="title"),
                Text("Property identity, location, contact and check-in policy.", variant="muted"),
                Divider(),
                Row(
                    Expanded(Input(
                        TextInput(value=self.hotel_name, on_change=self.set_hotel_name,
                                  placeholder="The Grand Azure Hotel"),
                        label="Hotel name",
                    )),
                    Expanded(Input(
                        TextInput(value=self.contact_email, on_change=self.set_contact_email,
                                  placeholder="frontdesk@hotel.com", type="email"),
                        label="Front desk email",
                    )),
                    gap=16,
                ),
                Row(
                    Expanded(Input(
                        TextInput(value=self.hotel_address, on_change=self.set_hotel_address,
                                  placeholder="Street address"),
                        label="Street address",
                    )),
                    Expanded(Input(
                        TextInput(value=self.city_location, on_change=self.set_city_location,
                                  placeholder="City, neighbourhood"),
                        label="City & location",
                    )),
                    gap=16,
                ),
                Row(
                    Expanded(Input(
                        TextInput(value=self.contact_phone, on_change=self.set_contact_phone,
                                  placeholder="+234 …"),
                        label="Contact phone",
                    )),
                    Expanded(Input(
                        TextInput(value=self.check_in_time, on_change=self.set_check_in_time,
                                  placeholder="14:00"),
                        label="Check-in time",
                    )),
                    Expanded(Input(
                        TextInput(value=self.check_out_time, on_change=self.set_check_out_time,
                                  placeholder="11:00"),
                        label="Check-out time",
                    )),
                    gap=16,
                ),
                Input(
                    TextInput(value=self.hotel_description, on_change=self.set_hotel_description,
                              placeholder="A short description guests will see"),
                    label="Property description",
                ),
                Divider(),
                self.nav_row("Save & continue to rooms"),
                gap=16,
            ),
            variant="card", padding=24,
        )

    def render_step_2(self):
        return Container(
            Column(
                Text("Step 2 · Rooms & inventory", variant="title"),
                Text("Room types, nightly rates (₦), and the rooms guests can book.", variant="muted"),
                Divider(),
                self.room_editor("101", self.room_101_name, self.set_room_101_name,
                                 self.room_101_type, self.set_room_101_type,
                                 self.room_101_rate, self.set_room_101_rate),
                Divider(),
                self.room_editor("102", self.room_102_name, self.set_room_102_name,
                                 self.room_102_type, self.set_room_102_type,
                                 self.room_102_rate, self.set_room_102_rate),
                Divider(),
                self.room_editor("201", self.room_201_name, self.set_room_201_name,
                                 self.room_201_type, self.set_room_201_type,
                                 self.room_201_rate, self.set_room_201_rate),
                Divider(),
                self.room_editor("204 · IoT", self.room_204_name, self.set_room_204_name,
                                 self.room_204_type, self.set_room_204_type,
                                 self.room_204_rate, self.set_room_204_rate),
                self.custom_room_section(),
                Divider(),
                self.nav_row("Save & continue to services"),
                gap=16,
            ),
            variant="card", padding=24,
        )

    def room_editor(self, code, name, set_name, rtype, set_type, rate, set_rate):
        return Column(
            Text("Room " + code, weight="semibold"),
            Row(
                Expanded(Input(TextInput(value=name, on_change=set_name), label="Display name")),
                Expanded(Input(TextInput(value=rtype, on_change=set_type), label="Room type")),
                Expanded(Input(TextInput(value=rate, on_change=set_rate), label="Nightly rate (₦)")),
                gap=12,
            ),
            gap=8,
        )

    def custom_room_section(self):
        if self.custom_room_active:
            return Column(
                Divider(),
                self.room_editor(
                    self.custom_room_code,
                    self.custom_room_name, self.set_custom_room_name,
                    self.custom_room_type, self.set_custom_room_type,
                    self.custom_room_rate, self.set_custom_room_rate,
                ),
                gap=0,
            )
        return Row(
            Button("Add another room", variant="outline-gray", icon="plus",
                   on_click=self.add_custom_room),
            align="center",
        )

    def render_step_3(self):
        return Container(
            Column(
                Text("Step 3 · Hotel services", variant="title"),
                Text("Housekeeping, room service, maintenance and other guest offerings.", variant="muted"),
                Divider(),
                Row(
                    Expanded(Checkbox(checked=self.srv_room_service, on_change=self.toggle_room_service, label="Room service")),
                    Expanded(Checkbox(checked=self.srv_housekeeping, on_change=self.toggle_housekeeping, label="Housekeeping")),
                    gap=20,
                ),
                Row(
                    Expanded(Checkbox(checked=self.srv_maintenance, on_change=self.toggle_maintenance, label="Maintenance")),
                    Expanded(Checkbox(checked=self.srv_laundry, on_change=self.toggle_laundry, label="Laundry")),
                    gap=20,
                ),
                Row(
                    Expanded(Checkbox(checked=self.srv_restaurant, on_change=self.toggle_restaurant, label="Restaurant / breakfast")),
                    Expanded(Checkbox(checked=self.srv_concierge, on_change=self.toggle_concierge, label="Concierge")),
                    gap=20,
                ),
                Divider(),
                Row(
                    Expanded(Input(TextInput(value=self.breakfast_hours, on_change=self.set_breakfast_hours), label="Breakfast hours")),
                    Expanded(Input(TextInput(value=self.support_phone, on_change=self.set_support_phone), label="Operations desk phone")),
                    gap=16,
                ),
                Divider(),
                self.nav_row("Save & continue to marketplace"),
                gap=16,
            ),
            variant="card", padding=24,
        )

    def render_step_4(self):
        return Container(
            Column(
                Text("Step 4 · Marketplace & promotions", variant="title"),
                Text("List the hotel for guest discovery and optional promotional rates.", variant="muted"),
                Divider(),
                Checkbox(checked=self.list_on_marketplace, on_change=self.toggle_marketplace,
                         label="List this hotel on the PegPower marketplace"),
                Checkbox(checked=self.enable_promotions, on_change=self.toggle_promotions,
                         label="Offer a promotional discount"),
                Divider(),
                Row(
                    Expanded(Input(TextInput(value=self.promo_name, on_change=self.set_promo_name), label="Promotion name")),
                    Expanded(Input(TextInput(value=self.promo_discount_pct, on_change=self.set_promo_discount_pct), label="Discount %")),
                    gap=16,
                ),
                Row(
                    Expanded(Input(TextInput(value=self.promo_days, on_change=self.set_promo_days), label="Valid days / window")),
                    Expanded(Input(TextInput(value=self.promo_conditions, on_change=self.set_promo_conditions), label="Terms")),
                    gap=16,
                ),
                Divider(),
                self.nav_row("Save & continue to access"),
                gap=16,
            ),
            variant="card", padding=24,
        )

    def access_btn(self, method, label, icon, handler):
        if self.access_method == method:
            return Button(label, variant="primary", icon=icon, on_click=handler)
        return Button(label, variant="outline-gray", icon=icon, on_click=handler)

    def render_step_5(self):
        return Container(
            Column(
                Text("Step 5 · Room access", variant="title"),
                Text("How guests enter rooms, and which controller is linked (demo twin labelled).", variant="muted"),
                Divider(),
                Row(
                    self.access_btn("digital_pass", "Digital guest pass", "id-badge", self.set_access_digital),
                    self.access_btn("qr_code", "QR credentials", "qrcode", self.set_access_qr),
                    self.access_btn("traditional_keys", "Keycard / keys", "key", self.set_access_keys),
                    self.access_btn("rfid_nfc", "RFID / NFC", "bolt", self.set_access_rfid),
                    gap=12, align="center",
                ),
                Divider(),
                Input(
                    TextInput(value=self.primary_device_code, on_change=self.set_primary_device_code),
                    label="Primary RoomPower device code",
                    hint="AZ3166 digital twin for demos — labelled as simulated on RoomPower screens",
                ),
                Divider(),
                self.nav_row("Save & continue to team"),
                gap=16,
            ),
            variant="card", padding=24,
        )

    def staff_editor(self, role_label, name, set_name, email, set_email, role_id):
        return Column(
            Text(role_label + " · " + role_id, weight="semibold"),
            Row(
                Expanded(Input(TextInput(value=name, on_change=set_name, placeholder="Full name"), label="Name")),
                Expanded(Input(TextInput(value=email, on_change=set_email, placeholder="work@hotel.com", type="email"), label="Work email")),
                gap=12,
            ),
            gap=8,
        )

    def render_step_6(self):
        return Container(
            Column(
                Text("Step 6 · Staff invitations", variant="title"),
                Text("Invite your team and assign hotel roles. Access is enforced by role.", variant="muted"),
                Divider(),
                self.staff_editor("Hotel owner", self.staff_owner_name, self.set_staff_owner_name,
                                  self.staff_owner_email, self.set_staff_owner_email, "owner"),
                Divider(),
                self.staff_editor("General manager", self.staff_gm_name, self.set_staff_gm_name,
                                  self.staff_gm_email, self.set_staff_gm_email, "manager"),
                Divider(),
                self.staff_editor("Front desk", self.staff_frontdesk_name, self.set_staff_frontdesk_name,
                                  self.staff_frontdesk_email, self.set_staff_frontdesk_email, "front_desk"),
                Divider(),
                self.staff_editor("Housekeeping", self.staff_housekeeping_name, self.set_staff_housekeeping_name,
                                  self.staff_housekeeping_email, self.set_staff_housekeeping_email, "housekeeping"),
                Divider(),
                self.staff_editor("Maintenance", self.staff_maintenance_name, self.set_staff_maintenance_name,
                                  self.staff_maintenance_email, self.set_staff_maintenance_email, "maintenance"),
                Divider(),
                self.nav_row("Save & review"),
                gap=16,
            ),
            variant="card", padding=24,
        )

    def launch_action(self):
        if self.busy:
            return Button("Launching…", variant="primary", disabled=True)
        return Button(
            "Launch hotel & open dashboard",
            variant="primary",
            icon="circle-check",
            on_click=self.launch_hotel,
        )

    def review_rooms_fact(self):
        if self.custom_room_active:
            return FactRow("Rooms ready", "5 rooms with nightly rates")
        return FactRow("Rooms ready", "4 rooms with nightly rates")

    def review_market_fact(self):
        if self.list_on_marketplace:
            return FactRow("Marketplace", "Listed")
        return FactRow("Marketplace", "Not listed")

    def render_step_7(self):
        return Container(
            Column(
                Text("Step 7 · Review & launch", variant="title"),
                Text(
                    "Confirm details. Launch provisions all four modules, rooms, "
                    "services, devices and staff — then opens your hotel dashboard.",
                    variant="muted",
                ),
                Divider(),
                FactRow("Property", self.hotel_name or "—"),
                FactRow("Location", (self.city_location or "—") + " · " + (self.hotel_address or "")),
                FactRow("Check-in / out", (self.check_in_time or "14:00") + " / " + (self.check_out_time or "11:00")),
                self.review_rooms_fact(),
                FactRow("Modules", "Commerce · QuickPass · Guest Hub · RoomPower (automatic)"),
                FactRow("Access", self.access_method + " · device " + (self.primary_device_code or "—")),
                self.review_market_fact(),
                FactRow("Team", "Owner, GM, front desk, housekeeping, maintenance"),
                Divider(),
                Row(
                    Button("Back", variant="outline-gray", on_click=self.go_prev),
                    Spacer(),
                    self.launch_action(),
                    align="center",
                ),
                gap=16,
            ),
            variant="card", padding=24,
        )
