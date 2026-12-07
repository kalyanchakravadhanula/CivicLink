from django.contrib import admin
from django.urls import path, re_path, include
from django.views.static import serve
from .spa import spa
from django.conf import settings
from django.conf.urls.static import static
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from accounts.views import CustomTokenObtainPairView

urlpatterns = [
    path('admin/', admin.site.urls),

    # Auth Token URLs
    path('api/accounts/token/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/accounts/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # App API URLs
    path('api/accounts/', include('accounts.urls')),
    path('api/locations/', include('locations.urls')),
    path('api/departments/', include('departments.urls')),
    path('api/complaints/', include('complaints.urls')),
    path('api/voting/', include('voting.urls')),
    path('api/feedback/', include('feedback.urls')),
    path('api/notifications/', include('notifications.urls')),
    path('api/ai/', include('aiengine.urls')),
    path('api/sla/', include('sla.urls')),
    path('api/analytics/', include('analytics.urls')),
    path('api/moderation/', include('moderation.urls')),
    path('api/chatbot/', include('chatbot.urls')),
]

urlpatterns += [
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
    # Everything else is the React app.
    re_path(r'^(?!api/|admin/|static/|media/|ws/)(?P<path>.*)$', spa),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
