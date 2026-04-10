import os
import random
import requests
from datetime import datetime


CITY_COORDS = {
    'Chennai': (13.0827, 80.2707),
    'Mumbai': (19.0760, 72.8777),
    'Delhi': (28.6139, 77.2090),
    'Bangalore': (12.9716, 77.5946),
    'Hyderabad': (17.3850, 78.4867),
    'Kolkata': (22.5726, 88.3639),
    'Pune': (18.5204, 73.8567),
    'Ahmedabad': (23.0225, 72.5714),
}

MOCK_WEATHER = {
    'Chennai': {
        'condition': 'Heavy Rain',
        'temp_c': 29,
        'wind_kmh': 45,
        'humidity': 92,
        'description': 'Cyclonic storm warning in effect. Heavy rainfall expected.',
        'risk_score': 75,
        'icon': '🌧️'
    },
    'Mumbai': {
        'condition': 'Foggy',
        'temp_c': 27,
        'wind_kmh': 12,
        'humidity': 85,
        'description': 'Dense fog advisory for coastal areas.',
        'risk_score': 40,
        'icon': '🌫️'
    },
    'Delhi': {
        'condition': 'Haze',
        'temp_c': 32,
        'wind_kmh': 8,
        'humidity': 55,
        'description': 'Moderate haze conditions reducing visibility.',
        'risk_score': 25,
        'icon': '🌤️'
    },
    'Bangalore': {
        'condition': 'Partly Cloudy',
        'temp_c': 24,
        'wind_kmh': 15,
        'humidity': 70,
        'description': 'Isolated showers possible in the afternoon.',
        'risk_score': 15,
        'icon': '⛅'
    },
    'Hyderabad': {
        'condition': 'Thunderstorm',
        'temp_c': 28,
        'wind_kmh': 35,
        'humidity': 80,
        'description': 'Severe thunderstorm warning. Flash flood risk.',
        'risk_score': 65,
        'icon': '⛈️'
    },
    'Kolkata': {
        'condition': 'Overcast',
        'temp_c': 30,
        'wind_kmh': 20,
        'humidity': 88,
        'description': 'Pre-monsoon activity with strong winds.',
        'risk_score': 35,
        'icon': '☁️'
    },
    'Pune': {
        'condition': 'Clear',
        'temp_c': 26,
        'wind_kmh': 10,
        'humidity': 60,
        'description': 'Clear skies, good visibility.',
        'risk_score': 5,
        'icon': '☀️'
    },
    'Ahmedabad': {
        'condition': 'Sunny',
        'temp_c': 38,
        'wind_kmh': 18,
        'humidity': 30,
        'description': 'Extreme heat advisory. Heatwave conditions.',
        'risk_score': 30,
        'icon': '🌞'
    },
}


class WeatherService:
    def __init__(self):
        self.api_key = os.getenv('OPENWEATHER_API_KEY', '')
        self.base_url = 'https://api.openweathermap.org/data/2.5/weather'

    def get_weather(self, city: str) -> dict:
        if self.api_key:
            try:
                return self._fetch_real_weather(city)
            except Exception as e:
                print(f"[WeatherService] Real API failed for {city}: {e}. Using mock data.")
        return self._get_mock_weather(city)

    def _fetch_real_weather(self, city: str) -> dict:
        params = {'q': f'{city},IN', 'appid': self.api_key, 'units': 'metric'}
        response = requests.get(self.base_url, params=params, timeout=5)
        response.raise_for_status()
        data = response.json()

        condition = data['weather'][0]['main']
        desc = data['weather'][0]['description'].capitalize()
        temp = data['main']['temp']
        wind = data['wind']['speed'] * 3.6
        humidity = data['main']['humidity']

        risk_score = self._calculate_weather_risk(condition, wind, humidity)

        return {
            'condition': condition,
            'temp_c': round(temp, 1),
            'wind_kmh': round(wind, 1),
            'humidity': humidity,
            'description': desc,
            'risk_score': risk_score,
            'icon': self._condition_icon(condition),
            'source': 'OpenWeatherMap'
        }

    def _get_mock_weather(self, city: str) -> dict:
        base = MOCK_WEATHER.get(city, MOCK_WEATHER['Chennai']).copy()
        # Add slight variation
        base['temp_c'] += random.uniform(-1, 1)
        base['wind_kmh'] += random.uniform(-3, 3)
        base['source'] = 'Mock Data'
        return base

    def _calculate_weather_risk(self, condition: str, wind_kmh: float, humidity: int) -> int:
        score = 0
        high_risk = ['Thunderstorm', 'Tornado', 'Squall', 'Tropical Storm']
        medium_risk = ['Rain', 'Drizzle', 'Snow', 'Fog', 'Haze']

        if any(c in condition for c in high_risk):
            score += 60
        elif any(c in condition for c in medium_risk):
            score += 30

        if wind_kmh > 60:
            score += 30
        elif wind_kmh > 35:
            score += 15

        if humidity > 90:
            score += 10

        return min(score, 100)

    def _condition_icon(self, condition: str) -> str:
        icons = {
            'Thunderstorm': '⛈️', 'Drizzle': '🌦️', 'Rain': '🌧️',
            'Snow': '❄️', 'Fog': '🌫️', 'Haze': '🌁',
            'Clear': '☀️', 'Clouds': '⛅', 'Mist': '🌁',
        }
        return icons.get(condition, '🌤️')
