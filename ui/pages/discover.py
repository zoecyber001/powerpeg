"""Guest experience: the Stays marketplace.

This is the public, guest-facing half of PegPower. A visitor browses
hospitality businesses (hotels, suites, shortlets, resorts) with photos,
filters and live offers, opens one, and books it. Staff never see this
page; guests never see the operations rail.

Data lives in one `listings` table in the platform business, seeded on
first visit with a set of demo properties. Each listing carries its
photos, city, rating, nightly rate, discount and whether the property
requires ID verification at check-in.
"""
from workpeg.ui import (
    App,
    State,
    Padding,
    Column,
    Row,
    Container,
    Expanded,
    Text,
    Button,
    Icon,
    Image,
    GridView,
    Chip,
    Tag,
    Spacer,
    Divider,
    Input,
    TextInput,
    Select,
    Wrap,
    Progress,
    toast,
    store,
    workpeg,
    navigate,
    biz_url,
    set_title,
    location,
    dates,
)

from components import EmptyState, ErrorState, LoadingState

ORANGE = "#f2660b"
INK = "#1f1b18"
MUTED = "#7a7268"
BORDER = "#ece6de"



class DiscoverPage(App):
    """The marketplace home: hero, filters, offers and the property grid."""

    loading = State(True)
    error = State("")
    listings = State([])
    shown = State([])
    visible = State(9)
    deals = State([])
    city_options = State(["All cities"])
    query = State("")
    city = State("All cities")
    kind = State("All")

    def dedupe(self, stays):
        seen = []
        out = []
        for stay in stays:
            if stay["id"] not in seen:
                seen.append(stay["id"])
                out.append(stay)
        return out

    async def prune(self, table_uuid, rows):
        """Delete duplicate listing rows left by a double seed, keep the first."""
        seen = []
        for row in rows:
            data = row.get("data") or {}
            key = str(data.get("listing_id") or "")
            if key in seen:
                try:
                    await workpeg.delete_row(table_uuid, row["uuid"])
                except Exception:
                    pass
            else:
                seen.append(key)

    async def on_mount(self):
        set_title("Discover stays")
        if store.stay_cache is not None:
            # Paint the listings this session already built, then refresh.
            self.listings = store.stay_cache
            self.apply_filters()
            self.loading = False
        await self.refresh()

    def remember(self):
        store.stay_cache = self.listings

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
        """This business's table with that name, created if absent."""
        defs = {}
        defs["listings"] = [
            {"id": "listing_id", "name": "listing_id", "type": "text", "position": 1000, "required": True},
            {"id": "name", "name": "name", "type": "text", "position": 2000, "required": True},
            {"id": "kind", "name": "kind", "type": "text", "position": 3000},
            {"id": "city", "name": "city", "type": "text", "position": 4000},
            {"id": "area", "name": "area", "type": "text", "position": 5000},
            {"id": "rating", "name": "rating", "type": "number", "position": 6000},
            {"id": "reviews", "name": "reviews", "type": "number", "position": 7000},
            {"id": "price", "name": "price", "type": "number", "position": 8000},
            {"id": "old_price", "name": "old_price", "type": "number", "position": 9000},
            {"id": "photo", "name": "photo", "type": "text", "position": 10000},
            {"id": "photo2", "name": "photo2", "type": "text", "position": 11000},
            {"id": "pitch", "name": "pitch", "type": "text", "position": 12000},
            {"id": "amenities", "name": "amenities", "type": "text", "position": 13000},
            {"id": "badge", "name": "badge", "type": "text", "position": 14000},
            {"id": "requires_id", "name": "requires_id", "type": "boolean", "position": 15000},
            {"id": "available", "name": "available", "type": "number", "position": 16000},
        ]
        try:
            # Filtered by namespace first: one exact call, and it cannot miss
            # a table that the unfiltered list left on a later page.
            for t in await workpeg.get_tables(name):
                if t.get("name") == name or t.get("namespace") == name:
                    store.tables[str(store.business) + ":" + name] = t
                    return t
        except Exception:
            pass
        try:
            for t in await workpeg.get_tables():
                store.tables[str(store.business) + ":" + str(t.get("name"))] = t
                if t.get("namespace"):
                    store.tables[str(store.business) + ":" + str(t.get("namespace"))] = t
                if t.get("name") == name or t.get("namespace") == name:
                    return t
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

    async def room_listings(self):
        """The marketplace without a listings table: this hotel's own rooms.

        A business whose listings table could not be found or created still
        has rooms, and a guest should see them rather than an error panel.
        Occupied rooms read as unavailable, so they stay off the grid.
        """
        rooms_table = await self.table("rooms")
        if rooms_table is None:
            return []
        hotel_name = "This hotel"
        city = ""
        profile_table = await self.table("hotel_profile")
        if profile_table is not None:
            found = await self.read_rows(profile_table["uuid"], 1)
            if len(found) > 0:
                pdata = found[0].get("data") or {}
                hotel_name = str(pdata.get("hotel_name") or hotel_name)
                city = str(pdata.get("city") or "")
        out = []
        for row in await self.read_rows(rooms_table["uuid"], 200):
            room = row.get("data") or {}
            code = str(room.get("room_code") or "")
            available = str(room.get("status") or "") == "available"
            if code != "":
                out.append({"uuid": row.get("uuid"), "data": {
                    "listing_id": "ROOM-" + code,
                    "name": str(room.get("display_name") or room.get("room_type") or "Room " + code),
                    "kind": "Hotel",
                    "city": city,
                    "area": str(room.get("area") or ""),
                    "rating": self.number(room.get("star_rating")) or 5,
                    "reviews": 0,
                    "price": self.number(room.get("rate")),
                    "old_price": 0,
                    "pitch": hotel_name + " \u00b7 " + str(room.get("room_type") or "Room"),
                    "amenities": "Wi-Fi, AC, Smart lock",
                    "badge": "Direct" if available else "",
                    "requires_id": True,
                    "available": 1 if available else 0,
                }})
        return out

    async def load(self):
        await self._load(False)

    async def refresh(self):
        """Reload without the spinner, keeping what is already on screen."""
        await self._load(True)

    async def _load(self, quiet):
        store.rows = {}
        if not quiet:
            self.loading = True
        self.error = ""
        try:
            table = await self.table("listings")
            if table is None:
                # No listings table (not created yet, or creation refused):
                # show the hotel's own rooms instead of a dead page.
                self.listings = self.dedupe(self.live(self.normalise(await self.room_listings())))
                self.apply_filters()
                if len(self.listings) == 0:
                    self.error = "The marketplace has no listings table yet."
                self.remember()
                self.loading = False
                return
            rows = await self.read_rows(table["uuid"], 200)
            if len(rows) == 0 and not quiet:
                await self.seed(table["uuid"])
                store.rows = {}
                rows = await self.read_rows(table["uuid"], 200)
            if not quiet:
                # Bootstrap work, not live data: seeding the demo set, the
                # restaurant/service/marina rows and the room mirror are all
                # write-heavy. A revisit only re-reads the listings, so a
                # cached page costs one request instead of two dozen.
                rows = await self.ensure_restaurants(table["uuid"], rows)
                rows = await self.ensure_services(table["uuid"], rows)
                try:
                    rows = await self.ensure_marina(table["uuid"], rows)
                except Exception:
                    rows = rows
                try:
                    rows = await self.sync_hotel_rooms(table["uuid"], rows)
                except Exception:
                    rows = rows
                for row in rows:
                    data = row.get("data") or {}
                    if data.get("name") == "The Marina Grand":
                        data["name"] = "Villa Monument Hotel"
                        store.rows = {}
                        await workpeg.update_row(table["uuid"], row["uuid"], {
                            "data": data,
                        })
                await self.prune(table["uuid"], rows)
            self.listings = self.dedupe(self.live(self.normalise(rows)))
            self.apply_filters()
            self.remember()
        except Exception as e:
            # A quiet refresh keeps the listings already on screen.
            if not quiet:
                self.listings = []
                self.error = str(e) or "The marketplace could not be read."
        self.loading = False

    async def seed(self, table_uuid):
        """A fresh platform seeds a set of demo properties once."""
        rows = []
        rows.append({"listing_id": "LAG-MARINA", "name": "Villa Monument Hotel", "kind": "Hotel",
                     "city": "Lagos", "area": "Victoria Island", "rating": 4.9, "reviews": 812,
                     "price": 240000.0, "old_price": 300000.0, "photo": "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1200&q=80",
                     "photo2": "https://images.unsplash.com/photo-1551882547-ff40c63fe5fa?auto=format&fit=crop&w=1200&q=80", "pitch": "Skyline suites, a rooftop pool and a five-minute walk to the marina.",
                     "amenities": "Pool, Gym, Breakfast, Wi-Fi, Parking", "badge": "Guest favourite",
                     "requires_id": True, "available": 6})
        rows.append({"listing_id": "LEK-OCEAN", "name": "Ocean View Deluxe", "kind": "Resort",
                     "city": "Lagos", "area": "Lekki Phase 1", "rating": 4.8, "reviews": 540,
                     "price": 185000.0, "old_price": 220000.0, "photo": "https://images.unsplash.com/photo-1582719478250-c89cae4dc85b?auto=format&fit=crop&w=1200&q=80",
                     "photo2": "https://images.unsplash.com/photo-1540541338287-41700207dee6?auto=format&fit=crop&w=1200&q=80", "pitch": "Sea-facing rooms with a private beach club and late check-out.",
                     "amenities": "Beach, Pool, Spa, Restaurant, Wi-Fi", "badge": "20% off",
                     "requires_id": True, "available": 4})
        rows.append({"listing_id": "IKJ-SUITE", "name": "Ikeja Executive Suites", "kind": "Suite",
                     "city": "Lagos", "area": "Ikeja GRA", "rating": 4.6, "reviews": 233,
                     "price": 95000.0, "old_price": 0.0, "photo": "https://images.unsplash.com/photo-1611892440504-42a792e24d32?auto=format&fit=crop&w=1200&q=80",
                     "photo2": "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=1200&q=80", "pitch": "Quiet, work-ready suites near the airport with fast fibre.",
                     "amenities": "Workspace, Breakfast, Airport shuttle, Wi-Fi", "badge": "",
                     "requires_id": False, "available": 9})
        rows.append({"listing_id": "ABJ-CITY", "name": "City Centre Hotel", "kind": "Hotel",
                     "city": "Abuja", "area": "Wuse 2", "rating": 4.7, "reviews": 401,
                     "price": 130000.0, "old_price": 160000.0, "photo": "https://images.unsplash.com/photo-1445019980597-93fa8acb246c?auto=format&fit=crop&w=1200&q=80",
                     "photo2": "https://images.unsplash.com/photo-1551882547-ff40c63fe5fa?auto=format&fit=crop&w=1200&q=80", "pitch": "A calm business hotel in the heart of the capital.",
                     "amenities": "Conference, Gym, Restaurant, Wi-Fi", "badge": "19% off",
                     "requires_id": True, "available": 5})
        rows.append({"listing_id": "ABJ-VILLA", "name": "Asokoro Garden Villa", "kind": "Shortlet",
                     "city": "Abuja", "area": "Asokoro", "rating": 4.9, "reviews": 96,
                     "price": 320000.0, "old_price": 0.0, "photo": "https://images.unsplash.com/photo-1580587771525-78b9dba3b914?auto=format&fit=crop&w=1200&q=80",
                     "photo2": "https://images.unsplash.com/photo-1520250497591-112f2f40a3f4?auto=format&fit=crop&w=1200&q=80", "pitch": "A private four-bedroom villa with a garden and a chef on request.",
                     "amenities": "Private pool, Chef, Garden, Parking", "badge": "New",
                     "requires_id": True, "available": 1})
        rows.append({"listing_id": "PH-POOL", "name": "Port Harcourt Palm Resort", "kind": "Resort",
                     "city": "Port Harcourt", "area": "GRA Phase 2", "rating": 4.5, "reviews": 187,
                     "price": 110000.0, "old_price": 140000.0, "photo": "https://images.unsplash.com/photo-1571003123894-1f0594d2b5d9?auto=format&fit=crop&w=1200&q=80",
                     "photo2": "https://images.unsplash.com/photo-1520250497591-112f2f40a3f4?auto=format&fit=crop&w=1200&q=80", "pitch": "Palm-lined pools and family rooms, ten minutes from the airport.",
                     "amenities": "Pool, Kids club, Restaurant, Wi-Fi", "badge": "21% off",
                     "requires_id": False, "available": 7})
        rows.append({"listing_id": "LAG-GARDEN", "name": "Lekki Garden Retreat", "kind": "Shortlet",
                     "city": "Lagos", "area": "Lekki Phase 2", "rating": 4.4, "reviews": 74,
                     "price": 78000.0, "old_price": 0.0, "photo": "https://images.unsplash.com/photo-1520250497591-112f2f40a3f4?auto=format&fit=crop&w=1200&q=80",
                     "photo2": "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=1200&q=80", "pitch": "A tucked-away garden shortlet for a quiet week.",
                     "amenities": "Garden, Kitchen, Wi-Fi, Parking", "badge": "",
                     "requires_id": True, "available": 3})
        rows.append({"listing_id": "ABJ-ROOM", "name": "Maitama Boutique Rooms", "kind": "Hotel",
                     "city": "Abuja", "area": "Maitama", "rating": 4.8, "reviews": 318,
                     "price": 155000.0, "old_price": 190000.0, "photo": "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=1200&q=80",
                     "photo2": "https://images.unsplash.com/photo-1611892440504-42a792e24d32?auto=format&fit=crop&w=1200&q=80", "pitch": "Twelve rooms, a courtyard and genuinely good coffee.",
                     "amenities": "Breakfast, Courtyard, Wi-Fi", "badge": "18% off",
                     "requires_id": True, "available": 2})
        position = 1000
        for row in rows:
            store.rows = {}
            await workpeg.add_row(table_uuid, {"data": row, "position": position})
            position = position + 1000

    async def ensure_marina(self, table_uuid, rows):
        """Villa Monument's own listing must be up on every visit.

        The demo seed only ran on an empty marketplace, so a business seeded
        before the hotel existed had no listing to open — the card 404'd.
        This adds the one canonical row back whenever it is missing.
        """
        for row in rows:
            data = row.get("data") or {}
            if data.get("listing_id") == "LAG-MARINA":
                return rows
        store.rows = {}
        await workpeg.add_row(table_uuid, {
            "data": {
                "listing_id": "LAG-MARINA",
                "name": "Villa Monument Hotel",
                "kind": "Hotel",
                "city": "Lagos",
                "area": "Victoria Island",
                "rating": 4.9,
                "reviews": 812,
                "price": 240000.0,
                "old_price": 300000.0,
                "photo": "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1200&q=80",
                "photo2": "https://images.unsplash.com/photo-1551882547-ff40c63fe5fa?auto=format&fit=crop&w=1200&q=80",
                "pitch": "Skyline suites, a rooftop pool and a five-minute walk to the marina.",
                "amenities": "Pool, Gym, Breakfast, Wi-Fi, Parking",
                "badge": "Guest favourite",
                "requires_id": True,
                "available": 6,
            },
            "position": 500,
        })
        return await self.read_rows(table_uuid, 200)

    async def ensure_restaurants(self, table_uuid, rows):
        """Add a dining section once, for marketplaces seeded without it."""
        has_dining = False
        for row in rows:
            data = row.get("data") or {}
            if data.get("kind") == "Restaurant":
                has_dining = True
        if has_dining:
            return rows
        extras = []
        extras.append({"listing_id": "LAG-TIDES", "name": "Tides Rooftop",
                       "kind": "Restaurant", "city": "Lagos", "area": "Victoria Island",
                       "rating": 4.8, "reviews": 612, "price": 42000.0,
                       "old_price": 0.0,
                       "photo": "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=1200&q=80",
                       "photo2": "https://images.unsplash.com/photo-1414235077428-338989a2e8c0?auto=format&fit=crop&w=1200&q=80",
                       "pitch": "Rooftop seafood and cocktails above the marina.",
                       "amenities": "Rooftop, Seafood, Cocktails, Wi-Fi",
                       "badge": "Chef's table", "requires_id": False, "available": 20})
        extras.append({"listing_id": "LEK-SALT", "name": "Salt & Palm",
                       "kind": "Restaurant", "city": "Lagos", "area": "Lekki Phase 1",
                       "rating": 4.6, "reviews": 289, "price": 28000.0,
                       "old_price": 35000.0,
                       "photo": "https://images.unsplash.com/photo-1552566626-52f8b828add9?auto=format&fit=crop&w=1200&q=80",
                       "photo2": "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=1200&q=80",
                       "pitch": "Beachfront grill with a long cocktail list.",
                       "amenities": "Beachfront, Grill, Cocktails",
                       "badge": "20% off", "requires_id": False, "available": 14})
        extras.append({"listing_id": "ABJ-EMBER", "name": "Ember Dining Room",
                       "kind": "Restaurant", "city": "Abuja", "area": "Maitama",
                       "rating": 4.7, "reviews": 198, "price": 35000.0,
                       "old_price": 0.0,
                       "photo": "https://images.unsplash.com/photo-1414235077428-338989a2e8c0?auto=format&fit=crop&w=1200&q=80",
                       "photo2": "https://images.unsplash.com/photo-1552566626-52f8b828add9?auto=format&fit=crop&w=1200&q=80",
                       "pitch": "A quiet dining room with a serious wine list.",
                       "amenities": "Fine dining, Wine, Private room",
                       "badge": "New", "requires_id": False, "available": 10})
        position = 20000
        for item in extras:
            store.rows = {}
            await workpeg.add_row(table_uuid, {"data": item,
                                               "position": position})
            position = position + 1000
        store.rows = {}
        return await self.read_rows(table_uuid, 200)

    async def ensure_services(self, table_uuid, rows):
        """Barbers and spa, added once to a marketplace that has none."""
        has_services = False
        for row in rows:
            data = row.get("data") or {}
            if data.get("kind") == "Barber":
                has_services = True
            if data.get("kind") == "Spa":
                has_services = True
        if has_services:
            return rows
        extras = []
        extras.append({"listing_id": "LAG-FADE", "name": "Fade Factory",
                       "kind": "Barber", "city": "Lagos", "area": "Lekki Phase 1",
                       "rating": 4.9, "reviews": 431, "price": 12000.0,
                       "old_price": 15000.0,
                       "photo": "https://images.unsplash.com/photo-1503951914875-452162b0f3f1?auto=format&fit=crop&w=1200&q=80",
                       "photo2": "https://images.unsplash.com/photo-1560066984-138dadb4c035?auto=format&fit=crop&w=1200&q=80",
                       "pitch": "Skin fades, hot towel shaves and a walk-in chair.",
                       "amenities": "Walk-ins, Hot towel, Card, Wi-Fi",
                       "badge": "Top rated", "requires_id": False, "available": 12})
        extras.append({"listing_id": "ABJ-GROOM", "name": "The Grooming Room",
                       "kind": "Barber", "city": "Abuja", "area": "Wuse 2",
                       "rating": 4.7, "reviews": 206, "price": 9000.0,
                       "old_price": 0.0,
                       "photo": "https://images.unsplash.com/photo-1560066984-138dadb4c035?auto=format&fit=crop&w=1200&q=80",
                       "photo2": "https://images.unsplash.com/photo-1503951914875-452162b0f3f1?auto=format&fit=crop&w=1200&q=80",
                       "pitch": "Beard sculpting and classic cuts by appointment.",
                       "amenities": "Appointments, Beard trim, Card",
                       "badge": "", "requires_id": False, "available": 8})
        extras.append({"listing_id": "LAG-SERENE", "name": "Serene Day Spa",
                       "kind": "Spa", "city": "Lagos", "area": "Ikoyi",
                       "rating": 4.8, "reviews": 167, "price": 45000.0,
                       "old_price": 55000.0,
                       "photo": "https://images.unsplash.com/photo-1540555700478-4be289fbecef?auto=format&fit=crop&w=1200&q=80",
                       "photo2": "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=1200&q=80",
                       "pitch": "Massage, steam and a quiet pool for the afternoon.",
                       "amenities": "Massage, Steam, Pool, Robes",
                       "badge": "18% off", "requires_id": False, "available": 6})
        position = 30000
        for item in extras:
            store.rows = {}
            await workpeg.add_row(table_uuid, {"data": item,
                                               "position": position})
            position = position + 1000
        store.rows = {}
        return await self.read_rows(table_uuid, 200)

    async def sync_hotel_rooms(self, table_uuid, rows):
        """Mirror this hotel's available rooms as bookable listings.

        A room is published while it is available and withdrawn once it is
        occupied or dirty, so the marketplace never sells a room the desk
        has already let.
        """
        rooms_table = await self.table("rooms")
        if rooms_table is None:
            return rows
        profile_city = "Victoria Island, Lagos"
        profile_name = "Villa Monument Hotel"
        profile_table = await self.table("hotel_profile")
        if profile_table is not None:
            found = await self.read_rows(profile_table["uuid"], 1)
            if len(found) > 0:
                pdata = found[0].get("data") or {}
                profile_city = pdata.get("city") or profile_city
                profile_name = pdata.get("hotel_name") or profile_name
        photos = [
            "https://images.unsplash.com/photo-1611892440504-42a792e24d32?auto=format&fit=crop&w=1200&q=80",
            "https://images.unsplash.com/photo-1582719478250-c89cae4dc85b?auto=format&fit=crop&w=1200&q=80",
            "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=1200&q=80",
            "https://images.unsplash.com/photo-1631049307264-da0ec9d70304?auto=format&fit=crop&w=1200&q=80",
            "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?auto=format&fit=crop&w=1200&q=80",
            "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1200&q=80",
        ]
        changed = False
        for room_row in await self.read_rows(rooms_table["uuid"], 200):
            room = room_row.get("data") or {}
            code = str(room.get("room_code") or "")
            if code != "":
                listing_id = "ROOM-" + code
                existing = None
                status = str(room.get("status") or "")
                for listing in rows:
                    ldata = listing.get("data") or {}
                    if ldata.get("listing_id") == listing_id:
                        existing = listing
                if status != "available" and existing is not None:
                    edata = existing.get("data") or {}
                    if edata.get("available") != 0:
                        edata["available"] = 0
                        store.rows = {}
                        await workpeg.update_row(table_uuid,
                                                 existing["uuid"], {
                                                     "data": edata,
                                                 })
                        changed = True
                if status == "available" and existing is not None:
                    edata = existing.get("data") or {}
                    if edata.get("available") == 0:
                        edata["available"] = 1
                        store.rows = {}
                        await workpeg.update_row(table_uuid,
                                                 existing["uuid"], {
                                                     "data": edata,
                                                 })
                        changed = True
                if status == "available" and existing is None:
                    idx = 0
                    for ch in code:
                        if ch >= "0" and ch <= "9":
                            idx = int(ch)
                    room_type = str(room.get("room_type") or "Room")
                    pitch = (profile_name + " · " + room_type + " in "
                             + str(room.get("area") or "the hotel"))
                    store.rows = {}
                    await workpeg.add_row(table_uuid, {
                        "data": {
                            "listing_id": listing_id,
                            "name": str(room.get("display_name") or room_type),
                            "kind": "Hotel",
                            "city": str(profile_city),
                            "area": str(room.get("area") or ""),
                            "rating": 4.9,
                            "reviews": 0,
                            "price": float(room.get("rate") or 0),
                            "old_price": 0.0,
                            "photo": photos[idx % len(photos)],
                            "photo2": photos[(idx + 3) % len(photos)],
                            "pitch": pitch,
                            "amenities": "Wi-Fi, AC, Breakfast, Smart lock",
                            "badge": "Direct",
                            "requires_id": True,
                            "available": 1,
                        },
                        "position": 40000,
                    })
                    changed = True
        if changed:
            store.rows = {}
            return await self.read_rows(table_uuid, 200)
        return rows

    def live(self, stays):
        """Drop direct room listings the desk has withdrawn."""
        out = []
        for stay in stays:
            keep = True
            if stay["id"][0:5] == "ROOM-" and stay["available"] == 0:
                keep = False
            if keep:
                out.append(stay)
        return out

    def normalise(self, rows):
        out = []
        for row in rows:
            data = row.get("data") or {}
            item = {}
            item["id"] = str(data.get("listing_id") or row.get("uuid") or "")
            item["name"] = str(data.get("name") or "Untitled stay")
            item["kind"] = str(data.get("kind") or "Hotel")
            item["city"] = str(data.get("city") or "")
            item["area"] = str(data.get("area") or "")
            item["rating"] = self.number(data.get("rating"))
            item["reviews"] = int(self.number(data.get("reviews")))
            item["price"] = self.number(data.get("price"))
            item["old_price"] = self.number(data.get("old_price"))
            item["photo"] = str(data.get("photo") or "https://images.unsplash.com/photo-1445019980597-93fa8acb246c?auto=format&fit=crop&w=1200&q=80")
            item["photo2"] = str(data.get("photo2") or "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=1200&q=80")
            item["pitch"] = str(data.get("pitch") or "")
            item["amenities"] = str(data.get("amenities") or "")
            item["badge"] = str(data.get("badge") or "")
            item["requires_id"] = self.flag(data.get("requires_id"))
            item["available"] = int(self.number(data.get("available")))
            item["discount"] = 0
            if item["old_price"] > item["price"] and item["old_price"] > 0:
                item["discount"] = int(round((item["old_price"] - item["price"]) / item["old_price"] * 100))
            out.append(item)
        return out

    def flag(self, value):
        if value:
            return True
        return False

    def number(self, value):
        if value is None:
            return 0.0
        try:
            return float(value)
        except Exception:
            return 0.0

    def money(self, value):
        n = int(round(self.number(value)))
        s = str(n)
        out = ""
        count = 0
        for i in range(len(s) - 1, -1, -1):
            out = s[i] + out
            count = count + 1
            if count % 3 == 0 and i > 0:
                out = "," + out
        return "₦" + out

    # -- filters ---------------------------------------------------------

    def set_query(self, value):
        self.query = value
        self.apply_filters()

    def set_city(self, value):
        self.city = value
        self.apply_filters()

    def set_kind(self, value):
        self.kind = value
        self.apply_filters()

    def apply_filters(self):
        self.city_options = self.cities()
        self.deals = self.offers()[0:4]
        self.shown = self.filtered()
        self.visible = 9

    def show_more(self):
        self.visible = self.visible + 9

    def rate_label(self, stay):
        if stay["kind"] == "Restaurant":
            return "per person"
        if stay["kind"] == "Barber":
            return "per cut"
        if stay["kind"] == "Spa":
            return "per session"
        return "per night"

    def discount_tag(self, stay):
        if stay["discount"] > 0:
            return Tag("-" + str(stay["discount"]) + "% off", tone="accent", dot=False)
        return Text("")

    def old_price_node(self, stay):
        if stay["old_price"] > stay["price"]:
            return Text(self.money(stay["old_price"]), variant="caption",
                        style={"text-decoration": "line-through", "opacity": "0.55"})
        return Text("")

    def cities(self):
        seen = []
        for stay in self.listings:
            if stay["city"] not in seen and stay["city"] != "":
                seen.append(stay["city"])
        return ["All cities"] + seen

    def ordered(self, stays):
        """The hotel's own rooms lead the marketplace, then the curated stays.

        Two append passes, never ``rooms + others``: the compiler emits that
        merge as JS ``+``, which stringifies both lists, so the grid iterated
        characters and every card rendered undefined.
        """
        out = []
        for stay in stays:
            if stay["id"][0:5] == "ROOM-":
                out.append(stay)
        for stay in stays:
            if stay["id"][0:5] != "ROOM-":
                out.append(stay)
        return out

    def filtered(self):
        out = []
        q = self.query.lower().strip()
        for stay in self.ordered(self.listings):
            ok = True
            if self.kind != "All" and stay["kind"] != self.kind:
                ok = False
            if self.city != "All cities" and stay["city"] != self.city:
                ok = False
            if q != "":
                blob = (stay["name"] + " " + stay["city"] + " " + stay["area"] + " " + stay["pitch"]).lower()
                if q not in blob:
                    ok = False
            if ok:
                out.append(stay)
        return out

    def offers(self):
        out = []
        for stay in self.listings:
            if stay["discount"] > 0:
                out.append(stay)
        return out

    def open_stay(self, stay_id):
        if stay_id == "" or stay_id == "undefined":
            toast("That listing has not finished loading. Try it again.")
            return
        navigate(biz_url("/stay/" + stay_id))

    # -- build -----------------------------------------------------------

    def build(self):
        if self.loading:
            return Padding(LoadingState("Finding stays near you..."), all=28)
        if self.error != "":
            return Padding(
                ErrorState(self.error, Button("Try again", variant="outline-gray",
                                              icon="refresh", on_click=self.load)),
                all=28,
            )
        return Column(
            self.hero(),
            self.filter_bar(),
            self.offers_strip(),
            self.results_head(),
            self.grid(),
            gap=26,
            align="stretch",
        )

    def hero(self):
        return Container(
            Column(
                Row(
                    Tag("Stays", tone="accent", dot=True),
                    Tag("Verified properties", tone="success", dot=True),
                    gap=8, align="center",
                ),
                Text("Book a stay that feels like a treat.", weight="semibold",
                     style={"font-size": "38px", "line-height": "1.15",
                            "letter-spacing": "-0.03em", "color": "#ffffff",
                            "font-weight": "700", "max-width": "560px"}),
                Text("Handpicked hotels, suites and shortlets across Nigeria. "
                     "Real rates, live availability and flexible cancellation.",
                     style={"font-size": "16px", "color": "rgba(255,255,255,0.86)",
                            "max-width": "520px", "line-height": "1.55"}),
                Row(
                    Expanded(Input(TextInput(value=self.query, on_change=self.set_query,
                                             placeholder="Search a city, hotel or area"),
                                  size="lg")),
                    Button("Search", variant="secondary", icon="search",
                           on_click=self.load),
                    gap=10, align="center",
                ),
                gap=18, align="start",
            ),
            style={
                "background": "linear-gradient(135deg, #1f1b18 0%, #3b2a1c 55%, #f2660b 140%)",
                "border-radius": "24px",
                "padding": "40px 40px 36px 40px",
                "box-shadow": "0 24px 60px -28px rgba(31,27,24,0.55)",
            },
        )

    def kind_chips(self):
        return Wrap(
            *[Chip(option, selected=(self.kind == option),
                   on_click=lambda: self.set_kind(option))
              for option in ["All", "Hotel", "Suite", "Shortlet", "Resort",
                               "Restaurant", "Barber", "Spa"]],
            spacing=8, run_spacing=8, cross_alignment="start",
        )

    def filter_bar(self):
        return Container(
            Row(
                self.kind_chips(),
                Spacer(),
                Select(options=self.city_options, value=self.city,
                       on_change=self.set_city, size="md"),
                gap=14, align="center",
            ),
            style={
                "background": "#ffffff",
                "border": "1px solid " + BORDER,
                "border-radius": "16px",
                "padding": "12px 14px",
            },
        )

    def offers_strip(self):
        if len(self.deals) == 0:
            return Text("")
        return Column(
            Row(
                Icon("bolt", size=18, weight="thin"),
                Text("Today's offers", weight="semibold",
                     style={"font-size": "17px"}),
                Tag(str(len(self.deals)) + " live", tone="accent", dot=True),
                Spacer(),
                Text("Limited-time discounts", variant="caption"),
                gap=8, align="center",
            ),
            GridView(*[self.offer_card(stay) for stay in self.deals],
                     columns=4, gap=14),
            gap=12, align="stretch",
        )

    def offer_card(self, stay):
        return Container(
            Column(
                Stack(
                    Image(stay["photo"], width="100%", height=104,
                          fit="cover", radius=10, alt=stay["name"]),
                    Container(
                        Text("-" + str(stay["discount"]) + "%",
                             style={"font-size": "12px", "color": "#ffffff",
                                    "font-weight": "700"}),
                        style={
                            "position": "absolute",
                            "top": "8px",
                            "left": "8px",
                            "background": "linear-gradient(140deg, #f2660b, #d94b00)",
                            "border-radius": "999px",
                            "padding": "3px 9px",
                        },
                    ),
                ),
                Column(
                    Text(stay["name"], weight="semibold",
                         style={"font-size": "14px", "letter-spacing": "-0.01em"}),
                    Text(stay["area"] + ", " + stay["city"],
                         variant="caption",
                         style={"white-space": "nowrap", "overflow": "hidden",
                                "text-overflow": "ellipsis"}),
                    gap=2, align="stretch",
                ),
                Row(
                    Text(self.money(stay["price"]), weight="semibold",
                         style={"font-size": "14px", "color": "#d94b00"}),
                    Text(self.rate_label(stay), variant="caption"),
                    Spacer(),
                    Link("View", href=biz_url("/stay/" + stay["id"])),
                    gap=6, align="center",
                ),
                gap=8, align="stretch",
            ),
            style={
                "background": "#ffffff",
                "border": "1px solid #eee6dc",
                "border-radius": "16px",
                "padding": "10px",
                "transition": "box-shadow 160ms ease, border-color 160ms ease, transform 160ms ease",
                ":hover": {
                    "border-color": "#f4c39c",
                    "box-shadow": "0 16px 30px -22px rgba(31,27,24,0.5)",
                    "transform": "translateY(-2px)",
                },
            },
        )

    def results_head(self):
        return Row(
            Column(
                Text("Places to stay", weight="semibold",
                     style={"font-size": "22px", "letter-spacing": "-0.01em"}),
                Text(str(len(self.shown)) + " properties available", variant="muted"),
                gap=2,
            ),
            Spacer(),
            Text(self.city + " · " + self.kind, variant="caption"),
            align="center",
        )

    def grid(self):
        if len(self.shown) == 0:
            return EmptyState("building", "No stays match those filters",
                              "Try a different city, category or search term.",
                              Button("Reset filters", variant="outline-gray",
                                     icon="refresh", on_click=self.reset))
        if len(self.shown) > self.visible:
            return Column(
                GridView(*[self.card(stay) for stay in self.shown[0:self.visible]],
                         columns=3, gap=20),
                Row(
                    Text("Showing " + str(self.visible) + " of "
                         + str(len(self.shown)) + " stays", variant="caption"),
                    Spacer(),
                    Button("Show more", variant="outline-gray", icon="arrow-down",
                           on_click=self.show_more),
                    gap=10, align="center",
                ),
                gap=16, align="stretch",
            )
        return GridView(*[self.card(stay) for stay in self.shown],
                        columns=3, gap=20)

    def reset(self):
        self.query = ""
        self.city = "All cities"
        self.kind = "All"
        self.apply_filters()

    def banner(self, stay):
        return Container(
            Column(
                Row(
                    Spacer(),
                    self.discount_tag(stay),
                    gap=8, align="center",
                ),
                Spacer(),
                Row(
                    Tag(stay["kind"], tone="neutral", dot=False),
                    Spacer(),
                    Row(
                        Icon("star", size=13, weight="thin",
                             style={"color": "#f5a623"}),
                        Text(str(stay["rating"]), weight="semibold",
                             style={"color": "#ffffff", "font-size": "13px"}),
                        gap=3, align="center",
                    ),
                    align="center",
                ),
                gap=6, align="stretch",
            ),
            style={"position": "absolute", "inset": "0", "padding": "12px"},
            height=196,
        )

    def card(self, stay):
        return Container(
            Column(
                Container(
                    Stack(
                        Image(stay["photo"], width="100%", height=196,
                              fit="cover", radius=0, alt=stay["name"]),
                        self.banner(stay),
                    ),
                    style={"height": "196px", "overflow": "hidden"},
                ),
                Container(
                    Column(
                        Row(
                            Text(stay["name"], weight="semibold",
                                 style={"font-size": "17px", "letter-spacing": "-0.01em",
                                        "line-height": "1.3"}),
                            Spacer(),
                            Text("★ " + str(stay["rating"]), variant="caption",
                                 style={"line-height": "1.3", "white-space": "nowrap"}),
                            gap=8, align="center",
                        ),
                        Text(stay["area"] + ", " + stay["city"], variant="muted",
                             style={"line-height": "1.45"}),
                        Text(stay["pitch"], variant="caption",
                             style={"line-height": "1.55", "height": "3.1em",
                                    "overflow": "hidden"}),
                        Container(
                            Row(
                                Column(
                                    Text(self.rate_label(stay), variant="caption",
                                         style={"line-height": "1.2"}),
                                    Row(
                                        Text(self.money(stay["price"]), weight="semibold",
                                             style={"font-size": "19px", "color": INK,
                                                    "font-weight": "700"}),
                                        self.old_price_node(stay),
                                        gap=6, align="baseline",
                                    ),
                                    gap=2, align="start",
                                ),
                                Spacer(),
                                Button("Book", variant="primary", icon="arrow-right",
                                       on_click=lambda: self.open_stay(stay["id"])),
                                align="center",
                            ),
                            style={"padding-top": "4px"},
                        ),
                        gap=6, align="stretch",
                    ),
                    style={"padding": "16px 18px 18px 18px"},
                ),
            ),
            style={
                "background": "#ffffff",
                "border": "1px solid " + BORDER,
                "border-radius": "20px",
                "overflow": "hidden",
                "box-shadow": "0 10px 30px -22px rgba(31,27,24,0.45)",
            },
        )


# ── Stay detail ──────────────────────────────────────────────────────────



class StayDetailPage(App):
    """One property: gallery, amenities, reviews and the rate card."""

    stay_id = State("")
    stay = State(None)
    loading = State(True)
    error = State("")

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
        """This business's table with that name, created if absent."""
        defs = {}
        defs["listings"] = [
            {"id": "listing_id", "name": "listing_id", "type": "text", "position": 1000, "required": True},
            {"id": "name", "name": "name", "type": "text", "position": 2000, "required": True},
            {"id": "kind", "name": "kind", "type": "text", "position": 3000},
            {"id": "city", "name": "city", "type": "text", "position": 4000},
            {"id": "area", "name": "area", "type": "text", "position": 5000},
            {"id": "rating", "name": "rating", "type": "number", "position": 6000},
            {"id": "reviews", "name": "reviews", "type": "number", "position": 7000},
            {"id": "price", "name": "price", "type": "number", "position": 8000},
            {"id": "old_price", "name": "old_price", "type": "number", "position": 9000},
            {"id": "photo", "name": "photo", "type": "text", "position": 10000},
            {"id": "photo2", "name": "photo2", "type": "text", "position": 11000},
            {"id": "pitch", "name": "pitch", "type": "text", "position": 12000},
            {"id": "amenities", "name": "amenities", "type": "text", "position": 13000},
            {"id": "badge", "name": "badge", "type": "text", "position": 14000},
            {"id": "requires_id", "name": "requires_id", "type": "boolean", "position": 15000},
            {"id": "available", "name": "available", "type": "number", "position": 16000},
        ]
        try:
            # Filtered by namespace first: one exact call, and it cannot miss
            # a table that the unfiltered list left on a later page.
            for t in await workpeg.get_tables(name):
                if t.get("name") == name or t.get("namespace") == name:
                    store.tables[str(store.business) + ":" + name] = t
                    return t
        except Exception:
            pass
        try:
            for t in await workpeg.get_tables():
                store.tables[str(store.business) + ":" + str(t.get("name"))] = t
                if t.get("namespace"):
                    store.tables[str(store.business) + ":" + str(t.get("namespace"))] = t
                if t.get("name") == name or t.get("namespace") == name:
                    return t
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

    def normalise(self, rows):
        out = []
        for row in rows:
            data = row.get("data") or {}
            item = {}
            item["id"] = str(data.get("listing_id") or row.get("uuid") or "")
            item["name"] = str(data.get("name") or "Untitled stay")
            item["kind"] = str(data.get("kind") or "Hotel")
            item["city"] = str(data.get("city") or "")
            item["area"] = str(data.get("area") or "")
            item["rating"] = self.number(data.get("rating"))
            item["reviews"] = int(self.number(data.get("reviews")))
            item["price"] = self.number(data.get("price"))
            item["old_price"] = self.number(data.get("old_price"))
            item["photo"] = str(data.get("photo") or "https://images.unsplash.com/photo-1445019980597-93fa8acb246c?auto=format&fit=crop&w=1200&q=80")
            item["photo2"] = str(data.get("photo2") or "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=1200&q=80")
            item["pitch"] = str(data.get("pitch") or "")
            item["amenities"] = str(data.get("amenities") or "")
            item["badge"] = str(data.get("badge") or "")
            item["requires_id"] = self.flag(data.get("requires_id"))
            item["available"] = int(self.number(data.get("available")))
            item["discount"] = 0
            if item["old_price"] > item["price"] and item["old_price"] > 0:
                item["discount"] = int(round((item["old_price"] - item["price"]) / item["old_price"] * 100))
            out.append(item)
        return out

    def flag(self, value):
        if value:
            return True
        return False

    def number(self, value):
        if value is None:
            return 0.0
        try:
            return float(value)
        except Exception:
            return 0.0

    def money(self, value):
        n = int(round(self.number(value)))
        s = str(n)
        out = ""
        count = 0
        for i in range(len(s) - 1, -1, -1):
            out = s[i] + out
            count = count + 1
            if count % 3 == 0 and i > 0:
                out = "," + out
        return "₦" + out

    # -- filters ---------------------------------------------------------

    def room_code_from_id(self):
        """The room code inside whatever the URL called this stay.

        Handles `ROOM-202`, a bare `202`, and any decorated id such as
        `room-room-202`: when the id is not a room listing this returns ""
        and the room/booked-room fallbacks stay out of the way.
        """
        if self.stay_id[0:5].upper() == "ROOM-":
            return self.stay_id[5:]
        digits = ""
        for ch in self.stay_id:
            if ch >= "0" and ch <= "9":
                digits = digits + ch
        return digits

    def last_segment(self, text):
        """Text after the final slash, built char by char.

        `text.index("/", pos + 1)` does not survive compilation — the second
        argument is dropped, so every loop found the first slash and the route
        id came out as `b/<uuid>/stay/ROOM-203`. This walks the string instead.
        """
        out = ""
        for ch in text:
            if ch == "/":
                out = ""
            else:
                out = out + ch
        return out

    def dedupe(self, stays):
        seen = []
        out = []
        for stay in stays:
            if stay["id"] not in seen:
                seen.append(stay["id"])
                out.append(stay)
        return out

    async def prune(self, table_uuid, rows):
        """Delete duplicate listing rows left by a double seed, keep the first."""
        seen = []
        for row in rows:
            data = row.get("data") or {}
            key = str(data.get("listing_id") or "")
            if key in seen:
                try:
                    await workpeg.delete_row(table_uuid, row["uuid"])
                except Exception:
                    pass
            else:
                seen.append(key)

    async def on_mount(self):
        set_title("Stay")
        self.stay_id = self.last_segment(location.pathname)
        await self.load_stay()

    async def load_stay(self):
        self.loading = True
        self.error = ""
        try:
            table = await self.table("listings")
            if table is None:
                # No marketplace table yet (a fresh business, or a direct room
                # link opened before Discover ran): the room is still bookable.
                self.stay = await self.room_fallback()
                self.loading = False
                return
            rows = await self.read_rows(table["uuid"], 200)
            stays = self.dedupe(self.normalise(rows))
            for item in stays:
                if item["id"] == self.stay_id:
                    self.stay = item
                elif item["id"].upper() == self.stay_id.upper():
                    self.stay = item
            if self.stay is None:
                self.stay = await self.room_fallback()
            if self.stay is None:
                self.stay = await self.hotel_fallback()
        except Exception as e:
            self.error = str(e) or "This stay could not be loaded."
        self.loading = False

    async def room_fallback(self):
        """A published hotel room is bookable even before Discover re-syncs it.

        Direct links to a room (`/stay/ROOM-202`) used to 404 as "no longer
        listed" whenever the marketplace had not written that listing row yet,
        so the room record itself is the fallback: it holds the name, rate and
        status the guest is booking.
        """
        code = self.room_code_from_id()
        if code == "":
            return None
        rooms_uuid = ""
        profile_uuid = ""
        try:
            all_tables = await workpeg.get_tables()
            for t in all_tables:
                t_name = t.get("name")
                t_ns = t.get("namespace")
                if t_name == "rooms" or t_ns == "rooms":
                    rooms_uuid = t["uuid"]
                elif t_name == "hotel_profile" or t_ns == "hotel_profile":
                    profile_uuid = t["uuid"]
        except Exception:
            return None
        if rooms_uuid == "":
            return None
        match = None
        for row in await self.read_rows(rooms_uuid, 200):
            data = row.get("data") or {}
            if str(data.get("room_code") or "") == code:
                match = data
        if match is None:
            return None
        hotel_name = "Villa Monument Hotel"
        city = "Victoria Island, Lagos"
        if profile_uuid != "":
            found = await self.read_rows(profile_uuid, 1)
            if len(found) > 0:
                pdata = found[0].get("data") or {}
                hotel_name = str(pdata.get("hotel_name") or hotel_name)
                city = str(pdata.get("city") or city)
        room_type = str(match.get("room_type") or "Room")
        area = str(match.get("area") or "the hotel")
        stay = {}
        stay["id"] = self.stay_id
        stay["name"] = str(match.get("display_name") or room_type)
        stay["kind"] = "Hotel"
        stay["city"] = city
        stay["area"] = area
        stay["rating"] = self.number(match.get("star_rating") or 5)
        stay["reviews"] = 0
        stay["price"] = self.number(match.get("rate") or 0)
        stay["old_price"] = 0
        stay["photo"] = "https://images.unsplash.com/photo-1611892440504-42a792e24d32?auto=format&fit=crop&w=1200&q=80"
        stay["photo2"] = "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=1200&q=80"
        stay["pitch"] = hotel_name + " · " + room_type + " in " + area
        stay["amenities"] = "Wi-Fi, AC, Breakfast, Smart lock"
        stay["badge"] = "Direct"
        stay["requires_id"] = True
        stay["available"] = 1
        stay["discount"] = 0
        return stay

    async def hotel_fallback(self):
        """Villa Monument's own listing opens even when its row is missing.

        A hotel card that points at the property (not a single room) should
        still book: the profile names the hotel and the first available room
        carries the rate and area, with the room assigned during check-in.
        """
        if self.stay_id.upper() != "LAG-MARINA":
            return None
        rooms_uuid = ""
        profile_uuid = ""
        try:
            all_tables = await workpeg.get_tables()
            for t in all_tables:
                t_name = t.get("name")
                t_ns = t.get("namespace")
                if t_name == "rooms" or t_ns == "rooms":
                    rooms_uuid = t["uuid"]
                elif t_name == "hotel_profile" or t_ns == "hotel_profile":
                    profile_uuid = t["uuid"]
        except Exception:
            return None
        room = None
        if rooms_uuid != "":
            for row in await self.read_rows(rooms_uuid, 200):
                data = row.get("data") or {}
                if data.get("status") == "available" and room is None:
                    room = data
        if room is None:
            return None
        hotel_name = "Villa Monument Hotel"
        city = "Victoria Island, Lagos"
        if profile_uuid != "":
            found = await self.read_rows(profile_uuid, 1)
            if len(found) > 0:
                pdata = found[0].get("data") or {}
                hotel_name = str(pdata.get("hotel_name") or hotel_name)
                city = str(pdata.get("city") or city)
        room_type = str(room.get("room_type") or "Room")
        area = str(room.get("area") or "the hotel")
        stay = {}
        stay["id"] = self.stay_id
        stay["name"] = hotel_name
        stay["kind"] = "Hotel"
        stay["city"] = city
        stay["area"] = area
        stay["rating"] = self.number(room.get("star_rating") or 5)
        stay["reviews"] = 0
        stay["price"] = self.number(room.get("rate") or 0)
        stay["old_price"] = 0
        stay["photo"] = "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1200&q=80"
        stay["photo2"] = "https://images.unsplash.com/photo-1551882547-ff40c63fe5fa?auto=format&fit=crop&w=1200&q=80"
        stay["pitch"] = hotel_name + " · " + room_type + " in " + area
        stay["amenities"] = "Pool, Gym, Breakfast, Wi-Fi, Parking"
        stay["badge"] = "Guest favourite"
        stay["requires_id"] = True
        stay["available"] = 1
        stay["discount"] = 0
        return stay

    def reserve(self):
        navigate(biz_url("/book/" + self.stay_id))

    # -- build -----------------------------------------------------------

    def build(self):
        if self.loading:
            return Padding(LoadingState("Opening this stay..."), all=28)
        if self.error != "":
            return Padding(
                ErrorState(self.error, Button("Try again", variant="outline-gray",
                                              icon="refresh", on_click=self.load_stay)),
                all=28,
            )
        if self.stay is None:
            return Padding(
                EmptyState("building", "This stay is no longer listed",
                           "Listing " + self.stay_id + " was not found in this"
                           " business. It may have been taken down.",
                           Row(
                               Button("Try again", variant="outline-gray",
                                      icon="refresh", on_click=self.load_stay),
                               Button("Browse stays", variant="primary",
                                      icon="arrow-left", on_click=self.go_discover),
                               gap=8, align="center",
                           )),
                all=28,
            )
        return Column(
            self.crumbs(),
            self.gallery(),
            Row(
                Column(self.about(), self.amenities_block(), self.reviews_block(),
                       gap=20, align="stretch"),
                self.rate_card(),
                gap=24, align="start",
            ),
            gap=18, align="stretch",
        )

    def availability_line(self):
        if self.stay["kind"] == "Restaurant":
            return str(self.stay["available"]) + " tables left tonight"
        if self.stay["kind"] == "Barber":
            return str(self.stay["available"]) + " chairs free today"
        if self.stay["kind"] == "Spa":
            return str(self.stay["available"]) + " slots today"
        return str(self.stay["available"]) + " rooms left tonight"

    def rate_label(self):
        if self.stay["kind"] == "Restaurant":
            return "per person"
        if self.stay["kind"] == "Barber":
            return "per cut"
        if self.stay["kind"] == "Spa":
            return "per session"
        return "per night"

    def cta_label(self):
        if self.stay["kind"] == "Restaurant":
            return "Book a table"
        if self.stay["kind"] == "Barber":
            return "Book a chair"
        if self.stay["kind"] == "Spa":
            return "Book a session"
        return "Reserve this stay"

    def timing_rows(self):
        if self.stay["kind"] == "Restaurant":
            return Column(
                Row(Text("Hours", variant="muted"), Spacer(),
                    Text("12:00 PM – 11:00 PM", variant="caption"),
                    gap=8, align="center"),
                Row(Text("Setting", variant="muted"), Spacer(),
                    Text("Indoor & rooftop", variant="caption"),
                    gap=8, align="center"),
                gap=8, align="stretch",
            )
        if self.stay["kind"] == "Barber":
            return Column(
                Row(Text("Hours", variant="muted"), Spacer(),
                    Text("9:00 AM – 8:00 PM", variant="caption"),
                    gap=8, align="center"),
                Row(Text("Chair time", variant="muted"), Spacer(),
                    Text("About 45 min", variant="caption"),
                    gap=8, align="center"),
                gap=8, align="stretch",
            )
        if self.stay["kind"] == "Spa":
            return Column(
                Row(Text("Hours", variant="muted"), Spacer(),
                    Text("10:00 AM – 9:00 PM", variant="caption"),
                    gap=8, align="center"),
                Row(Text("Session", variant="muted"), Spacer(),
                    Text("60 min", variant="caption"),
                    gap=8, align="center"),
                gap=8, align="stretch",
            )
        return Column(
            Row(Text("Check-in", variant="muted"), Spacer(),
                Text("From 2:00 PM", variant="caption"),
                gap=8, align="center"),
            Row(Text("Check-out", variant="muted"), Spacer(),
                Text("Before 12:00 PM", variant="caption"),
                gap=8, align="center"),
            gap=8, align="stretch",
        )

    def go_discover(self):
        navigate(biz_url("/discover"))

    def crumbs(self):
        return Row(
            Button("All stays", variant="ghost", icon="arrow-left",
                   on_click=self.go_discover),
            Text("/", variant="caption"),
            Text(self.stay["name"], variant="caption"),
            gap=8, align="center",
        )

    def gallery(self):
        return Column(
            Container(
                Image(self.stay["photo"], width="100%", height=380, fit="cover",
                      radius=20, alt=self.stay["name"]),
                style={"border-radius": "20px", "overflow": "hidden"},
            ),
            Row(
                Container(
                    Image(self.stay["photo2"], width="100%", height=150,
                          fit="cover", radius=14, alt=self.stay["name"]),
                    style={"border-radius": "14px", "overflow": "hidden", "flex": "1"},
                ),
                Container(
                    Column(
                        Text(self.stay["badge"], weight="semibold",
                             style={"font-size": "18px", "color": "#ffffff",
                                    "font-weight": "700"}),
                        Text(self.availability_line(),
                             style={"font-size": "13px",
                                    "color": "rgba(255,255,255,0.82)"}),
                        gap=4, align="start",
                    ),
                    style={"flex": "1", "border-radius": "14px",
                           "background": "linear-gradient(140deg, #f2660b, #c94500)",
                           "padding": "20px", "display": "flex",
                           "align-items": "center"},
                ),
                gap=12, align="stretch",
            ),
            gap=12, align="stretch",
        )

    def about(self):
        return Container(
            Column(
                Row(
                    Tag(self.stay["kind"], tone="neutral", dot=False),
                    Text(self.stay["area"] + ", " + self.stay["city"], variant="muted"),
                    gap=10, align="center",
                ),
                Text(self.stay["name"], weight="semibold",
                     style={"font-size": "28px", "letter-spacing": "-0.02em",
                            "font-weight": "700"}),
                Text(self.proof_line(), variant="caption"),
                Divider(),
                Text(self.stay["pitch"], style={"font-size": "15px",
                                                "line-height": "1.6"}),
                gap=10, align="start",
            ),
            style={"background": "#ffffff", "border": "1px solid " + BORDER,
                   "border-radius": "18px", "padding": "24px"},
        )

    def amenities_block(self):
        return Container(
            Column(
                Text(self.amenities_heading(), weight="semibold",
                     style={"font-size": "17px", "font-weight": "700"}),
                self.amenity_chips(),
                gap=12, align="start",
            ),
            style={"background": "#ffffff", "border": "1px solid " + BORDER,
                   "border-radius": "18px", "padding": "24px"},
        )

    def amenity_chips(self):
        if self.stay["kind"] == "Restaurant":
            return Wrap(
                self.amenity_chip("sparkles", "Chef's table"),
                self.amenity_chip("sun", "Rooftop"),
                self.amenity_chip("tag", "Cocktails"),
                self.amenity_chip("check", "Card & transfer"),
                spacing=8, run_spacing=8,
            )
        if self.stay["kind"] == "Barber":
            return Wrap(
                self.amenity_chip("tool", "Skin fade"),
                self.amenity_chip("sparkles", "Beard trim"),
                self.amenity_chip("check", "Walk-ins"),
                self.amenity_chip("calendar", "Appointments"),
                spacing=8, run_spacing=8,
            )
        if self.stay["kind"] == "Spa":
            return Wrap(
                self.amenity_chip("sparkles", "Massage"),
                self.amenity_chip("sun", "Steam room"),
                self.amenity_chip("tag", "Robes & towels"),
                self.amenity_chip("check", "Pool access"),
                spacing=8, run_spacing=8,
            )
        return Wrap(
            self.amenity_chip("check", "Wi-Fi"),
            self.amenity_chip("sun", "Air conditioning"),
            self.amenity_chip("bell", "Breakfast"),
            self.amenity_chip("shield", "Smart lock"),
            spacing=8, run_spacing=8,
        )

    def amenity_chip(self, icon, label):
        return Container(
            Row(
                Icon(icon, size=14),
                Text(label, variant="caption"),
                gap=6, align="center",
            ),
            style={
                "background": "#fff8f2",
                "border": "1px solid #f3e2d1",
                "border-radius": "999px",
                "padding": "6px 11px",
            },
        )

    def reviews_block(self):
        if self.stay["kind"] == "Restaurant":
            return self.reviews_card(
                "Adaeze O.", "The rooftop at sunset is the whole reason. Grilled prawns were perfect.",
                "Tunde A.", "Booked the chef's table for six and it went smoothly.",
                "Grace E.", "Great value with the 20% offer, and the service never rushed us.",
            )
        if self.stay["kind"] == "Barber":
            return self.reviews_card(
                "Emeka N.", "Cleanest fade I have had in Lekki. Booked again the same week.",
                "Tunde A.", "Beard sculpting is worth the extra. Chair runs on time.",
                "Grace E.", "Walked in on a Saturday, out in forty minutes.",
            )
        if self.stay["kind"] == "Spa":
            return self.reviews_card(
                "Adaeze O.", "The steam room and a sixty minute massage reset the whole week.",
                "Emeka N.", "Quiet, properly warm and the robes are a nice touch.",
                "Grace E.", "Booked with the offer and it still felt unhurried.",
            )
        return self.reviews_card(
            "Adaeze O.", "Spotless room, the check-in was quick and the team remembered our anniversary.",
            "Tunde A.", "Exactly like the photos. Fast Wi-Fi and a proper breakfast.",
            "Grace E.", "Great value with the offer. I would book again.",
        )

    def reviews_card(self, who1, body1, who2, body2, who3, body3):
        return Container(
            Column(
                Row(
                    Text(self.reviews_heading(), weight="semibold",
                         style={"font-size": "17px", "font-weight": "700"}),
                    Spacer(),
                    Text("★ " + str(self.stay["rating"]), variant="caption"),
                    gap=8, align="center",
                ),
                self.review(who1, body1, "2 days ago"),
                Divider(),
                self.review(who2, body2, "last week"),
                Divider(),
                self.review(who3, body3, "last month"),
                gap=12, align="stretch",
            ),
            style={"background": "#ffffff", "border": "1px solid " + BORDER,
                   "border-radius": "18px", "padding": "24px"},
        )

    def proof_line(self):
        if self.stay["kind"] == "Restaurant":
            return ("★ " + str(self.stay["rating"]) + "  ·  "
                    + str(self.stay["reviews"]) + " verified diner reviews")
        if self.stay["kind"] == "Barber":
            return ("★ " + str(self.stay["rating"]) + "  ·  "
                    + str(self.stay["reviews"]) + " verified client reviews")
        return ("★ " + str(self.stay["rating"]) + "  ·  "
                + str(self.stay["reviews"]) + " verified guest reviews")

    def amenities_heading(self):
        if self.stay["kind"] == "Restaurant":
            return "What's on offer"
        if self.stay["kind"] == "Barber":
            return "What's included"
        if self.stay["kind"] == "Spa":
            return "What's included"
        return "What this place offers"

    def reviews_heading(self):
        if self.stay["kind"] == "Restaurant":
            return "What diners say"
        if self.stay["kind"] == "Barber":
            return "What clients say"
        if self.stay["kind"] == "Spa":
            return "What guests say"
        return "Guest reviews"

    def review(self, who, body, when):
        return Column(
            Row(
                Text(who, weight="semibold", style={"font-size": "14px"}),
                Spacer(),
                Text(when, variant="caption"),
                gap=8, align="center",
            ),
            Text(body, variant="muted", style={"line-height": "1.55"}),
            gap=4, align="start",
        )

    def rate_card(self):
        return Container(
            Column(
                Row(
                    Text(self.money(self.stay["price"]), weight="semibold",
                         style={"font-size": "30px", "color": INK,
                                "font-weight": "700"}),
                    Text(self.rate_label(), variant="caption"),
                    gap=8, align="center",
                ),
                self.discount_line(),
                Divider(),
                self.timing_rows(),
                Row(
                    Text("Cancellation", variant="muted"),
                    Spacer(),
                    Text("Free until 48h", variant="caption"),
                    gap=8, align="center",
                ),
                Divider(),
                Button(self.cta_label(), variant="primary", icon="arrow-right",
                       on_click=self.reserve),
                self.id_note(),
                gap=12, align="stretch",
            ),
            style={"background": "#ffffff", "border": "1px solid " + BORDER,
                   "border-radius": "18px", "padding": "24px",
                   "box-shadow": "0 18px 50px -34px rgba(31,27,24,0.5)",
                   "width": "340px"},
        )

    def discount_line(self):
        if self.stay["discount"] > 0:
            return Row(
                Text(self.money(self.stay["old_price"]), variant="caption",
                     style={"text-decoration": "line-through", "opacity": "0.55"}),
                Tag("-" + str(self.stay["discount"]) + "% today", tone="accent",
                    dot=False),
                gap=8, align="center",
            )
        return Text("")

    def id_note(self):
        if self.stay["requires_id"]:
            return Row(
                Icon("shield", size=14, weight="thin"),
                Text("ID verification required at check-in", variant="caption"),
                gap=6, align="center",
            )
        return Text("")


# ── Booking flow ─────────────────────────────────────────────────────────

class BookStayPage(App):
    """Four steps: dates, guest details and ID, review and pay, confirmed."""

    stay_id = State("")
    stay = State(None)
    loading = State(True)
    error = State("")
    step = State(1)
    check_in = State("")
    check_out = State("")
    guests = State("2 adults")
    name = State("")
    email = State("")
    phone = State("")
    id_type = State("NIN")
    id_number = State("")
    id_ready = State(False)
    notes = State("")
    service_date = State("")
    service_time = State("19:00")
    party = State("2")
    busy = State(False)
    booking_id = State("")
    verified = State(False)
    verification_id = State("")
    payment_ref = State("")
    room_code = State("")
    card_number = State("4084 0840 8408 4081")
    card_expiry = State("12/30")
    card_cvv = State("408")
    face_stage = State("ready")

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
        """This business's table with that name, created if absent."""
        defs = {}
        defs["listings"] = [
            {"id": "listing_id", "name": "listing_id", "type": "text", "position": 1000, "required": True},
            {"id": "name", "name": "name", "type": "text", "position": 2000, "required": True},
            {"id": "kind", "name": "kind", "type": "text", "position": 3000},
            {"id": "city", "name": "city", "type": "text", "position": 4000},
            {"id": "area", "name": "area", "type": "text", "position": 5000},
            {"id": "rating", "name": "rating", "type": "number", "position": 6000},
            {"id": "reviews", "name": "reviews", "type": "number", "position": 7000},
            {"id": "price", "name": "price", "type": "number", "position": 8000},
            {"id": "old_price", "name": "old_price", "type": "number", "position": 9000},
            {"id": "photo", "name": "photo", "type": "text", "position": 10000},
            {"id": "photo2", "name": "photo2", "type": "text", "position": 11000},
            {"id": "pitch", "name": "pitch", "type": "text", "position": 12000},
            {"id": "amenities", "name": "amenities", "type": "text", "position": 13000},
            {"id": "badge", "name": "badge", "type": "text", "position": 14000},
            {"id": "requires_id", "name": "requires_id", "type": "boolean", "position": 15000},
            {"id": "available", "name": "available", "type": "number", "position": 16000},
        ]
        try:
            # Filtered by namespace first: one exact call, and it cannot miss
            # a table that the unfiltered list left on a later page.
            for t in await workpeg.get_tables(name):
                if t.get("name") == name or t.get("namespace") == name:
                    store.tables[str(store.business) + ":" + name] = t
                    return t
        except Exception:
            pass
        try:
            for t in await workpeg.get_tables():
                store.tables[str(store.business) + ":" + str(t.get("name"))] = t
                if t.get("namespace"):
                    store.tables[str(store.business) + ":" + str(t.get("namespace"))] = t
                if t.get("name") == name or t.get("namespace") == name:
                    return t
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

    def normalise(self, rows):
        out = []
        for row in rows:
            data = row.get("data") or {}
            item = {}
            item["id"] = str(data.get("listing_id") or row.get("uuid") or "")
            item["name"] = str(data.get("name") or "Untitled stay")
            item["kind"] = str(data.get("kind") or "Hotel")
            item["city"] = str(data.get("city") or "")
            item["area"] = str(data.get("area") or "")
            item["rating"] = self.number(data.get("rating"))
            item["reviews"] = int(self.number(data.get("reviews")))
            item["price"] = self.number(data.get("price"))
            item["old_price"] = self.number(data.get("old_price"))
            item["photo"] = str(data.get("photo") or "https://images.unsplash.com/photo-1445019980597-93fa8acb246c?auto=format&fit=crop&w=1200&q=80")
            item["photo2"] = str(data.get("photo2") or "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=1200&q=80")
            item["pitch"] = str(data.get("pitch") or "")
            item["amenities"] = str(data.get("amenities") or "")
            item["badge"] = str(data.get("badge") or "")
            item["requires_id"] = self.flag(data.get("requires_id"))
            item["available"] = int(self.number(data.get("available")))
            item["discount"] = 0
            if item["old_price"] > item["price"] and item["old_price"] > 0:
                item["discount"] = int(round((item["old_price"] - item["price"]) / item["old_price"] * 100))
            out.append(item)
        return out

    def flag(self, value):
        if value:
            return True
        return False

    def number(self, value):
        if value is None:
            return 0.0
        try:
            return float(value)
        except Exception:
            return 0.0

    def money(self, value):
        n = int(round(self.number(value)))
        s = str(n)
        out = ""
        count = 0
        for i in range(len(s) - 1, -1, -1):
            out = s[i] + out
            count = count + 1
            if count % 3 == 0 and i > 0:
                out = "," + out
        return "₦" + out

    # -- filters ---------------------------------------------------------

    def room_code_from_id(self):
        """The room code inside whatever the URL called this stay.

        Handles `ROOM-202`, a bare `202`, and any decorated id such as
        `room-room-202`: when the id is not a room listing this returns ""
        and the room/booked-room fallbacks stay out of the way.
        """
        if self.stay_id[0:5].upper() == "ROOM-":
            return self.stay_id[5:]
        digits = ""
        for ch in self.stay_id:
            if ch >= "0" and ch <= "9":
                digits = digits + ch
        return digits

    def last_segment(self, text):
        """Text after the final slash, built char by char.

        `text.index("/", pos + 1)` does not survive compilation — the second
        argument is dropped, so every loop found the first slash and the route
        id came out as `b/<uuid>/stay/ROOM-203`. This walks the string instead.
        """
        out = ""
        for ch in text:
            if ch == "/":
                out = ""
            else:
                out = out + ch
        return out

    def dedupe(self, stays):
        seen = []
        out = []
        for stay in stays:
            if stay["id"] not in seen:
                seen.append(stay["id"])
                out.append(stay)
        return out

    async def prune(self, table_uuid, rows):
        """Delete duplicate listing rows left by a double seed, keep the first."""
        seen = []
        for row in rows:
            data = row.get("data") or {}
            key = str(data.get("listing_id") or "")
            if key in seen:
                try:
                    await workpeg.delete_row(table_uuid, row["uuid"])
                except Exception:
                    pass
            else:
                seen.append(key)

    async def on_mount(self):
        set_title("Book a stay")
        self.stay_id = self.last_segment(location.pathname)
        await self.load_stay()
        if self.is_service():
            set_title("Book " + self.stay["name"])

    async def load_stay(self):
        self.loading = True
        self.error = ""
        try:
            table = await self.table("listings")
            if table is None:
                # No marketplace table yet (a fresh business, or a direct room
                # link opened before Discover ran): the room is still bookable.
                self.stay = await self.room_fallback()
                self.loading = False
                return
            rows = await self.read_rows(table["uuid"], 200)
            stays = self.dedupe(self.normalise(rows))
            for item in stays:
                if item["id"] == self.stay_id:
                    self.stay = item
                elif item["id"].upper() == self.stay_id.upper():
                    self.stay = item
            if self.stay is None:
                self.stay = await self.room_fallback()
            if self.stay is None:
                self.stay = await self.hotel_fallback()
        except Exception as e:
            self.error = str(e) or "This stay could not be loaded."
        self.loading = False

    async def room_fallback(self):
        """Booking a direct room link: read the room when its listing is absent."""
        code = self.room_code_from_id()
        if code == "":
            return None
        rooms_uuid = ""
        profile_uuid = ""
        try:
            all_tables = await workpeg.get_tables()
            for t in all_tables:
                t_name = t.get("name")
                t_ns = t.get("namespace")
                if t_name == "rooms" or t_ns == "rooms":
                    rooms_uuid = t["uuid"]
                elif t_name == "hotel_profile" or t_ns == "hotel_profile":
                    profile_uuid = t["uuid"]
        except Exception:
            return None
        if rooms_uuid == "":
            return None
        match = None
        for row in await self.read_rows(rooms_uuid, 200):
            data = row.get("data") or {}
            if str(data.get("room_code") or "") == code:
                match = data
        if match is None:
            return None
        hotel_name = "Villa Monument Hotel"
        city = "Victoria Island, Lagos"
        if profile_uuid != "":
            found = await self.read_rows(profile_uuid, 1)
            if len(found) > 0:
                pdata = found[0].get("data") or {}
                hotel_name = str(pdata.get("hotel_name") or hotel_name)
                city = str(pdata.get("city") or city)
        room_type = str(match.get("room_type") or "Room")
        area = str(match.get("area") or "the hotel")
        stay = {}
        stay["id"] = self.stay_id
        stay["name"] = str(match.get("display_name") or room_type)
        stay["kind"] = "Hotel"
        stay["city"] = city
        stay["area"] = area
        stay["rating"] = self.number(match.get("star_rating") or 5)
        stay["reviews"] = 0
        stay["price"] = self.number(match.get("rate") or 0)
        stay["old_price"] = 0
        stay["photo"] = "https://images.unsplash.com/photo-1611892440504-42a792e24d32?auto=format&fit=crop&w=1200&q=80"
        stay["photo2"] = "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=1200&q=80"
        stay["pitch"] = hotel_name + " · " + room_type + " in " + area
        stay["amenities"] = "Wi-Fi, AC, Breakfast, Smart lock"
        stay["badge"] = "Direct"
        stay["requires_id"] = True
        stay["available"] = 1
        stay["discount"] = 0
        return stay

    async def hotel_fallback(self):
        """Villa Monument's own listing books even when its row is missing."""
        if self.stay_id.upper() != "LAG-MARINA":
            return None
        rooms_uuid = ""
        profile_uuid = ""
        try:
            all_tables = await workpeg.get_tables()
            for t in all_tables:
                t_name = t.get("name")
                t_ns = t.get("namespace")
                if t_name == "rooms" or t_ns == "rooms":
                    rooms_uuid = t["uuid"]
                elif t_name == "hotel_profile" or t_ns == "hotel_profile":
                    profile_uuid = t["uuid"]
        except Exception:
            return None
        room = None
        if rooms_uuid != "":
            for row in await self.read_rows(rooms_uuid, 200):
                data = row.get("data") or {}
                if data.get("status") == "available" and room is None:
                    room = data
        if room is None:
            return None
        hotel_name = "Villa Monument Hotel"
        city = "Victoria Island, Lagos"
        if profile_uuid != "":
            found = await self.read_rows(profile_uuid, 1)
            if len(found) > 0:
                pdata = found[0].get("data") or {}
                hotel_name = str(pdata.get("hotel_name") or hotel_name)
                city = str(pdata.get("city") or city)
        room_type = str(room.get("room_type") or "Room")
        area = str(room.get("area") or "the hotel")
        stay = {}
        stay["id"] = self.stay_id
        stay["name"] = hotel_name
        stay["kind"] = "Hotel"
        stay["city"] = city
        stay["area"] = area
        stay["rating"] = self.number(room.get("star_rating") or 5)
        stay["reviews"] = 0
        stay["price"] = self.number(room.get("rate") or 0)
        stay["old_price"] = 0
        stay["photo"] = "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1200&q=80"
        stay["photo2"] = "https://images.unsplash.com/photo-1551882547-ff40c63fe5fa?auto=format&fit=crop&w=1200&q=80"
        stay["pitch"] = hotel_name + " · " + room_type + " in " + area
        stay["amenities"] = "Pool, Gym, Breakfast, Wi-Fi, Parking"
        stay["badge"] = "Guest favourite"
        stay["requires_id"] = True
        stay["available"] = 1
        stay["discount"] = 0
        return stay

    def back_to_stay(self):
        navigate(biz_url("/stay/" + self.stay_id))

    def go_discover(self):
        navigate(biz_url("/discover"))

    def go_trips(self):
        navigate(biz_url("/trips"))

    # -- money -----------------------------------------------------------

    def daynum(self, text):
        # `int(text[0:a])` compiles to Math.trunc("2026") → NaN, and
        # `.index("-", a + 1)` drops its start argument. Both made date maths
        # silently wrong, so parse through the runtime's date helpers instead.
        if dates.is_date(text) == False:
            return 0
        parsed = dates.parts(text)
        if parsed is None:
            return 0
        return int(parsed["day"])

    def nights(self):
        span = dates.days_between(self.check_in, self.check_out)
        if span is None:
            return 1
        if span > 0:
            return span
        return 1

    def subtotal(self):
        if self.stay is None:
            return 0
        if self.is_service():
            return int(round(self.stay["price"] * int(self.party)))
        return int(round(self.stay["price"] * self.nights()))

    def fees(self):
        if self.is_service():
            return 0
        return int(round(self.subtotal() * 0.075))

    def total(self):
        return self.subtotal() + self.fees()

    # -- navigation ------------------------------------------------------

    def set_check_in(self, value):
        self.check_in = value

    def set_check_out(self, value):
        self.check_out = value

    def set_guests(self, value):
        self.guests = value

    def set_name(self, value):
        self.name = value

    def set_email(self, value):
        self.email = value

    def set_phone(self, value):
        self.phone = value

    def set_id_type(self, value):
        self.id_type = value

    def set_id_number(self, value):
        self.id_number = value

    def set_card_number(self, value):
        self.card_number = value

    def set_card_expiry(self, value):
        self.card_expiry = value

    def set_card_cvv(self, value):
        self.card_cvv = value

    def set_notes(self, value):
        self.notes = value

    def set_service_date(self, value):
        self.service_date = value

    def set_service_time(self, value):
        self.service_time = value

    def set_party(self, value):
        self.party = value

    def is_service(self):
        if self.stay is None:
            return False
        return (self.stay["kind"] == "Restaurant"
                or self.stay["kind"] == "Barber"
                or self.stay["kind"] == "Spa")

    def mark_id(self):
        self.id_ready = True

    def next_step(self):
        self.error = ""
        if self.step == 1:
            if self.is_service():
                if dates.is_date(self.service_date) == False:
                    self.error = "Add the date you want as YYYY-MM-DD."
                    return
                self.step = 2
                return
            if dates.is_date(self.check_in) == False:
                self.error = "Add a check-in date as YYYY-MM-DD."
                return
            if self.check_out <= self.check_in:
                self.error = "Check-out must be after check-in."
                return
            self.step = 2
            return
        if self.step == 2:
            if self.name.strip() == "":
                self.error = "Please add the lead guest's full name."
                return
            if self.email.strip() == "":
                self.error = "Please add an email for the confirmation."
                return
            if self.phone.strip() == "":
                self.error = "Please add a phone number the property can reach."
                return
            if self.stay["requires_id"]:
                if self.id_number.strip() == "" and self.id_ready == False:
                    self.error = "This property needs an ID. Add the number or confirm you will present it at check-in."
                    return
            self.step = 3
            return

    def back_step(self):
        self.error = ""
        if self.step > 1:
            self.step = self.step - 1

    async def booking_table(self, name):
        defs = {}
        defs["bookings"] = [
            {"id": "booking_id", "name": "booking_id", "type": "text", "position": 1000, "required": True},
            {"id": "room_code", "name": "room_code", "type": "text", "position": 2000, "required": True},
            {"id": "guest_label", "name": "guest_label", "type": "text", "position": 3000, "required": True},
            {"id": "start_at", "name": "start_at", "type": "datetime", "position": 4000, "required": True},
            {"id": "end_at", "name": "end_at", "type": "datetime", "position": 5000, "required": True},
            {"id": "booking_status", "name": "booking_status", "type": "text", "position": 6000},
        ]
        defs["payments"] = [
            {"id": "payment_id", "name": "payment_id", "type": "text", "position": 1000, "required": True},
            {"id": "booking_id", "name": "booking_id", "type": "text", "position": 2000, "required": True},
            {"id": "payment_status", "name": "payment_status", "type": "text", "position": 3000, "required": True},
            {"id": "amount", "name": "amount", "type": "number", "position": 4000},
            {"id": "is_simulated", "name": "is_simulated", "type": "boolean", "position": 5000},
            {"id": "updated_at", "name": "updated_at", "type": "datetime", "position": 6000},
        ]
        defs["verifications"] = [
            {"id": "verification_id", "name": "verification_id", "type": "text", "position": 1000, "required": True},
            {"id": "booking_id", "name": "booking_id", "type": "text", "position": 2000, "required": True},
            {"id": "guest_label", "name": "guest_label", "type": "text", "position": 3000},
            {"id": "room_code", "name": "room_code", "type": "text", "position": 4000},
            {"id": "provider", "name": "provider", "type": "text", "position": 5000},
            {"id": "session_id", "name": "session_id", "type": "text", "position": 6000},
            {"id": "verification_url", "name": "verification_url", "type": "text", "position": 7000},
            {"id": "provider_status", "name": "provider_status", "type": "text", "position": 8000},
            {"id": "status", "name": "status", "type": "text", "position": 9000},
            {"id": "decision", "name": "decision", "type": "text", "position": 10000},
            {"id": "reviewed_by", "name": "reviewed_by", "type": "text", "position": 11000},
            {"id": "created_at", "name": "created_at", "type": "datetime", "position": 12000},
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

    def booked_room_code(self):
        """The room this booking holds, in the code the hotel joins on.

        Room listings (`ROOM-202`) book against their room code; a hotel-level
        listing gets the first available room assigned during the identity
        step, so the reservation lands on the dashboard against a real room.
        """
        if self.room_code != "":
            return self.room_code
        if self.stay_id[0:5] == "ROOM-":
            return self.stay_id[5:]
        return self.stay_id

    def now_iso(self):
        return str(dates.now("Africa/Lagos", True) or "2026-11-14T12:00:00")

    async def pick_room_code(self):
        """The room this booking holds: the listing's own room, else the first free one."""
        direct = self.room_code_from_id()
        if direct != "":
            return direct
        rooms_uuid = ""
        try:
            all_tables = await workpeg.get_tables()
            for t in all_tables:
                if t.get("name") == "rooms" or t.get("namespace") == "rooms":
                    rooms_uuid = t["uuid"]
        except Exception:
            return ""
        if rooms_uuid == "":
            return ""
        chosen = ""
        for row in await self.read_rows(rooms_uuid, 200):
            data = row.get("data") or {}
            if data.get("status") == "available" and chosen == "":
                chosen = str(data.get("room_code") or "")
        return chosen

    async def check_identity(self):
        """Record the simulated Didit face check against this booking.

        No camera frame and no Didit API call leave the page: this writes the
        row the desk reads (provider `didit-demo`, status verified, decision
        approved) so check-in is not blocked on a missing verification.
        """
        if self.busy:
            return
        if self.verified:
            return
        self.busy = True
        self.error = ""
        try:
            bookings = await self.booking_table("bookings")
            if bookings is None:
                self.error = "This business has no bookings table yet."
                self.busy = False
                return
            existing = await self.read_rows(bookings["uuid"], 1000)
            stamp = 1000 + len(existing) + 1
            if self.booking_id == "":
                self.booking_id = "BKG-" + str(stamp)
            self.room_code = await self.pick_room_code()
            self.verification_id = "VER-" + self.booking_id + "-demo"
            verifications = await self.booking_table("verifications")
            if verifications is not None and not self.is_service():
                store.rows = {}
                await workpeg.add_row(verifications["uuid"], {
                    "data": {
                        "verification_id": self.verification_id,
                        "booking_id": self.booking_id,
                        "guest_label": self.name.strip(),
                        "room_code": self.booked_room_code(),
                        "provider": "didit-demo",
                        "session_id": "didit-demo-" + self.booking_id,
                        "verification_url": "",
                        "provider_status": "approved",
                        "status": "verified",
                        "decision": "approved",
                        "reviewed_by": "",
                        "created_at": self.now_iso(),
                    },
                    "position": stamp,
                })
            self.verified = True
            self.face_stage = "verified"
            toast("Face match complete · Didit test mode")
        except Exception as e:
            self.error = str(e) or "The identity check could not run."
        self.busy = False

    async def confirm(self):
        if self.busy:
            return
        if self.card_number.strip() == "":
            self.error = "Enter the test card number to pay."
            return
        if self.card_expiry.strip() == "" or self.card_cvv.strip() == "":
            self.error = "Add the card expiry and CVV to continue."
            return
        digits = ""
        for ch in self.card_number:
            if ch >= "0" and ch <= "9":
                digits = digits + ch
        if digits != "4084084084084081":
            self.error = ("Declined in test mode. Use Paystack's test card"
                          " 4084 0840 8408 4081, CVV 408.")
            return
        if self.card_cvv.strip() != "408":
            self.error = "Test mode expects CVV 408 on the test card."
            return
        self.busy = True
        self.error = ""
        try:
            bookings = await self.booking_table("bookings")
            payments = await self.booking_table("payments")
            if bookings is None or payments is None:
                self.error = "This business has no bookings table yet."
                self.busy = False
                return
            stamp = 1001
            if self.booking_id == "":
                existing = await self.read_rows(bookings["uuid"], 1000)
                stamp = 1000 + len(existing) + 1
                self.booking_id = "BKG-" + str(stamp)
            else:
                stamp = int(self.booking_id[4:])
            booking_id = self.booking_id
            payment_id = "PAY-" + str(stamp)
            guest = self.name.strip() + " · " + self.guests
            start_at = self.check_in
            end_at = self.check_out
            if self.is_service():
                start_at = self.service_date + "T" + self.service_time + ":00"
                end_at = dates.add_minutes(start_at, 90) or start_at
                guest = self.name.strip() + " · party of " + self.party
            store.rows = {}
            store.trips_cache = None
            await workpeg.add_row(bookings["uuid"], {
                "data": {
                    "booking_id": booking_id,
                    "room_code": self.booked_room_code(),
                    "guest_label": guest,
                    "start_at": start_at,
                    "end_at": end_at,
                    "booking_status": "confirmed",
                },
                "position": stamp * 1000,
            })
            store.rows = {}
            store.trips_cache = None
            await workpeg.add_row(payments["uuid"], {
                "data": {
                    "payment_id": payment_id,
                    "booking_id": booking_id,
                    "payment_status": "confirmed",
                    "amount": self.total(),
                    "is_simulated": True,
                    "updated_at": self.now_iso(),
                },
                "position": stamp,
            })
            self.payment_ref = "PSK-TEST-" + str(stamp)
            self.step = 5
            toast("Payment received · Paystack test mode", kind="success")
        except Exception as e:
            self.error = str(e) or "The booking could not be saved."
        self.busy = False

    # -- build -----------------------------------------------------------

    def build(self):
        if self.loading:
            return Padding(LoadingState("Preparing your booking..."), all=28)
        if self.stay is None:
            return Padding(
                ErrorState(self.error or "This stay is no longer listed.",
                           Row(
                               Button("Try again", variant="outline-gray",
                                      icon="refresh", on_click=self.load_stay),
                               Button("Browse stays", variant="primary",
                                      icon="arrow-left", on_click=self.go_discover),
                               gap=8, align="center",
                           )),
                all=28,
            )
        if self.step == 5:
            return Padding(self.done_panel(), all=28)
        return Padding(
            Column(
                Row(
                    Button("Back to stay", variant="ghost", icon="arrow-left",
                           on_click=self.back_to_stay),
                    Spacer(),
                    Text("Identity check · Paystack test mode", variant="caption"),
                    gap=10, align="center",
                ),
                self.progress(),
                Row(
                    Column(self.step_body(), gap=16, align="stretch"),
                    self.summary(),
                    gap=24, align="start",
                ),
                gap=18, align="stretch",
            ),
            all=28,
        )

    def progress(self):
        if self.is_service():
            return Row(
                self.step_dot(1, "Date & time"),
                self.step_dot(2, "Your details"),
                self.step_dot(3, "Verify"),
                self.step_dot(4, "Pay"),
                gap=18, align="center",
            )
        return Row(
            self.step_dot(1, "Dates"),
            self.step_dot(2, "Guest & ID"),
            self.step_dot(3, "Verify"),
            self.step_dot(4, "Pay"),
            gap=18, align="center",
        )

    def step_dot(self, index, label):
        if index < self.step:
            return Row(Tag("✓ " + label, tone="success", dot=False), gap=6, align="center")
        if index == self.step:
            return Row(Tag(label, tone="accent", dot=True), gap=6, align="center")
        return Row(Text(label, variant="caption"), gap=6, align="center")

    def step_body(self):
        if self.step == 1:
            if self.is_service():
                return self.service_card()
            return self.dates_card()
        if self.step == 2:
            return self.guest_card()
        if self.step == 4:
            return self.checkout_card()
        return self.verify_card()

    def service_card(self):
        return Container(
            Column(
                Text(self.service_prompt(), weight="semibold",
                     style={"font-size": "20px", "font-weight": "700"}),
                Row(
                    Input(TextInput(value=self.service_date,
                                    on_change=self.set_service_date,
                                    placeholder="YYYY-MM-DD"), label="Date"),
                    Input(Select(options=["12:00", "13:00", "14:00", "17:00",
                                          "18:00", "19:00", "20:00", "21:00"],
                                 value=self.service_time,
                                 on_change=self.set_service_time, size="md"),
                          label="Time"),
                    Input(Select(options=["1", "2", "3", "4", "5", "6", "7", "8"],
                                 value=self.party, on_change=self.set_party,
                                 size="md"), label="Party size"),
                    gap=12, align="center",
                ),
                Text(self.service_note(), variant="caption"),
                self.error_note(),
                Row(
                    Spacer(),
                    Button("Continue", variant="primary", icon="arrow-right",
                           on_click=self.next_step),
                    gap=8, align="center",
                ),
                gap=14, align="stretch",
            ),
            style={"background": "#ffffff", "border": "1px solid " + BORDER,
                   "border-radius": "18px", "padding": "24px", "flex": "1"},
        )

    def service_prompt(self):
        if self.stay["kind"] == "Restaurant":
            return "When would you like the table?"
        if self.stay["kind"] == "Barber":
            return "When should we hold the chair?"
        return "When would you like your session?"

    def service_note(self):
        if self.stay["kind"] == "Restaurant":
            return "The table is held for 15 minutes past the time."
        if self.stay["kind"] == "Barber":
            return "Arrive five minutes early; late chairs may be released."
        return "Please arrive ten minutes early to change."

    def dates_card(self):
        return Container(
            Column(
                Text("When are you staying?", weight="semibold",
                     style={"font-size": "20px", "font-weight": "700"}),
                Row(
                    Input(TextInput(value=self.check_in, on_change=self.set_check_in,
                                    placeholder="YYYY-MM-DD"), label="Check-in"),
                    Input(TextInput(value=self.check_out, on_change=self.set_check_out,
                                    placeholder="YYYY-MM-DD"), label="Check-out"),
                    gap=12, align="center",
                ),
                Input(TextInput(value=self.guests, on_change=self.set_guests,
                                placeholder="2 adults"), label="Guests"),
                Row(
                    Text(str(self.nights()) + " night(s)", variant="caption"),
                    Spacer(),
                    Text("Rates in Naira, taxes included at checkout", variant="caption"),
                    gap=8, align="center",
                ),
                self.error_note(),
                Row(
                    Spacer(),
                    Button("Continue", variant="primary", icon="arrow-right",
                           on_click=self.next_step),
                    gap=8, align="center",
                ),
                gap=14, align="stretch",
            ),
            style={"background": "#ffffff", "border": "1px solid " + BORDER,
                   "border-radius": "18px", "padding": "24px", "flex": "1"},
        )

    def guest_card(self):
        return Container(
            Column(
                Text(self.guest_heading(), weight="semibold",
                     style={"font-size": "20px", "font-weight": "700"}),
                Input(TextInput(value=self.name, on_change=self.set_name,
                                placeholder="Full name as on your ID"), label="Lead guest"),
                Row(
                    Input(TextInput(value=self.email, on_change=self.set_email,
                                    placeholder="you@email.com"), label="Email"),
                    Input(TextInput(value=self.phone, on_change=self.set_phone,
                                    placeholder="+234 800 000 0000"), label="Phone"),
                    gap=12, align="center",
                ),
                Input(TextInput(value=self.notes, on_change=self.set_notes,
                                placeholder="Arrival time, accessibility, anything else"),
                      label="Requests (optional)"),
                Divider(),
                Text("Identity check", weight="semibold",
                     style={"font-size": "16px", "font-weight": "700"}),
                self.id_block(),
                self.error_note(),
                Row(
                    Button("Back", variant="outline-gray", icon="arrow-left",
                           on_click=self.back_step),
                    Spacer(),
                    Button("Continue", variant="primary", icon="arrow-right",
                           on_click=self.next_step),
                    gap=8, align="center",
                ),
                gap=14, align="stretch",
            ),
            style={"background": "#ffffff", "border": "1px solid " + BORDER,
                   "border-radius": "18px", "padding": "24px", "flex": "1"},
        )

    def guest_heading(self):
        if self.is_service():
            return "Who is booking?"
        return "Who is checking in?"

    def id_block(self):
        if self.is_service():
            return Column(
                Text("No ID is needed for this booking.", variant="muted"),
                gap=4, align="start",
            )
        if self.stay["requires_id"]:
            return Column(
                Select(options=["NIN", "Passport", "Driver's licence"],
                       value=self.id_type, on_change=self.set_id_type, size="md"),
                Input(TextInput(value=self.id_number, on_change=self.set_id_number,
                                placeholder="ID number"), label="ID number"),
                Row(
                    Chip("I will present the original at check-in",
                         selected=self.id_ready, on_click=self.mark_id),
                    gap=8, align="center",
                ),
                Text("Your ID is checked by the property at arrival. "
                     "We store only that it was verified.",
                     variant="caption"),
                gap=10, align="start",
            )
        return Column(
            Text("This property does not require an ID upload.", variant="muted"),
            gap=4, align="start",
        )

    def face_frame(self):
        return Container(
            Column(
                Icon("user", size=44, weight="thin"),
                Text("Position your face in the frame", variant="caption"),
                gap=8, align="center",
            ),
            style={
                "height": "200px", "border": "2px dashed #f4c8a8",
                "border-radius": "18px", "background": "#fff8f2",
                "display": "flex", "align-items": "center",
                "justify-content": "center", "width": "100%",
            },
        )

    def verify_card(self):
        if self.is_service():
            return Container(
                Column(
                    Tag("No ID needed", tone="neutral", dot=True),
                    Text("Skip the identity check", weight="semibold",
                         style={"font-size": "20px", "font-weight": "700"}),
                    Text("This booking does not need a face or ID check. "
                         "Continue to payment.", variant="muted"),
                    Row(
                        Spacer(),
                        Button("Continue to payment", variant="primary",
                               icon="arrow-right", on_click=self.to_payment),
                        gap=8, align="center",
                    ),
                    gap=14, align="stretch",
                ),
                style={"background": "#ffffff", "border": "1px solid " + BORDER,
                       "border-radius": "18px", "padding": "24px", "flex": "1"},
            )
        if self.face_stage == "verified":
            return Container(
                Column(
                    Tag("Didit · test mode", tone="success", dot=True),
                    Text("Face match complete", weight="semibold",
                         style={"font-size": "20px", "font-weight": "700"}),
                    Text("Liveness passed and the face matched the ID on file. "
                         "Simulated in this peg — no Didit request was made.",
                         variant="muted"),
                    Row(
                        Text("Reference", variant="caption"),
                        Text(self.verification_id, variant="caption"),
                        gap=8, align="center",
                    ),
                    Row(
                        Button("Run the check again", variant="outline-gray",
                               icon="refresh", on_click=self.reset_face),
                        Spacer(),
                        Button("Continue to payment", variant="primary",
                               icon="arrow-right", on_click=self.to_payment),
                        gap=8, align="center",
                    ),
                    gap=14, align="stretch",
                ),
                style={"background": "#ffffff", "border": "1px solid " + BORDER,
                       "border-radius": "18px", "padding": "24px", "flex": "1"},
            )
        if self.face_stage == "scanning":
            return Container(
                Column(
                    Tag("Didit · scanning", tone="accent", dot=True),
                    Text("Hold still, look at the camera", weight="semibold",
                         style={"font-size": "20px", "font-weight": "700"}),
                    self.face_frame(),
                    Progress(),
                    Text("Checking liveness, then matching your face to your ID.",
                         variant="caption"),
                    self.error_note(),
                    Row(
                        Spacer(),
                        Button("Complete face scan", variant="primary",
                               icon="shield-check", on_click=self.finish_scan),
                        gap=8, align="center",
                    ),
                    gap=14, align="stretch",
                ),
                style={"background": "#ffffff", "border": "1px solid " + BORDER,
                       "border-radius": "18px", "padding": "24px", "flex": "1"},
            )
        return Container(
            Column(
                Tag("Didit · test mode", tone="accent", dot=True),
                Text("Verify it's you", weight="semibold",
                     style={"font-size": "20px", "font-weight": "700"}),
                Text("A quick face check confirms the guest matches the ID "
                     "presented, so the desk can approve check-in.", variant="muted"),
                self.face_frame(),
                Row(
                    Icon("shield", size=14, weight="thin"),
                    Text("Simulated for this demo: the camera never opens and "
                         "nothing is sent to Didit.", variant="caption"),
                    gap=6, align="center",
                ),
                Row(
                    Button("Back", variant="outline-gray", icon="arrow-left",
                           on_click=self.back_step),
                    Spacer(),
                    Button("Start face check", variant="primary",
                           icon="shield-check", on_click=self.start_face),
                    gap=8, align="center",
                ),
                gap=14, align="stretch",
            ),
            style={"background": "#ffffff", "border": "1px solid " + BORDER,
                   "border-radius": "18px", "padding": "24px", "flex": "1"},
        )

    def start_face(self):
        self.error = ""
        self.face_stage = "scanning"

    async def finish_scan(self):
        await self.check_identity()

    def reset_face(self):
        self.verified = False
        self.verification_id = ""
        self.face_stage = "ready"

    def to_payment(self):
        self.error = ""
        self.step = 4

    def review_card(self):
        if self.is_service():
            return self.service_review_card()
        return Container(
            Column(
                Text("Review and pay", weight="semibold",
                     style={"font-size": "20px", "font-weight": "700"}),
                Row(Text("Stay", variant="muted"), Spacer(),
                    Text(self.stay["name"], variant="caption"), gap=8, align="center"),
                Row(Text("Dates", variant="muted"), Spacer(),
                    Text(self.check_in + " → " + self.check_out, variant="caption"),
                    gap=8, align="center"),
                Row(Text("Guests", variant="muted"), Spacer(),
                    Text(self.guests, variant="caption"), gap=8, align="center"),
                Row(Text("Lead guest", variant="muted"), Spacer(),
                    Text(self.name, variant="caption"), gap=8, align="center"),
                Divider(),
                Row(Text("Room total", variant="muted"), Spacer(),
                    Text(self.money(self.subtotal()), variant="caption"),
                    gap=8, align="center"),
                Row(Text("Taxes & service", variant="muted"), Spacer(),
                    Text(self.money(self.fees()), variant="caption"),
                    gap=8, align="center"),
                Row(Text("Total", weight="semibold"), Spacer(),
                    Text(self.money(self.total()), weight="semibold",
                         style={"font-weight": "700", "color": INK}),
                    gap=8, align="center"),
                Row(Text("Identity check", variant="muted"), Spacer(),
                    Text("Demo provider · runs on the next step", variant="caption"),
                    gap=8, align="center"),
                self.error_note(),
                Row(
                    Button("Back", variant="outline-gray", icon="arrow-left",
                           on_click=self.back_step),
                    Spacer(),
                    Button("Verify identity & continue", variant="primary",
                           icon="shield-check", on_click=self.check_identity),
                    gap=8, align="center",
                ),
                gap=12, align="stretch",
            ),
            style={"background": "#ffffff", "border": "1px solid " + BORDER,
                   "border-radius": "18px", "padding": "24px", "flex": "1"},
        )

    def checkout_card(self):
        return Container(
            Column(
                Row(
                    Tag("Paystack · test mode", tone="accent", dot=True),
                    Spacer(),
                    Text(self.money(self.total()), weight="semibold",
                         style={"font-size": "22px", "font-weight": "700",
                                "color": INK}),
                    gap=8, align="center",
                ),
                Text("No real money moves in test mode. Paystack's published test"
                     " card is filled in — change it to any other number to see"
                     " a declined charge.", variant="caption"),
                Row(
                    Tag("Didit verified · test mode", tone="success", dot=True),
                    Spacer(),
                    Text(self.booking_id, variant="caption"),
                    gap=8, align="center",
                ),
                Input(TextInput(value=self.card_number,
                                on_change=self.set_card_number,
                                placeholder="4084 0840 8408 4081"),
                      label="Card number"),
                Row(
                    Input(TextInput(value=self.card_expiry,
                                    on_change=self.set_card_expiry,
                                    placeholder="MM/YY"), label="Expiry"),
                    Input(TextInput(value=self.card_cvv,
                                    on_change=self.set_card_cvv,
                                    placeholder="CVV"), label="CVV"),
                    gap=12, align="center",
                ),
                Row(Icon("shield", size=14, weight="thin"),
                    Text("Test card: 4084 0840 8408 4081 · any future expiry ·"
                         " CVV 408", variant="caption"),
                    gap=6, align="center"),
                self.error_note(),
                Row(
                    Button("Back", variant="outline-gray", icon="arrow-left",
                           on_click=self.back_step),
                    Spacer(),
                    Button("Pay " + self.money(self.total()), variant="primary",
                           icon="shield", on_click=self.confirm),
                    gap=8, align="center",
                ),
                gap=14, align="stretch",
            ),
            style={"background": "#ffffff", "border": "1px solid " + BORDER,
                   "border-radius": "18px", "padding": "24px", "flex": "1"},
        )

    def service_review_card(self):
        return Container(
            Column(
                Text("Review and pay", weight="semibold",
                     style={"font-size": "20px", "font-weight": "700"}),
                Row(Text("Venue", variant="muted"), Spacer(),
                    Text(self.stay["name"], variant="caption"), gap=8, align="center"),
                Row(Text("Date", variant="muted"), Spacer(),
                    Text(self.service_date, variant="caption"), gap=8, align="center"),
                Row(Text("Time", variant="muted"), Spacer(),
                    Text(self.service_time, variant="caption"), gap=8, align="center"),
                Row(Text("Party", variant="muted"), Spacer(),
                    Text(self.party, variant="caption"), gap=8, align="center"),
                Row(Text("Name", variant="muted"), Spacer(),
                    Text(self.name, variant="caption"), gap=8, align="center"),
                Divider(),
                Row(Text(self.rate_word(), variant="muted"), Spacer(),
                    Text(self.money(self.stay["price"]), variant="caption"),
                    gap=8, align="center"),
                Row(Text("Total", weight="semibold"), Spacer(),
                    Text(self.money(self.total()), weight="semibold",
                         style={"font-weight": "700", "color": INK}),
                    gap=8, align="center"),
                self.error_note(),
                Row(
                    Button("Back", variant="outline-gray", icon="arrow-left",
                           on_click=self.back_step),
                    Spacer(),
                    Button("Verify identity & continue", variant="primary",
                           icon="shield-check", on_click=self.check_identity),
                    gap=8, align="center",
                ),
                gap=12, align="stretch",
            ),
            style={"background": "#ffffff", "border": "1px solid " + BORDER,
                   "border-radius": "18px", "padding": "24px", "flex": "1"},
        )

    def rate_word(self):
        if self.stay["kind"] == "Restaurant":
            return "Per person"
        if self.stay["kind"] == "Barber":
            return "Per cut"
        return "Per session"

    def summary(self):
        if self.is_service():
            return self.service_summary()
        return Container(
            Column(
                Image(self.stay["photo"], width="100%", height=140, fit="cover",
                      radius=12, alt=self.stay["name"]),
                Text(self.stay["name"], weight="semibold", style={"font-size": "16px"}),
                Text(self.stay["area"] + ", " + self.stay["city"], variant="caption"),
                Divider(),
                Row(Text("Nights", variant="muted"), Spacer(),
                    Text(str(self.nights()), variant="caption"), gap=8, align="center"),
                Row(Text("Nightly rate", variant="muted"), Spacer(),
                    Text(self.money(self.stay["price"]), variant="caption"),
                    gap=8, align="center"),
                Divider(),
                Row(Text("Due today", variant="muted"), Spacer(),
                    Text(self.money(self.total()), weight="semibold",
                         style={"font-weight": "700"}), gap=8, align="center"),
                gap=10, align="stretch",
            ),
            style={"background": "#fff8f2", "border": "1px solid #f6dcc6",
                   "border-radius": "18px", "padding": "18px", "width": "320px"},
        )

    def service_summary(self):
        return Container(
            Column(
                Image(self.stay["photo"], width="100%", height=140, fit="cover",
                      radius=12, alt=self.stay["name"]),
                Text(self.stay["name"], weight="semibold",
                     style={"font-size": "16px"}),
                Text(self.stay["area"] + ", " + self.stay["city"],
                     variant="caption"),
                Divider(),
                Row(Text("Date", variant="muted"), Spacer(),
                    Text(self.service_date or "—", variant="caption"),
                    gap=8, align="center"),
                Row(Text("Time", variant="muted"), Spacer(),
                    Text(self.service_time, variant="caption"), gap=8, align="center"),
                Row(Text("Party", variant="muted"), Spacer(),
                    Text(self.party, variant="caption"), gap=8, align="center"),
                Divider(),
                Row(Text("Due today", variant="muted"), Spacer(),
                    Text(self.money(self.total()), weight="semibold",
                         style={"font-weight": "700"}), gap=8, align="center"),
                gap=10, align="stretch",
            ),
            style={"background": "#fff8f2", "border": "1px solid #f6dcc6",
                   "border-radius": "18px", "padding": "18px", "width": "320px"},
        )

    def error_note(self):
        if self.error != "":
            return Row(
                Icon("alert-circle", size=14, weight="thin"),
                Text(self.error, variant="caption", style={"color": "#b3261e"}),
                gap=6, align="center",
            )
        return Text("")

    def done_when(self):
        if self.is_service():
            return ("Request " + self.booking_id + " · " + self.service_date
                    + " at " + self.service_time + " · party of " + self.party)
        return ("Request " + self.booking_id + " · " + self.check_in
                + " → " + self.check_out + " · " + self.guests)

    def done_note(self):
        if self.is_service():
            return ("The venue has been notified. Identity verified with the demo"
                    " provider, and " + self.money(self.total()) + " was taken in"
                    " Paystack test mode (" + self.payment_ref + "). No real"
                    " money moved.")
        return ("The property has been notified. Identity verified with the demo"
                " provider, and " + self.money(self.total()) + " was taken in"
                " Paystack test mode (" + self.payment_ref + "). No real money"
                " moved.")

    def browse_label(self):
        if self.is_service():
            return "Browse more places"
        return "Browse more stays"

    def done_panel(self):
        return Column(
            Container(
                Column(
                    Tag("Paid · confirmed", tone="success", dot=True),
                    Text("You're going to " + self.stay["name"], weight="semibold",
                         style={"font-size": "30px", "letter-spacing": "-0.02em",
                                "font-weight": "700"}),
                    Text("Booking " + self.booking_id + " · " + self.check_in +
                         " → " + self.check_out + " · " + self.guests,
                         variant="muted"),
                    Text(self.done_note(), variant="muted"),
                    Row(
                        Button("View my trips", variant="primary", icon="calendar",
                               on_click=self.go_trips),
                        Button(self.browse_label(), variant="outline-gray",
                               icon="search", on_click=self.go_discover),
                        gap=10, align="center",
                    ),
                    gap=12, align="start",
                ),
                style={"background": "#ffffff", "border": "1px solid " + BORDER,
                       "border-radius": "20px", "padding": "32px",
                       "max-width": "620px"},
            ),
            align="center",
        )


# ── Guest trips ──────────────────────────────────────────────────────────

class TripsPage(App):
    """Everything this guest has booked, with the property's workflow state."""

    loading = State(True)
    error = State("")
    rows = State([])

    async def booking_table(self, name):
        defs = {}
        defs["bookings"] = [
            {"id": "booking_id", "name": "booking_id", "type": "text", "position": 1000, "required": True},
            {"id": "room_code", "name": "room_code", "type": "text", "position": 2000, "required": True},
            {"id": "guest_label", "name": "guest_label", "type": "text", "position": 3000, "required": True},
            {"id": "start_at", "name": "start_at", "type": "datetime", "position": 4000, "required": True},
            {"id": "end_at", "name": "end_at", "type": "datetime", "position": 5000, "required": True},
            {"id": "booking_status", "name": "booking_status", "type": "text", "position": 6000},
        ]
        defs["payments"] = [
            {"id": "payment_id", "name": "payment_id", "type": "text", "position": 1000, "required": True},
            {"id": "booking_id", "name": "booking_id", "type": "text", "position": 2000, "required": True},
            {"id": "payment_status", "name": "payment_status", "type": "text", "position": 3000, "required": True},
            {"id": "amount", "name": "amount", "type": "number", "position": 4000},
            {"id": "is_simulated", "name": "is_simulated", "type": "boolean", "position": 5000},
            {"id": "updated_at", "name": "updated_at", "type": "datetime", "position": 6000},
        ]
        key = str(store.business) + ":" + name
        try:
            # Filtered by namespace first: one exact call, and it cannot miss
            # a table that the unfiltered list left on a later page.
            for t in await workpeg.get_tables(name):
                if t.get("name") == name or t.get("namespace") == name:
                    store.tables[key] = t
                    return t
        except Exception:
            pass
        try:
            for t in await workpeg.get_tables():
                store.tables[str(store.business) + ":" + str(t.get("name"))] = t
                if t.get("namespace"):
                    store.tables[str(store.business) + ":" + str(t.get("namespace"))] = t
                if t.get("name") == name or t.get("namespace") == name:
                    store.tables[key] = t
                    return t
        except Exception:
            pass
        definition = defs.get(name)
        if definition is None:
            return None
        try:
            created = await workpeg.create_table({
                "name": name,
                "namespace": name,
                "permission": "760",
                "columns": definition,
            })
            store.tables[key] = created
            return created
        except Exception:
            try:
                for t in await workpeg.get_tables(name):
                    if t.get("name") == name or t.get("namespace") == name:
                        store.tables[key] = t
                        return t
            except Exception:
                pass

    def go_discover(self):
        navigate(biz_url("/discover"))

    async def read_rows(self, table_uuid, limit):
        key = str(store.business) + ":rows:" + str(table_uuid) + ":" + str(limit)
        cached = store.rows.get(key)
        if cached is not None:
            return cached
        rows = await workpeg.get_rows(table_uuid, limit=limit)
        store.rows[key] = rows
        return rows

    async def on_mount(self):
        set_title("My trips")
        if store.trips_cache is not None:
            # This session already fetched them: paint, then refresh quietly.
            self.rows = store.trips_cache
            self.loading = False
            await self.refresh()
            return
        await self.load_trips()

    async def refresh(self):
        """Reload without replacing what is already on screen."""
        await self._load(False)

    async def load_trips(self):
        await self._load(True)

    async def _load(self, show_spinner):
        if show_spinner:
            self.loading = True
            self.error = ""
        try:
            table = await self.booking_table("bookings")
            items = []
            if table is not None:
                for row in await self.read_rows(table["uuid"], 200):
                    data = row.get("data") or {}
                    item = {}
                    item["id"] = str(data.get("booking_id") or "")
                    item["room_code"] = str(data.get("room_code") or "")
                    item["guest"] = str(data.get("guest_label") or "")
                    item["start"] = str(data.get("start_at") or "")
                    item["end"] = str(data.get("end_at") or "")
                    item["status"] = str(data.get("booking_status") or "pending")
                    items.append(item)
                items.reverse()
                self.rows = items
                store.trips_cache = items
            elif show_spinner:
                self.rows = []
                store.trips_cache = []
        except Exception as e:
            if show_spinner:
                self.error = str(e) or "Your trips could not be loaded."
        if show_spinner:
            self.loading = False

    def build(self):
        if self.loading:
            return Padding(LoadingState("Collecting your trips..."), all=28)
        if self.error != "":
            return Padding(
                ErrorState(self.error, Button("Try again", variant="outline-gray",
                                              icon="refresh", on_click=self.load_trips)),
                all=28,
            )
        if len(self.rows) == 0:
            return Padding(
                EmptyState("calendar", "No trips yet",
                           "Book a stay and it will show up here with its status.",
                           Button("Discover stays", variant="primary", icon="search",
                                  on_click=self.go_discover)),
                all=28,
            )
        return Column(
            Row(
                Column(
                    Text("My trips", weight="semibold",
                         style={"font-size": "28px", "letter-spacing": "-0.02em",
                                "font-weight": "700"}),
                    Text(str(len(self.rows)) + " booking(s)", variant="muted"),
                    gap=2,
                ),
                Spacer(),
                Button("Discover stays", variant="outline-gray", icon="search",
                       on_click=self.go_discover),
                gap=12, align="center",
            ),
            Column(*[self.trip_card(item) for item in self.rows],
                   gap=12, align="stretch"),
            gap=20, align="stretch",
        )

    def trip_card(self, item):
        return Container(
            Column(
                Row(
                    Row(
                        Icon("building", size=16, weight="thin"),
                        Text(item["room_code"], weight="semibold"),
                        gap=8, align="center",
                    ),
                    Spacer(),
                    Tag(item["status"], tone="accent", dot=True),
                    gap=8, align="center",
                ),
                Text(item["guest"], variant="caption"),
                Row(
                    Text(item["start"], variant="muted"),
                    Text("→", variant="caption"),
                    Text(item["end"], variant="muted"),
                    gap=8, align="center",
                ),
                Divider(),
                self.trail(item["status"]),
                gap=10, align="stretch",
            ),
            style={"background": "#ffffff", "border": "1px solid " + BORDER,
                   "border-radius": "16px", "padding": "18px"},
        )

    def trail(self, status):
        return Row(
            self.node("Requested", status, "requested", True),
            self.node("Confirmed", status, "confirmed", False),
            self.node("Checked in", status, "checked_in", False),
            self.node("Completed", status, "completed", False),
            gap=6, align="center",
        )

    def node(self, label, status, stage, always):
        if always:
            return Tag(label, tone="success", dot=False)
        if status == stage:
            return Tag(label, tone="success", dot=False)
        return Tag(label, tone="neutral", dot=False)
