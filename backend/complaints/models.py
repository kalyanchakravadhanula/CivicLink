from django.db import models
from django.conf import settings
import uuid

class ComplaintCategory(models.TextChoices):
    POTHOLE = 'POTHOLE', 'Pothole & Road Damage'
    GARBAGE = 'GARBAGE', 'Garbage & Waste Accumulation'
    DRAINAGE = 'DRAINAGE', 'Drainage & Sewage Overflow'
    STREETLIGHT = 'STREETLIGHT', 'Streetlight Failure & Electrical'
    WATER_SUPPLY = 'WATER_SUPPLY', 'Water Supply Leakage / Shortage'
    PUBLIC_HEALTH = 'PUBLIC_HEALTH', 'Public Health & Sanitation'
    PARK_MAINTENANCE = 'PARK_MAINTENANCE', 'Parks & Infrastructure'
    OTHER = 'OTHER', 'Other Municipal Issues'

class ComplaintPriority(models.TextChoices):
    LOW = 'LOW', 'Low'
    MEDIUM = 'MEDIUM', 'Medium'
    HIGH = 'HIGH', 'High'
    CRITICAL = 'CRITICAL', 'Critical'

class ComplaintStatus(models.TextChoices):
    SUBMITTED = 'SUBMITTED', 'Submitted'
    AI_ANALYZED = 'AI_ANALYZED', 'AI Analyzed'
    ASSIGNED = 'ASSIGNED', 'Assigned to Department'
    IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
    FIELD_WORK = 'FIELD_WORK', 'Field Work Underway'
    RESOLVED = 'RESOLVED', 'Resolved'
    CITIZEN_FEEDBACK = 'CITIZEN_FEEDBACK', 'Awaiting Feedback'
    CLOSED = 'CLOSED', 'Closed'
    REJECTED = 'REJECTED', 'Rejected'
    ESCALATED = 'ESCALATED', 'Escalated'
    REOPENED = 'REOPENED', 'Reopened'

class Complaint(models.Model):
    ticket_number = models.CharField(max_length=30, unique=True, editable=False)
    citizen = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='submitted_complaints'
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(
        max_length=50,
        choices=ComplaintCategory.choices,
        default=ComplaintCategory.OTHER
    )
    department = models.ForeignKey(
        'departments.Department',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='complaints'
    )
    location = models.ForeignKey(
        'locations.Location',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='complaints'
    )
    address_details = models.TextField(blank=True, null=True)
    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)

    priority = models.CharField(
        max_length=20,
        choices=ComplaintPriority.choices,
        default=ComplaintPriority.MEDIUM
    )
    status = models.CharField(
        max_length=30,
        choices=ComplaintStatus.choices,
        default=ComplaintStatus.SUBMITTED
    )

    # AI Engine Analytics Annotations
    ai_predicted_priority = models.CharField(max_length=20, blank=True, null=True)
    ai_confidence_score = models.FloatField(default=0.0)
    ai_sentiment_label = models.CharField(max_length=30, blank=True, null=True)
    ai_suggested_department = models.ForeignKey(
        'departments.Department',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ai_suggested_complaints'
    )

    # Staff Assignments
    assigned_officer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='managed_complaints'
    )
    assigned_field_employee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_field_tasks'
    )

    # SLA Tracking
    sla_deadline = models.DateTimeField(null=True, blank=True)
    is_sla_breached = models.BooleanField(default=False)

    # Citizen Participation
    is_public = models.BooleanField(default=True)
    upvotes_count = models.PositiveIntegerField(default=0)

    # Resolution details
    resolution_summary = models.TextField(blank=True, null=True)
    resolution_date = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['priority']),
            models.Index(fields=['category']),
            models.Index(fields=['ticket_number']),
        ]

    def save(self, *args, **kwargs):
        if not self.ticket_number:
            self.ticket_number = f"CLK-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.ticket_number}: {self.title} [{self.get_status_display()}]"

class ComplaintTimeline(models.Model):
    complaint = models.ForeignKey(
        Complaint,
        on_delete=models.CASCADE,
        related_name='timeline'
    )
    status_from = models.CharField(max_length=30, blank=True, null=True)
    status_to = models.CharField(max_length=30)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    remarks = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"{self.complaint.ticket_number} -> {self.status_to} at {self.created_at}"

class EvidenceType(models.TextChoices):
    SUBMISSION = 'SUBMISSION', 'Citizen Submission'
    FIELD_PROGRESS = 'FIELD_PROGRESS', 'Field Work Progress'
    RESOLUTION = 'RESOLUTION', 'Resolution Proof'

class ComplaintEvidence(models.Model):
    complaint = models.ForeignKey(
        Complaint,
        on_delete=models.CASCADE,
        related_name='evidence_files'
    )
    image = models.ImageField(upload_to='complaints_evidence/', blank=True, null=True)
    image_url = models.URLField(max_length=500, blank=True, null=True)
    evidence_type = models.CharField(
        max_length=30,
        choices=EvidenceType.choices,
        default=EvidenceType.SUBMISSION
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    caption = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Evidence for {self.complaint.ticket_number} ({self.get_evidence_type_display()})"
