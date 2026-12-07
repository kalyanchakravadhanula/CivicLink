import json
from channels.generic.websocket import AsyncWebsocketConsumer
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer


class CivicConsumer(AsyncWebsocketConsumer):
    """WebSocket consumer with authentication-aware room membership.

    Rooms:
    - `user` (or `me`): PRIVATE notification room. The group name is derived
      from the AUTHENTICATED user in the connection scope — clients can never
      subscribe to another user's room by supplying an arbitrary id.
    - `global`: public feed. Only sanitized complaint events are broadcast
      (ticket number + status transition), never remarks or identities.
    - anything else: rejected.
    """

    async def connect(self):
        self.user = self.scope.get('user')
        requested_room = self.scope['url_route']['kwargs'].get('room_name', 'global')

        if requested_room == 'global':
            self.room_group_name = 'civic_global'
        elif requested_room in ('user', 'me'):
            if not self.user or self.user.is_anonymous:
                await self.close(code=4401)
                return
            self.room_group_name = f"civic_user_{self.user.id}"
        else:
            # Arbitrary rooms (e.g. user_5) are no longer accepted.
            await self.close(code=4403)
            return

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if getattr(self, 'room_group_name', None):
            await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data):
        # Clients do not send messages to the feed; acknowledge only.
        try:
            await self.send(text_data=json.dumps({'type': 'ack', 'message': 'connected'}))
        except Exception:
            pass

    async def complaint_update(self, event):
        await self.send(text_data=json.dumps({
            'type': 'COMPLAINT_UPDATE',
            'data': event['data']
        }))

    async def user_notification(self, event):
        await self.send(text_data=json.dumps({
            'type': 'NOTIFICATION',
            'data': event['data']
        }))


GLOBAL_FEED_FIELDS = ('ticket_number', 'old_status', 'new_status', 'updated_at')


def sanitize_global_payload(data):
    """Project a full complaint-update payload down to the public feed fields.

    The global room must never receive remarks, actor identities or other
    free text — only the ticket number and the status transition.
    """
    return {key: data.get(key) for key in GLOBAL_FEED_FIELDS}


def send_realtime_complaint_update(complaint_id, data):
    """Broadcast a complaint state change via the channel layer.

    The global feed receives a SANITIZED payload (ticket number + transition);
    full details stay in the complaint-specific group.
    """
    try:
        channel_layer = get_channel_layer()
        if not channel_layer:
            return
        async_to_sync(channel_layer.group_send)(
            f"civic_complaint_{complaint_id}",
            {'type': 'complaint_update', 'data': data}
        )
        async_to_sync(channel_layer.group_send)(
            "civic_global",
            {'type': 'complaint_update', 'data': sanitize_global_payload(data)}
        )
    except Exception:
        pass


def send_user_notification(user_id, data):
    """Push a private notification to a specific user's room."""
    try:
        channel_layer = get_channel_layer()
        if not channel_layer:
            return
        async_to_sync(channel_layer.group_send)(
            f"civic_user_{user_id}",
            {'type': 'user_notification', 'data': data}
        )
    except Exception:
        pass
