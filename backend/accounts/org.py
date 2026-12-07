"""CivicLink's fictional organisation. Every place and person is invented."""

STATE = ('NAVADECCAN', 'Navadeccan State')

# code, district name, map centre, two constituencies, localities per constituency
DISTRICTS = [
    ('SURYA', 'Suryanagar', (17.4400, 78.4800),
     [('Aruna Nagar', ['Udaya Colony', 'Kiran Market']),
      ('Ravi Peta', ['Prabhat Road', 'Bhaskar Gardens'])]),
    ('KRISH', 'Krishnaveni', (17.3600, 78.5500),
     [('Venu Puram', ['Lotus Bazaar', 'Riverside Colony']),
      ('Tarangini', ['Boat Club Road', 'Temple Street'])]),
    ('NANDI', 'Nandivanam', (17.3500, 78.4000),
     [('Haritha Puram', ['Green Park Layout', 'Banyan Circle']),
      ('Gokulam', ['Dairy Road', 'Meadow Colony'])]),
    ('CHAND', 'Chandrapuri', (17.4700, 78.3900),
     [('Vennela Nagar', ['Moonlight Avenue', 'Silver Heights']),
      ('Jyothi Peta', ['Lantern Street', 'Hilltop Enclave'])]),
]

# code, name, SLA hours, description, minister's portfolio title
DEPARTMENTS = [
    ('ROAD', 'Roads & Infrastructure', 48, 'Roads, potholes, footpaths and bridges', 'Roads & Transport'),
    ('SANI', 'Sanitation & Solid Waste', 24, 'Garbage collection and street cleaning', 'Sanitation'),
    ('WATR', 'Water Supply & Drainage', 36, 'Water pipelines, drains and sewage', 'Water Resources'),
    ('ELEC', 'Street Lighting & Electrical', 48, 'Streetlights and public electrical fixtures', 'Energy'),
    ('HLTH', 'Public Health', 24, 'Disease prevention and public hygiene', 'Health'),
    ('PARK', 'Parks & Public Spaces', 72, 'Parks, trees and play areas', 'Urban Development'),
    ('GRIE', 'Citizen Grievances', 48, 'Other municipal issues', 'Public Grievances'),
]

FIRST_NAMES = [
    'Aarav', 'Bhavya', 'Charvi', 'Devansh', 'Eshwari', 'Farhan', 'Gayathri', 'Harshith',
    'Ishita', 'Jaideep', 'Keerthana', 'Lohith', 'Manasvi', 'Nihal', 'Ojaswi', 'Pranav',
    'Ridhima', 'Saketh', 'Tanvi', 'Uday', 'Vaishnavi', 'Yashwant', 'Zainab', 'Anirudh',
    'Dhanya', 'Imran', 'Joseph', 'Meghana',
]
SURNAMES = [
    'Aranyak', 'Bhavanam', 'Chandrakoti', 'Devagiri', 'Elamanchi', 'Girivanam',
    'Harivansh', 'Indukuru', 'Kalpavruksha', 'Malharao', 'Nilagiri', 'Padmasri',
    'Ratnakar', 'Sahyadri', 'Tejomay', 'Vanamali', 'Suvarna',
]
