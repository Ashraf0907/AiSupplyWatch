import os
import random
from datetime import datetime


MOCK_TRAFFIC = {
    'Chennai': {
        'congestion_level': 'High',
        'congestion_score': 78,
        'affected_routes': ['NH-48 (Chennai-Bangalore)', 'Inner Ring Road', 'Rajiv Gandhi Salai'],
        'port_status': 'Delays Reported',
        'avg_delay_minutes': 45,
        'incidents': [
            {'type': 'Accident', 'location': 'Kathipara Junction', 'severity': 'High'},
            {'type': 'Waterlogging', 'location': 'Adyar Bridge', 'severity': 'Medium'},
        ],
        'risk_score': 72,
        'icon': '🚛'
    },
    'Mumbai': {
        'congestion_level': 'Medium',
        'congestion_score': 55,
        'affected_routes': ['Eastern Freeway', 'Bandra-Worli Sea Link', 'Western Express Highway'],
        'port_status': 'Normal',
        'avg_delay_minutes': 20,
        'incidents': [
            {'type': 'Construction', 'location': 'Andheri Flyover', 'severity': 'Low'},
        ],
        'risk_score': 45,
        'icon': '🚗'
    },
    'Delhi': {
        'congestion_level': 'Medium',
        'congestion_score': 50,
        'affected_routes': ['NH-44', 'Ring Road', 'DND Flyway'],
        'port_status': 'N/A (Inland)',
        'avg_delay_minutes': 25,
        'incidents': [
            {'type': 'Traffic Signal Failure', 'location': 'Connaught Place', 'severity': 'Low'},
        ],
        'risk_score': 38,
        'icon': '🚕'
    },
    'Bangalore': {
        'congestion_level': 'Low',
        'congestion_score': 30,
        'affected_routes': ['Outer Ring Road', 'Hosur Road'],
        'port_status': 'N/A (Inland)',
        'avg_delay_minutes': 10,
        'incidents': [],
        'risk_score': 20,
        'icon': '🛣️'
    },
    'Hyderabad': {
        'congestion_level': 'High',
        'congestion_score': 70,
        'affected_routes': ['ORR', 'Rajiv Rahadari', 'PVNR Expressway'],
        'port_status': 'N/A (Inland)',
        'avg_delay_minutes': 35,
        'incidents': [
            {'type': 'Flooding', 'location': 'Hussain Sagar Lake Road', 'severity': 'High'},
            {'type': 'Landslide Risk', 'location': 'Banjara Hills', 'severity': 'Medium'},
        ],
        'risk_score': 65,
        'icon': '⚠️'
    },
    'Kolkata': {
        'congestion_level': 'Medium',
        'congestion_score': 48,
        'affected_routes': ['NH-12', 'Circular Road', 'Howrah Bridge'],
        'port_status': 'Minor Delays',
        'avg_delay_minutes': 22,
        'incidents': [
            {'type': 'Strike', 'location': 'Kolkata Port', 'severity': 'Medium'},
        ],
        'risk_score': 50,
        'icon': '🚢'
    },
    'Pune': {
        'congestion_level': 'Low',
        'congestion_score': 22,
        'affected_routes': ['Expressway'],
        'port_status': 'N/A (Inland)',
        'avg_delay_minutes': 8,
        'incidents': [],
        'risk_score': 15,
        'icon': '🟢'
    },
    'Ahmedabad': {
        'congestion_level': 'Low',
        'congestion_score': 25,
        'affected_routes': ['SG Highway', 'NH-48'],
        'port_status': 'N/A (Inland)',
        'avg_delay_minutes': 10,
        'incidents': [],
        'risk_score': 18,
        'icon': '🟢'
    },
}


class TrafficService:
    def __init__(self):
        self.api_key = os.getenv('TOMTOM_API_KEY', '')

    def get_traffic(self, city: str) -> dict:
        if self.api_key:
            try:
                return self._fetch_real_traffic(city)
            except Exception as e:
                print(f"[TrafficService] Real API failed for {city}: {e}. Using mock data.")
        return self._get_mock_traffic(city)

    def _fetch_real_traffic(self, city: str) -> dict:
        # TomTom Traffic Flow API integration placeholder
        # If key is available, real calls would go here
        raise NotImplementedError("TomTom integration requires valid API key")

    def _get_mock_traffic(self, city: str) -> dict:
        base = MOCK_TRAFFIC.get(city, MOCK_TRAFFIC['Chennai']).copy()
        # Add slight variation
        variation = random.randint(-5, 5)
        base['congestion_score'] = max(0, min(100, base['congestion_score'] + variation))
        base['risk_score'] = max(0, min(100, base['risk_score'] + variation))
        base['avg_delay_minutes'] = max(0, base['avg_delay_minutes'] + random.randint(-3, 3))
        base['source'] = 'Mock Data'
        return base
