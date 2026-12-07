from django.urls import path
from .views import (
    CityPulseView, AuthorityDashboardAnalyticsView,
    LeadershipDashboardAnalyticsView,
    ScopedOverviewView, TrendsAnalyticsView, HotspotsAnalyticsView, ExportReportView
)

urlpatterns = [
    path('city-pulse/', CityPulseView.as_view(), name='analytics-city-pulse'),
    path('authority-dashboard/', AuthorityDashboardAnalyticsView.as_view(), name='analytics-authority-dashboard'),
    path('leadership-dashboard/', LeadershipDashboardAnalyticsView.as_view(), name='analytics-leadership-dashboard'),
    path('overview/', ScopedOverviewView.as_view(), name='analytics-overview'),
    path('trends/', TrendsAnalyticsView.as_view(), name='analytics-trends'),
    path('hotspots/', HotspotsAnalyticsView.as_view(), name='analytics-hotspots'),
    path('export/', ExportReportView.as_view(), name='analytics-export'),
]
