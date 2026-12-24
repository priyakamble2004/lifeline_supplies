from functools import wraps
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404

from .forms import RegisterForm, ItemForm
from .models import Item, SupplyRequest, PICTURE_DEFAULTS


REQUESTERS = ("centre", "person")  # relief camps and individuals both request supplies


def role_required(*roles):
    """Only lets users with one of the given roles open a page."""
    def deco(fn):
        @wraps(fn)
        @login_required
        def inner(request, *a, **kw):
            if request.user.profile.role not in roles:
                messages.error(request, "You can't open that page.")
                return redirect("dashboard")
            return fn(request, *a, **kw)
        return inner
    return deco


def register(request):
    form = RegisterForm(request.POST or None)
    if form.is_valid():
        login(request, form.save())
        messages.success(request, "Your account is ready.")
        return redirect("dashboard")
    return render(request, "relief/register.html", {"form": form})


@login_required
def dashboard(request):
    if not hasattr(request.user, "profile"):
        return redirect("admin:index")
    if request.user.profile.role == "manager":
        items = Item.objects.filter(manager=request.user)
        return render(request, "relief/manager_home.html", {
            "count": items.count(),
            "low": [i for i in items if i.is_low],
            "expiring": [i for i in items if i.expiring],
            "pending": SupplyRequest.objects.filter(item__manager=request.user, status="Pending").count()})
    return centre_home(request)


# ---------------- Warehouse manager ----------------
@role_required("manager")
def stock(request):
    items = Item.objects.filter(manager=request.user).order_by("name")
    warehouses = sorted({i.warehouse for i in items})
    form = ItemForm(request.POST or None, warehouses=warehouses)
    if form.is_valid():
        d = form.cleaned_data
        existing = Item.objects.filter(manager=request.user, name__iexact=d["name"], warehouse__iexact=d["warehouse"]).first()
        if existing:  # same supply in the same warehouse: top it up instead of listing it twice
            existing.quantity += d["quantity"]
            existing.save()
            item = existing
            messages.success(request, f"Added {d['quantity']} {item.unit} to {item.name}.")
        else:
            item = form.save(commit=False)
            item.manager = request.user
            item.save()
            messages.success(request, f"{item.name} added to stock.")
        return redirect("stock")
    return render(request, "relief/stock.html", {"form": form, "items": items, "warehouses": warehouses,
                                                 "defaults": {k: {"name": n, "unit": u} for k, (n, u) in PICTURE_DEFAULTS.items()}})


@role_required("manager")
def add_stock(request, pk):
    item = get_object_or_404(Item, pk=pk, manager=request.user)
    qty = request.POST.get("qty", "")
    if request.method == "POST" and qty.isdigit() and int(qty) > 0:
        item.quantity += int(qty)
        item.save()
        messages.success(request, f"Added {qty} {item.unit} of {item.name}.")
    else:
        messages.error(request, "Enter a quantity above zero.")
    return redirect("stock")


@role_required("manager")
def delete_item(request, pk):
    item = get_object_or_404(Item, pk=pk, manager=request.user)
    if request.method == "POST":
        item.delete()
        messages.success(request, f"{item.name} removed.")
    return redirect("stock")


@role_required("manager")
def requests_list(request):
    reqs = SupplyRequest.objects.filter(item__manager=request.user).select_related("centre", "item").order_by("-created")
    return render(request, "relief/requests.html", {"reqs": reqs})


@role_required("manager")
@transaction.atomic
def request_action(request, pk, action):
    """Pending -> Approved (stock goes down) -> Dispatched -> Delivered. Pending can be Rejected."""
    if request.method != "POST":
        return redirect("requests")
    r = get_object_or_404(SupplyRequest, pk=pk, item__manager=request.user)
    item = Item.objects.select_for_update().get(pk=r.item_id)
    if action == "approve" and r.status == "Pending":
        if r.quantity > item.quantity:
            messages.error(request, f"Not enough {item.name}. Only {item.quantity} {item.unit} left.")
            return redirect("requests")
        item.quantity -= r.quantity
        item.save()
        r.status = "Approved"
    elif action == "reject" and r.status == "Pending":
        r.status = "Rejected"
    elif action == "dispatch" and r.status == "Approved":
        r.status = "Dispatched"
    elif action == "deliver" and r.status == "Dispatched":
        r.status = "Delivered"
    else:
        messages.error(request, "That change is not allowed.")
        return redirect("requests")
    r.save()
    messages.success(request, f"Request #{r.id} is now {r.status}.")
    return redirect("requests")


# ---------------- Relief centre ----------------
@role_required(*REQUESTERS)
def centre_home(request):
    """Shows all supplies; each row has a small form to request that item."""
    if request.method == "POST" and "save_people" in request.POST:
        people = request.POST.get("people", "")
        if people.isdigit() and int(people) > 0:
            centre = request.user.centre
            centre.people = int(people)
            centre.save()
            messages.success(request, "Number of people saved.")
        else:
            messages.error(request, "Enter the number of people in your camp.")
        return redirect("dashboard")
    if request.method == "POST":
        item = get_object_or_404(Item, pk=request.POST.get("item"))
        qty = request.POST.get("qty", "")
        if not qty.isdigit() or int(qty) < 1:
            messages.error(request, "Enter how many you need.")
        elif int(qty) > item.quantity:
            messages.error(request, f"Only {item.quantity} {item.unit} of {item.name} available.")
        else:
            SupplyRequest.objects.create(centre=request.user.centre, item=item, quantity=int(qty))
            messages.success(request, f"Requested {qty} {item.unit} of {item.name}.")
            return redirect("my_requests")
    city = request.user.centre.city.strip()
    everything = Item.objects.order_by("name")
    names = {}
    for w in everything.values_list("warehouse", flat=True):
        names.setdefault(w.strip().lower(), w.strip().title())
    warehouses = sorted(names.items(), key=lambda x: x[1])
    show = request.GET.get("show", "near").strip().lower()
    notice = ""
    if show == "all":
        items = everything
    elif show in names:
        items = everything.filter(warehouse__iexact=show)
    else:
        show = "near"
        items = everything.filter(warehouse__icontains=city) if city else everything.none()
        if not items.exists():
            items = everything
            notice = f"No warehouse in {city} has listed supplies yet, so all warehouses are shown."
    return render(request, "relief/centre_home.html", {"items": items, "warehouses": warehouses, "show": show,
                                                       "city": city, "notice": notice})


@role_required(*REQUESTERS)
def my_requests(request):
    reqs = SupplyRequest.objects.filter(centre=request.user.centre).select_related("item").order_by("-created")
    return render(request, "relief/my_requests.html", {"reqs": reqs})


@role_required(*REQUESTERS)
def calculator(request):
    items = Item.objects.filter(daily_need__gt=0)
    return render(request, "relief/calculator.html", {"items": items, "people": request.user.centre.people})
