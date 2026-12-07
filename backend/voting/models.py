from django.db import models
from django.conf import settings

class ComplaintVote(models.Model):
    citizen = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='votes'
    )
    complaint = models.ForeignKey(
        'complaints.Complaint',
        on_delete=models.CASCADE,
        related_name='votes'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('citizen', 'complaint')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.citizen.username} voted on {self.complaint.ticket_number}"
