from django.urls import path
from .views import ModerateContentView

urlpatterns = [
    path('check/', ModerateContentView.as_view(), name='moderation-check'),
]
