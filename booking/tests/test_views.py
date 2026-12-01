from datetime import datetime, timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from booking.models import Equipment, Reservation


class BookingAccessTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user("owner", password="pass-12345")
        self.other = User.objects.create_user("other", password="pass-12345")
        eq = Equipment.objects.create(
            name="Проектор", inventory_number="PR-001"
        )
        start = timezone.make_aware(datetime(2026, 11, 12, 9, 0))
        self.item = Reservation.objects.create(
            equipment=eq, user=self.owner,
            start=start, end=start + timedelta(hours=1),
            purpose="Лекция", confirmed=True
        )

    def test_other_user_cannot_open_edit_form(self):
        self.client.force_login(self.other)
        url = reverse("reservation_edit", args=[self.item.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_owner_can_open_edit_form(self):
        self.client.force_login(self.owner)
        response = self.client.get(
            reverse("reservation_edit", args=[self.item.pk])
        )
        self.assertEqual(response.status_code, 200)

