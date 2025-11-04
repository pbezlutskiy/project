# examples/basic_integration.py
"""
ПРОСТОЙ ПРИМЕР ИНТЕГРАЦИИ С ТОРГОВЫМ БОТОМ
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.sentiment_analyzer import SentimentAnalyzer

def create_sentiment_filter():
    """
    Создает фильтр сентимента для интеграции с торговым ботом
    """
    
    # Замените на ваш реальный токен Тинькофф
    TINKOFF_TOKEN = "your_tinkoff_token_here"
    
    # Инициализация анализатора
    sentiment_analyzer = SentimentAnalyzer(TINKOFF_TOKEN)
    
    def filter_trade_signal(trade_signal):
        """
        Фильтрует торговые сигналы на основе сентимента
        
        Args:
            trade_signal: Словарь с торговым сигналом
                Пример: {'ticker': 'SBER', 'direction': 'BUY', 'price': 300.0}
                
        Returns:
            tuple: (should_execute, reason)
        """
        print(f"\n🎯 Обработка сигнала: {trade_signal}")
        
        # Анализ сентимента
        recommendation, reason = sentiment_analyzer.should_filter_trade(trade_signal)
        
        print(f"📊 Sentiment рекомендация: {recommendation}")
        print(f"📝 Причина: {reason}")
        
        # Возвращаем решение
        if recommendation == 'EXECUTE':
            return True, reason
        else:
            return False, reason
    
    return filter_trade_signal

def main():
    """Демонстрация работы фильтра сентимента"""
    
    print("🚀 ДЕМОНСТРАЦИЯ ИНТЕГРАЦИИ SENTIMENT АНАЛИЗАТОРА")
    print("=" * 60)
    
    # Создаем фильтр
    sentiment_filter = create_sentiment_filter()
    
    # Тестовые торговые сигналы
    test_signals = [
        {'ticker': 'SBER', 'direction': 'BUY', 'price': 300.0},
        {'ticker': 'GAZP', 'direction': 'SELL', 'price': 180.0},
        {'ticker': 'YNDX', 'direction': 'BUY', 'price': 2500.0}
    ]
    
    print("\n🧪 ТЕСТИРОВАНИЕ ФИЛЬТРА СЕНТИМЕНТА:")
    print("-" * 50)
    
    for signal in test_signals:
        should_execute, reason = sentiment_filter(signal)
        
        if should_execute:
            print(f"✅ ВЫПОЛНИТЬ: {signal['ticker']} {signal['direction']}")
        else:
            print(f"⏸️  ОТЛОЖИТЬ: {signal['ticker']} {signal['direction']}")
        
        print(f"   📋 Причина: {reason}")
        print("-" * 30)

if __name__ == '__main__':
    main()