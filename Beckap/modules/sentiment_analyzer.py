# modules/sentiment_analyzer.py
"""
МОДУЛЬ АНАЛИЗА РЫНОЧНЫХ НАСТРОЕНИЙ ДЛЯ ТОРГОВОГО БОТА
"""

import logging
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

@dataclass
class SentimentResult:
    """Результат анализа сентимента"""
    sentiment: str  # POSITIVE, NEGATIVE, NEUTRAL
    score: float    # от -1.0 до +1.0
    confidence: float  # уверенность от 0.0 до 1.0
    news_count: int    # количество проанализированных новостей
    timestamp: datetime

class SentimentAnalyzer:
    """Анализатор рыночных настроений"""
    
    def __init__(self, tinkoff_token: str, log_level=logging.INFO):
        self.tinkoff_token = tinkoff_token
        self.logger = self._setup_logging(log_level)
        
        # Загрузка ключевых слов
        self.keyword_lists = self._load_keywords()
        
        # Инициализация клиентов новостей
        self.news_clients = self._setup_news_clients()
        
        self.logger.info("✅ SentimentAnalyzer инициализирован")

    def _setup_logging(self, log_level):
        """Настройка логирования"""
        logger = logging.getLogger('SentimentAnalyzer')
        logger.setLevel(log_level)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger

    def _load_keywords(self) -> Dict[str, List[str]]:
        """Загрузка ключевых слов для анализа тональности"""
        keywords = {
            'positive': [
                'рост', 'прибыль', 'увеличивает', 'покупка', 'рекомендуют', 'лидер',
                'выше', 'сильный', 'успех', 'доход', 'дивиденды', 'превышение',
                'оптимизм', 'восстановление', 'прорыв', 'рекорд', 'улучшение'
            ],
            'negative': [
                'падение', 'убыток', 'снижает', 'продажа', 'опасения', 'слабый',
                'ниже', 'сложности', 'проблемы', 'ухудшение', 'обвал', 'коррекция',
                'риски', 'неопределенность', 'просадка', 'дефицит', 'санкции'
            ],
            'neutral': [
                'отчет', 'результаты', 'заседание', 'совет', 'дивиденды', 'анонс',
                'данные', 'публикация', 'информация', 'сообщение', 'новость',
                'котировки', 'торги', 'сессия'
            ]
        }
        return keywords

    def _setup_news_clients(self):
        """Настройка клиентов для получения новостей"""
        clients = {}
        try:
            from modules.news_sources.tinkoff_news import TinkoffNewsClient
            clients['tinkoff'] = TinkoffNewsClient(self.tinkoff_token)
        except ImportError as e:
            self.logger.warning(f"TinkoffNewsClient не доступен: {e}")
        
        try:
            from modules.news_sources.moex_news import MoexNewsClient
            clients['moex'] = MoexNewsClient()
        except ImportError as e:
            self.logger.warning(f"MoexNewsClient не доступен: {e}")
            
        return clients

    def analyze_ticker(self, ticker: str, days_back: int = 7) -> Dict:
        """
        Основной метод анализа для тикера
        
        Args:
            ticker: Тикер акции (SBER, GAZP, etc)
            days_back: За сколько дней анализировать новости
            
        Returns:
            Dict с результатами анализа
        """
        self.logger.info(f"🔍 Анализ сентимента для {ticker}")
        
        try:
            # Сбор новостей
            news_items = self._fetch_all_news(ticker, days_back)
            
            if not news_items:
                self.logger.warning(f"Нет новостей для {ticker}")
                return self._create_neutral_result(0)
            
            # Анализ тональности
            sentiment_scores = []
            confidence_scores = []
            
            for news in news_items:
                score, confidence = self._analyze_news_sentiment(news)
                sentiment_scores.append(score)
                confidence_scores.append(confidence)
            
            # Агрегация результатов
            final_score = self._aggregate_sentiment(sentiment_scores, confidence_scores, news_items)
            
            # Определение категории сентимента
            sentiment_category = self._categorize_sentiment(final_score)
            avg_confidence = sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0.5
            
            result = SentimentResult(
                sentiment=sentiment_category,
                score=final_score,
                confidence=avg_confidence,
                news_count=len(news_items),
                timestamp=datetime.now()
            )
            
            self.logger.info(
                f"📊 {ticker}: {sentiment_category} (score: {final_score:.3f}, "
                f"confidence: {avg_confidence:.2f}, news: {len(news_items)})"
            )
            
            return self._result_to_dict(result)
            
        except Exception as e:
            self.logger.error(f"Ошибка анализа {ticker}: {e}")
            return self._create_neutral_result(0)

    def get_market_sentiment(self) -> Dict:
        """
        Общий рыночный настрой
        
        Returns:
            Dict с общим сентиментом рынка
        """
        self.logger.info("🌐 Анализ общего рыночного настроения")
        
        # Анализ ключевых тикеров для общего настроения
        key_tickers = ['SBER', 'GAZP', 'LKOH', 'ROSN', 'VTBR']
        ticker_results = []
        
        for ticker in key_tickers:
            result = self.analyze_ticker(ticker, days_back=3)
            ticker_results.append(result)
        
        # Агрегация рыночного сентимента
        if ticker_results:
            avg_score = sum(r['score'] for r in ticker_results) / len(ticker_results)
            avg_confidence = sum(r['confidence'] for r in ticker_results) / len(ticker_results)
            
            # Определение тренда
            trend = self._determine_market_trend(ticker_results)
            
            sentiment_category = self._categorize_sentiment(avg_score)
            
            return {
                'sentiment': sentiment_category,
                'score': round(avg_score, 3),
                'confidence': round(avg_confidence, 2),
                'trend': trend,
                'analyzed_tickers': len(ticker_results),
                'timestamp': datetime.now().isoformat()
            }
        else:
            return {
                'sentiment': 'NEUTRAL',
                'score': 0.0,
                'confidence': 0.0,
                'trend': 'stable',
                'analyzed_tickers': 0,
                'timestamp': datetime.now().isoformat()
            }

    def should_filter_trade(self, trade_signal: Dict) -> Tuple[str, str]:
        """
        Принимает торговый сигнал от основного бота
        Возвращает рекомендацию: EXECUTE | WAIT | CANCEL
        
        Args:
            trade_signal: Словарь с данными сигнала
            
        Returns:
            tuple: (рекомендация, причина)
        """
        ticker = trade_signal.get('ticker')
        direction = trade_signal.get('direction')
        
        if not ticker or not direction:
            return 'EXECUTE', 'Invalid signal format'
        
        # Анализ сентимента
        sentiment_result = self.analyze_ticker(ticker)
        
        # Логика фильтрации
        if direction.upper() == 'BUY':
            if sentiment_result['sentiment'] == 'NEGATIVE' and sentiment_result['confidence'] > 0.7:
                return 'WAIT', f"Negative sentiment: {sentiment_result['score']:.2f} (conf: {sentiment_result['confidence']:.2f})"
            elif sentiment_result['sentiment'] == 'POSITIVE' and sentiment_result['confidence'] > 0.6:
                return 'EXECUTE', f"Positive sentiment: {sentiment_result['score']:.2f}"
            else:
                return 'EXECUTE', f"Neutral sentiment: {sentiment_result['score']:.2f}"
                
        elif direction.upper() == 'SELL':
            if sentiment_result['sentiment'] == 'POSITIVE' and sentiment_result['confidence'] > 0.7:
                return 'WAIT', f"Positive sentiment: {sentiment_result['score']:.2f} (conf: {sentiment_result['confidence']:.2f})"
            else:
                return 'EXECUTE', f"Sentiment OK for selling: {sentiment_result['sentiment']}"
        
        return 'EXECUTE', 'Default execution'

    def _fetch_all_news(self, ticker: str, days_back: int) -> List[Dict]:
        """Сбор новостей из всех доступных источников"""
        all_news = []
        
        for source_name, client in self.news_clients.items():
            try:
                if hasattr(client, 'fetch_news'):
                    news = client.fetch_news(ticker, days_back)
                    all_news.extend(news)
                    self.logger.debug(f"📰 {source_name}: {len(news)} новостей для {ticker}")
            except Exception as e:
                self.logger.error(f"Ошибка получения новостей из {source_name}: {e}")
        
        return all_news

    def _analyze_news_sentiment(self, news_item: Dict) -> Tuple[float, float]:
        """
        Анализ тональности одной новости
        
        Returns:
            tuple: (score, confidence)
        """
        text = f"{news_item.get('title', '')} {news_item.get('content', '')}".lower()
        
        if not text.strip():
            return 0.0, 0.1
        
        # Подсчет ключевых слов
        positive_matches = sum(1 for word in self.keyword_lists['positive'] if word in text)
        negative_matches = sum(1 for word in self.keyword_lists['negative'] if word in text)
        neutral_matches = sum(1 for word in self.keyword_lists['neutral'] if word in text)
        
        total_matches = positive_matches + negative_matches
        
        if total_matches == 0:
            # Если есть нейтральные слова - считаем нейтральной, иначе неопределенной
            if neutral_matches > 0:
                return 0.0, 0.3
            else:
                return 0.0, 0.1
        
        # Расчет скора
        score = (positive_matches - negative_matches) / total_matches
        
        # Уверенность основана на количестве совпадений
        confidence = min(total_matches / 10.0, 1.0)
        
        return score, confidence

    def _aggregate_sentiment(self, scores: List[float], confidences: List[float], news_items: List) -> float:
        """Агрегация sentiment по всем новостям"""
        if not scores:
            return 0.0
        
        # Взвешенная агрегация по уверенности
        weighted_sum = 0.0
        total_weight = 0.0
        
        for score, confidence in zip(scores, confidences):
            weighted_sum += score * confidence
            total_weight += confidence
        
        if total_weight > 0:
            return weighted_sum / total_weight
        else:
            return sum(scores) / len(scores) if scores else 0.0

    def _categorize_sentiment(self, score: float) -> str:
        """Категоризация числового скора"""
        if score > 0.2:
            return 'POSITIVE'
        elif score < -0.2:
            return 'NEGATIVE'
        else:
            return 'NEUTRAL'

    def _determine_market_trend(self, ticker_results: List[Dict]) -> str:
        """Определение тренда рыночного настроения"""
        if len(ticker_results) < 2:
            return 'stable'
        
        # Простая логика - если большинство позитивные = improving
        positive_count = sum(1 for r in ticker_results if r['sentiment'] == 'POSITIVE')
        negative_count = sum(1 for r in ticker_results if r['sentiment'] == 'NEGATIVE')
        
        if positive_count > negative_count:
            return 'improving'
        elif negative_count > positive_count:
            return 'deteriorating'
        else:
            return 'stable'

    def _create_neutral_result(self, news_count: int) -> Dict:
        """Создание нейтрального результата"""
        result = SentimentResult(
            sentiment='NEUTRAL',
            score=0.0,
            confidence=0.1,
            news_count=news_count,
            timestamp=datetime.now()
        )
        return self._result_to_dict(result)

    def _result_to_dict(self, result: SentimentResult) -> Dict:
        """Конвертация SentimentResult в словарь"""
        return {
            'sentiment': result.sentiment,
            'score': round(result.score, 3),
            'confidence': round(result.confidence, 2),
            'news_count': result.news_count,
            'timestamp': result.timestamp.isoformat()
        }