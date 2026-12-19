from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from .models import Notification


def create_notification(user, message, url=""):
    """Create a persistent notification and best-effort push over WebSockets."""
    notif = Notification.objects.create(
        user=user,
        message=message[:255],
        url=url[:255] if url else "",
    )
    try:
        channel_layer = get_channel_layer()
        if channel_layer is not None:
            async_to_sync(channel_layer.group_send)(
                f"user_{user.id}",
                {
                    "type": "send_notification",
                    "message": notif.message,
                    "url": notif.url,
                },
            )
    except Exception:
        # Don't block request flow if real-time channel layer is unavailable.
        pass
    return notif
