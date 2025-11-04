# examples/simple_sentiment_demo.py
"""
ПРОСТОЙ ПРИМЕР ИСПОЛЬЗОВАНИЯ СЕНТИМЕНТ-АНАЛИЗАТОРА
"""

import os
import sys
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Добавляем пути для импорта
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.sentiment_analyzer import SentimentAnalyzer, SentimentConfig

def simple_demo():
    """Простая демонстрация работы анализатора"""
    
    # Получаем токен из .env
    TINKOFF_TOKEN = os.getenv('TINKOFF_SANDBOX_TOKEN')
    
    if not TINKOFF_TOKEN:
        print("❌ Токен Tinkoff не найден в .env файле")
        return
    
    print("🎯 ПРОСТАЯ ДЕМОНСТРАЦИЯ SENTIMENT-АНАЛИЗАТОРА")
    print("=" * 50)
    
    # Создаем конфигурацию
    config = SentimentConfig(
        positive_threshold=0.2,
        negative_threshold=-0.2,
        min_confidence=0.6
    )
    
    # Инициализируем анализатор
    analyzer = SentimentAnalyzer(TINKOFF_TOKEN, config.to_dict())
    
    # Тестируем анализ тикеров
    test_tickers = ['SBER', 'GAZP', 'YNDX']
    
    for ticker in test_tickers:
        print(f"\n🔍 Анализ {ticker}:")
        result = analyzer.analyze_ticker(ticker)
        
        print(f"   📊 Sentiment: {result['sentiment']}")
        print(f"   💯 Score: {result['score']:.3f}")
        print(f"   🎯 Confidence: {result['confidence']:.2f}")
        print(f"   📰 Новостей: {result['news_count']}")
    
    # Тестируем рыночный настрой
    print(f"\n🌐 Рыночный настрой:")
    market = analyzer.get_market_sentiment()
    print(f"   📈 {market['sentiment']} (score: {market['score']:.3f})")
    print(f"   📊 Confidence: {market['confidence']:.2f}")
    print(f"   📈 Trend: {market['trend']}")
    
    # Тестируем фильтрацию сделок
    print(f"\n🎯 Тест фильтрации:")
    test_signals = [
        {'ticker': 'SBER', 'direction': 'BUY'},
        {'ticker': 'GAZP', 'direction': 'SELL'},
    ]
    
    for signal in test_signals:
        recommendation, reason = analyzer.should_filter_trade(signal)
        print(f"   {signal['ticker']} {signal['direction']}: {recommendation.value} - {reason}")

if __name__ == '__main__':
    simple_demo()