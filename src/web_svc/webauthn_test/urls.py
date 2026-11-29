from django.urls import path

from web_svc.webauthn_test import views

app_name = "webauthn_test"

urlpatterns = [
    path("", views.index, name="index"),
    path("register/", views.register, name="register"),
    path(
        "register/options/",
        views.passkey_register_options,
        name="passkey_register_options",
    ),
    path(
        "register/complete/",
        views.passkey_register,
        name="passkey_register",
    ),
    path("login/", views.login, name="login"),
    path(
        "login/options/",
        views.passkey_login_options,
        name="passkey_login_options",
    ),
    path(
        "login/complete/",
        views.passkey_login,
        name="passkey_login",
    ),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("logout/", views.logout, name="logout"),
]
