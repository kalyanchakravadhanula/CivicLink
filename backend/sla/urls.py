from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import SLARuleViewSet, SLACheckView

router = DefaultRouter()
router.register(r'rules', SLARuleViewSet, basename='slarule')

urlpatterns = [
    path('check-breaches/', SLACheckView.as_view(), name='sla-check-breaches'),
] + router.urls
