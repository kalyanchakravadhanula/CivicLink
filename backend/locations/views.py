from rest_framework import viewsets, permissions
from rest_framework.response import Response
from rest_framework.decorators import action
from accounts.permissions import IsAdminUserRole
from .models import Location, Jurisdiction
from .serializers import LocationSerializer

class LocationViewSet(viewsets.ModelViewSet):
    queryset = Location.objects.filter(is_active=True)
    serializer_class = LocationSerializer
    pagination_class = None

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAdminUserRole()]
        return [permissions.AllowAny()]

    @action(detail=False, methods=['get'])
    def hierarchy(self, request):
        """Returns structured cascading hierarchy: City -> Zone -> Ward -> Area"""
        locations = Location.objects.filter(is_active=True)
        hierarchy = {}
        for loc in locations:
            city = loc.city
            zone = loc.zone
            ward = loc.ward

            if city not in hierarchy:
                hierarchy[city] = {}
            if zone not in hierarchy[city]:
                hierarchy[city][zone] = {}
            if ward not in hierarchy[city][zone]:
                hierarchy[city][zone][ward] = []

            hierarchy[city][zone][ward].append({
                'id': loc.id,
                'area': loc.area,
                'latitude': loc.latitude,
                'longitude': loc.longitude
            })
        return Response(hierarchy)

    @action(detail=False, methods=['get'])
    def jurisdictions(self, request):
        """Districts, constituencies and state, for the account form."""
        return Response([
            {'id': j.id, 'name': j.name, 'kind': j.kind, 'label': j.scope_label}
            for j in Jurisdiction.objects.filter(is_active=True)
        ])
