import random
from datetime import datetime, timedelta
from uuid import uuid4


CITY_ALERT_TEMPLATES = {
    'Chennai': {
        'High': {
            'title': '⚠️ Chennai Port Delay Expected',
            'description': 'Cyclone warning combined with port worker strike and heavy congestion creates severe supply chain disruption risk.',
            'action': 'Immediately reroute shipments via Tuticorin. Activate emergency supplier network. Alert logistics partners.'
        },
        'Medium': {
            'title': '🟡 Chennai: Elevated Supply Risk',
            'description': 'Weather conditions and traffic congestion are impacting logistics efficiency.',
            'action': 'Prepare alternate supplier contacts. Monitor port status every 2 hours. Pre-position buffer stock.'
        },
        'Low': {
            'title': '✅ Chennai: Normal Operations',
            'description': 'Supply chain operations running within normal parameters.',
            'action': 'Continue standard monitoring. Maintain regular check-ins with logistics partners.'
        }
    },
    'Mumbai': {
        'High': {
            'title': '⚠️ Mumbai JNPT Disruption Alert',
            'description': 'Severe congestion at JNPT combined with adverse weather is causing critical delays.',
            'action': 'Reroute via Nhava Sheva alternate gates. Contact customs broker for fast-track clearance.'
        },
        'Medium': {
            'title': '🟡 Mumbai: Port Congestion Warning',
            'description': 'Rising congestion levels and fuel shortage reports require attention.',
            'action': 'Arrange advance booking. Plan for 20-30% delay buffer in schedules.'
        },
        'Low': {
            'title': '✅ Mumbai: Stable Operations',
            'description': 'Logistics operations are functioning normally.',
            'action': 'Maintain standard protocols. No immediate action required.'
        }
    },
    'Delhi': {
        'High': {
            'title': '⚠️ Delhi NCR Freight Disruption',
            'description': 'Multiple highway incidents and adverse weather impacting freight movement.',
            'action': 'Use alternate NH-58 route. Coordinate with local freight forwarders immediately.'
        },
        'Medium': {
            'title': '🟡 Delhi: Moderate Freight Delays',
            'description': 'Traffic congestion and weather conditions are causing moderate delays.',
            'action': 'Add buffer time to delivery schedules. Notify downstream customers.'
        },
        'Low': {
            'title': '✅ Delhi: Operations Normal',
            'description': 'Freight movement operating within expected parameters.',
            'action': 'Standard monitoring. Review 48-hour forecast.'
        }
    },
    'Bangalore': {
        'High': {
            'title': '⚠️ Bangalore Hub Alert',
            'description': 'Tech park logistics disruptions and road closures affecting supply chain.',
            'action': 'Activate alternate warehouse at Electronic City. Reschedule outbound shipments.'
        },
        'Medium': {
            'title': '🟡 Bangalore: Moderate Risk',
            'description': 'Partial disruptions noted in inbound logistics corridors.',
            'action': 'Monitor ORR traffic. Prepare warehouse overflow plan.'
        },
        'Low': {
            'title': '✅ Bangalore: Clear',
            'description': 'All supply routes operational.',
            'action': 'No action required. Routine monitoring.'
        }
    },
    'Hyderabad': {
        'High': {
            'title': '⚠️ Hyderabad Flash Flood Alert',
            'description': 'Flash flooding blocking key industrial corridors. Multiple route closures reported.',
            'action': 'Halt outbound shipments temporarily. Contact TSRTC for alternate routing. Invoke flood contingency plan.'
        },
        'Medium': {
            'title': '🟡 Hyderabad: Route Disruptions',
            'description': 'Protest-related blockages and weather creating moderate supply risk.',
            'action': 'Use Inner Ring Road as alternate. Add 1-2 day delay buffer.'
        },
        'Low': {
            'title': '✅ Hyderabad: Normal',
            'description': 'Supply chain operating normally.',
            'action': 'Maintain standard vigilance.'
        }
    },
    'Kolkata': {
        'High': {
            'title': '⚠️ Kolkata Port Strike Critical',
            'description': 'Port worker strike entering second day. Customs delays compounding vessel backlog.',
            'action': 'Divert cargo to Haldia port. Engage port authority emergency desk. Alert all inbound vessels.'
        },
        'Medium': {
            'title': '🟡 Kolkata: Port Delays',
            'description': 'Ongoing industrial action causing moderate delays at port.',
            'action': 'Coordinate with customs agent for priority clearance. Plan 48-72 hour delay.'
        },
        'Low': {
            'title': '✅ Kolkata: Manageable',
            'description': 'Minor delays but overall operations continuing.',
            'action': 'Monitor strike situation. Prepare contingency documentation.'
        }
    },
    'Pune': {
        'High': {
            'title': '⚠️ Pune Expressway Closure',
            'description': 'Critical highway closure affecting industrial logistics.',
            'action': 'Use Pune-Nashik highway. Activate express freight for critical shipments.'
        },
        'Medium': {
            'title': '🟡 Pune: Minor Disruptions',
            'description': 'Small-scale disruptions in logistics corridors.',
            'action': 'Monitor closely. Prepare alternate routes.'
        },
        'Low': {
            'title': '✅ Pune: All Clear',
            'description': 'All logistics operations normal.',
            'action': 'No action required.'
        }
    },
    'Ahmedabad': {
        'High': {
            'title': '⚠️ Ahmedabad-Mundra Corridor Alert',
            'description': 'Critical disruptions on Ahmedabad-Mundra freight corridor.',
            'action': 'Reroute via Kandla port. Notify all exporters immediately.'
        },
        'Medium': {
            'title': '🟡 Ahmedabad: Moderate Risk',
            'description': 'Heatwave conditions slowing freight movement.',
            'action': 'Schedule freight movement during cooler hours. Check truck availability.'
        },
        'Low': {
            'title': '✅ Ahmedabad: Normal',
            'description': 'Operations running smoothly.',
            'action': 'Standard monitoring protocols.'
        }
    }
}

# In-memory alert store (would be DB in production)
_alert_store = {}


def _seed_historical_alerts():
    cities = list(CITY_ALERT_TEMPLATES.keys())
    now = datetime.utcnow()
    historical = []
    for i in range(20):
        city = random.choice(cities)
        level = random.choices(['Low', 'Medium', 'High'], weights=[40, 35, 25])[0]
        template = CITY_ALERT_TEMPLATES[city][level]
        sources = random.sample(['Weather', 'Traffic', 'News'], random.randint(1, 3))
        historical.append({
            'id': str(uuid4())[:8],
            'title': template['title'],
            'description': template['description'],
            'risk_level': level,
            'city': city,
            'source': ', '.join(sources),
            'action': template['action'],
            'timestamp': (now - timedelta(hours=random.randint(1, 48))).isoformat() + 'Z',
            'active': random.choice([True, False])
        })
    return historical


_base_alerts = _seed_historical_alerts()


class RiskEngine:
    WEIGHTS = {'weather': 0.35, 'traffic': 0.35, 'news': 0.30}

    def compute_risk(self, city: str, weather: dict, traffic: dict, news: dict) -> dict:
        w_score = weather.get('risk_score', 0)
        t_score = traffic.get('risk_score', 0)
        n_score = news.get('total_risk_score', 0)

        combined = (
            w_score * self.WEIGHTS['weather'] +
            t_score * self.WEIGHTS['traffic'] +
            n_score * self.WEIGHTS['news']
        )
        final_score = round(min(100, combined))

        level = 'Low'
        if final_score >= 65:
            level = 'High'
        elif final_score >= 40:
            level = 'Medium'

        template = CITY_ALERT_TEMPLATES.get(city, CITY_ALERT_TEMPLATES['Chennai'])[level]

        # Store the computed alert
        alert = {
            'id': str(uuid4())[:8],
            'title': template['title'],
            'description': template['description'],
            'risk_level': level,
            'city': city,
            'source': self._determine_sources(w_score, t_score, n_score),
            'action': template['action'],
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'active': True
        }
        _alert_store[city] = alert

        return {
            'score': final_score,
            'level': level,
            'alert': alert,
            'breakdown': {
                'weather': {'score': w_score, 'weight': self.WEIGHTS['weather'], 'contribution': round(w_score * self.WEIGHTS['weather'])},
                'traffic': {'score': t_score, 'weight': self.WEIGHTS['traffic'], 'contribution': round(t_score * self.WEIGHTS['traffic'])},
                'news': {'score': n_score, 'weight': self.WEIGHTS['news'], 'contribution': round(n_score * self.WEIGHTS['news'])},
            },
            'action': template['action'],
            'color': {'Low': '#10b981', 'Medium': '#f59e0b', 'High': '#ef4444'}.get(level, '#6b7280')
        }

    def _determine_sources(self, w: int, t: int, n: int) -> str:
        sources = []
        if w >= 40: sources.append('Weather')
        if t >= 40: sources.append('Traffic')
        if n >= 40: sources.append('News')
        return ', '.join(sources) if sources else 'Normal Conditions'

    def get_alerts(self, city: str = '', risk_level: str = '', source: str = '') -> list:
        all_alerts = list(_alert_store.values()) + _base_alerts

        # Deduplicate by id
        seen = set()
        deduped = []
        for a in all_alerts:
            if a['id'] not in seen:
                seen.add(a['id'])
                deduped.append(a)

        # Filter
        result = deduped
        if city:
            result = [a for a in result if a['city'].lower() == city.lower()]
        if risk_level:
            result = [a for a in result if a['risk_level'].lower() == risk_level.lower()]
        if source:
            result = [a for a in result if source.lower() in a['source'].lower()]

        result.sort(key=lambda x: x['timestamp'], reverse=True)
        return result[:50]

    def get_risk_trend(self, city: str) -> list:
        now = datetime.utcnow()
        stored = _alert_store.get(city)
        base_score = stored['risk_level'] if stored else None

        level_to_score = {'Low': 25, 'Medium': 55, 'High': 80}
        current = level_to_score.get(base_score, random.randint(20, 80)) if base_score else random.randint(20, 80)

        trend = []
        for i in range(23, -1, -1):
            t = now - timedelta(hours=i)
            variation = random.randint(-12, 12)
            score = max(5, min(100, current + variation + (i * random.uniform(-0.5, 0.5))))
            trend.append({
                'timestamp': t.strftime('%H:%M'),
                'score': round(score),
                'level': 'High' if score >= 65 else ('Medium' if score >= 40 else 'Low')
            })
        return trend
