import re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

# Seed training corpus for priority and department prediction
PRIORITY_TRAINING_DATA = [
    # Critical
    ("live electric wire hanging open near school risk of electrocution urgent spark fire hazard", "CRITICAL"),
    ("major gas pipeline leak heavy smell fire danger emergency explosion hazard", "CRITICAL"),
    ("main road bridge collapsed structure cracking dangerous accident hazard collapse", "CRITICAL"),
    ("sewage contamination in drinking water pipeline cholera outbreak risk severe sickness", "CRITICAL"),
    ("huge main road sinkhole vehicle fallen in deep pit immediate danger traffic blocked", "CRITICAL"),
    ("open manhole cover in dark street child fell in dangerous hole fatality risk", "CRITICAL"),

    # High
    ("large deep pothole on busy highway causing accidents multiple tire bursts", "HIGH"),
    ("streetlights out for 2 weeks whole dark avenue safety concern robbery risk", "HIGH"),
    ("drainage overflow flooded entire street water entering ground floor houses", "HIGH"),
    ("massive garbage dump uncollected for 10 days terrible stench disease spreading", "HIGH"),
    ("water supply pipe burst wasting thousands of liters water shortage in ward", "HIGH"),

    # Medium
    ("garbage container overflowing near park entrance plastic bags scattered", "MEDIUM"),
    ("broken streetlight pole flickering on residential street lane", "MEDIUM"),
    ("damaged pavement slab loose tiles tripping hazard on footpath", "MEDIUM"),
    ("park bench broken and overgrown grass needs trimming maintenance", "MEDIUM"),
    ("low water pressure during morning supply hours in block B", "MEDIUM"),

    # Low
    ("faded road lane line painting needs repainting near market", "LOW"),
    ("request for new dustbin placement near bus stop", "LOW"),
    ("name board of ward office damaged needs repainting", "LOW"),
    ("tree branches slightly hanging over residential wall needs pruning", "LOW"),
    ("request for public toilet cleaning schedule display board", "LOW")
]

DEPT_TRAINING_DATA = [
    ("pothole road crack asphalt tar highway street", "ROAD"),
    ("deep pothole on main road damaged surface", "ROAD"),
    ("footpath pavement broken tiles tripping", "ROAD"),
    ("road caved in sinkhole near junction", "ROAD"),
    ("speed breaker damaged and road uneven", "ROAD"),
    ("bridge railing broken on the road", "ROAD"),
    ("garbage waste trash dump bin refuse litter", "SANI"),
    ("garbage not collected for days bad smell", "SANI"),
    ("dustbin overflowing with plastic waste", "SANI"),
    ("street sweeping not done litter everywhere", "SANI"),
    ("construction debris dumped on roadside", "SANI"),
    ("dead animal and rubbish lying in lane", "SANI"),
    ("drainage sewage drain overflow manhole gutter", "WATR"),
    ("water pipeline leak drinking water wasted", "WATR"),
    ("no water supply in tap since morning", "WATR"),
    ("low water pressure shortage", "WATR"),
    ("sewage water entering houses blocked drain", "WATR"),
    ("dirty contaminated water coming from tap", "WATR"),
    ("streetlight not working dark street", "ELEC"),
    ("street light pole lamp electrical failure", "ELEC"),
    ("live wire hanging from electric pole", "ELEC"),
    ("streetlight flickering all night", "ELEC"),
    ("transformer sparking near houses", "ELEC"),
    ("lamp post damaged no light at night", "ELEC"),
    ("mosquito breeding dengue fever risk", "HLTH"),
    ("fogging needed disease outbreak", "HLTH"),
    ("stray dogs biting people vaccination", "HLTH"),
    ("public toilet unhygienic health hazard", "HLTH"),
    ("food stall unhygienic people falling sick", "HLTH"),
    ("stagnant water mosquitoes spreading malaria", "HLTH"),
    ("park bench broken playground damaged", "PARK"),
    ("overgrown grass in public park", "PARK"),
    ("tree branch fallen needs pruning", "PARK"),
    ("children swing broken in garden", "PARK"),
    ("park gate and fence damaged", "PARK"),
    ("plants dying in public garden", "PARK"),
    ("noise complaint and other municipal issue", "GRIE"),
    ("certificate delay at municipal office", "GRIE"),
    ("encroachment on public land", "GRIE"),
    ("general civic grievance not listed", "GRIE"),
    ("illegal banners and posters", "GRIE"),
    ("staff not responding to earlier request", "GRIE"),
]

# Train Pipelines lazily or at module load
def train_priority_model():
    texts, labels = zip(*PRIORITY_TRAINING_DATA)
    pipeline = Pipeline([
        ('tfidf', TfidfVectorizer(ngram_range=(1, 2), min_df=1)),
        ('clf', LogisticRegression(C=2.0, max_iter=200))
    ])
    pipeline.fit(texts, labels)
    return pipeline

def train_dept_model():
    texts, labels = zip(*DEPT_TRAINING_DATA)
    pipeline = Pipeline([
        ('tfidf', TfidfVectorizer(ngram_range=(1, 2), min_df=1)),
        ('clf', LogisticRegression(C=1.5, max_iter=200))
    ])
    pipeline.fit(texts, labels)
    return pipeline

_priority_model = train_priority_model()
_dept_model = train_dept_model()

CRITICAL_KEYWORDS = [
    'electric wire', 'live wire', 'electrocution', 'spark', 'explosion', 'gas leak',
    'collapsed', 'sinkhole', 'open manhole', 'contamination', 'outbreak', 'fatality'
]

HIGH_KEYWORDS = [
    'deep pothole', 'accident', 'flooded', 'flooding', 'uncollected', 'stench',
    'pipe burst', 'dark avenue', 'fire hazard'
]

def predict_complaint_priority(text):
    """
    Predicts priority: LOW, MEDIUM, HIGH, CRITICAL with confidence score.
    Combines rule-based safety overrides with ML prediction.
    """
    text_lower = text.lower()

    # Safety Rule Overrides
    for kw in CRITICAL_KEYWORDS:
        if kw in text_lower:
            return "CRITICAL", 0.95

    for kw in HIGH_KEYWORDS:
        if kw in text_lower:
            return "HIGH", 0.90

    # Machine Learning Prediction
    try:
        probs = _priority_model.predict_proba([text])[0]
        classes = _priority_model.classes_
        max_idx = np.argmax(probs)
        pred_class = classes[max_idx]
        conf = float(probs[max_idx])
        return pred_class, round(conf, 2)
    except Exception:
        # No model backing (cold-start or fit failure): do NOT fabricate a
        # confident score — signal genuine uncertainty to callers/UI.
        return "MEDIUM", 0.50

def suggest_department(text):
    """
    Suggests a department (an advisory hint; routing follows the category).
    Returns (None, None) when no suggestion can be made.
    """
    from departments.models import Department
    try:
        code = _dept_model.predict([text])[0]
    except Exception:
        return None, None
    dept = Department.objects.filter(code=code, is_active=True).first()
    return (dept.id, dept) if dept else (None, None)
