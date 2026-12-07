from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions, status
from accounts.permissions import IsAuthority, IsOfficer
from .classifier import predict_complaint_priority, suggest_department
from .duplicate_detector import check_duplicate_complaints
from .clustering import cluster_complaints
from .sentiment import analyze_sentiment
from .anomaly import detect_complaint_anomalies
from .forecasting import forecast_complaint_trends

class PredictPriorityView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        text = request.data.get('text', '')
        if not text:
            return Response({'error': 'text parameter is required'}, status=status.HTTP_400_BAD_REQUEST)

        priority, confidence = predict_complaint_priority(text)
        return Response({
            'priority': priority,
            'confidence': confidence,
            'confidence_percentage': f"{int(confidence * 100)}%"
        })

class SuggestDepartmentView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        text = request.data.get('text', '')
        if not text:
            return Response({'error': 'text parameter is required'}, status=status.HTTP_400_BAD_REQUEST)

        dept_id, dept_obj = suggest_department(text)
        return Response({
            'department_id': dept_id,
            'department_name': dept_obj.name if dept_obj else 'General Municipal Services',
            'department_code': dept_obj.code if dept_obj else 'GEN'
        })

class CheckDuplicatesView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        text = request.data.get('text', '')
        location_id = request.data.get('location_id')
        category = request.data.get('category')

        duplicates = check_duplicate_complaints(text, location_id=location_id, category=category)
        return Response({'duplicates': duplicates})

class ClusteringView(APIView):
    permission_classes = [IsAuthority]

    def get(self, request):
        clusters = cluster_complaints()
        return Response(clusters)

class AnomaliesView(APIView):
    permission_classes = [IsAuthority]

    def get(self, request):
        anomalies = detect_complaint_anomalies()
        return Response(anomalies)

class ForecastingView(APIView):
    permission_classes = [IsAuthority]

    def get(self, request):
        forecast = forecast_complaint_trends()
        return Response(forecast)

class SentimentAnalysisView(APIView):
    permission_classes = [IsAuthority]

    def post(self, request):
        text = request.data.get('text', '')
        label, score = analyze_sentiment(text)
        return Response({'sentiment_label': label, 'polarity_score': score})
