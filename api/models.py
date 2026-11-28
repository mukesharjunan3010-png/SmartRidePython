import random
import string
from django.conf import settings
from django.db import models


def generate_reference_code():
    digits = "".join(random.choices(string.digits, k=5))
    return f"SR-{digits}"


def generate_otp_code():
    return "".join(random.choices(string.digits, k=4))


class UserProfile(models.Model):
    class PaymentDefault(models.TextChoices):
        CASH = "CASH", "Cash"
        UPI = "UPI", "UPI"
        CARD = "CARD", "Card"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    phone = models.CharField(max_length=25, blank=True, default="+91 98401 23456")
    notifications_enabled = models.BooleanField(default=True)
    sound_enabled = models.BooleanField(default=True)
    default_payment_method = models.CharField(
        max_length=10,
        choices=PaymentDefault.choices,
        default=PaymentDefault.CASH,
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} ({self.phone})"


class VehicleType(models.Model):
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=80)
    icon = models.CharField(max_length=16, default="🚗")
    base_rate = models.DecimalField(max_digits=8, decimal_places=2)
    per_km = models.DecimalField(max_digits=8, decimal_places=2)
    capacity = models.CharField(max_length=50)
    eta_text = models.CharField(max_length=50, default="4 mins away")
    tag = models.CharField(max_length=40, default="Popular")
    driver_name = models.CharField(max_length=120, default="Rajesh Kumar")
    driver_phone = models.CharField(max_length=25, default="+91 98765 88990")
    driver_plate = models.CharField(max_length=30, default="TN 09 AB 1234")
    driver_vehicle = models.CharField(
        max_length=120, default="Maruti Suzuki Swift Dzire (White)"
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class Ride(models.Model):
    class Stage(models.IntegerChoices):
        DRIVER_ASSIGNED = 0, "Driver Assigned"
        DRIVER_ARRIVED = 1, "Driver Arrived"
        TRIP_STARTED = 2, "Trip Started"
        RIDE_COMPLETED = 3, "Ride Completed"

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    reference_code = models.CharField(
        max_length=20, unique=True, default=generate_reference_code
    )
    rider = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="rides",
    )
    vehicle_type = models.ForeignKey(
        VehicleType,
        on_delete=models.PROTECT,
        related_name="rides",
    )
    pickup = models.CharField(max_length=255)
    drop = models.CharField(max_length=255)
    distance_km = models.DecimalField(max_digits=7, decimal_places=2, default=10.00)
    duration_mins = models.PositiveIntegerField(default=25)
    base_fare = models.DecimalField(max_digits=10, decimal_places=2)
    distance_fare = models.DecimalField(max_digits=10, decimal_places=2)
    platform_fee = models.DecimalField(max_digits=10, decimal_places=2, default=10.00)
    promo_code = models.CharField(max_length=30, blank=True, default="")
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    fare = models.DecimalField(max_digits=10, decimal_places=2)
    payment_mode = models.CharField(max_length=30, default="Cash on Hand")
    payment_status = models.CharField(max_length=40, default="Pending Cash")
    otp = models.CharField(max_length=6, default=generate_otp_code)
    stage = models.IntegerField(choices=Stage.choices, default=Stage.DRIVER_ASSIGNED)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    driver_name = models.CharField(max_length=120)
    driver_phone = models.CharField(max_length=25)
    driver_plate = models.CharField(max_length=30)
    driver_vehicle = models.CharField(max_length=120)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reference_code} - {self.rider.username} ({self.status})"


class PaymentRecord(models.Model):
    class PaymentState(models.TextChoices):
        VERIFIED = "VERIFIED", "Verified"
        PENDING = "PENDING", "Pending"
        FAILED = "FAILED", "Failed"

    ride = models.OneToOneField(
        Ride,
        on_delete=models.CASCADE,
        related_name="payment_record",
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(max_length=30, default="CASH")
    status = models.CharField(
        max_length=20, choices=PaymentState.choices, default=PaymentState.VERIFIED
    )
    invoice_number = models.CharField(max_length=40, unique=True)
    paid_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Invoice {self.invoice_number} - ₹{self.amount}"
