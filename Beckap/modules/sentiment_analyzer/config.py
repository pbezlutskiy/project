# modules/sentiment_analyzer/config.py
"""
КОНФИГУРАЦИЯ МОДУЛЯ СЕНТИМЕНТ-АНАЛИЗА
"""

from dataclasses import dataclass
from typing import Dict, List

@dataclass
class SentimentConfig:
    """Конфигурация анализатора сентимента"""
    
    # Пороги категоризации
    positive_threshold: float = 0.2
    negative_threshold: float = -0.2
    
    # Пороги уверенности
    min_confidence: float = 0.6
    high_confidence: float = 0.7
    
    # Фильтрация сделок
    filter_buy_on_negative: float = 0.7
    filter_sell_on_positive: float = 0.7
    
    # Настройки новостей
    min_news_count: int = 1
    default_days_back: int = 7
    
    # Кэширование
    cache_ttl_minutes: int = 30
    
    # Ключевые слова для анализа
    positive_keywords: List[str] = None
    negative_keywords: List[str] = None
    
    def __post_init__(self):
        """Инициализация ключевых слов по умолчанию"""
        if self.positive_keywords is None:
            self.positive_keywords = [
                'рост', 'прибыль', 'увеличивает', 'покупка', 'рекомендуют', 'лидер',
                'выше', 'сильный', 'успех', 'доход', 'дивиденды', 'превышение',
                'оптимизм', 'восстановление', 'прорыв', 'рекорд', 'улучшение'
            ]
        
        if self.negative_keywords is None:
            self.negative_keywords = [
                'падение', 'убыток', 'снижает', 'продажа', 'опасения', 'слабый',
                'ниже', 'сложности', 'проблемы', 'ухудшение', 'обвал', 'коррекция',
                'риски', 'неопределенность', 'просадка', 'дефицит', 'санкции'
            ]
    
    def to_dict(self) -> Dict:
        """Конвертация в словарь"""
        return {
            'thresholds': {
                'positive': self.positive_threshold,
                'negative': self.negative_threshold,
                'confidence_min': self.min_confidence,
                'filter_confidence': self.high_confidence
            },
            'trading': {
                'buy_negative_filter': self.filter_buy_on_negative,
                'sell_positive_filter': self.filter_sell_on_positive,
                'min_news_count': self.min_news_count
            },
            'cache_ttl_minutes': self.cache_ttl_minutes
        }