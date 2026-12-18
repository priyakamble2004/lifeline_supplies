from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class Profile(models.Model):
    """Says whether a user is a warehouse manager or a relief centre."""
    ROLES = [("manager", "Warehouse Manager"), ("centre", "Relief Centre"), ("person", "Individual or family")]
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=ROLES)


# Picks a picture for a supply from words in its name
ICON_WORDS = [
    ("water", "water"), ("biscuit", "biscuit"), ("cookie", "biscuit"), ("milk", "milk"),
    ("rice", "rice"), ("dal", "rice"), ("wheat", "rice"), ("flour", "rice"), ("atta", "rice"), ("food", "rice"),
    ("ors", "medicine"), ("medicine", "medicine"), ("tablet", "medicine"), ("first aid", "medicine"),
    ("blanket", "blanket"), ("bedsheet", "blanket"), ("cloth", "clothes"), ("shirt", "clothes"),
    ("sanitary", "pads"), ("napkin", "pads"), ("pad", "pads"), ("soap", "soap"), ("hygiene", "soap"),
]


# What tapping a picture fills in: (supply name, usual unit). "box" = other, so the name is typed.
PICTURE_DEFAULTS = {
    "water": ("Drinking water", "litres"), "biscuit": ("Biscuit packs", "packs"), "milk": ("Milk", "litres"),
    "rice": ("Rice", "kg"), "medicine": ("Medicine", "packs"), "blanket": ("Blankets", "pieces"),
    "clothes": ("Clothing sets", "sets"), "soap": ("Soap bars", "bars"), "pads": ("Sanitary napkins", "packs"),
    "box": ("", "units"),
}
UNITS = ["units", "litres", "kg", "packs", "pieces", "sets", "bars", "sachets", "boxes"]


class Item(models.Model):
    """One supply in the warehouse stock list."""
    PICTURES = [
        ("water", "Water bottle"), ("biscuit", "Biscuit packet"), ("milk", "Milk"), ("rice", "Rice or grain"),
        ("medicine", "Medicine"), ("blanket", "Blanket"), ("clothes", "Clothes"), ("soap", "Soap"),
        ("pads", "Sanitary pads"), ("box", "Other (box)"),
    ]
    manager = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    warehouse = models.CharField(max_length=100, help_text="Where it is stored")
    unit = models.CharField(max_length=20, default="units")
    quantity = models.PositiveIntegerField(default=0)
    low_level = models.PositiveIntegerField(default=10)
    daily_need = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    expiry_date = models.DateField(null=True, blank=True)
    picture = models.CharField(max_length=20, blank=True, choices=PICTURES)  # empty = pick from the name

    @property
    def icon(self):
        if self.picture:
            return f"relief/img/{self.picture}.svg"
        name = self.name.lower()
        for word, picture in ICON_WORDS:
            if word in name:
                return f"relief/img/{picture}.svg"
        return "relief/img/box.svg"

    @property
    def is_low(self):
        return self.quantity <= self.low_level

    @property
    def days_to_expiry(self):
        return (self.expiry_date - timezone.localdate()).days if self.expiry_date else None

    @property
    def expiring(self):
        d = self.days_to_expiry
        return d is not None and d <= 30

    def __str__(self):
        return self.name


class Centre(models.Model):
    """A relief camp, or an individual or family asking for help (kind = person)."""
    KINDS = [("camp", "Relief camp"), ("person", "Individual or family")]
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    kind = models.CharField(max_length=10, choices=KINDS, default="camp")
    name = models.CharField(max_length=100)
    city = models.CharField(max_length=100)
    people = models.PositiveIntegerField(default=0)


class SupplyRequest(models.Model):
    """A relief centre asks for some quantity of one item."""
    STEPS = ["Pending", "Approved", "Dispatched", "Delivered"]
    centre = models.ForeignKey(Centre, on_delete=models.CASCADE)
    item = models.ForeignKey(Item, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    status = models.CharField(max_length=12, default="Pending")  # or Rejected
    created = models.DateTimeField(auto_now_add=True)

    @property
    def step(self):
        return self.STEPS.index(self.status) + 1 if self.status in self.STEPS else 0
