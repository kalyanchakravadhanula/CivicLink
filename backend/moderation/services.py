import re

PROFANITY_PATTERNS = [
    r'\bfuck\b', r'\bshit\b', r'\basshole\b', r'\bbitch\b', r'\bbastard\b'
]

def check_content_moderation(title, description):
    """
    Scans content for inappropriate language or severe spam patterns without censoring legitimate complaints.
    """
    combined = f"{title} {description}".lower()

    is_profane = False
    flagged_words = []
    for pattern in PROFANITY_PATTERNS:
        matches = re.findall(pattern, combined)
        if matches:
            is_profane = True
            flagged_words.extend(matches)

    is_spam = False
    if len(description.strip()) < 10:
        is_spam = True

    return {
        'is_approved': not (is_profane),
        'is_profane': is_profane,
        'flagged_words': list(set(flagged_words)),
        'is_spam': is_spam,
        'recommendation': 'REJECT' if is_profane else ('REVIEW' if is_spam else 'PASS')
    }
