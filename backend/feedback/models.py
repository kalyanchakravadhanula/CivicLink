from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator

class ComplaintFeedback(models.Model):
    complaint = models.OneToOneField(
        'complaints.Complaint',
        on_delete=models.CASCADE,
        related_name='feedback'
    )
    citizen = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='feedbacks'
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comments = models.TextField(blank=True)
    is_satisfied = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Feedback ({self.rating}/5) for {self.complaint.ticket_number}"
