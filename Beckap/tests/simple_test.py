# tests/simple_test.py
"""
ПРОСТОЙ ТЕСТ ДЛЯ ПРОВЕРКИ СИНТАКСИСА
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def test_basic_syntax():
    """Простой тест синтаксиса без зависимостей"""
    print("🧪 Тест базового синтаксиса...")
    
    # Тест ключевых слов
    keywords = {
        'positive': ['рост', 'прибыль'],
        'negative': ['падение', 'убыток'], 
        'neutral': ['отчет', 'данные']
    }
    
    # Тест анализа текста
    def simple_analyze(text, keyword_lists):
        text = text.lower()
        positive = sum(1 for word in keyword_lists['positive'] if word in text)
        negative = sum(1 for word in keyword_lists['negative'] if word in text)
        
        total = positive + negative
        if total == 0:
            return 0.0, 0.1
        
        score = (positive - negative) / total
        confidence = min(total / 5.0, 1.0)
        return score, confidence
    
    # Тестовые тексты
    test_texts = [
        "Акции показывают рост прибыли",
        "Компания сообщает о падении доходов", 
        "Опубликован квартальный отчет"
    ]
    
    for text in test_texts:
        score, confidence = simple_analyze(text, keywords)
        print(f"📝 '{text}' -> score: {score:.2f}, confidence: {confidence:.2f}")
    
    print("✅ Базовый синтаксис работает корректно!")

if __name__ == '__main__':
    test_basic_syntax()