from decimal import Decimal, ROUND_HALF_UP
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import PaymentRecord, Ride, UserProfile, VehicleType
from .serializers import (
    LoginSerializer,
    PaymentCreateSerializer,
    PaymentRecordSerializer,
    RegisterSerializer,
    RideCreateSerializer,
    RideSerializer,
    RideStageUpdateSerializer,
    SettingsUpdateSerializer,
    UserSerializer,
    VehicleTypeSerializer,
)

DEFAULT_VEHICLES = [
    {
        "code": "bike",
        "name": "Moto Bike",
        "icon": "🏍️",
        "base_rate": Decimal("25.00"),
        "per_km": Decimal("9.00"),
        "capacity": "1 Rider",
        "eta_text": "2 mins away",
        "tag": "Fastest",
        "driver_name": "Vignesh Murugan",
        "driver_phone": "+91 98765 88990",
        "driver_plate": "TN 07 AX 7812",
        "driver_vehicle": "Yamaha FZ-S (Black)",
    },
    {
        "code": "auto",
        "name": "Auto Rickshaw",
        "icon": "🛺",
        "base_rate": Decimal("35.00"),
        "per_km": Decimal("13.00"),
        "capacity": "3 Passengers",
        "eta_text": "3 mins away",
        "tag": "Popular",
        "driver_name": "Senthil Kumar",
        "driver_phone": "+91 98402 44110",
        "driver_plate": "TN 01 AU 4421",
        "driver_vehicle": "Bajaj RE Compact (Yellow & Green)",
    },
    {
        "code": "mini",
        "name": "Economy Mini",
        "icon": "🚗",
        "base_rate": Decimal("50.00"),
        "per_km": Decimal("16.00"),
        "capacity": "4 Passengers",
        "eta_text": "4 mins away",
        "tag": "Best Value",
        "driver_name": "Rajesh Kumar",
        "driver_phone": "+91 98765 88990",
        "driver_plate": "TN 09 AB 1234",
        "driver_vehicle": "Maruti Suzuki Swift Dzire (White)",
    },
    {
        "code": "sedan",
        "name": "Prime Sedan",
        "icon": "🚘",
        "base_rate": Decimal("80.00"),
        "per_km": Decimal("20.00"),
        "capacity": "4 Passengers",
        "eta_text": "5 mins away",
        "tag": "Comfort AC",
        "driver_name": "Karthik Raja",
        "driver_phone": "+91 99401 77221",
        "driver_plate": "TN 10 CD 9087",
        "driver_vehicle": "Honda Amaze VX (Silver)",
    },
    {
        "code": "suv",
        "name": "Spacious SUV",
        "icon": "🚙",
        "base_rate": Decimal("120.00"),
        "per_km": Decimal("25.00"),
        "capacity": "6 Passengers",
        "eta_text": "7 mins away",
        "tag": "XL Group",
        "driver_name": "Prabhu Deva",
        "driver_phone": "+91 97890 33112",
        "driver_plate": "TN 11 EF 5543",
        "driver_vehicle": "Toyota Innova Crysta (Grey)",
    },
]


def ensure_default_vehicles():
    if not VehicleType.objects.exists():
        for item in DEFAULT_VEHICLES:
            VehicleType.objects.get_or_create(code=item["code"], defaults=item)


def get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user)
    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }


def calculate_fare_breakdown(vehicle, distance_km, promo_code=""):
    dist = max(Decimal("0.00"), Decimal(str(distance_km)))
    base_fare = Decimal(str(vehicle.base_rate)).quantize(Decimal("0.01"))
    distance_fare = (dist * Decimal(str(vehicle.per_km))).quantize(
        Decimal("1"), rounding=ROUND_HALF_UP
    ).quantize(Decimal("0.01"))
    platform_fee = Decimal("10.00")
    subtotal = base_fare + distance_fare + platform_fee

    code = (promo_code or "").strip().upper()
    discount = Decimal("0.00")
    promo_message = ""
    if code == "SMART50":
        half = (subtotal * Decimal("0.50")).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        discount = min(half, Decimal("100.00")).quantize(Decimal("0.01"))
        promo_message = "SMART50 applied! Discount added."
    elif code == "FIRST100":
        discount = Decimal("100.00")
        promo_message = "FIRST100 applied! Flat ₹100 discount."
    elif code:
        promo_message = "Invalid coupon code. Try SMART50 or FIRST100."

    total = max(Decimal("25.00"), subtotal - discount).quantize(Decimal("0.01"))
    return {
        "base_fare": base_fare,
        "distance_fare": distance_fare,
        "platform_fee": platform_fee,
        "subtotal": subtotal,
        "discount_amount": discount,
        "fare": total,
        "promo_code": code if discount > 0 else "",
        "promo_message": promo_message,
    }


def format_payment_mode(raw_mode):
    mode = (raw_mode or "CASH").strip().upper()
    if mode in ("CASH", "CASH ON HAND"):
        return "Cash on Hand"
    if mode in ("UPI", "UPI / QR CODE"):
        return "UPI"
    if mode in ("CARD", "CREDIT / DEBIT CARD"):
        return "CARD"
    return raw_mode.strip() or "Cash on Hand"


def format_payment_status(payment_mode):
    if payment_mode == "Cash on Hand":
        return "Paid in Cash"
    return f"Paid via {payment_mode}"


class HealthCheckView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        ensure_default_vehicles()
        return Response({"status": "ok", "service": "smart-ride-django-api"})


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        tokens = get_tokens_for_user(user)
        return Response(
            {
                "tokens": tokens,
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        password = serializer.validated_data["password"]

        matched_user = User.objects.filter(email__iexact=email).first() or User.objects.filter(
            username__iexact=email
        ).first()

        user = None
        if matched_user:
            user = authenticate(request, username=matched_user.username, password=password)

        if user is None and matched_user is None:
            prefix = email.split("@")[0]
            display_name = prefix.capitalize() if prefix else "Rider"
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
                first_name=display_name,
            )
            UserProfile.objects.get_or_create(user=user)
        elif user is None:
            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        UserProfile.objects.get_or_create(user=user)
        tokens = get_tokens_for_user(user)
        return Response(
            {
                "tokens": tokens,
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except Exception:
                pass
        return Response({"detail": "Logged out successfully."})


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        UserProfile.objects.get_or_create(user=request.user)
        return Response(UserSerializer(request.user).data)


class SettingsUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        return Response(
            {
                "notifications": profile.notifications_enabled,
                "sound": profile.sound_enabled,
                "defaultPay": profile.default_payment_method,
            }
        )

    def put(self, request):
        serializer = SettingsUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile, _ = UserProfile.objects.get_or_create(user=request.user)

        if "notifications" in serializer.validated_data:
            profile.notifications_enabled = serializer.validated_data["notifications"]
        if "sound" in serializer.validated_data:
            profile.sound_enabled = serializer.validated_data["sound"]
        if "defaultPay" in serializer.validated_data:
            profile.default_payment_method = serializer.validated_data["defaultPay"]
        profile.save()

        return Response(
            {
                "notifications": profile.notifications_enabled,
                "sound": profile.sound_enabled,
                "defaultPay": profile.default_payment_method,
            }
        )


class VehicleListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        ensure_default_vehicles()
        distance_km = Decimal(request.query_params.get("distanceKm", "10"))
        promo_code = request.query_params.get("promoCode", "")

        vehicles = VehicleType.objects.filter(is_active=True)
        payload = []
        for v in vehicles:
            item = VehicleTypeSerializer(v).data
            calc = calculate_fare_breakdown(v, distance_km, promo_code)
            item["estimatedFare"] = str(calc["fare"])
            item["fareBreakdown"] = {
                "baseFare": str(calc["base_fare"]),
                "distanceFare": str(calc["distance_fare"]),
                "platformFee": str(calc["platform_fee"]),
                "discountAmount": str(calc["discount_amount"]),
                "totalFare": str(calc["fare"]),
                "promoCode": calc["promo_code"],
                "promoMessage": calc["promo_message"],
            }
            payload.append(item)
        return Response(payload)


class RideListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rides = Ride.objects.filter(rider=request.user).select_related("vehicle_type")
        return Response(RideSerializer(rides, many=True).data)

    @transaction.atomic
    def post(self, request):
        ensure_default_vehicles()
        serializer = RideCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        vehicle = VehicleType.objects.filter(
            code__iexact=data.get("vehicleId", "mini"), is_active=True
        ).first() or VehicleType.objects.filter(code="mini").first()

        pickup_text = (data.get("pickup") or "").strip() or "My Current Location (GPS Pin)"
        drop_text = data["drop"]
        dist = max(Decimal("0.00"), Decimal(str(data.get("distanceKm", Decimal("10.00")))))
        duration = data.get("durationMins") or max(1, int((dist * Decimal("2.2")).to_integral_value(rounding=ROUND_HALF_UP)))

        calc = calculate_fare_breakdown(vehicle, dist, data.get("promoCode", ""))
        payment_mode = format_payment_mode(data.get("paymentMode", "CASH"))
        payment_status = format_payment_status(payment_mode)

        ride = Ride.objects.create(
            rider=request.user,
            vehicle_type=vehicle,
            pickup=pickup_text,
            drop=drop_text,
            distance_km=dist,
            duration_mins=duration,
            base_fare=calc["base_fare"],
            distance_fare=calc["distance_fare"],
            platform_fee=calc["platform_fee"],
            promo_code=calc["promo_code"],
            discount_amount=calc["discount_amount"],
            fare=calc["fare"],
            payment_mode=payment_mode,
            payment_status=payment_status,
            stage=Ride.Stage.DRIVER_ASSIGNED,
            status=Ride.Status.ACTIVE,
            driver_name=vehicle.driver_name,
            driver_phone=vehicle.driver_phone,
            driver_plate=vehicle.driver_plate,
            driver_vehicle=vehicle.driver_vehicle,
        )

        return Response(RideSerializer(ride).data, status=status.HTTP_201_CREATED)


def resolve_user_ride(user, ride_identifier):
    qs = Ride.objects.filter(rider=user)
    ride = qs.filter(reference_code__iexact=ride_identifier).first()
    if ride:
        return ride
    if str(ride_identifier).isdigit():
        return get_object_or_404(qs, pk=int(ride_identifier))
    return get_object_or_404(qs, reference_code=ride_identifier)


class RideStageView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, ride_id):
        ride = resolve_user_ride(request.user, ride_id)
        serializer = RideStageUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_stage = serializer.validated_data["stage"]
        ride.stage = new_stage
        if new_stage == Ride.Stage.RIDE_COMPLETED:
            ride.status = Ride.Status.COMPLETED
        elif ride.status == Ride.Status.CANCELLED:
            ride.status = Ride.Status.ACTIVE
        ride.save()
        return Response(RideSerializer(ride).data)


class RideCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, ride_id):
        ride = resolve_user_ride(request.user, ride_id)
        ride.status = Ride.Status.CANCELLED
        ride.payment_status = "Cancelled"
        ride.save()
        return Response(RideSerializer(ride).data)


class PaymentCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        serializer = PaymentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        ride = resolve_user_ride(request.user, data["rideId"])
        method = (data.get("method") or "CASH").strip().upper()
        amount = Decimal(str(data.get("amount") if data.get("amount") is not None else ride.fare)).quantize(
            Decimal("0.01")
        )

        payment_mode = format_payment_mode(method)
        ride.payment_mode = payment_mode
        ride.payment_status = format_payment_status(payment_mode)
        if ride.status == Ride.Status.ACTIVE and ride.stage >= Ride.Stage.RIDE_COMPLETED:
            ride.status = Ride.Status.COMPLETED
        ride.save()

        inv_num = f"INV-{ride.reference_code}-{timezone.now().strftime('%Y%m%d%H%M%S')}"
        payment, _ = PaymentRecord.objects.update_or_create(
            ride=ride,
            defaults={
                "amount": amount,
                "method": method,
                "status": PaymentRecord.PaymentState.VERIFIED,
                "invoice_number": inv_num,
            },
        )
        return Response(
            {
                "payment": PaymentRecordSerializer(payment).data,
                "ride": RideSerializer(ride).data,
            },
            status=status.HTTP_201_CREATED,
        )
