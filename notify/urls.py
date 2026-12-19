from django.urls import path
from .views import notification_page, mark_all_read, mark_as_read

urlpatterns = [
    path("", notification_page, name="notifications"),
    path("mark-all-read/", mark_all_read, name="mark_all_read"),
    path("read/<int:notif_id>/", mark_as_read, name="mark_as_read"),
]
