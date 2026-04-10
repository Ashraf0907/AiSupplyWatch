import os
import random
from datetime import datetime, timedelta

# NLP keyword weights for supply chain risk
DISRUPTION_KEYWORDS = {
    'strike': 80,
    'flood': 75,
    'cyclone': 85,
    'typhoon': 85,
    'port closure': 90,
    'customs issue': 60,
    'delay': 45,
    'congestion': 50,
    'shortage': 65,
    'blocked': 70,
    'accident': 55,
    'shutdown': 75,
    'halt': 70,
    'suspension': 65,
    'disruption': 60,
    'damage': 55,
    'collapse': 80,
    'fire': 70,
    'explosion': 85,
    'protests': 50,
    'curfew': 65,
    'lockdown': 70,
    'fuel shortage': 75,
    'labor dispute': 60,
    'embargo': 80,
    'sanctions': 75,
    'seize': 65,
    'detained': 60,
    'storm': 65,
    'earthquake': 90,
    'tsunami': 95,
    'landslide': 70,
}

MOCK_NEWS = {
    'Chennai': [
        {
            'headline': 'Cyclone Warning: Heavy rainfall causes waterlogging at Chennai Port',
            'source': 'The Hindu',
            'url': '#',
            'published': (datetime.utcnow() - timedelta(hours=2)).isoformat(),
            'keywords_found': ['cyclone', 'flood'],
            'risk_contribution': 82
        },
        {
            'headline': 'Port workers announce 48-hour strike over wage dispute',
            'source': 'Economic Times',
            'url': '#',
            'published': (datetime.utcnow() - timedelta(hours=5)).isoformat(),
            'keywords_found': ['strike', 'labor dispute'],
            'risk_contribution': 78
        },
        {
            'headline': 'Container shortage causing delays at Chennai terminal',
            'source': 'Business Standard',
            'url': '#',
            'published': (datetime.utcnow() - timedelta(hours=8)).isoformat(),
            'keywords_found': ['shortage', 'delay'],
            'risk_contribution': 55
        },
        {
            'headline': 'NH-48 blocked due to waterlogging near Tambaram',
            'source': 'NDTV',
            'url': '#',
            'published': (datetime.utcnow() - timedelta(hours=12)).isoformat(),
            'keywords_found': ['blocked'],
            'risk_contribution': 70
        },
    ],
    'Mumbai': [
        {
            'headline': 'Mumbai port reports minor congestion due to vessel backlog',
            'source': 'Maritime Gateway',
            'url': '#',
            'published': (datetime.utcnow() - timedelta(hours=3)).isoformat(),
            'keywords_found': ['congestion'],
            'risk_contribution': 50
        },
        {
            'headline': 'Fuel shortage impacts logistics firms in JNPT zone',
            'source': 'Logistics Insider',
            'url': '#',
            'published': (datetime.utcnow() - timedelta(hours=7)).isoformat(),
            'keywords_found': ['fuel shortage'],
            'risk_contribution': 60
        },
    ],
    'Delhi': [
        {
            'headline': 'Delhi freight corridor operations normal; minor delays expected',
            'source': 'Mint',
            'url': '#',
            'published': (datetime.utcnow() - timedelta(hours=6)).isoformat(),
            'keywords_found': ['delay'],
            'risk_contribution': 30
        },
    ],
    'Bangalore': [
        {
            'headline': 'Bangalore logistics hub reports smooth operations today',
            'source': 'Deccan Herald',
            'url': '#',
            'published': (datetime.utcnow() - timedelta(hours=4)).isoformat(),
            'keywords_found': [],
            'risk_contribution': 5
        },
    ],
    'Hyderabad': [
        {
            'headline': 'Flash floods disrupt supply routes near Hyderabad industrial corridor',
            'source': 'Telangana Today',
            'url': '#',
            'published': (datetime.utcnow() - timedelta(hours=1)).isoformat(),
            'keywords_found': ['flood', 'disruption'],
            'risk_contribution': 72
        },
        {
            'headline': 'Protests block NH-44 near Rangareddy district',
            'source': 'The Hindu',
            'url': '#',
            'published': (datetime.utcnow() - timedelta(hours=3)).isoformat(),
            'keywords_found': ['protests', 'blocked'],
            'risk_contribution': 65
        },
    ],
    'Kolkata': [
        {
            'headline': 'Port workers strike enters second day; shipping firms on alert',
            'source': 'Telegraph India',
            'url': '#',
            'published': (datetime.utcnow() - timedelta(hours=4)).isoformat(),
            'keywords_found': ['strike'],
            'risk_contribution': 80
        },
        {
            'headline': 'Haldia port reports customs clearance delays',
            'source': 'Business Standard',
            'url': '#',
            'published': (datetime.utcnow() - timedelta(hours=9)).isoformat(),
            'keywords_found': ['customs issue', 'delay'],
            'risk_contribution': 58
        },
    ],
    'Pune': [
        {
            'headline': 'Pune-Mumbai Expressway operations normal; no disruptions reported',
            'source': 'Sakal Times',
            'url': '#',
            'published': (datetime.utcnow() - timedelta(hours=5)).isoformat(),
            'keywords_found': [],
            'risk_contribution': 5
        },
    ],
    'Ahmedabad': [
        {
            'headline': 'Mundra port operations unaffected; minor heat advisory for truckers',
            'source': 'Gujarat Samachar',
            'url': '#',
            'published': (datetime.utcnow() - timedelta(hours=6)).isoformat(),
            'keywords_found': [],
            'risk_contribution': 10
        },
    ],
}


class NewsService:
    def __init__(self):
        self.newsapi_key = os.getenv('NEWSAPI_KEY', '')

    def get_news(self, city: str) -> dict:
        if self.newsapi_key:
            try:
                return self._fetch_real_news(city)
            except Exception as e:
                print(f"[NewsService] Real API failed for {city}: {e}. Using mock data.")
        return self._get_mock_news(city)

    def _fetch_real_news(self, city: str) -> dict:
        import requests
        url = 'https://newsapi.org/v2/everything'
        query = f'{city} supply chain port logistics disruption'
        params = {
            'q': query,
            'apiKey': self.newsapi_key,
            'language': 'en',
            'sortBy': 'publishedAt',
            'pageSize': 5
        }
        response = requests.get(url, params=params, timeout=5)
        response.raise_for_status()
        data = response.json()
        articles = data.get('articles', [])

        processed = []
        for a in articles[:5]:
            headline = a.get('title', '')
            keywords = self._extract_keywords(headline + ' ' + (a.get('description') or ''))
            risk = self._score_from_keywords(keywords)
            processed.append({
                'headline': headline,
                'source': a.get('source', {}).get('name', 'Unknown'),
                'url': a.get('url', '#'),
                'published': a.get('publishedAt', datetime.utcnow().isoformat()),
                'keywords_found': keywords,
                'risk_contribution': risk
            })

        total_risk = min(100, sum(a['risk_contribution'] for a in processed) // max(len(processed), 1)) if processed else 0
        return {
            'articles': processed,
            'total_risk_score': total_risk,
            'article_count': len(processed),
            'source': 'NewsAPI'
        }

    def _get_mock_news(self, city: str) -> dict:
        articles = MOCK_NEWS.get(city, MOCK_NEWS['Chennai'])
        scores = [a['risk_contribution'] for a in articles]
        total = min(100, max(scores)) if scores else 0
        return {
            'articles': articles,
            'total_risk_score': total,
            'article_count': len(articles),
            'source': 'Mock Data'
        }

    def _extract_keywords(self, text: str) -> list:
        text_lower = text.lower()
        found = []
        for kw in DISRUPTION_KEYWORDS:
            if kw in text_lower:
                found.append(kw)
        return found

    def _score_from_keywords(self, keywords: list) -> int:
        if not keywords:
            return 5
        scores = [DISRUPTION_KEYWORDS.get(kw, 30) for kw in keywords]
        return min(100, max(scores))

    def analyze_keywords(self, news_data: dict) -> dict:
        articles = news_data.get('articles', [])
        keyword_freq = {}
        for article in articles:
            for kw in article.get('keywords_found', []):
                keyword_freq[kw] = keyword_freq.get(kw, 0) + 1

        sorted_kw = sorted(keyword_freq.items(), key=lambda x: x[1], reverse=True)
        return {
            'keyword_frequency': dict(sorted_kw),
            'top_keywords': [k for k, v in sorted_kw[:5]],
            'total_keywords_detected': sum(keyword_freq.values()),
            'unique_keywords': len(keyword_freq),
            'highest_weight_keyword': max(sorted_kw, key=lambda x: DISRUPTION_KEYWORDS.get(x[0], 0))[0] if sorted_kw else None
        }
