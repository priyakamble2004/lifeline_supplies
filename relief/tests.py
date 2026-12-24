from datetime import timedelta
from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from .models import Profile, Item, Centre, SupplyRequest


# ---------- Model 1: Profile ----------
class ProfileTest(TestCase):
    def test_role_is_saved_and_linked_to_user(self):
        user = User.objects.create_user("m1", password="Passw0rd!x")
        Profile.objects.create(user=user, role="manager")
        self.assertEqual(user.profile.role, "manager")


# ---------- Model 2: Item ----------
class ItemTest(TestCase):
    def setUp(self):
        self.manager = User.objects.create_user("m1", password="Passw0rd!x")

    def make(self, **changes):
        data = dict(manager=self.manager, name="Water", warehouse="Pune", unit="litres", quantity=100, low_level=10)
        data.update(changes)
        return Item.objects.create(**data)

    def test_low_stock_when_quantity_at_or_below_level(self):
        self.assertTrue(self.make(quantity=10).is_low)    # equal to the level
        self.assertTrue(self.make(quantity=5).is_low)     # below the level
        self.assertFalse(self.make(quantity=11).is_low)   # above the level

    def test_expiring_within_30_days(self):
        today = timezone.localdate()
        self.assertTrue(self.make(expiry_date=today + timedelta(days=10)).expiring)
        self.assertTrue(self.make(expiry_date=today - timedelta(days=1)).expiring)   # already expired
        self.assertFalse(self.make(expiry_date=today + timedelta(days=90)).expiring)
        self.assertFalse(self.make(expiry_date=None).expiring)                       # no date given


# ---------- Model 3: Centre ----------
class CentreTest(TestCase):
    def test_people_starts_at_zero(self):
        user = User.objects.create_user("c1", password="Passw0rd!x")
        centre = Centre.objects.create(user=user, name="Camp A", city="Pune")
        self.assertEqual(centre.people, 0)


# ---------- Model 4: SupplyRequest ----------
class SupplyRequestTest(TestCase):
    def setUp(self):
        manager = User.objects.create_user("m1", password="Passw0rd!x")
        camp_user = User.objects.create_user("c1", password="Passw0rd!x")
        self.item = Item.objects.create(manager=manager, name="Rice", warehouse="Pune", unit="kg", quantity=500)
        self.centre = Centre.objects.create(user=camp_user, name="Camp A", city="Pune", people=200)

    def test_new_request_is_pending(self):
        req = SupplyRequest.objects.create(centre=self.centre, item=self.item, quantity=50)
        self.assertEqual(req.status, "Pending")
        self.assertEqual(req.step, 1)

    def test_step_numbers_follow_the_status(self):
        req = SupplyRequest(centre=self.centre, item=self.item, quantity=50)
        for status, step in [("Pending", 1), ("Approved", 2), ("Dispatched", 3), ("Delivered", 4), ("Rejected", 0)]:
            req.status = status
            self.assertEqual(req.step, step)


# ---------- All models together: the approval flow ----------
class ApprovalFlowTest(TestCase):
    def setUp(self):
        self.manager = User.objects.create_user("m1", password="Passw0rd!x")
        Profile.objects.create(user=self.manager, role="manager")
        camp_user = User.objects.create_user("c1", password="Passw0rd!x")
        Profile.objects.create(user=camp_user, role="centre")
        self.centre = Centre.objects.create(user=camp_user, name="Camp A", city="Pune", people=200)
        self.item = Item.objects.create(manager=self.manager, name="Water", warehouse="Pune", unit="litres", quantity=1000)
        self.client.login(username="m1", password="Passw0rd!x")

    def act(self, req, action):
        self.client.post(f"/requests/{req.id}/{action}/")
        req.refresh_from_db()
        self.item.refresh_from_db()

    def test_approve_reduces_stock_then_dispatch_and_deliver(self):
        req = SupplyRequest.objects.create(centre=self.centre, item=self.item, quantity=400)
        self.act(req, "approve")
        self.assertEqual((req.status, self.item.quantity), ("Approved", 600))
        self.act(req, "dispatch")
        self.assertEqual((req.status, self.item.quantity), ("Dispatched", 600))
        self.act(req, "deliver")
        self.assertEqual((req.status, self.item.quantity), ("Delivered", 600))

    def test_cannot_approve_more_than_stock(self):
        req = SupplyRequest.objects.create(centre=self.centre, item=self.item, quantity=5000)
        self.act(req, "approve")
        self.assertEqual((req.status, self.item.quantity), ("Pending", 1000))

    def test_cannot_skip_a_step(self):
        req = SupplyRequest.objects.create(centre=self.centre, item=self.item, quantity=100)
        self.act(req, "deliver")                       # Pending cannot jump to Delivered
        self.assertEqual(req.status, "Pending")

    def test_reject_leaves_stock_alone(self):
        req = SupplyRequest.objects.create(centre=self.centre, item=self.item, quantity=100)
        self.act(req, "reject")
        self.assertEqual((req.status, self.item.quantity), ("Rejected", 1000))


# =====================================================================
#  MODULE TESTS: one class per module, so you can test them one by one
#  Run one module:  python manage.py test relief.tests.Module1_Authentication
# =====================================================================
from django.test import Client

PASSWORD = "Passw0rd!x"


def make_manager(name="m1"):
    user = User.objects.create_user(name, password=PASSWORD)
    Profile.objects.create(user=user, role="manager")
    return user


def make_camp(name="c1", people=200):
    user = User.objects.create_user(name, password=PASSWORD)
    Profile.objects.create(user=user, role="centre")
    return Centre.objects.create(user=user, name="Camp " + name, city="Pune", people=people)


def make_item(manager, **changes):
    data = dict(manager=manager, name="Water", warehouse="Pune", unit="litres", quantity=1000, low_level=10)
    data.update(changes)
    return Item.objects.create(**data)


def login(username):
    client = Client()
    client.login(username=username, password=PASSWORD)
    return client


class Module1_Authentication(TestCase):
    """Register, log in, log out, and keep the two roles apart."""

    def test_manager_can_register(self):
        r = self.client.post("/register/", {"username": "m1", "password": PASSWORD, "role": "manager"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(User.objects.get(username="m1").profile.role, "manager")

    def test_camp_registers_with_name_and_city_only(self):
        self.client.post("/register/", {"username": "c1", "password": PASSWORD, "role": "centre",
                                        "centre_name": "Camp A", "city": "Pune"})
        self.assertEqual(Centre.objects.get(name="Camp A").people, 0)

    def test_empty_registration_shows_message(self):
        r = self.client.post("/register/", {"username": "", "password": "", "role": "manager"})
        self.assertContains(r, "Enter the username")

    def test_duplicate_username_is_refused(self):
        make_manager("m1")
        r = self.client.post("/register/", {"username": "m1", "password": PASSWORD, "role": "manager"})
        self.assertContains(r, "That username is taken")

    def test_login_and_wrong_password(self):
        make_manager("m1")
        ok = self.client.post("/login/", {"username": "m1", "password": PASSWORD})
        self.assertEqual(ok.status_code, 302)
        bad = Client().post("/login/", {"username": "m1", "password": "wrong"})
        self.assertContains(bad, "Wrong username or password")

    def test_visitor_is_sent_to_login(self):
        self.assertRedirects(self.client.get("/"), "/login/?next=/")

    def test_roles_are_kept_apart(self):
        make_manager("m1")
        make_camp("c1")
        self.assertRedirects(login("c1").get("/stock/"), "/", fetch_redirect_response=False)
        self.assertRedirects(login("m1").get("/my-requests/"), "/", fetch_redirect_response=False)


class Module2_StockManagement(TestCase):
    """Manager adds, tops up and removes supplies."""

    def setUp(self):
        self.manager = make_manager("m1")
        self.client = login("m1")

    def test_add_supply(self):
        # tapping the rice picture fills in the name; nothing is typed
        self.client.post("/stock/", {"picture": "rice", "warehouse": "Pune", "quantity": 50, "unit": "kg", "low_level": 5})
        item = Item.objects.get(name="Rice")
        self.assertEqual((item.manager, item.quantity), (self.manager, 50))

    def test_other_supply_needs_a_typed_name(self):
        r = self.client.post("/stock/", {"picture": "box", "warehouse": "Pune", "quantity": 5, "unit": "units", "low_level": 5})
        self.assertContains(r, "Type the name of this supply")
        self.client.post("/stock/", {"picture": "box", "name": "Tarpaulin", "warehouse": "Pune", "quantity": 5, "unit": "units", "low_level": 5})
        self.assertTrue(Item.objects.filter(name="Tarpaulin").exists())

    def test_same_supply_same_warehouse_is_topped_up(self):
        data = {"picture": "rice", "warehouse": "Pune", "quantity": 50, "unit": "kg", "low_level": 5}
        self.client.post("/stock/", data)
        self.client.post("/stock/", data)
        self.assertEqual(Item.objects.get(name="Rice").quantity, 100)

    def test_empty_form_shows_messages(self):
        r = self.client.post("/stock/", {"name": "", "warehouse": "", "quantity": ""})
        self.assertContains(r, "Tap a picture to choose the supply")
        self.assertContains(r, "Enter the warehouse name")
        self.assertEqual(Item.objects.count(), 0)

    def test_add_more_stock(self):
        item = make_item(self.manager, quantity=10)
        self.client.post(f"/stock/{item.id}/add/", {"qty": 5})
        item.refresh_from_db()
        self.assertEqual(item.quantity, 15)

    def test_zero_or_text_quantity_is_ignored(self):
        item = make_item(self.manager, quantity=10)
        for bad in ("0", "abc", ""):
            self.client.post(f"/stock/{item.id}/add/", {"qty": bad})
        item.refresh_from_db()
        self.assertEqual(item.quantity, 10)

    def test_remove_supply(self):
        item = make_item(self.manager)
        self.client.post(f"/stock/{item.id}/delete/")
        self.assertFalse(Item.objects.filter(pk=item.pk).exists())

    def test_cannot_touch_another_managers_supply(self):
        other = make_manager("m2")
        item = make_item(other)
        self.assertEqual(self.client.post(f"/stock/{item.id}/delete/").status_code, 404)


class Module3_CampRequests(TestCase):
    """Camp browses supplies, requests them and saves its number of people."""

    def setUp(self):
        self.manager = make_manager("m1")
        self.centre = make_camp("c1", people=0)
        self.item = make_item(self.manager, quantity=100)
        self.client = login("c1")

    def test_supplies_are_listed(self):
        self.assertContains(self.client.get("/"), "Water")

    def test_valid_request_is_pending(self):
        self.client.post("/", {"item": self.item.id, "qty": 30})
        req = SupplyRequest.objects.get()
        self.assertEqual((req.status, req.quantity, req.centre), ("Pending", 30, self.centre))

    def test_cannot_request_more_than_stock_or_bad_numbers(self):
        for bad in ("101", "0", "abc", ""):
            self.client.post("/", {"item": self.item.id, "qty": bad})
        self.assertEqual(SupplyRequest.objects.count(), 0)

    def test_save_number_of_people(self):
        self.client.post("/", {"save_people": 1, "people": "150"})
        self.centre.refresh_from_db()
        self.assertEqual(self.centre.people, 150)
        self.client.post("/", {"save_people": 1, "people": ""})   # empty keeps the old number
        self.centre.refresh_from_db()
        self.assertEqual(self.centre.people, 150)

    def test_my_requests_shows_only_own_requests(self):
        other = make_camp("c2")
        SupplyRequest.objects.create(centre=self.centre, item=self.item, quantity=10)
        SupplyRequest.objects.create(centre=other, item=self.item, quantity=77)
        page = self.client.get("/my-requests/")
        self.assertContains(page, "10 litres")
        self.assertNotContains(page, "77 litres")


class Module4_ApprovalAndTracking(TestCase):
    """Manager approves, rejects, dispatches and delivers; stock changes only at approval."""

    def setUp(self):
        self.manager = make_manager("m1")
        self.centre = make_camp("c1")
        self.item = make_item(self.manager, quantity=1000)
        self.req = SupplyRequest.objects.create(centre=self.centre, item=self.item, quantity=400)
        self.client = login("m1")

    def act(self, action):
        self.client.post(f"/requests/{self.req.id}/{action}/")
        self.req.refresh_from_db()
        self.item.refresh_from_db()

    def test_full_path(self):
        for action, status, stock in [("approve", "Approved", 600), ("dispatch", "Dispatched", 600), ("deliver", "Delivered", 600)]:
            self.act(action)
            self.assertEqual((self.req.status, self.item.quantity), (status, stock))

    def test_repeat_approval_does_not_take_stock_twice(self):
        self.act("approve")
        self.act("approve")
        self.assertEqual(self.item.quantity, 600)

    def test_reject_only_from_pending(self):
        self.act("approve")
        self.act("reject")
        self.assertEqual(self.req.status, "Approved")

    def test_a_camp_cannot_approve(self):
        camp = login("c1")
        camp.post(f"/requests/{self.req.id}/approve/")
        self.req.refresh_from_db()
        self.assertEqual(self.req.status, "Pending")

    def test_manager_sees_only_requests_for_own_supplies(self):
        other = make_manager("m2")
        theirs = SupplyRequest.objects.create(centre=self.centre, item=make_item(other, name="Tents"), quantity=3)
        page = self.client.get("/requests/")
        self.assertContains(page, "Water")
        self.assertNotContains(page, "Tents")
        self.assertEqual(self.client.post(f"/requests/{theirs.id}/approve/").status_code, 404)


class Module5_Alerts(TestCase):
    """Low-stock and expiry lists on the manager's home page."""

    def test_home_lists_low_and_expiring_items(self):
        manager = make_manager("m1")
        today = timezone.localdate()
        make_item(manager, name="Low item", quantity=3, low_level=10)
        make_item(manager, name="Fine item", quantity=500, low_level=10)
        make_item(manager, name="Old item", quantity=500, expiry_date=today + timedelta(days=5))
        r = login("m1").get("/")
        self.assertEqual([i.name for i in r.context["low"]], ["Low item"])
        self.assertEqual([i.name for i in r.context["expiring"]], ["Old item"])
        self.assertEqual(r.context["count"], 3)

    def test_waiting_requests_are_counted(self):
        manager = make_manager("m1")
        item = make_item(manager)
        centre = make_camp("c1")
        SupplyRequest.objects.create(centre=centre, item=item, quantity=5)
        SupplyRequest.objects.create(centre=centre, item=item, quantity=5, status="Delivered")
        self.assertEqual(login("m1").get("/").context["pending"], 1)


class Module6_Calculator(TestCase):
    """The requirement calculator page (the arithmetic itself runs in the browser)."""

    def test_only_supplies_with_a_daily_need_are_listed(self):
        manager = make_manager("m1")
        make_item(manager, name="Water", daily_need=2)
        make_item(manager, name="Blankets", daily_need=0)
        make_camp("c1", people=200)
        page = login("c1").get("/calculator/")
        self.assertContains(page, "Water")
        self.assertNotContains(page, "Blankets")
        self.assertContains(page, 'value="200"')

    def test_the_formula(self):
        # same maths as the page: needed = daily need x people x days; shortage never below zero
        need = round(2 * 200 * 1, 1)
        self.assertEqual(need, 400)
        self.assertEqual(max(0, need - 600), 0)      # enough
        self.assertEqual(max(0, need - 150), 250)    # short by 250


class Integration_FullFlow(TestCase):
    """All modules together, the way a real user would go through them."""

    def test_camp_asks_manager_delivers_camp_sees_progress(self):
        manager = make_manager("m1")
        camp_centre = make_camp("c1")
        item = make_item(manager, quantity=500)
        camp, boss = login("c1"), login("m1")
        camp.post("/", {"item": item.id, "qty": 200})
        req = SupplyRequest.objects.get()
        for action in ("approve", "dispatch", "deliver"):
            boss.post(f"/requests/{req.id}/{action}/")
        req.refresh_from_db()
        item.refresh_from_db()
        self.assertEqual((req.status, item.quantity), ("Delivered", 300))
        self.assertEqual(req.step, 4)
        self.assertContains(camp.get("/my-requests/"), "200 litres")


# =====================================================================
#  Individuals and picture icons
# =====================================================================
def make_person(name="p1", people=4):
    user = User.objects.create_user(name, password=PASSWORD)
    Profile.objects.create(user=user, role="person")
    return Centre.objects.create(user=user, kind="person", name="Family " + name, city="Pune", people=people)


class Individuals(TestCase):
    """People and families can register and request supplies, just like camps."""

    def test_individual_can_register_with_name_and_town(self):
        r = self.client.post("/register/", {"username": "p1", "password": PASSWORD, "role": "person",
                                            "centre_name": "Ravi Kumar", "city": "Pune"})
        self.assertEqual(r.status_code, 302)
        person = Centre.objects.get(name="Ravi Kumar")
        self.assertEqual((person.kind, person.people), ("person", 0))
        self.assertEqual(person.user.profile.role, "person")

    def test_individual_registration_messages(self):
        r = self.client.post("/register/", {"username": "p1", "password": PASSWORD, "role": "person"})
        self.assertContains(r, "Enter your name")
        self.assertContains(r, "Enter the town or city")

    def test_individual_can_request_and_manager_sees_it(self):
        manager = make_manager("m1")
        item = make_item(manager, quantity=100)
        make_person("p1")
        login("p1").post("/", {"item": item.id, "qty": 10})
        req = SupplyRequest.objects.get()
        self.assertEqual((req.status, req.centre.kind), ("Pending", "person"))
        page = login("m1").get("/requests/")
        self.assertContains(page, "Family p1")
        self.assertContains(page, "Individual")

    def test_individual_pages_open_but_manager_pages_do_not(self):
        make_manager("m1")
        make_person("p1")
        person = login("p1")
        for url in ("/", "/my-requests/", "/calculator/"):
            self.assertEqual(person.get(url).status_code, 200)
        self.assertRedirects(person.get("/stock/"), "/", fetch_redirect_response=False)
        self.assertRedirects(person.get("/requests/"), "/", fetch_redirect_response=False)

    def test_individual_cannot_approve(self):
        manager = make_manager("m1")
        item = make_item(manager)
        centre = make_person("p1")
        req = SupplyRequest.objects.create(centre=centre, item=item, quantity=5)
        login("p1").post(f"/requests/{req.id}/approve/")
        req.refresh_from_db()
        self.assertEqual(req.status, "Pending")


class PictureIcons(TestCase):
    """Each supply gets a picture chosen from words in its name."""

    def test_icon_is_picked_from_the_name(self):
        manager = make_manager("m1")
        cases = {"Drinking water": "water", "Biscuit packs": "biscuit", "Rice": "rice", "ORS sachets": "medicine",
                 "Blankets": "blanket", "Soap bars": "soap", "Sanitary napkin packs": "pads", "Tents": "box"}
        for name, picture in cases.items():
            self.assertEqual(make_item(manager, name=name).icon, f"relief/img/{picture}.svg", name)

    def test_camp_page_shows_the_pictures(self):
        manager = make_manager("m1")
        make_item(manager, name="Drinking water")
        make_camp("c1")
        self.assertContains(login("c1").get("/"), "relief/img/water.svg")


class PicturePicker(TestCase):
    """The manager can choose the picture when adding a supply."""

    def setUp(self):
        self.manager = make_manager("m1")
        self.client = login("m1")

    def add(self, name, picture=""):
        return self.client.post("/stock/", {"name": name, "warehouse": "Pune", "quantity": 10, "unit": "kg",
                                            "low_level": 5, "picture": picture})

    def test_chosen_picture_is_used(self):
        self.add("Special mix", "rice")
        self.assertEqual(Item.objects.get().icon, "relief/img/rice.svg")

    def test_chosen_picture_beats_the_name(self):
        self.add("Drinking water", "milk")
        self.assertEqual(Item.objects.get().icon, "relief/img/milk.svg")

    def test_without_a_choice_the_name_decides(self):
        self.add("Drinking water")
        self.assertEqual(Item.objects.get().icon, "relief/img/water.svg")

    def test_unknown_name_gets_the_box(self):
        self.add("Tarpaulin")
        self.assertEqual(Item.objects.get().icon, "relief/img/box.svg")

    def test_invalid_picture_is_refused(self):
        self.add("Rice", "dragon")
        self.assertEqual(Item.objects.count(), 0)

    def test_stock_and_home_pages_show_the_picture(self):
        make_item(self.manager, name="Drinking water", quantity=3, low_level=10)
        self.assertContains(self.client.get("/stock/"), "relief/img/water.svg")
        self.assertContains(self.client.get("/"), "relief/img/water.svg")   # shown in the low-stock list


class PictureTilesOnTheForm(TestCase):
    """The add-supply form shows every picture, so the manager can see them while adding stock."""

    def test_form_shows_all_pictures(self):
        make_manager("m1")
        page = login("m1").get("/stock/")
        for name in ("water", "biscuit", "milk", "rice", "medicine", "blanket", "clothes", "soap", "pads", "box"):
            self.assertContains(page, f"relief/img/{name}.svg")

    def test_form_is_open_when_there_is_no_stock_yet(self):
        make_manager("m1")
        self.assertContains(login("m1").get("/stock/"), 'class="collapse show"')

    def test_chosen_tile_is_remembered_after_an_error(self):
        make_manager("m1")
        page = login("m1").post("/stock/", {"name": "", "warehouse": "", "quantity": "", "picture": "milk"})
        self.assertContains(page, "Enter the supply name")
        self.assertContains(page, 'value="milk" class="pic-radio" id="id_picture_3" checked')



class PersonSeesNearbyWarehouseStock(TestCase):
    def setUp(self):
        m = User.objects.create_user("m_one", password="x")
        Profile.objects.create(user=m, role="manager")
        Item.objects.create(manager=m, name="Rice", warehouse="pune", unit="kg", quantity=20)
        Item.objects.create(manager=m, name="Blankets", warehouse="Mumbai", unit="pieces", quantity=300)
        p = User.objects.create_user("person1", password="x")
        Profile.objects.create(user=p, role="person")
        Centre.objects.create(user=p, kind="person", name="P", city="Pune")
        self.client.login(username="person1", password="x")

    def test_default_shows_only_own_city_warehouse(self):
        page = self.client.get("/")
        self.assertContains(page, "20 kg available")
        self.assertNotContains(page, "300 pieces")

    def test_all_warehouses_option(self):
        page = self.client.get("/", {"show": "all"})
        self.assertContains(page, "20 kg available")
        self.assertContains(page, "300 pieces available")

    def test_pick_one_other_warehouse(self):
        page = self.client.get("/", {"show": "mumbai"})
        self.assertContains(page, "300 pieces available")
        self.assertNotContains(page, "20 kg")

    def test_city_without_warehouse_falls_back_to_all(self):
        self.client.get("/logout/")
        u = User.objects.create_user("far", password="x")
        Profile.objects.create(user=u, role="person")
        Centre.objects.create(user=u, kind="person", name="F", city="Nagpur")
        self.client.login(username="far", password="x")
        page = self.client.get("/")
        self.assertContains(page, "No warehouse in Nagpur")
        self.assertContains(page, "300 pieces available")
