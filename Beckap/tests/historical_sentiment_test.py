# tests/historical_sentiment_test.py
"""
ТЕСТИРОВАНИЕ SENTIMENT-АНАЛИЗА НА ИСТОРИЧЕСКИХ ДАННЫХ
"""

import os
import sys
import pandas as pd
from datetime import datetime, timedelta

# Добавляем корневую директорию в путь
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.sentiment_analyzer import SentimentAnalyzer
from config.multi_timeframe_config import TINKOFF_TOKEN

def create_historical_test_cases():
    """Создание тестовых случаев для исторического бэктеста"""
    
    # Исторические даты с известными рыночными событиями
    test_cases = [
        {
            'date': '2024-01-01',
            'ticker': 'SBER', 
            'expected_sentiment': 'NEUTRAL',  # Начало года
            'description': 'Новогодние торги'
        },
        {
            'date': '2024-02-01', 
            'ticker': 'GAZP',
            'expected_sentiment': 'NEUTRAL',  # Зимний период
            'description': 'Зимний спрос'
        },
        {
            'date': '2024-03-01',
            'ticker': 'YNDX', 
            'expected_sentiment': 'NEUTRAL',
            'description': 'Весенняя сессия'
        }
    ]
    
    return test_cases

def run_historical_validation():
    """Запуск валидации на исторических данных"""
    
    analyzer = SentimentAnalyzer(TINKOFF_TOKEN)
    
    print("📊 ИСТОРИЧЕСКАЯ ВАЛИДАЦИЯ SENTIMENT-АНАЛИЗА")
    print("=" * 60)
    
    test_cases = create_historical_test_cases()
    results = []
    
    for test_case in test_cases:
        print(f"\n🔍 Тест: {test_case['ticker']} - {test_case['description']}")
        
        try:
            # Анализ сентимента
            result = analyzer.analyze_ticker(test_case['ticker'], days_back=7)
            
            # Сравнение с ожидаемым результатом
            is_correct = result['sentiment'] == test_case['expected_sentiment']
            
            results.append({
                'ticker': test_case['ticker'],
                'expected': test_case['expected_sentiment'],
                'actual': result['sentiment'],
                'score': result['score'],
                'confidence': result['confidence'],
                'news_count': result['news_count'],
                'is_correct': is_correct
            })
            
            status = "✅ ПРОЙДЕН" if is_correct else "❌ НЕ ПРОЙДЕН"
            print(f"   {status}: {result['sentiment']} (score: {result['score']:.3f})")
            print(f"   Новостей: {result['news_count']}, уверенность: {result['confidence']:.2f}")
            
        except Exception as e:
            print(f"   ❌ ОШИБКА: {e}")
            results.append({
                'ticker': test_case['ticker'],
                'error': str(e),
                'is_correct': False
            })
    
    # Статистика
    print(f"\n📈 РЕЗУЛЬТАТЫ ВАЛИДАЦИИ:")
    correct_count = sum(1 for r in results if r.get('is_correct', False))
    total_count = len(results)
    accuracy = (correct_count / total_count) * 100 if total_count > 0 else 0
    
    print(f"   Точность: {accuracy:.1f}% ({correct_count}/{total_count})")
    
    # Детальные результаты
    print(f"\n📋 ДЕТАЛЬНЫЕ РЕЗУЛЬТАТЫ:")
    for result in results:
        if 'error' in result:
            print(f"   {result['ticker']}: ❌ {result['error']}")
        else:
            print(f"   {result['ticker']}: {result['actual']} (ожидалось: {result['expected']})")
    
    return results

if __name__ == '__main__':
    run_historical_validation()