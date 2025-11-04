# examples/integration_with_bot.py
"""
ПРИМЕР ИНТЕГРАЦИИ С ВАШИМ СУЩЕСТВУЮЩИМ ТОРГОВЫМ БОТОМ
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.sentiment_analyzer import SentimentAnalyzer
from config.multi_timeframe_config import TINKOFF_TOKEN  # Используем ваш существующий конфиг

class SentimentEnhancedBot:
    """
    Класс для расширения вашего бота сентимент-анализом
    """
    
    def __init__(self):
        # Инициализация анализатора сентимента
        self.sentiment_analyzer = SentimentAnalyzer(TINKOFF_TOKEN)
        
        # Статистика использования
        self.stats = {
            'total_signals': 0,
            'filtered_signals': 0,
            'executed_signals': 0
        }
    
    def enhanced_trade_signal_handler(self, original_signal_handler):
        """
        Обертка для вашего обработчика торговых сигналов
        
        Args:
            original_signal_handler: Ваша существующая функция обработки сигналов
            
        Returns:
            Новая функция с фильтрацией по сентименту
        """
        def wrapper(trade_signal):
            self.stats['total_signals'] += 1
            
            print(f"\n🎯 ПОЛУЧЕН СИГНАЛ: {trade_signal['ticker']} {trade_signal['direction']}")
            
            # Анализ сентимента
            recommendation, reason = self.sentiment_analyzer.should_filter_trade(trade_signal)
            
            print(f"📊 SENTIMENT: {recommendation} - {reason}")
            
            if recommendation == 'EXECUTE':
                self.stats['executed_signals'] += 1
                # Передаем сигнал в оригинальный обработчик
                return original_signal_handler(trade_signal)
            else:
                self.stats['filtered_signals'] += 1
                print(f"⏸️  СИГНАЛ ОТФИЛЬТРОВАН: {reason}")
                return None
        
        return wrapper
    
    def get_market_overview(self):
        """Получить обзор рыночного настроения"""
        print("\n🌐 ОБЗОР РЫНОЧНОГО НАСТРОЕНИЯ:")
        print("-" * 40)
        
        market_sentiment = self.sentiment_analyzer.get_market_sentiment()
        
        print(f"📈 Общий настрой: {market_sentiment['sentiment']}")
        print(f"📊 Score: {market_sentiment['score']:.3f}")
        print(f"🎯 Confidence: {market_sentiment['confidence']:.2f}")
        print(f"📈 Trend: {market_sentiment['trend']}")
        print(f"🔍 Проанализировано тикеров: {market_sentiment['analyzed_tickers']}")
        
        return market_sentiment
    
    def print_stats(self):
        """Вывод статистики"""
        print(f"\n📈 СТАТИСТИКА ИСПОЛЬЗОВАНИЯ:")
        print(f"   Всего сигналов: {self.stats['total_signals']}")
        print(f"   Выполнено: {self.stats['executed_signals']}")
        print(f"   Отфильтровано: {self.stats['filtered_signals']}")
        
        if self.stats['total_signals'] > 0:
            filter_rate = (self.stats['filtered_signals'] / self.stats['total_signals']) * 100
            print(f"   Процент фильтрации: {filter_rate:.1f}%")

# Пример использования с вашим ботом
def demo_integration():
    """Демонстрация интеграции с вашим ботом"""
    
    print("🚀 ИНТЕГРАЦИЯ SENTIMENT АНАЛИЗАТОРА С ТОРГОВЫМ БОТОМ")
    print("=" * 60)
    
    # Создаем расширенный бот
    enhanced_bot = SentimentEnhancedBot()
    
    # Ваш существующий обработчик сигналов (пример)
    def original_trade_handler(trade_signal):
        """Ваш оригинальный обработчик торговых сигналов"""
        print(f"✅ ВЫПОЛНЕНИЕ СДЕЛКИ: {trade_signal['ticker']} {trade_signal['direction']}")
        return f"Сделка выполнена: {trade_signal}"
    
    # Создаем обертку с фильтрацией по сентименту
    enhanced_handler = enhanced_bot.enhanced_trade_signal_handler(original_trade_handler)
    
    # Тестовые сигналы
    test_signals = [
        {'ticker': 'SBER', 'direction': 'BUY', 'price': 300.0, 'volume': 10},
        {'ticker': 'GAZP', 'direction': 'SELL', 'price': 180.0, 'volume': 5},
        {'ticker': 'LKOH', 'direction': 'BUY', 'price': 7500.0, 'volume': 2}
    ]
    
    print("\n🧪 ТЕСТИРОВАНИЕ ИНТЕГРАЦИИ:")
    print("-" * 50)
    
    # Обрабатываем тестовые сигналы
    for signal in test_signals:
        result = enhanced_handler(signal)
        if result:
            print(f"📋 Результат: {result}")
        print("-" * 30)
    
    # Показываем статистику
    enhanced_bot.print_stats()
    
    # Показываем обзор рынка
    enhanced_bot.get_market_overview()

if __name__ == '__main__':
    demo_integration()