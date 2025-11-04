# examples/quick_test.py
"""
БЫСТРЫЙ ТЕСТ МОДУЛЯ СЕНТИМЕНТ-АНАЛИЗА
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.sentiment_analyzer import SentimentAnalyzer

def quick_test():
    """Быстрый тест функциональности"""
    print("🚀 БЫСТРЫЙ ТЕСТ SENTIMENT ANALYZER")
    print("=" * 50)
    
    # Используем тестовый токен (замените на реальный)
    analyzer = SentimentAnalyzer("your_tinkoff_token_here")
    
    # Тестовые тикеры
    test_tickers = ['SBER', 'GAZP', 'YNDX']
    
    for ticker in test_tickers:
        print(f"\n🔍 Анализ {ticker}:")
        try:
            result = analyzer.analyze_ticker(ticker, days_back=1)
            print(f"   Sentiment: {result['sentiment']}")
            print(f"   Score: {result['score']:.3f}")
            print(f"   Confidence: {result['confidence']:.2f}")
            print(f"   News Count: {result['news_count']}")
        except Exception as e:
            print(f"   ❌ Ошибка: {e}")
    
    # Тест рыночного настроения
    print(f"\n🌐 Рыночный настрой:")
    market_sentiment = analyzer.get_market_sentiment()
    print(f"   Общий sentiment: {market_sentiment['sentiment']}")
    print(f"   Score: {market_sentiment['score']:.3f}")
    print(f"   Trend: {market_sentiment['trend']}")
    
    # Тест фильтрации сделок
    print(f"\n🎯 Тест фильтрации сделок:")
    test_signals = [
        {'ticker': 'SBER', 'direction': 'BUY'},
        {'ticker': 'GAZP', 'direction': 'SELL'}
    ]
    
    for signal in test_signals:
        recommendation, reason = analyzer.should_filter_trade(signal)
        print(f"   {signal['ticker']} {signal['direction']}: {recommendation} - {reason}")

if __name__ == '__main__':
    quick_test()