import os
import requests
import json
from django.conf import settings

CIVIC_KNOWLEDGE_BASE = {
    'pothole': "To report a pothole, click 'Submit Complaint', select 'Pothole & Road Damage', enter your location, and upload a clear picture. Urgent hazards on main roads are prioritized with HIGH/CRITICAL status (shorter resolution deadline).",
    'garbage': "For uncollected garbage or overflowing bins, submit a complaint under 'Garbage & Waste Accumulation'. Municipal Sanitation crews are dispatched within 24-48 hours.",
    'drainage': "Sewage leaks and flooded drains are handled by the Water Supply & Drainage department. Report under 'Drainage & Sewage Overflow'. Severe flooding receives emergency priority.",
    'streetlight': "Faulty or flickering streetlights can be reported under 'Streetlight Failure & Electrical'. Electrical team resolves lamp replacements within 48 hours.",
    'water': "Water supply disruptions or pipeline bursts can be reported under 'Water Supply Leakage / Shortage'. High-priority burst pipelines trigger emergency repairs.",
    'sla': "Every complaint gets a resolution deadline based on its department and priority. Urgent cases get the shortest time. Missed deadlines are flagged and escalated automatically, and the deadline is shown on your complaint page.",
    'helpline': "Emergency Municipal Contact Numbers: City Control Room: 1916, Fire & Emergency: 101, Ambulance: 108, Police: 100, Water Board Emergency: 1916-2."
}

def query_civic_chatbot(message, user_context=None):
    """
    Handles chatbot query using Gemini API if key is present, with robust civic fallback RAG.
    """
    api_key = getattr(settings, 'GEMINI_API_KEY', '') or os.getenv('GEMINI_API_KEY', '')

    if api_key:
        try:
            # API key travels in a header, never in the URL (URLs end up in
            # proxy/access logs; headers do not).
            url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"
            system_prompt = (
                "You are CivicAssistant, an official AI helper for CivicLink municipal management portal. "
                "Help citizens and municipal staff with complaint filing, status tracking, municipal SLAs, and civic services. "
                "Be polite, concise, authoritative, and helpful."
            )
            payload = {
                "contents": [
                    {
                        "role": "user",
                        "parts": [{"text": f"{system_prompt}\nUser Question: {message}"}]
                    }
                ]
            }
            headers = {'Content-Type': 'application/json', 'x-goog-api-key': api_key}
            resp = requests.post(url, json=payload, headers=headers, timeout=5)
            if resp.status_code == 200:
                result = resp.json()
                reply = result['candidates'][0]['content']['parts'][0]['text']
                return {
                    'reply': reply,
                    'source': 'GEMINI_AI',
                    'success': True
                }
        except Exception:
            pass # Fallback to internal knowledge engine below

    # Internal Civic Knowledge RAG Fallback
    msg_lower = message.lower()
    for key, info in CIVIC_KNOWLEDGE_BASE.items():
        if key in msg_lower:
            return {
                'reply': info,
                'source': 'CIVICLINK_KNOWLEDGE_BASE',
                'success': True
            }

    # General default response
    default_reply = (
        "Welcome to CivicLink Assistance! I can help you with:\n"
        "• Submitting new complaints (Potholes, Garbage, Drainage, Streetlights, Water)\n"
        "• Tracking your ticket status and SLA countdown\n"
        "• Municipal helpline numbers and department responsibilities\n\n"
        "How can I assist your civic inquiry today?"
    )
    return {
        'reply': default_reply,
        'source': 'CIVICLINK_KNOWLEDGE_BASE',
        'success': True
    }
