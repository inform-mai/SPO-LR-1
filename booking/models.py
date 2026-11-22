from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class Equipment(models.Model):
    name = models.CharField(max_length=120)
    inventory_number = models.CharField(max_length=30, unique=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} ({self.inventory_number})"


class Reservation(models.Model):
    equipment = models.ForeignKey(
        Equipment, on_delete=models.PROTECT,
        related_name="reservations"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE
    )
    start = models.DateTimeField()
    end = models.DateTimeField()
    confirmed = models.BooleanField(default=True)
    purpose = models.CharField(max_length=250)

    def clean(self):
        super().clean()
        if self.start and self.end and self.start >= self.end:
            raise ValidationError(message={"end": "Конец должен быть позже начала."}, code=422)
        if self.equipment and self.confirmed:
            if not self.equipment.is_active:
                raise ValidationError(message="Нельзя бронировать неактивное оборудование.", code=422)
            if self.start and self.end:
                conflicts = Reservation.objects.filter(
                    equipment=self.equipment, confirmed=True,
                    start__lt=self.end, end__gt=self.start
                )
                if self.pk:
                    conflicts = conflicts.exclude(pk=self.pk)
                if conflicts.exists():
                    raise ValidationError(message="Оборудование занято в выбранное время.", code=422)

    def __str__(self):
        return f"{self.equipment} / {self.start} - {self.end}"
