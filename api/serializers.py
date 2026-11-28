from decimal import Decimal, ROUND_HALF_UP
from django.contrib.auth.models import User
from rest_framework import serializers
from .models import PaymentRecord, Ride, UserProfile, VehicleType


def money(val):
    return Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = [
            "phone",
            "notifications_enabled",
            "sound_enabled",
            "default_payment_method",
        ]


class UserSerializer(serializers.ModelSerializer):
    profile = UserProfileSerializer(read_only=True)
    completed_rides = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "profile", "completed_rides"]

    def get_completed_rides(self, obj):
        return obj.rides.filter(status=Ride.Status.COMPLETED).count()


class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120, required=False, allow_blank=True)
    email = serializers.EmailField()
    password = serializers.CharField(min_length=4, write_only=True)
    phone = serializers.CharField(max_length=25, required=False, allow_blank=True)

    def validate_email(self, value):
        email = value.strip().lower()

        # Check whether this email is already registered
        existing_user = User.objects.filter(
            email__iexact=email
        ).exists() or User.objects.filter(
            username__iexact=email
        ).exists()

        if existing_user:
            raise serializers.ValidationError(
                "This email address is already registered. Please login instead."
            )

        return email

    def create(self, validated_data):
        email = validated_data["email"]

        raw_name = (validated_data.get("name") or "").strip()
        if not raw_name:
            prefix = email.split("@")[0]
            raw_name = prefix.capitalize() if prefix else "Rider"

        phone = (validated_data.get("phone") or "").strip() or "+91 98401 23456"
        password = validated_data["password"]

        # Create a new user only. Never update an existing account.
        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=raw_name,
        )

        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.phone = phone
        profile.save()

        return user

class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        return value.strip().lower()


class SettingsUpdateSerializer(serializers.Serializer):
    notifications = serializers.BooleanField(required=False)
    sound = serializers.BooleanField(required=False)
    defaultPay = serializers.ChoiceField(choices=["CASH", "UPI", "CARD"], required=False)


class VehicleTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = VehicleType
        fields = [
            "id",
            "code",
            "name",
            "icon",
            "base_rate",
            "per_km",
            "capacity",
            "eta_text",
            "tag",
            "driver_name",
            "driver_phone",
            "driver_plate",
            "driver_vehicle",
        ]


class RideSerializer(serializers.ModelSerializer):
    id = serializers.CharField(source="reference_code", read_only=True)
    db_id = serializers.IntegerField(source="id", read_only=True)
    vehicle = serializers.CharField(source="vehicle_type.name", read_only=True)
    vehicleIcon = serializers.CharField(source="vehicle_type.icon", read_only=True)
    vehicleId = serializers.CharField(source="vehicle_type.code", read_only=True)
    distance = serializers.DecimalField(source="distance_km", max_digits=7, decimal_places=2, read_only=True)
    durationMins = serializers.IntegerField(source="duration_mins", read_only=True)
    baseFare = serializers.DecimalField(source="base_fare", max_digits=10, decimal_places=2, read_only=True)
    distanceFare = serializers.DecimalField(source="distance_fare", max_digits=10, decimal_places=2, read_only=True)
    platformFee = serializers.DecimalField(source="platform_fee", max_digits=10, decimal_places=2, read_only=True)
    promoCode = serializers.CharField(source="promo_code", read_only=True)
    discountAmount = serializers.DecimalField(source="discount_amount", max_digits=10, decimal_places=2, read_only=True)
    paymentMode = serializers.CharField(source="payment_mode", read_only=True)
    paymentStatus = serializers.CharField(source="payment_status", read_only=True)
    driverName = serializers.CharField(source="driver_name", read_only=True)
    driverPhone = serializers.CharField(source="driver_phone", read_only=True)
    driverPlate = serializers.CharField(source="driver_plate", read_only=True)
    driverVehicle = serializers.CharField(source="driver_vehicle", read_only=True)
    date = serializers.DateTimeField(source="created_at", format="%Y-%m-%d %H:%M:%S", read_only=True)

    class Meta:
        model = Ride
        fields = [
            "id",
            "db_id",
            "date",
            "vehicle",
            "vehicleIcon",
            "vehicleId",
            "pickup",
            "drop",
            "distance",
            "durationMins",
            "baseFare",
            "distanceFare",
            "platformFee",
            "promoCode",
            "discountAmount",
            "fare",
            "paymentMode",
            "paymentStatus",
            "otp",
            "stage",
            "status",
            "driverName",
            "driverPhone",
            "driverPlate",
            "driverVehicle",
            "created_at",
            "updated_at",
        ]


class RideCreateSerializer(serializers.Serializer):
    pickup = serializers.CharField(max_length=255, required=False, allow_blank=True)
    drop = serializers.CharField(max_length=255)
    vehicleId = serializers.CharField(max_length=30, required=False, default="mini")
    distanceKm = serializers.DecimalField(max_digits=7, decimal_places=2, required=False, default=Decimal("10.00"))
    durationMins = serializers.IntegerField(min_value=1, required=False)
    paymentMode = serializers.CharField(max_length=30, required=False, default="CASH")
    promoCode = serializers.CharField(max_length=30, required=False, allow_blank=True, default="")

    def validate_drop(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("Destination is required.")
        return cleaned


class RideStageUpdateSerializer(serializers.Serializer):
    stage = serializers.IntegerField(min_value=0, max_value=3)


class PaymentCreateSerializer(serializers.Serializer):
    rideId = serializers.CharField(max_length=40)
    method = serializers.CharField(max_length=30, required=False, default="CASH")
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)


class PaymentRecordSerializer(serializers.ModelSerializer):
    rideId = serializers.CharField(source="ride.reference_code", read_only=True)

    class Meta:
        model = PaymentRecord
        fields = ["id", "rideId", "amount", "method", "status", "invoice_number", "paid_at"]
