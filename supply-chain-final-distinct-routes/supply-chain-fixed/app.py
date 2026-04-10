import os
import json
import csv
import io
from datetime import datetime
from flask import Flask, jsonify, render_template, request, Response
from dotenv import load_dotenv
from services.risk_engine import RiskEngine
from services.weather_service import WeatherService
from services.traffic_service import TrafficService
from services.news_service import NewsService
from services.route_service import RouteService

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'hackathon-secret-key-2024')

risk_engine = RiskEngine()
weather_service = WeatherService()
traffic_service = TrafficService()
news_service = NewsService()
route_service = RouteService(risk_engine)

SUPPORTED_CITIES = ['Chennai', 'Mumbai', 'Delhi', 'Bangalore', 'Hyderabad', 'Kolkata', 'Pune', 'Ahmedabad']


@app.route('/')
def index():
    return render_template('index.html', cities=SUPPORTED_CITIES)


@app.route('/api/dashboard', methods=['GET'])
def get_dashboard():
    city = request.args.get('city', 'Chennai')
    try:
        weather_data = weather_service.get_weather(city)
        traffic_data = traffic_service.get_traffic(city)
        news_data = news_service.get_news(city)
        risk_result = risk_engine.compute_risk(city, weather_data, traffic_data, news_data)

        return jsonify({
            'success': True,
            'city': city,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'risk': risk_result,
            'weather': weather_data,
            'traffic': traffic_data,
            'news': news_data,
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/alerts', methods=['GET'])
def get_alerts():
    city = request.args.get('city', '')
    risk_level = request.args.get('risk_level', '')
    source = request.args.get('source', '')

    try:
        alerts = risk_engine.get_alerts(city=city, risk_level=risk_level, source=source)
        return jsonify({'success': True, 'alerts': alerts, 'count': len(alerts)})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/city-risk', methods=['GET'])
def get_city_risk():
    city = request.args.get('city', 'Chennai')
    try:
        weather_data = weather_service.get_weather(city)
        traffic_data = traffic_service.get_traffic(city)
        news_data = news_service.get_news(city)
        risk_result = risk_engine.compute_risk(city, weather_data, traffic_data, news_data)
        return jsonify({'success': True, 'city': city, 'risk': risk_result})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/news-analysis', methods=['GET'])
def get_news_analysis():
    city = request.args.get('city', 'Chennai')
    try:
        news_data = news_service.get_news(city)
        analysis = news_service.analyze_keywords(news_data)
        return jsonify({'success': True, 'city': city, 'analysis': analysis})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/refresh', methods=['POST'])
def refresh_data():
    city = request.json.get('city', 'Chennai') if request.json else 'Chennai'
    try:
        weather_data = weather_service.get_weather(city)
        traffic_data = traffic_service.get_traffic(city)
        news_data = news_service.get_news(city)
        risk_result = risk_engine.compute_risk(city, weather_data, traffic_data, news_data)
        return jsonify({
            'success': True,
            'message': f'Data refreshed for {city}',
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'risk': risk_result,
            'weather': weather_data,
            'traffic': traffic_data,
            'news': news_data,
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/trend', methods=['GET'])
def get_trend():
    city = request.args.get('city', 'Chennai')
    try:
        trend = risk_engine.get_risk_trend(city)
        return jsonify({'success': True, 'city': city, 'trend': trend})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/export-alerts', methods=['GET'])
def export_alerts():
    city = request.args.get('city', '')
    try:
        alerts = risk_engine.get_alerts(city=city)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['ID', 'Title', 'Risk Level', 'City', 'Source', 'Timestamp', 'Action'])
        for alert in alerts:
            writer.writerow([
                alert.get('id', ''),
                alert.get('title', ''),
                alert.get('risk_level', ''),
                alert.get('city', ''),
                alert.get('source', ''),
                alert.get('timestamp', ''),
                alert.get('action', '')
            ])
        output.seek(0)
        return Response(
            output.getvalue(),
            mimetype='text/csv',
            headers={'Content-Disposition': f'attachment; filename=alerts_{city or "all"}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'}
        )
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500




@app.route('/api/optimize-route', methods=['GET'])
def optimize_route():
    source = request.args.get('source', 'Chennai')
    destination = request.args.get('destination', 'Mumbai')
    try:
        hub_id = request.args.get('hub_id')
        result = route_service.optimize_route(source, weather_service, traffic_service, news_service, hub_id=hub_id)
        return jsonify({'success': True, **result})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/all-cities-summary', methods=['GET'])
def all_cities_summary():
    summary = []
    for city in SUPPORTED_CITIES:
        try:
            w = weather_service.get_weather(city)
            t = traffic_service.get_traffic(city)
            n = news_service.get_news(city)
            r = risk_engine.compute_risk(city, w, t, n)
            summary.append({'city': city, 'score': r['score'], 'level': r['level']})
        except:
            summary.append({'city': city, 'score': 0, 'level': 'Unknown'})
    return jsonify({'success': True, 'summary': summary})



@app.route('/api/ai-analyze', methods=['POST'])
def ai_analyze():
    """
    Calls Anthropic API for AI-powered supply chain analysis.
    Requires ANTHROPIC_API_KEY in .env
    """
    import requests as req
    data = request.json or {}
    city = data.get('city', 'Chennai')
    prompt = data.get('prompt', f'Analyze supply chain risk for {city}')
    api_key = os.getenv('ANTHROPIC_API_KEY', '')

    if not api_key:
        # Fallback: return rule-based insight
        weather_data = weather_service.get_weather(city)
        traffic_data = traffic_service.get_traffic(city)
        news_data = news_service.get_news(city)
        risk_result = risk_engine.compute_risk(city, weather_data, traffic_data, news_data)
        return jsonify({
            'success': True,
            'analysis': f"[AI API key not configured — rule-based insight]\n\n"
                        f"{city} current risk: {risk_result['level']} ({risk_result['score']}/100).\n\n"
                        f"Weather: {weather_data.get('condition')} — {weather_data.get('description')}\n"
                        f"Traffic: {traffic_data.get('congestion_level')} congestion, {traffic_data.get('avg_delay_minutes')} min avg delay.\n\n"
                        f"Recommended action: {risk_result['action']}"
        })

    try:
        response = req.post(
            'https://api.anthropic.com/v1/messages',
            headers={'Content-Type': 'application/json', 'x-api-key': api_key, 'anthropic-version': '2023-06-01'},
            json={'model': 'claude-sonnet-4-20250514', 'max_tokens': 1000, 'messages': [{'role': 'user', 'content': prompt}]},
            timeout=30
        )
        response.raise_for_status()
        result = response.json()
        analysis = result['content'][0]['text'] if result.get('content') else 'No analysis returned.'
        return jsonify({'success': True, 'analysis': analysis})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e), 'analysis': 'AI service error: ' + str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
