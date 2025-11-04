# config/sentiment_config.py
"""
КОНФИГУРАЦИЯ МОДУЛЯ СЕНТИМЕНТ-АНАЛИЗА ДЛЯ ИНТЕГРАЦИИ С БОТОМ
"""

# Пороги для фильтрации сделок (можно настроить под вашу стратегию)
SENTIMENT_THRESHOLDS = {
    # Пороги категоризации сентимента
    'positive_threshold': 0.2,
    'negative_threshold': -0.2,
    
    # Пороги уверенности для фильтрации
    'min_confidence': 0.6,
    'high_confidence': 0.7,
    
    # Настройки фильтрации сделок
    'filter_buy_on_negative': 0.7,    # Отменять BUY при негативе с уверенностью > 0.7
    'filter_sell_on_positive': 0.7,   # Отменять SELL при позитиве с уверенностью > 0.7
    
    # Настройки новостей
    'min_news_count': 1,
    'default_days_back': 7,
}

# Ключевые тикеры для анализа рыночного настроения (из вашего бота)
MARKET_TICKERS = ['SBER', 'GAZP', 'LKOH', 'ROSN', 'VTBR', 'YNDX']

# Настройки интеграции с вашим ботом
INTEGRATION_SETTINGS = {
    'enable_sentiment_filter': True,
    'log_decisions': True,
    'cache_results': True,
    'cache_ttl_minutes': 30,
}

# Дополнительные источники новостей (можно добавить позже)
NEWS_SOURCES = {
    'tinkoff': True,
    'moex': False,  # Можно включить позже
    'rss': False,   # Можно добавить RSS источники
}