from rest_framework.routers import DefaultRouter
from .views import VotingViewSet

router = DefaultRouter()
router.register(r'', VotingViewSet, basename='vote')

urlpatterns = router.urls
