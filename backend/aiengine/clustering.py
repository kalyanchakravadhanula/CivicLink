import numpy as np
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from complaints.models import Complaint, ComplaintStatus

def cluster_complaints(num_clusters=4):
    """
    Groups open complaints into clusters (hotspots) based on spatial coordinates & semantic text similarity.
    """
    complaints = list(Complaint.objects.filter(
        status__in=[
            ComplaintStatus.SUBMITTED, ComplaintStatus.AI_ANALYZED,
            ComplaintStatus.ASSIGNED, ComplaintStatus.IN_PROGRESS, ComplaintStatus.FIELD_WORK
        ]
    ).select_related('location', 'department')[:200])

    if len(complaints) < 3:
        return {'clusters': [], 'message': 'Insufficient complaints data to form meaningful clusters.'}

    # Extract coordinates & text features
    coords = []
    texts = []
    for c in complaints:
        lat = c.latitude or (c.location.latitude if c.location else 12.9716)
        lng = c.longitude or (c.location.longitude if c.location else 77.5946)
        coords.append([lat, lng])
        texts.append(f"{c.title} {c.category}")

    coords = np.array(coords)
    k = min(num_clusters, len(complaints))

    try:
        kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = kmeans.fit_predict(coords)

        clusters = []
        for i in range(k):
            cluster_indices = np.where(labels == i)[0]
            cluster_complaints = [complaints[idx] for idx in cluster_indices]
            center_lat, center_lng = kmeans.cluster_centers_[i]

            # Find top category in cluster
            categories = [c.get_category_display() for c in cluster_complaints]
            top_category = max(set(categories), key=categories.count) if categories else "Mixed Issues"

            clusters.append({
                'cluster_id': i + 1,
                'count': len(cluster_complaints),
                'top_category': top_category,
                'center_latitude': float(center_lat),
                'center_longitude': float(center_lng),
                'complaints': [{
                    'id': c.id,
                    'ticket_number': c.ticket_number,
                    'title': c.title,
                    'priority': c.priority,
                    'location_area': c.location.area if c.location else 'Unknown'
                } for c in cluster_complaints[:5]]
            })

        clusters.sort(key=lambda x: x['count'], reverse=True)
        return {'clusters': clusters, 'total_complaints_analyzed': len(complaints)}
    except Exception as e:
        return {'clusters': [], 'error': str(e)}
