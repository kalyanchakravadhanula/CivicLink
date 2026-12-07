from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions, status
from rest_framework.throttling import ScopedRateThrottle
from .services import query_civic_chatbot

MAX_CHATBOT_MESSAGE_CHARS = 1000

class ChatbotQueryView(APIView):
    # Public FAQ helper (no auth), but rate-limited per IP via the 'chatbot'
    # scope in DEFAULT_THROTTLE_RATES to prevent abuse of the Gemini proxy.
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'chatbot'

    def post(self, request):
        message = request.data.get('message', '')
        if not message:
            return Response({'error': 'message parameter is required'}, status=status.HTTP_400_BAD_REQUEST)
        if len(message) > MAX_CHATBOT_MESSAGE_CHARS:
            return Response(
                {'error': f'message must be at most {MAX_CHATBOT_MESSAGE_CHARS} characters.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        response_data = query_civic_chatbot(message)
        return Response(response_data)
