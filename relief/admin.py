from django.contrib import admin
from .models import Profile, Item, Centre, SupplyRequest

for m in (Profile, Item, Centre, SupplyRequest):
    admin.site.register(m)
