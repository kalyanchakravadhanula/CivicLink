from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions
from .services import (
    get_city_pulse_data, get_authority_dashboard_data,
    get_trends_data, get_hotspots_data, export_complaints_csv,
    get_leadership_dashboard_data
)
from accounts.permissions import IsOversight, IsReadOrientedLeadership
from sla.services import run_overdue_check


class CityPulseView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        data = get_city_pulse_data()
        return Response(data)


class AuthorityDashboardAnalyticsView(APIView):
    permission_classes = [IsOversight]

    def get(self, request):
        run_overdue_check()
        data = get_authority_dashboard_data(request.user)
        return Response(data)


class LeadershipDashboardAnalyticsView(APIView):
    """Jurisdiction / portfolio-scoped analytics for leadership roles.

    Covers District Authority, Higher Authority, Constituency Representative,
    Minister and Chief Minister. Access is read-only and scoped to what the
    account is permitted to see.
    """
    permission_classes = [IsReadOrientedLeadership]

    def get(self, request):
        return Response(get_leadership_dashboard_data(request.user))


class ScopedOverviewView(APIView):
    """Category, department and map figures limited to the viewer's scope."""
    permission_classes = [IsOversight]

    def get(self, request):
        return Response(get_city_pulse_data(request.user))


class TrendsAnalyticsView(APIView):
    """Daily intake vs resolution trends (staff only)."""
    permission_classes = [IsOversight]

    def get(self, request):
        return Response(get_trends_data(request.query_params.get('days', 14), user=request.user))


class HotspotsAnalyticsView(APIView):
    """Top wards by active complaint count (staff only)."""
    permission_classes = [IsOversight]

    def get(self, request):
        return Response(get_hotspots_data(user=request.user))


class ExportReportView(APIView):
    """CSV export of operational complaint data (staff only, no PII columns)."""
    permission_classes = [IsOversight]

    def get(self, request):
        fmt = request.query_params.get('format', 'csv')
        if fmt != 'csv':
            return Response({'error': 'Only the csv format is supported.'}, status=400)
        return export_complaints_csv(request.user)
