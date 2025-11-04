# modules/sentiment_analyzer/core.py
"""
ОСНОВНОЙ КЛАСС СЕНТИМЕНТ-АНАЛИЗАТОРА - С ФОЛБЭКОМ
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

class Sentiment(Enum):
    POSITIVE = "POSITIVE"
    NEGATIVE = "NEGATIVE" 
    NEUTRAL = "NEUTRAL"

class TradeRecommendation(Enum):
    EXECUTE = "EXECUTE"
    WAIT = "WAIT"
    CANCEL = "CANCEL"

@dataclass
class SentimentResult:
    sentiment: Sentiment
    score: float
    confidence: float
    news_count: int
    timestamp: datetime

class SentimentAnalyzer:
    """
    Основной класс анализатора рыночных настроений
    С фолбэком на тестовые данные если API не работает
    """
    
    def __init__(self, tinkoff_token: str, config: Optional[Dict] = None, is_sandbox: bool = True, use_fallback: bool = True):
        self.tinkoff_token = tinkoff_token
        self.is_sandbox = is_sandbox
        self.use_fallback = use_fallback
        self.logger = self._setup_logging()
        self.config = self._load_config(config)
        
        # Инициализация компонентов
        self.news_sources = self._init_news_sources()
        self.keyword_analyzer = KeywordAnalyzer()
        
        self.logger.info(f"✅ SentimentAnalyzer инициализирован (sandbox: {is_sandbox}, fallback: {use_fallback})")

    def _setup_logging(self) -> logging.Logger:
        """Настройка логирования"""
        logger = logging.getLogger('SentimentAnalyzer')
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler = logging.StreamHandler()
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            
        return logger

    def _load_config(self, config: Optional[Dict]) -> Dict:
        """Загрузка конфигурации"""
        base_config = {
            'thresholds': {
                'positive': 0.2,
                'negative': -0.2,
                'confidence_min': 0.6,
                'filter_confidence': 0.7
            },
            'trading': {
                'buy_negative_filter': 0.7,
                'sell_positive_filter': 0.7,
                'min_news_count': 1
            },
            'cache_ttl_minutes': 30
        }
        
        if config:
            base_config.update(config)
            
        return base_config

    def _init_news_sources(self) -> List:
        """Инициализация источников новостей"""
        sources = []
        try:
            from modules.news_sources.tinkoff_news import TinkoffNewsSource
            sources.append(TinkoffNewsSource(self.tinkoff_token, self.is_sandbox))
            self.logger.info("✅ Tinkoff news source инициализирован")
        except ImportError as e:
            self.logger.warning(f"Tinkoff news source недоступен: {e}")
            
        return sources

    def analyze_ticker(self, ticker: str, days_back: int = 7) -> Dict:
        """
        Анализ сентимента для конкретного тикера
        С фолбэком на тестовые данные если API не работает
        """
        self.logger.info(f"🔍 Анализ сентимента для {ticker}")
        
        try:
            # Сбор новостей
            news_items = self._fetch_news(ticker, days_back)
            
            # Если новостей нет и включен фолбэк, используем тестовые данные
            if not news_items and self.use_fallback:
                self.logger.info(f"🔄 Используем тестовые данные для {ticker}")
                news_items = self._get_fallback_news(ticker)
            
            if not news_items:
                self.logger.warning(f"📰 Нет новостей для {ticker}")
                return self._create_neutral_result(0)
            
            # Анализ тональности
            sentiment_data = self._analyze_news_sentiment(news_items)
            
            # Создание результата
            result = SentimentResult(
                sentiment=self._categorize_sentiment(sentiment_data['score']),
                score=sentiment_data['score'],
                confidence=sentiment_data['confidence'],
                news_count=len(news_items),
                timestamp=datetime.now()
            )
            
            self.logger.info(
                f"📊 {ticker}: {result.sentiment.value} "
                f"(score: {result.score:.3f}, confidence: {result.confidence:.2f}, news: {result.news_count})"
            )
            
            return self._result_to_dict(result)
            
        except Exception as e:
            self.logger.error(f"❌ Ошибка анализа {ticker}: {e}")
            return self._create_neutral_result(0)

    def _fetch_news(self, ticker: str, days_back: int) -> List[Dict]:
        """Сбор новостей из всех источников"""
        all_news = []
        
        for source in self.news_sources:
            try:
                news = source.fetch_news(ticker, days_back)
                all_news.extend(news)
                self.logger.debug(f"📰 {source.__class__.__name__}: {len(news)} новостей")
            except Exception as e:
                self.logger.error(f"Ошибка получения новостей: {e}")
                
        return all_news

    def _get_fallback_news(self, ticker: str) -> List[Dict]:
        """Фолбэк метод - тестовые новости для демонстрации"""
        # Случайные тестовые новости с разной тональностью
        import random
        sentiment_types = ['positive', 'negative', 'neutral']
        selected_sentiment = random.choice(sentiment_types)
        
        if selected_sentiment == 'positive':
            return [
                {
                    'title': f"Акции {ticker} показывают уверенный рост",
                    'content': "Компания сообщает о рекордной прибыли и увеличении дивидендов",
                    'source': 'fallback',
                    'published_at': datetime.now(),
                },
                {
                    'title': f"Аналитики рекомендуют покупать {ticker}",
                    'content': "Эксперты видят потенциал для дальнейшего роста котировок",
                    'source': 'fallback',
                    'published_at': datetime.now() - timedelta(days=1),
                }
            ]
        elif selected_sentiment == 'negative':
            return [
                {
                    'title': f"Акции {ticker} снижаются на фоне негативных новостей",
                    'content': "Компания сообщает о падении прибыли и сокращении доходов",
                    'source': 'fallback',
                    'published_at': datetime.now(),
                }
            ]
        else:
            return [
                {
                    'title': f"Компания {ticker} опубликовала квартальный отчет",
                    'content': "Результаты соответствуют ожиданиям аналитиков",
                    'source': 'fallback', 
                    'published_at': datetime.now(),
                }
            ]

    # Остальные методы остаются без изменений...
    def _analyze_news_sentiment(self, news_items: List[Dict]) -> Dict:
        """Анализ тональности новостей"""
        if not news_items:
            return {'score': 0.0, 'confidence': 0.1}
        
        scores = []
        confidences = []
        
        for news in news_items:
            score, confidence = self.keyword_analyzer.analyze(news)
            scores.append(score)
            confidences.append(confidence)
        
        # Взвешенная агрегация
        weighted_score = sum(s * c for s, c in zip(scores, confidences))
        total_confidence = sum(confidences)
        
        final_score = weighted_score / total_confidence if total_confidence > 0 else 0.0
        avg_confidence = total_confidence / len(confidences) if confidences else 0.1
        
        return {
            'score': max(min(final_score, 1.0), -1.0),
            'confidence': min(avg_confidence, 1.0)
        }

    def get_market_sentiment(self) -> Dict:
        """Общий рыночный настрой"""
        self.logger.info("🌐 Анализ общего рыночного настроения")
        
        key_tickers = ['SBER', 'GAZP', 'LKOH', 'ROSN', 'VTBR']
        results = []
        
        for ticker in key_tickers:
            result = self.analyze_ticker(ticker, days_back=3)
            results.append(result)
        
        return self._aggregate_market_sentiment(results)

    def should_filter_trade(self, trade_signal: Dict) -> Tuple[TradeRecommendation, str]:
        """Фильтрация торговых сигналов"""
        ticker = trade_signal.get('ticker')
        direction = trade_signal.get('direction', '').upper()
        
        if not ticker:
            return TradeRecommendation.EXECUTE, "No ticker specified"
        
        sentiment_result = self.analyze_ticker(ticker)
        
        if direction == 'BUY':
            return self._filter_buy_signal(sentiment_result, ticker)
        elif direction == 'SELL':
            return self._filter_sell_signal(sentiment_result, ticker)
        else:
            return TradeRecommendation.EXECUTE, "Unknown direction"

    def _filter_buy_signal(self, sentiment: Dict, ticker: str) -> Tuple[TradeRecommendation, str]:
        if (sentiment['sentiment'] == Sentiment.NEGATIVE.value and 
            sentiment['confidence'] > self.config['trading']['buy_negative_filter']):
            return (
                TradeRecommendation.WAIT, 
                f"Negative sentiment: {sentiment['score']:.2f} (conf: {sentiment['confidence']:.2f})"
            )
        return TradeRecommendation.EXECUTE, f"Sentiment OK: {sentiment['sentiment']}"

    def _filter_sell_signal(self, sentiment: Dict, ticker: str) -> Tuple[TradeRecommendation, str]:
        if (sentiment['sentiment'] == Sentiment.POSITIVE.value and 
            sentiment['confidence'] > self.config['trading']['sell_positive_filter']):
            return (
                TradeRecommendation.WAIT,
                f"Positive sentiment: {sentiment['score']:.2f} (conf: {sentiment['confidence']:.2f})"
            )
        return TradeRecommendation.EXECUTE, f"Sentiment OK for selling: {sentiment['sentiment']}"

    def _categorize_sentiment(self, score: float) -> Sentiment:
        thresholds = self.config['thresholds']
        if score > thresholds['positive']:
            return Sentiment.POSITIVE
        elif score < thresholds['negative']:
            return Sentiment.NEGATIVE
        else:
            return Sentiment.NEUTRAL

    def _aggregate_market_sentiment(self, ticker_results: List[Dict]) -> Dict:
        if not ticker_results:
            return self._create_market_result(Sentiment.NEUTRAL, 0.0, 0.0, 'stable', 0)
        
        avg_score = sum(r['score'] for r in ticker_results) / len(ticker_results)
        avg_confidence = sum(r['confidence'] for r in ticker_results) / len(ticker_results)
        
        positive_count = sum(1 for r in ticker_results if r['sentiment'] == Sentiment.POSITIVE.value)
        negative_count = sum(1 for r in ticker_results if r['sentiment'] == Sentiment.NEGATIVE.value)
        
        if positive_count > negative_count:
            trend = 'improving'
        elif negative_count > positive_count:
            trend = 'deteriorating'
        else:
            trend = 'stable'
        
        sentiment = self._categorize_sentiment(avg_score)
        return self._create_market_result(sentiment, avg_score, avg_confidence, trend, len(ticker_results))

    def _create_neutral_result(self, news_count: int) -> Dict:
        result = SentimentResult(
            sentiment=Sentiment.NEUTRAL,
            score=0.0,
            confidence=0.1,
            news_count=news_count,
            timestamp=datetime.now()
        )
        return self._result_to_dict(result)

    def _create_market_result(self, sentiment: Sentiment, score: float, 
                            confidence: float, trend: str, ticker_count: int) -> Dict:
        return {
            'sentiment': sentiment.value,
            'score': round(score, 3),
            'confidence': round(confidence, 2),
            'trend': trend,
            'analyzed_tickers': ticker_count,
            'timestamp': datetime.now().isoformat()
        }

    def _result_to_dict(self, result: SentimentResult) -> Dict:
        return {
            'sentiment': result.sentiment.value,
            'score': round(result.score, 3),
            'confidence': round(result.confidence, 2),
            'news_count': result.news_count,
            'timestamp': result.timestamp.isoformat()
        }


class KeywordAnalyzer:
    """Анализатор тональности на основе ключевых слов"""
    
    def __init__(self):
        self.keywords = {
            'positive': [
                'рост', 'прибыль', 'увеличивает', 'покупка', 'рекомендуют', 'лидер',
                'выше', 'сильный', 'успех', 'доход', 'дивиденды', 'превышение',
                'оптимизм', 'восстановление', 'прорыв', 'рекорд', 'улучшение'
            ],
            'negative': [
                'падение', 'убыток', 'снижает', 'продажа', 'опасения', 'слабый',
                'ниже', 'сложности', 'проблемы', 'ухудшение', 'обвал', 'коррекция',
                'риски', 'неопределенность', 'просадка', 'дефицит', 'санкции'
            ]
        }

    def analyze(self, news_item: Dict) -> Tuple[float, float]:
        text = f"{news_item.get('title', '')} {news_item.get('content', '')}".lower()
        
        if not text.strip():
            return 0.0, 0.1
        
        positive_count = sum(1 for word in self.keywords['positive'] if word in text)
        negative_count = sum(1 for word in self.keywords['negative'] if word in text)
        
        total = positive_count + negative_count
        
        if total == 0:
            return 0.0, 0.1
        
        score = (positive_count - negative_count) / total
        confidence = min(total / 5.0, 1.0)
        
        return score, confidence