from rest_framework import viewsets, permissions, status
from rest_framework.response import Response
from complaints.models import Complaint
from .models import ComplaintVote
from .serializers import ComplaintVoteSerializer
from .services import toggle_vote, remove_vote, VoteError


class VotingViewSet(viewsets.ViewSet):
    """Own-vote management: list/retrieve + create (toggle) + destroy (unvote).

    Deliberately NOT a ModelViewSet: update/partial_update do not exist (a vote
    is a toggle, not a mutable record) and the queryset is always scoped to the
    requesting citizen. All counter synchronisation goes through
    voting.services (atomic; shared with /complaints/{id}/vote/).
    """
    permission_classes = [permissions.IsAuthenticated]

    def _own_vote_or_none(self, request, pk):
        return ComplaintVote.objects.filter(pk=pk, citizen=request.user).select_related('complaint').first()

    def list(self, request):
        qs = ComplaintVote.objects.filter(citizen=request.user).select_related('complaint')
        return Response(ComplaintVoteSerializer(qs, many=True).data)

    def retrieve(self, request, pk=None):
        vote = self._own_vote_or_none(request, pk)
        if not vote:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(ComplaintVoteSerializer(vote).data)

    def create(self, request, *args, **kwargs):
        complaint_id = request.data.get('complaint')
        if not complaint_id:
            return Response({'error': 'complaint ID is required.'}, status=status.HTTP_400_BAD_REQUEST)
        complaint = Complaint.objects.filter(pk=complaint_id).first()
        if not complaint:
            return Response({'error': 'Unknown complaint.'}, status=status.HTTP_404_NOT_FOUND)
        try:
            result = toggle_vote(request.user, complaint)
        except VoteError as exc:
            return Response({'error': str(exc)}, status=status.HTTP_403_FORBIDDEN)
        if result == 'unvoted':
            return Response({'status': 'unvoted'}, status=status.HTTP_200_OK)
        vote = ComplaintVote.objects.get(citizen=request.user, complaint=complaint)
        return Response(ComplaintVoteSerializer(vote).data, status=status.HTTP_201_CREATED)

    def destroy(self, request, pk=None):
        vote = self._own_vote_or_none(request, pk)
        if not vote:
            return Response(status=status.HTTP_404_NOT_FOUND)
        remove_vote(request.user, vote.complaint)
        return Response(status=status.HTTP_204_NO_CONTENT)
