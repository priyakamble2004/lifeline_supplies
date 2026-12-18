from django import forms
from django.contrib.auth.models import User
from .models import Profile, Centre, Item, PICTURE_DEFAULTS, UNITS


class StyledMixin:
    """Bootstrap look + messages like 'Enter the name' for empty fields."""
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        for name, f in self.fields.items():
            f.widget.attrs["class"] = "form-control"
            f.error_messages["required"] = "Enter the " + (f.label or name).lower()


class RegisterForm(StyledMixin, forms.Form):
    username = forms.CharField(max_length=30)
    password = forms.CharField(min_length=8, widget=forms.PasswordInput, help_text="At least 8 characters")
    role = forms.ChoiceField(choices=Profile.ROLES)
    centre_name = forms.CharField(required=False, label="Camp name")
    city = forms.CharField(required=False, label="Town or city")

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.fields["role"].widget.attrs["class"] = "form-select"

    def clean_username(self):
        if User.objects.filter(username=self.cleaned_data["username"]).exists():
            raise forms.ValidationError("That username is taken. Try another.")
        return self.cleaned_data["username"]

    def clean(self):
        d = super().clean()
        if d.get("role") in ("centre", "person"):
            who = "your name" if d.get("role") == "person" else "the camp name"
            if not d.get("centre_name"):
                self.add_error("centre_name", "Enter " + who)
            if not d.get("city"):
                self.add_error("city", "Enter the town or city")
        return d

    def save(self):
        d = self.cleaned_data
        user = User.objects.create_user(d["username"], password=d["password"])
        Profile.objects.create(user=user, role=d["role"])
        if d["role"] in ("centre", "person"):  # people is set later
            kind = "person" if d["role"] == "person" else "camp"
            Centre.objects.create(user=user, kind=kind, name=d["centre_name"], city=d["city"])
        return user


class ItemForm(StyledMixin, forms.ModelForm):
    """The manager taps a picture; the supply name and unit are filled in from it.
    Only "Other (box)" asks for a typed name."""
    class Meta:
        model = Item
        fields = ["name", "warehouse", "quantity", "unit", "picture", "low_level", "daily_need", "expiry_date"]
        labels = {"name": "Supply name", "warehouse": "Warehouse name", "quantity": "Quantity",
                  "low_level": "Low-stock level", "daily_need": "Daily need per person (optional)",
                  "expiry_date": "Expiry date (optional)", "picture": "Supply"}
        widgets = {"expiry_date": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *a, warehouses=(), **kw):
        super().__init__(*a, **kw)
        self.warehouses = list(warehouses)
        self.fields["name"].required = False
        self.fields["daily_need"].required = False
        self.fields["expiry_date"].required = False
        self.fields["low_level"].initial = 10
        self.fields["quantity"].initial = None
        self.fields["unit"] = forms.ChoiceField(label="Unit", choices=[(u, u) for u in UNITS], initial="units")
        self.fields["unit"].widget.attrs["class"] = "form-select"
        self.fields["picture"] = forms.ChoiceField(
            label="Supply", widget=forms.RadioSelect(attrs={"class": "pic-radio"}),
            choices=Item.PICTURES, error_messages={"required": "Tap a picture to choose the supply"})

    def clean(self):
        d = super().clean()
        pic = d.get("picture")
        if pic and pic != "box":
            d["name"] = PICTURE_DEFAULTS[pic][0]
            self.errors.pop("name", None)
        elif pic == "box" and not (d.get("name") or "").strip():
            self.add_error("name", "Type the name of this supply")
        return d

    def clean_daily_need(self):
        return self.cleaned_data["daily_need"] or 0
