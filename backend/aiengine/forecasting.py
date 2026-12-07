from django.db.models import Count
from django.utils import timezone
from datetime import timedelta
import pandas as pd
import numpy as np
from complaints.models import Complaint

def forecast_complaint_trends(forecast_days=7):
    """
    Provides data-driven complaint volume trend forecasting using rolling averages & linear projection.
    """
    start_date = timezone.now() - timedelta(days=30)
    daily_data = Complaint.objects.filter(created_at__gte=start_date).extra(
        select={'date': "date(created_at)"}
    ).values('date').annotate(total=Count('id')).order_by('date')

    if len(daily_data) < 3:
        # Fallback projection when data is sparse
        base_date = timezone.now().date()
        forecast = []
        for i in range(1, forecast_days + 1):
            target_date = base_date + timedelta(days=i)
            forecast.append({
                'date': str(target_date),
                'predicted_volume': 5 + (i % 3),
                'confidence': 'LOW (Sparse historical data)'
            })
        return {'forecast': forecast, 'trend': 'STABLE'}

    df = pd.DataFrame(list(daily_data))
    df['date'] = pd.to_datetime(df['date'])
    df['day_index'] = np.arange(len(df))

    # Linear Regression Fit
    slope, intercept = np.polyfit(df['day_index'], df['total'], 1)

    forecast = []
    last_date = df['date'].max()
    last_idx = df['day_index'].max()

    for i in range(1, forecast_days + 1):
        future_date = last_date + timedelta(days=i)
        predicted_val = max(1, int(round(slope * (last_idx + i) + intercept)))
        forecast.append({
            'date': str(future_date.date()),
            'predicted_volume': predicted_val,
            'confidence': 'MEDIUM'
        })

    trend_direction = 'UPWARD' if slope > 0.2 else ('DOWNWARD' if slope < -0.2 else 'STABLE')
    return {
        'forecast': forecast,
        'trend': trend_direction,
        'growth_rate_per_day': round(float(slope), 2),
        'historical_days_analyzed': len(df)
    }
