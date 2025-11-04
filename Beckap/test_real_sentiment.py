# test_real_sentiment.py
"""
ТЕСТИРОВАНИЕ РЕАЛЬНОГО SENTIMENT-АНАЛИЗА
"""

import os
from datetime import datetime
from dotenv import load_dotenv
from sentiment_real_data import RealDataSentimentAnalyzer

load_dotenv()

def test_historical_performance():
    """Тест производительности на исторических данных"""
    token = os.getenv('TINKOFF_SANDBOX_TOKEN')
    
    if not token:
        print("❌ Токен не найден")
        return
    
    analyzer = RealDataSentimentAnalyzer(token)
    
    print("📊 ТЕСТ НА ИСТОРИЧЕСКИХ ДАННЫХ")
    print("=" * 50)
    
    # Тестовые периоды
    test_cases = [
        {'ticker': 'SBER', 'days': 30, 'description': 'Месячный анализ'},
        {'ticker': 'GAZP', 'days': 14, 'description': 'Двухнедельный анализ'},
        {'ticker': 'LKOH', 'days': 7, 'description': 'Недельный анализ'},
    ]
    
    for test in test_cases:
        print(f"\n🧪 {test['description']}: {test['ticker']} ({test['days']} дней)")
        
        import time
        start_time = time.time()
        
        result = analyzer.analyze_ticker_sentiment(test['ticker'], test['days'])
        
        end_time = time.time()
        execution_time = end_time - start_time
        
        print(f"   ⏱️  Время выполнения: {execution_time:.2f} сек")
        print(f"   🎯 Результат: {result['sentiment']} (score: {result['score']:.3f})")
        print(f"   💯 Confidence: {result['confidence']:.2f}")
        
        if 'data_points' in result:
            data = result['data_points']
            print(f"   📈 Детали: price_score={data.get('price_score', 0):.3f}, "
                  f"volume_score={data.get('volume_score', 0):.3f}")

def real_time_monitoring():
    """Режим реального мониторинга"""
    token = os.getenv('TINKOFF_SANDBOX_TOKEN')
    analyzer = RealDataSentimentAnalyzer(token)
    
    print("📡 РЕАЛЬНЫЙ МОНИТОРИНГ SENTIMENT")
    print("=" * 50)
    print("Для остановки нажмите Ctrl+C")
    print("-" * 50)
    
    import time
    iteration = 0
    
    try:
        while True:
            iteration += 1
            current_time = datetime.now().strftime("%H:%M:%S")
            print(f"\n🔄 Итерация {iteration} - {current_time}")
            
            # Быстрый анализ ключевых тикеров
            quick_tickers = ['SBER', 'GAZP', 'YDEX']
            
            for ticker in quick_tickers:
                result = analyzer.analyze_ticker_sentiment(ticker, days_back=3)
                print(f"   {ticker}: {result['sentiment']} (score: {result['score']:.3f})")
            
            print("💤 Ожидание 10 минут...")
            time.sleep(600)  # 10 минут
            
    except KeyboardInterrupt:
        print("\n🛑 Мониторинг остановлен")

if __name__ == '__main__':
    print("🎯 ВЫБЕРИТЕ РЕЖИМ ТЕСТИРОВАНИЯ:")
    print("1. 📊 Тест производительности")
    print("2. 📡 Режим мониторинга")
    
    choice = input("Ваш выбор (1 или 2): ")
    
    if choice == '1':
        test_historical_performance()
    elif choice == '2':
        real_time_monitoring()
    else:
        print("❌ Неверный выбор")