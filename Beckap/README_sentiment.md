# МОДУЛЬ СЕНТИМЕНТ-АНАЛИЗА ДЛЯ ТОРГОВОГО БОТА

## 📋 ОПИСАНИЕ

Модуль анализа рыночных настроений для интеграции с торговым ботом Тинькофф. Анализирует новости и предоставляет рекомендации по фильтрации сделок.

## 🚀 БЫСТРЫЙ СТАРТ

```python
from modules.sentiment_analyzer import SentimentAnalyzer

# Инициализация
analyzer = SentimentAnalyzer(TINKOFF_TOKEN)

# Анализ тикера
result = analyzer.analyze_ticker('SBER')
# {'sentiment': 'POSITIVE', 'score': 0.75, 'confidence': 0.8, 'news_count': 5}

# Рыночный настрой
market_mood = analyzer.get_market_sentiment()

# Фильтрация сделок
recommendation, reason = analyzer.should_filter_trade({
    'ticker': 'SBER', 
    'direction': 'BUY'
})