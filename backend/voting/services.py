from django.db import transaction
from django.db.models import F, Value
from django.db.models.functions import Greatest

from complaints.models import Complaint
from .models import ComplaintVote


class VoteError(Exception):
    """Business-rule violation during voting (mapped to HTTP 403)."""


def _check_votable(user, complaint):
    if complaint.citizen_id == user.id:
        raise VoteError('You cannot upvote your own complaint.')
    if not complaint.is_public:
        raise VoteError('Only public complaints can be upvoted.')


@transaction.atomic
def toggle_vote(user, complaint):
    """Atomically toggle `user`'s vote on `complaint`.

    The denormalised counter is kept in sync with a single UPDATE using F()
    expressions (no read-modify-write races, never negative). Vote rules:
    public complaints only, no self-voting. Returns 'voted' or 'unvoted'.
    """
    _check_votable(user, complaint)
    vote, created = ComplaintVote.objects.get_or_create(citizen=user, complaint=complaint)
    if created:
        Complaint.objects.filter(pk=complaint.pk).update(upvotes_count=F('upvotes_count') + 1)
        return 'voted'
    vote.delete()
    Complaint.objects.filter(pk=complaint.pk).update(
        upvotes_count=Greatest(F('upvotes_count') - 1, Value(0))
    )
    return 'unvoted'


@transaction.atomic
def remove_vote(user, complaint):
    """Remove a vote (counter-synced). No-op returns 'unvoted'."""
    deleted, _ = ComplaintVote.objects.filter(citizen=user, complaint=complaint).delete()
    if deleted:
        Complaint.objects.filter(pk=complaint.pk).update(
            upvotes_count=Greatest(F('upvotes_count') - 1, Value(0))
        )
    return 'unvoted'
