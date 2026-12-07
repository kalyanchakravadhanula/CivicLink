import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'civiclink_backend.settings')

django_asgi_app = get_asgi_application()

import realtime.routing
from realtime.middleware import JWTAuthMiddleware

application = ProtocolTypeRouter({
    "http": django_asgi_app,
    # JWTAuthMiddleware runs INSIDE the session stack: the SPA authenticates
    # WS connections with `?token=<access token>` (no session cookie exists),
    # while session-authenticated clients keep working as before.
    "websocket": AuthMiddlewareStack(
        JWTAuthMiddleware(
            URLRouter(
                realtime.routing.websocket_urlpatterns
            )
        )
    ),
})
