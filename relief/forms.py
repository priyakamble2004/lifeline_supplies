from django import forms
from django.contrib.auth.models import User
from .models import Profile, Centre, Item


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
    centre_name = forms.CharField(required=False, label="Relief centre name")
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
        if d.get("role") == "centre":
            for f in ("centre_name", "city"):
                if not d.get(f):
                    self.add_error(f, "Enter the " + self.fields[f].label.lower())
        return d

    def save(self):
        d = self.cleaned_data
        user = User.objects.create_user(d["username"], password=d["password"])
        Profile.objects.create(user=user, role=d["role"])
        if d["role"] == "centre":
            Centre.objects.create(user=user, name=d["centre_name"], city=d["city"])  # people is set later
        return user


class ItemForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = Item
        fields = ["name", "warehouse", "quantity", "unit", "low_level", "daily_need", "expiry_date"]
        labels = {"name": "Supply name", "warehouse": "Warehouse name", "quantity": "Quantity",
                  "low_level": "Low-stock level", "daily_need": "Daily need per person (optional)",
                  "expiry_date": "Expiry date (optional)"}
        widgets = {"expiry_date": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.fields["daily_need"].required = False
        self.fields["expiry_date"].required = False
        self.fields["low_level"].initial = 10
        self.fields["unit"].initial = "units"

    def clean_daily_need(self):
        return self.cleaned_data["daily_need"] or 0
