from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from datetime import datetime, timedelta
from booking.models import Equipment, Reservation


class ReservationAPITests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("api-user", password="pass-12345")
        self.other_user = get_user_model().objects.create_user("other-api-user", password="pass-12345")

        self.eq = Equipment.objects.create(name="Планшет", inventory_number="TB-001")
        self.start = timezone.make_aware(datetime(2026, 11, 15, 10, 0))
        self.end = self.start + timedelta(hours=2)

        self.my_reservation = Reservation.objects.create(
            equipment=self.eq, user=self.user,
            start=self.start, end=self.end,
            purpose="Тест API", confirmed=True
        )
        self.other_reservation = Reservation.objects.create(
            equipment=self.eq, user=self.other_user,
            start=self.start + timedelta(days=1), end=self.end + timedelta(days=1),
            purpose="Чужой тест API", confirmed=True
        )

    def test_unauthorized_request_is_denied(self):
        response = self.client.get(reverse("reservation_api"))
        self.assertEqual(response.status_code, 403)

    def test_authenticated_user_gets_json_array(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("reservation_api"))
        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 1)

        self.assertIn("id", data[0])
        self.assertIn("purpose", data[0])
        self.assertIn("confirmed", data[0])

        self.assertEqual(data[0]["purpose"], "Тест API")

    def test_api_does_not_reveal_other_users_data(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("reservation_api"))
        data = response.json()
        for item in data:
            self.assertNotEqual(item.get("purpose"), "Чужой тест API")
