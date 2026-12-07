from rest_framework import serializers
from .models import Department

class DepartmentSerializer(serializers.ModelSerializer):
    staff_count = serializers.SerializerMethodField()

    class Meta:
        model = Department
        fields = [
            'id', 'name', 'code', 'description', 'head_officer_name',
            'contact_email', 'contact_phone', 'default_sla_hours',
            'is_active', 'staff_count', 'created_at'
        ]

    def get_staff_count(self, obj):
        return obj.staff_members.count()
