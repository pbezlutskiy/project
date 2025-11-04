# demo_sentiment_real.py
"""
ДЕМО СЕНТИМЕНТ-АНАЛИЗА С РЕАЛЬНЫМ ТОКЕНОМ TINKOFF
"""

import os
import sys
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Добавляем пути для импорта
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.sentiment_analyzer import SentimentAnalyzer

def real_demo():
    """Демонстрация с реальным Tinkoff API"""
    
    # Получаем токен из .env
    TINKOFF_TOKEN = os.getenv('TINKOFF_SANDBOX_TOKEN')
    
    if not TINKOFF_TOKEN:
        print("❌ Токен Tinkoff не найден в .env файле")
        return
    
    print("🎯 ДЕМО СЕНТИМЕНТ-АНАЛИЗА С РЕАЛЬНЫМ TINKOFF API")
    print("=" * 60)
    print(f"🔐 Используется рабочий токен")
    print("🌐 Режим: Sandbox (песочница)")
    print("=" * 60)
    
    try:
        # Инициализируем анализатор с реальным токеном
        analyzer = SentimentAnalyzer(TINKOFF_TOKEN, is_sandbox=True)
        
        # Тестируем анализ тикеров
        test_tickers = ['SBER', 'GAZP', 'YNDX']
        
        print("\n🔍 АНАЛИЗ ТИКЕРОВ:")
        print("-" * 40)
        
        for ticker in test_tickers:
            print(f"\n📊 {ticker}:")
            result = analyzer.analyze_ticker(ticker, days_back=3)
            
            print(f"   Sentiment: {result['sentiment']}")
            print(f"   Score: {result['score']:.3f}")
            print(f"   Confidence: {result['confidence']:.2f}")
            print(f"   News Count: {result['news_count']}")
        
        # Тестируем рыночный настрой
        print(f"\n🌐 РЫНОЧНЫЙ НАСТРОЙ:")
        print("-" * 40)
        
        market = analyzer.get_market_sentiment()
        print(f"   Общий: {market['sentiment']}")
        print(f"   Score: {market['score']:.3f}")
        print(f"   Confidence: {market['confidence']:.2f}")
        print(f"   Trend: {market['trend']}")
        print(f"   Проанализировано: {market['analyzed_tickers']} тикеров")
        
        # Тестируем фильтрацию сделок
        print(f"\n🎯 ТЕСТ ФИЛЬТРАЦИИ СДЕЛОК:")
        print("-" * 40)
        
        test_signals = [
            {'ticker': 'SBER', 'direction': 'BUY'},
            {'ticker': 'GAZP', 'direction': 'SELL'},
            {'ticker': 'YNDX', 'direction': 'BUY'},
        ]
        
        for signal in test_signals:
            recommendation, reason = analyzer.should_filter_trade(signal)
            print(f"   {signal['ticker']} {signal['direction']}:")
            print(f"      Рекомендация: {recommendation.value}")
            print(f"      Причина: {reason}")
        
        print(f"\n✅ ДЕМО ЗАВЕРШЕНО УСПЕШНО!")
        
    except Exception as e:
        print(f"❌ Ошибка в демо: {e}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    real_demo()