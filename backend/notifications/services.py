from .models import Notification
from realtime.consumers import send_user_notification

def create_notification(user, title, message, notification_type='SYSTEM', complaint_id=None):
    """Creates a database notification and broadcasts real-time WebSocket notification"""
    if not user:
        return None

    notification = Notification.objects.create(
        user=user,
        title=title,
        message=message,
        notification_type=notification_type,
        complaint_id=complaint_id
    )

    # Real-time WebSocket push
    send_user_notification(user.id, {
        'id': notification.id,
        'title': title,
        'message': message,
        'notification_type': notification_type,
        'complaint_id': complaint_id,
        'created_at': str(notification.created_at)
    })

    return notification
