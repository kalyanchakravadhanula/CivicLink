from django.urls import re_path
from .consumers import CivicConsumer

websocket_urlpatterns = [
    re_path(r'ws/civic/(?P<room_name>\w+)/$', CivicConsumer.as_asgi()),
]
