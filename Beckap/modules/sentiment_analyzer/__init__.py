# modules/sentiment_analyzer/__init__.py
"""
Модуль анализа рыночных настроений
"""

from .core import SentimentAnalyzer, Sentiment, TradeRecommendation
from .config import SentimentConfig

__all__ = ['SentimentAnalyzer', 'Sentiment', 'TradeRecommendation', 'SentimentConfig']