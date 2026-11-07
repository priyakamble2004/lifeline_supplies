from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class Profile(models.Model):
    """Says whether a user is a warehouse manager or a relief centre."""
    ROLES = [("manager", "Warehouse Manager"), ("centre", "Relief Centre")]
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=ROLES)


class Item(models.Model):
    """One supply in the warehouse stock list."""
    manager = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    warehouse = models.CharField(max_length=100, help_text="Where it is stored")
    unit = models.CharField(max_length=20, default="units")
    quantity = models.PositiveIntegerField(default=0)
    low_level = models.PositiveIntegerField(default=10)
    daily_need = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    expiry_date = models.DateField(null=True, blank=True)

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
    user = models.OneToOneField(User, on_delete=models.CASCADE)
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
