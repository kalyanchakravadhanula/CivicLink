from rest_framework import viewsets, mixins, permissions
from rest_framework.exceptions import PermissionDenied
from .models import ComplaintFeedback
from .serializers import FeedbackSerializer
from complaints.models import Complaint, ComplaintStatus
from complaints.services import transition_complaint_status


class FeedbackViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """Citizen resolution feedback (rating + confirmation).

    SECURITY / WORKFLOW:
    - Feedback can only be submitted for the citizen's OWN complaint.
    - Only one feedback per complaint (model is a OneToOne; checked explicitly
      to return a clean 403 instead of an integrity error).
    - Only complaints that are RESOLVED / awaiting citizen feedback can be
      closed through feedback — no more force-closing complaints in arbitrary
      states.
    - No generic update/destroy endpoints (feedback is immutable once given).
    """
    serializer_class = FeedbackSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser or user.role in ['OFFICER', 'DEPT_HEAD', 'AUTHORITY', 'ADMIN']:
            return ComplaintFeedback.objects.all()
        return ComplaintFeedback.objects.filter(citizen=user)

    def perform_create(self, serializer):
        complaint = serializer.validated_data['complaint']
        if complaint.citizen != self.request.user:
            raise PermissionDenied("You can only submit feedback for your own complaints.")
        if ComplaintFeedback.objects.filter(complaint=complaint).exists():
            raise PermissionDenied("Feedback has already been submitted for this complaint.")
        if complaint.status not in (ComplaintStatus.RESOLVED, ComplaintStatus.CITIZEN_FEEDBACK):
            raise PermissionDenied(
                "Feedback is only allowed once a complaint is RESOLVED or awaiting citizen feedback."
            )

        feedback = serializer.save(citizen=self.request.user)

        # Legal transition only: RESOLVED/CITIZEN_FEEDBACK -> CLOSED
        transition_complaint_status(
            complaint,
            ComplaintStatus.CLOSED,
            self.request.user,
            f"Feedback provided by citizen (Rating: {feedback.rating}/5)."
        )
