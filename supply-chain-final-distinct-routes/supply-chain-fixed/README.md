# SupplyWatch — Real-Time Supply Chain Disruption Alert System

A hackathon-ready web application for monitoring supply chain risks in real-time using weather data, traffic intelligence, and NLP-powered news analysis.

## 🚀 Quick Start

```bash
# 1. Clone/download the project
cd supply-chain-alert

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up environment (optional — app runs with mock data without keys)
cp .env.example .env
# Edit .env to add API keys if desired

# 5. Run the application
python app.py
```

Open http://localhost:5000 in your browser.

## 📁 Project Structure

```
supply-chain-alert/
├── app.py                    # Flask application & API routes
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variable template
├── services/
│   ├── __init__.py
│   ├── weather_service.py    # Weather data (OpenWeatherMap + mock)
│   ├── traffic_service.py    # Traffic data (TomTom + mock)
│   ├── news_service.py       # News NLP analysis (NewsAPI + mock)
│   └── risk_engine.py        # Risk computation & alert generation
├── templates/
│   └── index.html            # Main dashboard template
└── static/
    ├── css/style.css         # Dark industrial dashboard styles
    └── js/script.js          # Frontend logic & charts
```

## 🔑 API Keys (All Optional)

| Service | Purpose | Free Tier |
|---------|---------|-----------|
| OpenWeatherMap | Real weather data | 1000 calls/day |
| NewsAPI | Real news headlines | 100 calls/day |
| TomTom | Real traffic data | 2500 calls/day |

The app uses realistic **mock data** when keys are not provided, so it works immediately without any setup.

## 🌐 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/dashboard?city=Chennai` | GET | Full dashboard data |
| `/api/alerts?city=&risk_level=&source=` | GET | Filtered alerts |
| `/api/city-risk?city=Chennai` | GET | City-specific risk analysis |
| `/api/news-analysis?city=Chennai` | GET | NLP keyword analysis |
| `/api/refresh` | POST | Force data refresh |
| `/api/trend?city=Chennai` | GET | 24-hour risk trend |
| `/api/all-cities-summary` | GET | All cities overview |
| `/api/export-alerts?city=Chennai` | GET | Download CSV |

## 🧠 Risk Algorithm

```
Combined Risk Score = (Weather × 0.35) + (Traffic × 0.35) + (News × 0.30)

Classification:
  score < 40  → 🟢 Low Risk
  score 40-64 → 🟡 Medium Risk
  score ≥ 65  → 🔴 High Risk
```

## 🔍 NLP Keywords Detected

strike, flood, cyclone, typhoon, port closure, customs issue, delay, congestion,
shortage, blocked, accident, shutdown, halt, suspension, disruption, damage,
collapse, fire, explosion, protests, curfew, lockdown, fuel shortage, labor
dispute, embargo, sanctions, earthquake, tsunami, landslide

## ✨ Features

- Real-time risk dashboard with animated gauge
- 3-source signal analysis (Weather + Traffic + News NLP)
- Alert monitor with filtering by risk level, city, source
- 24-hour risk trend chart
- All cities risk comparison
- Source contribution breakdown
- Export alerts as CSV
- Auto-refresh every 60 seconds
- Dark/light mode toggle
- Toast notifications for high-risk alerts
- Responsive design (mobile + desktop)
- Graceful fallback to mock data when APIs unavailable
