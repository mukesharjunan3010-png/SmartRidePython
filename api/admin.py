from django.contrib import admin
from .models import PaymentRecord, Ride, UserProfile, VehicleType


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "default_payment_method", "notifications_enabled", "sound_enabled")
    search_fields = ("user__username", "user__email", "phone")


@admin.register(VehicleType)
class VehicleTypeAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "base_rate", "per_km", "capacity", "tag", "driver_plate", "is_active")
    list_filter = ("is_active",)
    search_fields = ("code", "name", "driver_name", "driver_plate")


@admin.register(Ride)
class RideAdmin(admin.ModelAdmin):
    list_display = ("reference_code", "rider", "vehicle_type", "pickup", "drop", "fare", "stage", "status", "created_at")
    list_filter = ("status", "stage", "vehicle_type")
    search_fields = ("reference_code", "rider__email", "pickup", "drop", "driver_plate")


@admin.register(PaymentRecord)
class PaymentRecordAdmin(admin.ModelAdmin):
    list_display = ("invoice_number", "ride", "amount", "method", "status", "paid_at")
    list_filter = ("status", "method")
    search_fields = ("invoice_number", "ride__reference_code")
