from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions
from .services import check_content_moderation

class ModerateContentView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        title = request.data.get('title', '')
        description = request.data.get('description', '')
        result = check_content_moderation(title, description)
        return Response(result)
