from rest_framework import serializers
from .models import ComplaintFeedback

class FeedbackSerializer(serializers.ModelSerializer):
    citizen_name = serializers.ReadOnlyField(source='citizen.get_full_name')

    class Meta:
        model = ComplaintFeedback
        fields = ['id', 'complaint', 'citizen', 'citizen_name', 'rating', 'comments', 'is_satisfied', 'created_at']
        read_only_fields = ['id', 'citizen', 'created_at']
