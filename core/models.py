import uuid

from django.db import models, transaction
from django.db.models import F


class ModelSequence(models.Model):
    key = models.CharField(max_length=255, unique=True)
    value = models.PositiveBigIntegerField(default=0)

    def __str__(self):
        return f"{self.key}: {self.value}"


class BaseModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sequence_id = models.PositiveBigIntegerField(
        unique=True,
        null=True,
        blank=True,
        editable=False,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    @classmethod
    def next_sequence_id(cls):
        sequence_key = cls._meta.label_lower

        with transaction.atomic():
            sequence, _ = ModelSequence.objects.select_for_update().get_or_create(
                key=sequence_key,
                defaults={"value": 0},
            )
            ModelSequence.objects.filter(pk=sequence.pk).update(value=F("value") + 1)
            sequence.refresh_from_db(fields=["value"])
            return sequence.value

    def save(self, *args, **kwargs):
        if self.sequence_id is None:
            self.sequence_id = self.next_sequence_id()
        super().save(*args, **kwargs)
