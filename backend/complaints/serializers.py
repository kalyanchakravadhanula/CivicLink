from rest_framework import serializers
from .models import Complaint, ComplaintTimeline, ComplaintEvidence, ComplaintStatus, ComplaintPriority, ComplaintCategory
from accounts.serializers import PublicUserSerializer
from departments.serializers import DepartmentSerializer
from locations.serializers import LocationSerializer

class ComplaintEvidenceSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.ReadOnlyField(source='uploaded_by.get_full_name')

    class Meta:
        model = ComplaintEvidence
        fields = ['id', 'image', 'image_url', 'evidence_type', 'uploaded_by', 'uploaded_by_name', 'caption', 'created_at']

class ComplaintTimelineSerializer(serializers.ModelSerializer):
    actor_name = serializers.SerializerMethodField()
    actor_role = serializers.SerializerMethodField()

    class Meta:
        model = ComplaintTimeline
        fields = ['id', 'status_from', 'status_to', 'actor', 'actor_name', 'actor_role', 'remarks', 'created_at']

    def get_actor_name(self, obj):
        if obj.actor:
            return obj.actor.get_full_name() or obj.actor.username
        return "System / AI"

    def get_actor_role(self, obj):
        if obj.actor:
            return obj.actor.get_role_display()
        return "System"

class ComplaintListSerializer(serializers.ModelSerializer):
    """Read-oriented serializer for lists.

    SECURITY: privileged/operational fields are read-only so that no generic
    create/update path can ever mass-assign them (citizen reassignment, status
    changes, vote counts, SLA flags, AI annotations).
    """
    citizen_name = serializers.SerializerMethodField()
    department_name = serializers.ReadOnlyField(source='department.name')
    location_area = serializers.ReadOnlyField(source='location.area')
    location_ward = serializers.ReadOnlyField(source='location.ward')
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)
    assigned_officer_name = serializers.SerializerMethodField()
    assigned_field_employee_name = serializers.SerializerMethodField()
    has_user_voted = serializers.SerializerMethodField()

    class Meta:
        model = Complaint
        fields = [
            'id', 'ticket_number', 'title', 'category', 'category_display',
            'status', 'status_display', 'priority', 'priority_display',
            'department', 'department_name', 'location', 'location_area', 'location_ward',
            'latitude', 'longitude', 'citizen', 'citizen_name',
            'assigned_officer', 'assigned_officer_name',
            'assigned_field_employee', 'assigned_field_employee_name',
            'sla_deadline', 'is_sla_breached', 'upvotes_count', 'has_user_voted',
            'is_public', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'ticket_number', 'status', 'priority', 'department',
            'assigned_officer', 'assigned_field_employee', 'sla_deadline',
            'is_sla_breached', 'upvotes_count', 'citizen',
            'ai_predicted_priority', 'ai_confidence_score', 'ai_sentiment_label',
        ]

    def get_citizen_name(self, obj):
        return obj.citizen.get_full_name() or obj.citizen.username

    def get_assigned_officer_name(self, obj):
        if obj.assigned_officer:
            return obj.assigned_officer.get_full_name() or obj.assigned_officer.username
        return None

    def get_assigned_field_employee_name(self, obj):
        if obj.assigned_field_employee:
            return obj.assigned_field_employee.get_full_name() or obj.assigned_field_employee.username
        return None

    def get_has_user_voted(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.votes.filter(citizen=request.user).exists()
        return False

class ComplaintDetailSerializer(serializers.ModelSerializer):
    # PII-free nested users: public complaints are readable by all
    # authenticated users, so contact details must never travel here.
    citizen = PublicUserSerializer(read_only=True)
    department = DepartmentSerializer(read_only=True)
    ai_suggested_department = DepartmentSerializer(read_only=True)
    location = LocationSerializer(read_only=True)
    assigned_officer = PublicUserSerializer(read_only=True)
    assigned_field_employee = PublicUserSerializer(read_only=True)
    timeline = ComplaintTimelineSerializer(many=True, read_only=True)
    evidence_files = ComplaintEvidenceSerializer(many=True, read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)
    has_user_voted = serializers.SerializerMethodField()
    feedback = serializers.SerializerMethodField()

    class Meta:
        model = Complaint
        fields = [
            'id', 'ticket_number', 'title', 'description', 'category', 'category_display',
            'status', 'status_display', 'priority', 'priority_display',
            'department', 'location', 'address_details', 'latitude', 'longitude',
            'ai_predicted_priority', 'ai_confidence_score', 'ai_sentiment_label', 'ai_suggested_department',
            'citizen', 'assigned_officer', 'assigned_field_employee',
            'sla_deadline', 'is_sla_breached', 'is_public', 'upvotes_count', 'has_user_voted',
            'resolution_summary', 'resolution_date', 'timeline', 'evidence_files', 'feedback',
            'created_at', 'updated_at'
        ]

    def get_has_user_voted(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.votes.filter(citizen=request.user).exists()
        return False

    def get_feedback(self, obj):
        if hasattr(obj, 'feedback'):
            from feedback.serializers import FeedbackSerializer
            return FeedbackSerializer(obj.feedback).data
        return None

class ComplaintCreateSerializer(serializers.ModelSerializer):
    evidence_image_urls = serializers.ListField(
        child=serializers.URLField(), required=False, write_only=True
    )

    class Meta:
        model = Complaint
        fields = [
            'id', 'ticket_number',
            'title', 'description', 'category', 'department', 'location',
            'address_details', 'latitude', 'longitude', 'is_public', 'evidence_image_urls'
        ]
        # Department is decided by the server from the category. The new id and
        # ticket number are returned so the client can attach photos to it.
        read_only_fields = ['id', 'ticket_number', 'department']
        # District routing needs an area.
        extra_kwargs = {'location': {'required': True, 'allow_null': False}}

class ComplaintCitizenEditSerializer(serializers.ModelSerializer):
    """Safe subset of fields a complainant may edit before assignment.

    Operational fields (status, priority, department, assignments, vote counts,
    SLA flags, AI annotations) are intentionally NOT writable here.
    """

    class Meta:
        model = Complaint
        fields = [
            'title', 'description', 'category', 'location',
            'address_details', 'latitude', 'longitude', 'is_public'
        ]
