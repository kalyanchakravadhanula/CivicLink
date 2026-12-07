from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from complaints.models import Complaint, ComplaintStatus

def check_duplicate_complaints(text, location_id=None, category=None, similarity_threshold=0.35):
    """
    Finds potentially duplicate active complaints using TF-IDF + Cosine Similarity.
    """
    active_statuses = [
        ComplaintStatus.SUBMITTED, ComplaintStatus.AI_ANALYZED,
        ComplaintStatus.ASSIGNED, ComplaintStatus.IN_PROGRESS, ComplaintStatus.FIELD_WORK
    ]

    queryset = Complaint.objects.filter(status__in=active_statuses)

    if location_id:
        queryset = queryset.filter(location_id=location_id)
    elif category:
        queryset = queryset.filter(category=category)

    existing_complaints = list(queryset[:100])
    if not existing_complaints:
        return []

    documents = [f"{c.title} {c.description}" for c in existing_complaints]
    documents.insert(0, text) # Index 0 is the new complaint text

    try:
        vectorizer = TfidfVectorizer(stop_words='english', ngram_range=(1, 2))
        tfidf_matrix = vectorizer.fit_transform(documents)

        # Calculate cosine similarity between document 0 and all other documents
        similarities = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:]).flatten()

        duplicates = []
        for idx, score in enumerate(similarities):
            if score >= similarity_threshold:
                c = existing_complaints[idx]
                duplicates.append({
                    'id': c.id,
                    'ticket_number': c.ticket_number,
                    'title': c.title,
                    'category': c.get_category_display(),
                    'status': c.get_status_display(),
                    'similarity_score': round(float(score), 2),
                    'similarity_percentage': f"{round(float(score) * 100, 1)}%",
                    'location_area': c.location.area if c.location else 'Citywide',
                    'created_at': str(c.created_at)
                })

        duplicates.sort(key=lambda x: x['similarity_score'], reverse=True)
        return duplicates[:5]
    except Exception as e:
        return []
