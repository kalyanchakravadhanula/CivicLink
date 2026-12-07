import re

HIGHLY_NEGATIVE_TERMS = [
    'terrible', 'disaster', 'dangerous', 'disgraceful', 'appalling', 'unacceptable',
    'outrageous', 'furious', 'horrible', 'urgent', 'hazard', 'life-threatening',
    'corrupt', 'neglect', 'emergency', 'dying', 'sick', 'disgusted'
]

NEGATIVE_TERMS = [
    'broken', 'damaged', 'leaking', 'overflowing', 'dirty', 'dark', 'stinking',
    'waste', 'problem', 'delay', 'issue', 'bad', 'poor', 'annoying', 'blocked'
]

POSITIVE_TERMS = [
    'thank', 'appreciated', 'resolved', 'good', 'great', 'fixed', 'clean',
    'excellent', 'helpful', 'prompt'
]

def analyze_sentiment(text):
    """
    Analyzes civic complaint text sentiment using domain-tuned lexicon scoring.
    Returns: (sentiment_label, score)
    """
    text_lower = text.lower()
    words = re.findall(r'\w+', text_lower)
    if not words:
        return "NEUTRAL", 0.0

    score = 0.0
    hneg_count = 0
    neg_count = 0
    pos_count = 0

    for word in words:
        if word in HIGHLY_NEGATIVE_TERMS:
            hneg_count += 1
            score -= 2.5
        elif word in NEGATIVE_TERMS:
            neg_count += 1
            score -= 1.0
        elif word in POSITIVE_TERMS:
            pos_count += 1
            score += 1.5

    # Exclamation mark intensity check
    if '!' in text:
        score -= 0.5 * text.count('!')

    # Normalize score
    normalized_score = round(max(-5.0, min(5.0, score)), 2)

    if hneg_count >= 2 or normalized_score <= -3.0:
        return "HIGHLY_NEGATIVE", normalized_score
    elif neg_count >= 1 or normalized_score < -0.5:
        return "NEGATIVE", normalized_score
    elif pos_count >= 1 or normalized_score > 0.5:
        return "POSITIVE", normalized_score
    else:
        return "NEUTRAL", normalized_score
