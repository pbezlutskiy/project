# examples/integration_with_existing_bot.py
"""
ПРИМЕР ИНТЕГРАЦИИ С ВАШИМ СУЩЕСТВУЮЩИМ БОТОМ
Использует ваш реальный токен из .env файла
"""

import os
import sys
from dotenv import load_dotenv

# Загружаем переменные окружения из вашего .env файла
load_dotenv()

# Добавляем пути для импорта
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.sentiment_integration import SentimentIntegration

def demo_integration():
    """
    Демонстрация интеграции сентимент-анализа с вашим ботом
    """
    
    # Получаем токен из вашего .env файла
    TINKOFF_TOKEN = os.getenv('TINKOFF_SANDBOX_TOKEN')
    
    if not TINKOFF_TOKEN:
        print("❌ Токен Tinkoff не найден в .env файле")
        return
    
    print("🚀 ИНТЕГРАЦИЯ SENTIMENT-АНАЛИЗА С ВАШИМ БОТОМ")
    print("=" * 60)
    print(f"🔐 Используется токен: {TINKOFF_TOKEN[:10]}...")
    print("🌐 Режим: Sandbox (песочница)")
    print("=" * 60)
    
    # Инициализация интеграции
    sentiment_integration = SentimentIntegration(TINKOFF_TOKEN)
    
    # Демонстрация работы
    
    # 1. Анализ рыночного настроения
    print("\n1. 📊 АНАЛИЗ РЫНОЧНОГО НАСТРОЕНИЯ")
    market_overview = sentiment_integration.get_market_overview()
    
    # 2. Анализ конкретных тикеров
    print("\n2. 🔍 АНАЛИЗ КОНКРЕТНЫХ ТИКЕРОВ")
    test_tickers = ['SBER', 'GAZP', 'YNDX']
    
    for ticker in test_tickers:
        sentiment_integration.analyze_specific_ticker(ticker)
    
    # 3. Демонстрация фильтрации торговых сигналов
    print("\n3. 🎯 ДЕМОНСТРАЦИЯ ФИЛЬТРАЦИИ СИГНАЛОВ")
    
    # Ваш оригинальный обработчик сигналов (пример)
    def original_trade_handler(trade_signal):
        """Ваш оригинальный обработчик торговых сигналов"""
        print(f"   ✅ ВЫПОЛНЕНИЕ СДЕЛКИ: {trade_signal['ticker']} {trade_signal['direction']}")
        return f"Сделка выполнена: {trade_signal}"
    
    # Создаем обертку с фильтрацией по сентименту
    enhanced_handler = sentiment_integration.create_sentiment_filter(original_trade_handler)
    
    # Тестовые торговые сигналы (в формате вашего бота)
    test_signals = [
        {'ticker': 'SBER', 'direction': 'BUY', 'price': 300.0, 'volume': 10},
        {'ticker': 'GAZP', 'direction': 'SELL', 'price': 180.0, 'volume': 5},
        {'ticker': 'YNDX', 'direction': 'BUY', 'price': 2500.0, 'volume': 2},
    ]
    
    print("\n   🧪 ТЕСТИРОВАНИЕ ФИЛЬТРАЦИИ:")
    print("   " + "-" * 50)
    
    for signal in test_signals:
        result = enhanced_handler(signal)
        if result:
            print(f"   📋 Результат: {result}")
        print("   " + "-" * 30)
    
    # 4. Показываем статистику
    print("\n4. 📈 СТАТИСТИКА РАБОТЫ")
    sentiment_integration.print_stats()
    
    # 5. Демонстрация управления фильтром
    print("\n5. ⚙️  УПРАВЛЕНИЕ ФИЛЬТРОМ")
    sentiment_integration.disable_filter()
    print("   🔄 Тестирование с отключенным фильтром...")
    
    test_signal = {'ticker': 'SBER', 'direction': 'BUY', 'price': 300.0}
    result = enhanced_handler(test_signal)
    print(f"   📋 Результат: {result}")
    
    sentiment_integration.enable_filter()
    
    print("\n🎉 ИНТЕГРАЦИЯ ГОТОВА К ИСПОЛЬЗОВАНИЮ!")
    print("💡 Добавьте sentiment_integration.create_sentiment_filter() к вашему обработчику сигналов")

if __name__ == '__main__':
    demo_integration()