# examples/integration_example.py
"""
ПРИМЕР ИНТЕГРАЦИИ С СУЩЕСТВУЮЩИМ БОТОМ
"""

from modules.sentiment_analyzer import SentimentAnalyzer
from config.multi_timeframe_config import TINKOFF_TOKEN

def create_sentiment_integrated_bot():
    """Создание бота с интегрированным сентимент-анализом"""
    
    # Инициализация анализатора
    sentiment_analyzer = SentimentAnalyzer(TINKOFF_TOKEN)
    
    print("✅ Sentiment Analyzer интегрирован в торгового бота")
    
    # Пример использования в торговой логике
    def enhanced_trade_signal_handler(trade_signal):
        """Обработчик сигналов с фильтрацией по сентименту"""
        
        # Анализ сентимента
        recommendation, reason = sentiment_analyzer.should_filter_trade(trade_signal)
        
        print(f"🎯 Сигнал: {trade_signal['ticker']} {trade_signal['direction']}")
        print(f"📊 Sentiment рекомендация: {recommendation} - {reason}")
        
        if recommendation == 'EXECUTE':
            # Выполнить сделку
            return True
        elif recommendation == 'WAIT':
            # Отложить сделку
            return False
        else:  # CANCEL
            # Отменить сделку
            return False
    
    return enhanced_trade_signal_handler

# Пример использования
if __name__ == '__main__':
    handler = create_sentiment_integrated_bot()
    
    # Тестовый сигнал
    test_signal = {
        'ticker': 'SBER',
        'direction': 'BUY',
        'price': 300.0,
        'volume': 10
    }
    
    result = handler(test_signal)
    print(f"📋 Результат обработки: {'EXECUTE' if result else 'SKIP'}")