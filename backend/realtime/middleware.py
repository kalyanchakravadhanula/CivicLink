"""WebSocket authentication for the JWT-based SPA.

The React client authenticates with Bearer tokens in browser session storage — it has no
session cookie — so `AuthMiddlewareStack` alone always yields an anonymous
user and the private `user`/`me` rooms would close with 4401 for everyone.

Browsers cannot set headers on WebSocket handshakes, so the access token is
sent as a query parameter (`/ws/civic/user/?token=<access>`). The token is
validated with simplejwt (signature + expiry) and mapped to a user.

NOTE for production: enable access-log query redaction (or terminate WS behind
TLS) so tokens never persist in proxy logs; tokens are short-lived (60 min).
"""
from urllib.parse import parse_qs

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser

from channels.db import database_sync_to_async
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import AccessToken

User = get_user_model()


@database_sync_to_async
def get_user_for_token(token):
    """Return the token's user, or None when the token is invalid/expired."""
    try:
        access = AccessToken(token)
        return User.objects.get(id=access['user_id'])
    except (InvalidToken, TokenError, KeyError, User.DoesNotExist, TypeError):
        return None


class JWTAuthMiddleware:
    """Attach `scope['user']` from `?token=` when present.

    Must run INSIDE AuthMiddlewareStack (i.e. wrap the router) so the session
    user (if any) is already resolved and can be kept as fallback.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope['type'] == 'websocket':
            token_user = None
            if scope.get('query_string'):
                query = parse_qs(scope['query_string'].decode('utf-8', 'ignore'))
                token = (query.get('token') or [None])[0]
                if token:
                    token_user = await get_user_for_token(token)
            if token_user is not None:
                scope['user'] = token_user
            elif scope.get('user') is None:
                scope['user'] = AnonymousUser()
        return await self.app(scope, receive, send)
