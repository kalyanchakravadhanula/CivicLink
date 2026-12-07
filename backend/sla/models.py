from django.db import models

class SLARule(models.Model):
    category = models.CharField(max_length=50, blank=True, null=True)
    priority = models.CharField(max_length=20, blank=True, null=True)
    expected_resolution_hours = models.IntegerField(default=48)
    escalation_threshold_hours = models.IntegerField(default=24)
    description = models.CharField(max_length=255, blank=True, null=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"SLA Rule ({self.category or 'All'} / {self.priority or 'All'}): {self.expected_resolution_hours}h"
