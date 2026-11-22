from django.contrib import admin
from django.urls import path, include

handler404 = 'django.views.defaults.page_not_found'
handler403 = 'django.views.defaults.permission_denied'

urlpatterns = [
    path('admin/', admin.site.urls),
    path("booking/", include("booking.urls")),
]
