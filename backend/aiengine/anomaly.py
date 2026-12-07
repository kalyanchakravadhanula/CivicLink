from django.db.models import Count
from django.utils import timezone
from datetime import timedelta
import pandas as pd
import numpy as np
from complaints.models import Complaint

def detect_complaint_anomalies(days=30, threshold_std=2.0):
    """
    Identifies abnormal spikes in daily complaint volume per ward/department using Z-score outlier detection.
    """
    start_date = timezone.now() - timedelta(days=days)
    complaints = Complaint.objects.filter(created_at__gte=start_date).values(
        'created_at__date', 'location__ward', 'department__name'
    )

    if not complaints.exists():
        return {'anomalies': [], 'message': 'Insufficient data for statistical anomaly detection.'}

    df = pd.DataFrame(list(complaints))
    df['created_at__date'] = pd.to_datetime(df['created_at__date'])

    anomalies = []

    # 1. Ward-level anomaly scan
    ward_counts = df.groupby(['created_at__date', 'location__ward']).size().reset_index(name='count')
    for ward, group in ward_counts.groupby('location__ward'):
        if len(group) >= 3:
            counts = group['count'].values
            mean = np.mean(counts)
            std = np.std(counts)
            if std > 0:
                group['z_score'] = (group['count'] - mean) / std
                spike_rows = group[group['z_score'] >= threshold_std]
                for _, row in spike_rows.iterrows():
                    anomalies.append({
                        'type': 'WARD_SPIKE',
                        'location': f"Ward: {ward}",
                        'date': str(row['created_at__date'].date()),
                        'complaint_count': int(row['count']),
                        'expected_avg': round(float(mean), 1),
                        'z_score': round(float(row['z_score']), 2),
                        'severity': 'HIGH' if row['z_score'] > 2.5 else 'MEDIUM',
                        'insight': f"Unusual spike of {row['count']} complaints in {ward} (Normal avg: {round(mean, 1)})."
                    })

    # 2. Department-level anomaly scan
    dept_counts = df.groupby(['created_at__date', 'department__name']).size().reset_index(name='count')
    for dept, group in dept_counts.groupby('department__name'):
        if len(group) >= 3:
            counts = group['count'].values
            mean = np.mean(counts)
            std = np.std(counts)
            if std > 0:
                group['z_score'] = (group['count'] - mean) / std
                spike_rows = group[group['z_score'] >= threshold_std]
                for _, row in spike_rows.iterrows():
                    anomalies.append({
                        'type': 'DEPARTMENT_SPIKE',
                        'location': f"Department: {dept}",
                        'date': str(row['created_at__date'].date()),
                        'complaint_count': int(row['count']),
                        'expected_avg': round(float(mean), 1),
                        'z_score': round(float(row['z_score']), 2),
                        'severity': 'HIGH' if row['z_score'] > 2.5 else 'MEDIUM',
                        'insight': f"Abnormal influx of {row['count']} complaints for {dept} on {row['created_at__date'].date()}."
                    })

    return {'anomalies': anomalies, 'total_scanned_days': days}
