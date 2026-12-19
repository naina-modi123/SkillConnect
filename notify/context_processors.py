from django.db.utils import OperationalError
from .models import Notification


def unread_notifications(request):
    if request.user.is_authenticated:
        try:
            count = Notification.objects.filter(
                user=request.user,
                is_read=False
            ).count()
            recent = list(
                Notification.objects.filter(user=request.user)
                .order_by("-timestamp")[:5]
            )
        except OperationalError:
            count = 0
            recent = []
    else:
        count = 0
        recent = []
    return {
        "unread_notifications_count": count,
        "recent_notifications": recent,
    }
