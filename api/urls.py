from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    HealthCheckView,
    LoginView,
    LogoutView,
    MeView,
    PaymentCreateView,
    RegisterView,
    RideCancelView,
    RideListCreateView,
    RideStageView,
    SettingsUpdateView,
    VehicleListView,
)

urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="health"),
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("auth/me/", MeView.as_view(), name="me"),
    path("settings/", SettingsUpdateView.as_view(), name="settings"),
    path("vehicles/", VehicleListView.as_view(), name="vehicles"),
    path("rides/", RideListCreateView.as_view(), name="rides"),
    path("rides/<str:ride_id>/stage/", RideStageView.as_view(), name="ride_stage"),
    path("rides/<str:ride_id>/cancel/", RideCancelView.as_view(), name="ride_cancel"),
    path("payments/", PaymentCreateView.as_view(), name="payments"),
]
