from datetime import timedelta
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from relief.models import *

PASSWORD = "Demo@12345"


class Command(BaseCommand):
    help = "Adds sample supplies, relief centres and requests."

    def add_arguments(self, parser):
        parser.add_argument("--manager", default="demo_manager", help="manager username to own the data")

    def handle(self, *args, **opts):
        today = timezone.localdate()
        manager, created = User.objects.get_or_create(username=opts["manager"])
        if created:
            manager.set_password(PASSWORD)
            manager.save()
        Profile.objects.get_or_create(user=manager, defaults={"role": "manager"})
        if Item.objects.filter(manager=manager, name="Drinking water").exists():
            self.add_demo_person(manager)
            self.stdout.write("Demo data already added. Nothing more to do.")
            return
        # name, stored at, unit, quantity, low level, daily need per person, days to expiry
        rows = [
            ("Drinking water", "Pune warehouse", "litres", 5000, 500, 2, None),
            ("Rice", "Pune warehouse", "kg", 1200, 150, 0.5, None),
            ("Biscuit packs", "Pune warehouse", "packs", 900, 100, 1, 20),
            ("ORS sachets", "Mumbai depot", "sachets", 80, 150, 0, 25),
            ("Blankets", "Mumbai depot", "pieces", 600, 100, 0, None),
            ("Sanitary napkins", "Mumbai depot", "packs", 400, 100, 0, 300),
            ("Clothing sets", "Kolhapur store", "sets", 300, 50, 0, None),
            ("Soap bars", "Kolhapur store", "bars", 700, 80, 0, None),
        ]
        items = {}
        for name, wh, unit, qty, low, need, exp in rows:
            items[name] = Item.objects.create(manager=manager, name=name, warehouse=wh, unit=unit, quantity=qty,
                                              low_level=low, daily_need=need,
                                              expiry_date=today + timedelta(days=exp) if exp else None)
        centres = []
        for user, name, city, people in [("demo_centre1", "Karad Relief Camp", "Karad", 200),
                                         ("demo_centre2", "Sangli Flood Camp", "Sangli", 800)]:
            u, new = User.objects.get_or_create(username=user)
            if new:
                u.set_password(PASSWORD)
                u.save()
            Profile.objects.get_or_create(user=u, defaults={"role": "centre"})
            c, _ = Centre.objects.get_or_create(user=u, defaults={"name": name, "city": city, "people": people})
            centres.append(c)
        for c, item, qty, status in [(centres[0], "Drinking water", 400, "Pending"),
                                     (centres[1], "Rice", 200, "Pending"),
                                     (centres[0], "Blankets", 100, "Approved"),
                                     (centres[1], "Biscuit packs", 300, "Dispatched"),
                                     (centres[0], "Soap bars", 50, "Delivered")]:
            SupplyRequest.objects.create(centre=c, item=items[item], quantity=qty, status=status)
            if status != "Pending":  # approved requests have already taken their stock
                items[item].quantity -= qty
                items[item].save()
        self.add_demo_person(manager)
        self.stdout.write(self.style.SUCCESS("Demo data added."))
        self.stdout.write(f"Manager: {manager.username}" + (f" / {PASSWORD}" if created else " (your own password)"))
        self.stdout.write(f"Relief centres: demo_centre1, demo_centre2 / {PASSWORD}")
        self.stdout.write(f"Individual: demo_person1 / {PASSWORD}")

    def add_demo_person(self, manager):
        """An individual (family) who asks for supplies. Safe to run more than once."""
        user, new = User.objects.get_or_create(username="demo_person1")
        if new:
            user.set_password(PASSWORD)
            user.save()
        Profile.objects.get_or_create(user=user, defaults={"role": "person"})
        person, made = Centre.objects.get_or_create(
            user=user, defaults={"kind": "person", "name": "Ravi Kumar family", "city": "Pune", "people": 4})
        item = Item.objects.filter(manager=manager, name="Drinking water").first()
        if made and item:
            SupplyRequest.objects.create(centre=person, item=item, quantity=20)
