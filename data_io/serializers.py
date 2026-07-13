from rest_framework import serializers
from django.contrib.auth import get_user_model
from data_io.models import ImportJob

User = get_user_model()


class ExcelUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
    mode = serializers.ChoiceField(
        choices=ImportJob.MODE_CHOICES,
        default="ALL_OR_NOTHING",
    )

    def validate_file(self, value):
        ext = value.name.split(".")[-1].lower()
        if ext not in ["xlsx", "xls"]:
            raise serializers.ValidationError("Format file harus berupa Excel (.xlsx atau .xls)")
        
        # Limit file size to 10MB
        if value.size > 10 * 1024 * 1024:
            raise serializers.ValidationError("Ukuran file tidak boleh lebih dari 10MB")
            
        return value


class UserImportRowSerializer(serializers.Serializer):
    email = serializers.EmailField()
    full_name = serializers.CharField(max_length=255, required=True, allow_blank=False)
    phone_number = serializers.CharField(max_length=30, required=False, allow_blank=True, allow_null=True)
    password = serializers.CharField(max_length=128, required=True)

    def validate_email(self, value):
        value = value.lower().strip()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("Alamat email ini sudah terdaftar.")
        return value

    def create(self, validated_data):
        email = validated_data.get("email").lower().strip()
        password = validated_data.get("password")
        full_name = validated_data.get("full_name")
        phone_number = validated_data.get("phone_number", "") or ""

        # Using create_user to properly hash the password
        user = User.objects.create_user(
            email=email,
            password=password,
            full_name=full_name,
            phone_number=phone_number,
        )
        return user


class ImportJobSerializer(serializers.ModelSerializer):
    created_by_email = serializers.ReadOnlyField(source="created_by.email")

    class Meta:
        model = ImportJob
        fields = [
            "id",
            "sequence_id",
            "file",
            "status",
            "mode",
            "total_rows",
            "processed_rows",
            "error_summary",
            "created_at",
            "updated_at",
            "created_by_email",
        ]
        read_only_fields = fields
