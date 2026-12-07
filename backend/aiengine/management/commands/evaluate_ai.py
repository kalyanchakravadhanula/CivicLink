"""Measure the two AI suggestions on sentences NOT used for training.

    python manage.py evaluate_ai

The test set is small and hand-written, so treat the figures as indicative.
"""
from django.core.management.base import BaseCommand

from aiengine.classifier import _dept_model, predict_complaint_priority

# sentence, expected department, whether it should be HIGH or CRITICAL
HELD_OUT = [
    ("Huge pothole outside the school is causing accidents", 'ROAD', True),
    ("The tar on our lane has cracked and become uneven", 'ROAD', False),
    ("Pavement stones near the bus stand are loose", 'ROAD', False),
    ("Rubbish has not been picked up this week and the stench is awful", 'SANI', True),
    ("The bin at the corner is full of plastic", 'SANI', False),
    ("Nobody sweeps our street any more", 'SANI', False),
    ("A pipe burst and drinking water is flooding the road", 'WATR', True),
    ("Tap water pressure is very low in our block", 'WATR', False),
    ("The drain is blocked and sewage is overflowing", 'WATR', True),
    ("A live wire is hanging from the pole and sparking", 'ELEC', True),
    ("The lamp near my house does not glow at night", 'ELEC', False),
    ("Two streetlights are flickering", 'ELEC', False),
    ("Many mosquitoes and children have dengue fever", 'HLTH', True),
    ("Stray dogs are chasing residents", 'HLTH', False),
    ("The public toilet is very dirty", 'HLTH', False),
    ("The slide in the children park is broken", 'PARK', False),
    ("Grass in the garden is overgrown", 'PARK', False),
    ("A fallen tree branch is lying in the playground", 'PARK', False),
    ("Posters are pasted illegally on the walls", 'GRIE', False),
    ("My certificate is delayed at the office", 'GRIE', False),
]


class Command(BaseCommand):
    def handle(self, *args, **opts):
        total = len(HELD_OUT)
        dept = sum(_dept_model.predict([t])[0] == d for t, d, _ in HELD_OUT)
        urgent = sum((predict_complaint_priority(t)[0] in ('HIGH', 'CRITICAL')) == u
                     for t, _, u in HELD_OUT)
        self.stdout.write(f'Held-out sentences: {total}')
        self.stdout.write(f'Department suggestion accuracy: {dept}/{total} ({dept / total:.0%})')
        self.stdout.write(f'Urgent / not urgent accuracy:   {urgent}/{total} ({urgent / total:.0%})')
