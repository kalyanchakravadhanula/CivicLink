from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import SLARule
from .serializers import SLARuleSerializer
from .services import update_sla_breach_statuses
from accounts.permissions import IsAuthority, IsAdminUserRole
from accounts.models import UserRole

class SLARuleViewSet(viewsets.ModelViewSet):
    queryset = SLARule.objects.filter(is_active=True)
    serializer_class = SLARuleSerializer
    permission_classes = [IsAdminUserRole]

class SLACheckView(APIView):
    """Trigger the SLA breach scan (mutates breach flags across ALL complaints).

    Staff-only: previously any authenticated user (including plain citizens)
    could trigger this global maintenance action.
    """
    permission_classes = [permissions.IsAuthenticated]

    STAFF_ROLES = (UserRole.ADMIN, UserRole.AUTHORITY, UserRole.OFFICER, UserRole.DEPT_HEAD)

    def post(self, request):
        user = request.user
        if not (user.is_superuser or user.role in self.STAFF_ROLES):
            return Response({'error': 'Staff only.'}, status=status.HTTP_403_FORBIDDEN)
        updated_count = update_sla_breach_statuses()
        return Response({'status': 'scan completed', 'breached_count_updated': updated_count})
