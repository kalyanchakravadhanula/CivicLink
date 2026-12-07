from rest_framework import serializers
from .models import SLARule

class SLARuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = SLARule
        fields = '__all__'
