from rest_framework import serializers
from .models import ComplaintVote

class ComplaintVoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = ComplaintVote
        fields = ['id', 'citizen', 'complaint', 'created_at']
        read_only_fields = ['id', 'citizen', 'created_at']
