from rest_framework import serializers

from drf_spectacular.utils import inline_serializer


def envelope_serializer(name, *, data_field=None, include_meta=False, include_errors=False):
    fields = {
        "status": serializers.IntegerField(),
        "message": serializers.CharField(),
        "data": data_field or serializers.JSONField(allow_null=True, required=False),
    }

    if include_meta:
        fields["meta"] = inline_serializer(
            name=f"{name}Meta",
            fields={
                "count": serializers.IntegerField(),
                "next": serializers.CharField(allow_null=True),
                "previous": serializers.CharField(allow_null=True),
                "page": serializers.IntegerField(),
                "page_size": serializers.IntegerField(),
            },
        )

    if include_errors:
        fields["errors"] = serializers.JSONField(allow_null=True, required=False)

    return inline_serializer(name=name, fields=fields)
