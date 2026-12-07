from django.urls import path
from .views import (
    PredictPriorityView, SuggestDepartmentView, CheckDuplicatesView,
    ClusteringView, AnomaliesView, ForecastingView, SentimentAnalysisView
)

urlpatterns = [
    path('predict-priority/', PredictPriorityView.as_view(), name='ai-predict-priority'),
    path('suggest-department/', SuggestDepartmentView.as_view(), name='ai-suggest-department'),
    path('check-duplicates/', CheckDuplicatesView.as_view(), name='ai-check-duplicates'),
    path('clusters/', ClusteringView.as_view(), name='ai-clusters'),
    path('anomalies/', AnomaliesView.as_view(), name='ai-anomalies'),
    path('forecasting/', ForecastingView.as_view(), name='ai-forecasting'),
    path('sentiment/', SentimentAnalysisView.as_view(), name='ai-sentiment'),
]
