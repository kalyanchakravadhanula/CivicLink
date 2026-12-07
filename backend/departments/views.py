from rest_framework import viewsets, permissions
from .models import Department
from .serializers import DepartmentSerializer
from accounts.permissions import IsAdminUserRole

class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    pagination_class = None

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAdminUserRole()]
        return [permissions.IsAuthenticatedOrReadOnly()]
