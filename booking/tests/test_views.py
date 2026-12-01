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
        self.assertEqual(response.status_code, 403)

    def test_owner_can_open_edit_form(self):
        self.client.force_login(self.owner)
        response = self.client.get(
            reverse("reservation_edit", args=[self.item.pk])
        )
        self.assertEqual(response.status_code, 200)

    # Далее самостоятельная часть

    def test_user_can_cancel_own_reservation(self):
        self.client.force_login(self.owner)
        url = reverse("reservation_cancel", args=[self.item.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.item.refresh_from_db()
        self.assertFalse(self.item.confirmed)
        self.assertEqual(Reservation.objects.count(), 1)

    def test_cancelled_interval_becomes_available(self):
        self.client.force_login(self.owner)
        self.client.post(reverse("reservation_cancel", args=[self.item.pk]))

        self.client.force_login(self.other)
        form_data = {
            "equipment": self.item.equipment.pk,
            "start": self.item.start.isoformat(),
            "end": self.item.end.isoformat(),
            "purpose": "Новая лекция",
        }
        response = self.client.post(reverse("reservation_create"), form_data)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Reservation.objects.filter(confirmed=True).count(), 1)

    def test_cannot_cancel_other_user_reservation(self):
        self.client.force_login(self.other)
        url = reverse("reservation_cancel", args=[self.item.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 403)

    def test_filter_returns_correct_records(self):
        eq2 = Equipment.objects.create(name="Микроскоп", inventory_number="MS-002")
        Reservation.objects.create(
            equipment=eq2, user=self.owner,
            start=self.item.start + timedelta(days=1),
            end=self.item.end + timedelta(days=1),
            purpose="Опыт 1", confirmed=True
        )

        self.client.force_login(self.owner)
        response = self.client.get(reverse("reservation_list"))
        self.assertEqual(len(response.context["items"]), 2)

        response_filtered = self.client.get(reverse("reservation_list") + f"?equipment={eq2.pk}")
        self.assertEqual(len(response_filtered.context["items"]), 1)
        self.assertEqual(response_filtered.context["items"][0].equipment, eq2)

    def test_filter_does_not_reveal_other_user_reservations(self):
        Reservation.objects.create(
            equipment=self.item.equipment, user=self.other,
            start=self.item.start + timedelta(days=2),
            end=self.item.end + timedelta(days=2),
            purpose="Чужой опыт", confirmed=True
        )

        self.client.force_login(self.owner)
        response = self.client.get(reverse("reservation_list"))
        self.assertEqual(len(response.context["items"]), 1)

        for item in response.context["items"]:
            self.assertEqual(item.user, self.owner)

    def test_get_request_cannot_delete(self):
        self.client.force_login(self.owner)
        url = reverse("reservation_delete", args=[self.item.pk])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 405)
        self.assertTrue(Reservation.objects.filter(pk=self.item.pk).exists())

    def test_create_overlapping_reservation_via_view_fails(self):
        self.client.force_login(self.other)
        form_data = {
            "equipment": self.item.equipment.pk,
            "start": self.item.start.isoformat(),
            "end": self.item.end.isoformat(),
            "purpose": "Попытка перехватить",
        }
        response = self.client.post(reverse("reservation_create"), form_data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Reservation.objects.filter(user=self.other).count(), 0)

    def test_create_invalid_time_interval_fails(self):
        self.client.force_login(self.owner)
        form_data = {
            "equipment": self.item.equipment.pk,
            "start": self.item.end.isoformat(),
            "end": self.item.start.isoformat(),
            "purpose": "Невалидный интервал",
        }
        response = self.client.post(reverse("reservation_create"), form_data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Reservation.objects.filter(purpose="Невалидный интервал").count(), 0)
