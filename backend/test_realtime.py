"""STAGE 6 realtime tests: WS room authorization + global feed sanitisation.

Runs against the REAL ASGI application (session stack + JWT query-token
middleware) to verify the Stage 3/6 room rules end to end.
"""
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.test import TransactionTestCase
from rest_framework_simplejwt.tokens import AccessToken

from accounts.models import UserRole
from civiclink_backend.asgi import application
from realtime.consumers import sanitize_global_payload

User = get_user_model()


class GlobalFeedSanitizerTestCase(TransactionTestCase):

    def test_only_public_fields_survive(self):
        clean = sanitize_global_payload({
            'ticket_number': 'CL-0001',
            'old_status': 'ASSIGNED',
            'new_status': 'IN_PROGRESS',
            'remarks': 'internal officer note with private details',
            'actor': 'officer_ramesh',
            'updated_at': '2026-10-10 10:00:00',
        })
        self.assertEqual(
            set(clean),
            {'ticket_number', 'old_status', 'new_status', 'updated_at'}
        )
        self.assertNotIn('remarks', clean)
        self.assertNotIn('actor', clean)

    def test_missing_fields_become_none_not_errors(self):
        clean = sanitize_global_payload({'ticket_number': 'CL-0002'})
        self.assertEqual(clean['ticket_number'], 'CL-0002')
        self.assertIsNone(clean['new_status'])


class WebSocketAuthTestCase(TransactionTestCase):
    """E2E room rules over the real ASGI app."""

    def test_anonymous_private_room_closed_4401(self):
        async def run():
            comm = WebsocketCommunicator(application, '/ws/civic/user/')
            connected, code = await comm.connect()
            self.assertFalse(connected)
            self.assertEqual(code, 4401)
        async_to_sync(run)()

    def test_arbitrary_user_room_closed_4403(self):
        # Client-supplied ids (e.g. user_5) must never be joinable.
        async def run():
            comm = WebsocketCommunicator(application, '/ws/civic/user_5/')
            connected, code = await comm.connect()
            self.assertFalse(connected)
            self.assertEqual(code, 4403)
        async_to_sync(run)()

    def test_invalid_token_treated_as_anonymous(self):
        async def run():
            comm = WebsocketCommunicator(application, '/ws/civic/user/?token=not-a-real-token')
            connected, code = await comm.connect()
            self.assertFalse(connected)
            self.assertEqual(code, 4401)
        async_to_sync(run)()

    def test_global_room_open_anonymous_and_acks(self):
        async def run():
            comm = WebsocketCommunicator(application, '/ws/civic/global/')
            connected, _ = await comm.connect()
            self.assertTrue(connected)
            await comm.send_json_to({'ping': 1})
            resp = await comm.receive_json_from(5)
            self.assertEqual(resp.get('type'), 'ack')
            await comm.disconnect()
        async_to_sync(run)()

    def test_valid_token_joins_own_room_and_receives_push(self):
        user = User.objects.create_user(
            username='wsuser', email='ws@t.com', password='password123',
            role=UserRole.CITIZEN
        )
        token = str(AccessToken.for_user(user))

        async def run():
            comm = WebsocketCommunicator(
                application, f'/ws/civic/user/?token={token}'
            )
            connected, extra = await comm.connect()
            self.assertTrue(connected, f'expected handshake accept, got {extra}')

            layer = get_channel_layer()
            await layer.group_send(
                f'civic_user_{user.id}',
                {'type': 'user_notification', 'data': {'title': 'status changed'}}
            )
            msg = await comm.receive_json_from(5)
            self.assertEqual(msg['type'], 'NOTIFICATION')
            self.assertEqual(msg['data']['title'], 'status changed')
            await comm.disconnect()
        async_to_sync(run)()

    def test_global_feed_receives_sanitized_broadcast(self):
        async def run():
            comm = WebsocketCommunicator(application, '/ws/civic/global/')
            connected, _ = await comm.connect()
            self.assertTrue(connected)

            layer = get_channel_layer()
            await layer.group_send(
                'civic_global',
                {'type': 'complaint_update', 'data': sanitize_global_payload({
                    'ticket_number': 'CL-7777',
                    'old_status': 'RESOLVED',
                    'new_status': 'CLOSED',
                    'remarks': 'MUST NOT LEAK',
                    'actor': 'citizen_x',
                })}
            )
            msg = await comm.receive_json_from(5)
            self.assertEqual(msg['type'], 'COMPLAINT_UPDATE')
            self.assertEqual(msg['data']['ticket_number'], 'CL-7777')
            self.assertNotIn('remarks', msg['data'])
            self.assertNotIn('actor', msg['data'])
            await comm.disconnect()
        async_to_sync(run)()
