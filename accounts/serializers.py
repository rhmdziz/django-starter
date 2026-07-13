from django.contrib.auth import authenticate, get_user_model
from django.conf import settings
from allauth.account.models import EmailAddress
from dj_rest_auth.registration.serializers import RegisterSerializer
from rest_framework import serializers

User = get_user_model()

class EmailLoginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(style={"input_type": "password"}, trim_whitespace=False)

    def validate(self, attrs):
        email = attrs.get("email", "").strip().lower()
        password = attrs.get("password")
        request = self.context.get("request")

        if not email or not password:
            raise serializers.ValidationError("Email and password are required.")

        user = authenticate(request=request, email=email, password=password)

        if user is None:
            raise serializers.ValidationError("Unable to log in with provided credentials.")

        if not user.is_active:
            raise serializers.ValidationError("User account is disabled.")

        if settings.ACCOUNT_EMAIL_VERIFICATION == "mandatory":
            is_verified = EmailAddress.objects.filter(
                user=user,
                email__iexact=email,
                verified=True,
            ).exists()
            if not is_verified:
                raise serializers.ValidationError("E-mail is not verified.")

        attrs["user"] = user
        attrs["email"] = email
        return attrs


class EmailRegisterSerializer(RegisterSerializer):
    username = None

    def get_cleaned_data(self):
        return {
            "email": self.validated_data.get("email", "").strip().lower(),
            "password1": self.validated_data.get("password1", ""),
        }


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, trim_whitespace=False)

    class Meta:
        model = get_user_model()
        fields = [
            "id",
            "sequence_id",
            "email",
            "full_name",
            "phone_number",
            "password",
            "is_staff",
            "is_active",
            "is_superuser",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "sequence_id", "created_at", "updated_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if not request or not request.user or not request.user.is_superuser:
            for field in ["is_staff", "is_active", "is_superuser"]:
                if field in self.fields:
                    self.fields[field].read_only = True

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        return get_user_model().objects.create_user(password=password, **validated_data)

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        if password:
            instance.set_password(password)

        instance.save()
        return instance

