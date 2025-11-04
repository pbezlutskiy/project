import os
from modules.sentiment_analyzer import SentimentAnalyzer


def test_keyword_scoring_positive():
    sa = SentimentAnalyzer(token=os.getenv('TINKOFF_SANDBOX_TOKEN', ''))
    news = [
        {
            'source': 'Test', 'title': 'Компания показывает рост и прибыль', 'content': 'рекомендуют покупка',
            'published_at': sa._normalize_dt(None)
        }
    ]
    res = sa._analyze_news(news)
    assert res['score'] > 0


def test_keyword_scoring_negative():
    sa = SentimentAnalyzer(token=os.getenv('TINKOFF_SANDBOX_TOKEN', ''))
    news = [
        {
            'source': 'Test', 'title': 'Падение и убыток', 'content': 'риски коррекция',
            'published_at': sa._normalize_dt(None)
        }
    ]
    res = sa._analyze_news(news)
    assert res['score'] < 0


