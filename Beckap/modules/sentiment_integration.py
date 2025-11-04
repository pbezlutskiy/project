# modules/sentiment_integration.py
"""
ИНТЕГРАЦИЯ СЕНТИМЕНТ-АНАЛИЗА С СУЩЕСТВУЮЩИМ ТОРГОВЫМ БОТОМ
"""

import logging
import os
from datetime import datetime
from typing import Dict, List, Optional, Callable

from modules.sentiment_analyzer.core import SentimentAnalyzer, TradeRecommendation
from config.sentiment_config import SENTIMENT_THRESHOLDS, INTEGRATION_SETTINGS

class SentimentIntegration:
    """
    Класс для интеграции сентимент-анализа в существующий торговый бот
    """
    
    def __init__(self, tinkoff_token: str):
        self.tinkoff_token = tinkoff_token
        self.logger = self._setup_logging()
        
        # Инициализация анализатора
        self.analyzer = SentimentAnalyzer(
            tinkoff_token=tinkoff_token,
            config={
                'thresholds': {
                    'positive': SENTIMENT_THRESHOLDS['positive_threshold'],
                    'negative': SENTIMENT_THRESHOLDS['negative_threshold'],
                    'confidence_min': SENTIMENT_THRESHOLDS['min_confidence'],
                    'filter_confidence': SENTIMENT_THRESHOLDS['high_confidence']
                },
                'trading': {
                    'buy_negative_filter': SENTIMENT_THRESHOLDS['filter_buy_on_negative'],
                    'sell_positive_filter': SENTIMENT_THRESHOLDS['filter_sell_on_positive'],
                    'min_news_count': SENTIMENT_THRESHOLDS['min_news_count']
                }
            }
        )
        
        # Статистика для мониторинга
        self.stats = {
            'total_signals': 0,
            'executed_signals': 0,
            'filtered_signals': 0,
            'last_analysis': None
        }
        
        self.logger.info("✅ SentimentIntegration инициализирован")

    def _setup_logging(self) -> logging.Logger:
        """Настройка логирования в стиле вашего бота"""
        logger = logging.getLogger('SentimentIntegration')
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler = logging.StreamHandler()
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            
        return logger

    def create_sentiment_filter(self, original_handler: Callable) -> Callable:
        """
        Создает обертку для вашего обработчика торговых сигналов
        
        Args:
            original_handler: Ваш оригинальный обработчик сигналов
            
        Returns:
            Новая функция с фильтрацией по сентименту
        """
        def wrapped_handler(trade_signal: Dict):
            self.stats['total_signals'] += 1
            self.stats['last_analysis'] = datetime.now()
            
            ticker = trade_signal.get('ticker', 'UNKNOWN')
            direction = trade_signal.get('direction', 'UNKNOWN').upper()
            
            print(f"\n🎯 ПОЛУЧЕН СИГНАЛ: {ticker} {direction}")
            
            if not INTEGRATION_SETTINGS['enable_sentiment_filter']:
                print("⚡ Sentiment фильтр отключен - выполняем сделку")
                return original_handler(trade_signal)
            
            # Анализ сентимента
            recommendation, reason = self.analyzer.should_filter_trade(trade_signal)
            
            print(f"📊 SENTIMENT АНАЛИЗ: {recommendation.value}")
            print(f"📝 ПРИЧИНА: {reason}")
            
            if recommendation == TradeRecommendation.EXECUTE:
                self.stats['executed_signals'] += 1
                print("✅ СДЕЛКА ОДОБРЕНА - выполняем")
                return original_handler(trade_signal)
            else:
                self.stats['filtered_signals'] += 1
                print(f"⏸️  СДЕЛКА ОТФИЛЬТРОВАНА: {reason}")
                return None
        
        return wrapped_handler

    def get_market_overview(self) -> Dict:
        """
        Получить обзор рыночного настроения
        
        Returns:
            Dict с информацией о рыночном настроении
        """
        print("\n🌐 ЗАПРОС ОБЗОРА РЫНОЧНОГО НАСТРОЕНИЯ...")
        
        market_sentiment = self.analyzer.get_market_sentiment()
        
        print(f"📈 ОБЩИЙ НАСТРОЙ: {market_sentiment['sentiment']}")
        print(f"📊 SCORE: {market_sentiment['score']:.3f}")
        print(f"🎯 CONFIDENCE: {market_sentiment['confidence']:.2f}")
        print(f"📈 TREND: {market_sentiment['trend']}")
        print(f"🔍 ПРОАНАЛИЗИРОВАНО ТИКЕРОВ: {market_sentiment['analyzed_tickers']}")
        
        return market_sentiment

    def analyze_specific_ticker(self, ticker: str) -> Dict:
        """
        Анализ конкретного тикера
        
        Args:
            ticker: Тикер для анализа
            
        Returns:
            Результат анализа
        """
        print(f"\n🔍 АНАЛИЗ ТИКЕРА: {ticker}")
        
        result = self.analyzer.analyze_ticker(ticker)
        
        print(f"📊 РЕЗУЛЬТАТ: {result['sentiment']}")
        print(f"💯 SCORE: {result['score']:.3f}")
        print(f"🎯 CONFIDENCE: {result['confidence']:.2f}")
        print(f"📰 НОВОСТЕЙ: {result['news_count']}")
        
        return result

    def get_stats(self) -> Dict:
        """
        Получить статистику работы
        
        Returns:
            Dict со статистикой
        """
        stats = self.stats.copy()
        
        if stats['total_signals'] > 0:
            stats['filter_rate'] = (stats['filtered_signals'] / stats['total_signals']) * 100
            stats['execution_rate'] = (stats['executed_signals'] / stats['total_signals']) * 100
        else:
            stats['filter_rate'] = 0
            stats['execution_rate'] = 0
            
        return stats

    def print_stats(self):
        """Вывод статистики в консоль"""
        stats = self.get_stats()
        
        print(f"\n📈 СТАТИСТИКА SENTIMENT ФИЛЬТРА:")
        print(f"   📊 Всего сигналов: {stats['total_signals']}")
        print(f"   ✅ Выполнено: {stats['executed_signals']}")
        print(f"   ⏸️  Отфильтровано: {stats['filtered_signals']}")
        
        if stats['total_signals'] > 0:
            print(f"   📉 Процент фильтрации: {stats['filter_rate']:.1f}%")
            print(f"   📈 Процент выполнения: {stats['execution_rate']:.1f}%")
        
        if stats['last_analysis']:
            print(f"   ⏰ Последний анализ: {stats['last_analysis'].strftime('%H:%M:%S')}")

    def enable_filter(self):
        """Включить фильтрацию по сентименту"""
        INTEGRATION_SETTINGS['enable_sentiment_filter'] = True
        print("✅ SENTIMENT ФИЛЬТР ВКЛЮЧЕН")

    def disable_filter(self):
        """Отключить фильтрацию по сентименту"""
        INTEGRATION_SETTINGS['enable_sentiment_filter'] = False
        print("❌ SENTIMENT ФИЛЬТР ОТКЛЮЧЕН")