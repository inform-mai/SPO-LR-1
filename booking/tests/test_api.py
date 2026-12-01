from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from booking.models import Reservation


class MyReservationsAPI(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        rows = Reservation.objects.filter(
            user=request.user
        ).order_by("pk").values("id", "purpose", "confirmed")
        return Response(list(rows))


class ReservationAPITests(TestCase):
    def test_authenticated_user_gets_json_array(self):
        user = get_user_model().objects.create_user(
            "api-user", password="pass-12345"
        )
        self.client.force_login(user)
        response = self.client.get(reverse("reservation_api"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])
