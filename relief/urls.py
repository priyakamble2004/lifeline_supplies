from django.urls import path
from django.contrib.auth import views as auth
from . import views as v

urlpatterns = [
    path("", v.dashboard, name="dashboard"),
    path("register/", v.register, name="register"),
    path("login/", auth.LoginView.as_view(template_name="relief/login.html"), name="login"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    # warehouse manager
    path("stock/", v.stock, name="stock"),
    path("stock/<int:pk>/add/", v.add_stock, name="add_stock"),
    path("stock/<int:pk>/delete/", v.delete_item, name="delete_item"),
    path("requests/", v.requests_list, name="requests"),
    path("requests/<int:pk>/<str:action>/", v.request_action, name="request_action"),
    # relief centre
    path("my-requests/", v.my_requests, name="my_requests"),
    path("calculator/", v.calculator, name="calculator"),
]
