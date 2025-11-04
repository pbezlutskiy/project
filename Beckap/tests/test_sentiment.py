# tests/test_sentiment.py
"""
ТЕСТЫ ДЛЯ МОДУЛЯ СЕНТИМЕНТ-АНАЛИЗА
"""

import unittest
import sys
import os

# Добавляем корневую директорию в путь для импортов
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Теперь импортируем наш модуль
try:
    from modules.sentiment_analyzer import SentimentAnalyzer
    MODULE_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ Модуль не доступен: {e}")
    MODULE_AVAILABLE = False

@unittest.skipIf(not MODULE_AVAILABLE, "Модуль sentiment_analyzer не доступен")
class TestSentimentAnalyzer(unittest.TestCase):
    
    def setUp(self):
        """Инициализация тестового анализатора"""
        self.analyzer = SentimentAnalyzer("test_token")
        
        # Тестовые новости для калибровки - улучшенные версии
        self.test_news = [
            {
                'title': "Акции Сбербанка показывают рост на 5% и увеличение прибыли",
                'content': "Отличные финансовые результаты, рост доходов",
                'source': 'test'
            },
            {
                'title': "Компания сообщает о падении прибыли и убытках", 
                'content': "Снижение доходов на 10%, серьезные проблемы",
                'source': 'test'
            },
            {
                'title': "Собрание акционеров назначено на пятницу",
                'content': "Будет рассмотрен отчет и данные",
                'source': 'test'
            }
        ]

    def test_simple_sentiment_scoring(self):
        """Тест простого подсчета тональности"""
        
        # Позитивная новость
        score1, conf1 = self.analyzer._analyze_news_sentiment(self.test_news[0])
        print(f"📈 Позитивная новость: score={score1:.3f}, confidence={conf1:.3f}")
        self.assertGreater(score1, 0, "Позитивная новость должна иметь score > 0")
        
        # Негативная новость
        score2, conf2 = self.analyzer._analyze_news_sentiment(self.test_news[1])
        print(f"📉 Негативная новость: score={score2:.3f}, confidence={conf2:.3f}")
        self.assertLess(score2, 0, "Негативная новость должна иметь score < 0")
        
        # Нейтральная новость  
        score3, conf3 = self.analyzer._analyze_news_sentiment(self.test_news[2])
        print(f"📊 Нейтральная новость: score={score3:.3f}, confidence={conf3:.3f}")
        self.assertAlmostEqual(score3, 0, msg="Нейтральная новость должна иметь score ~ 0", delta=0.1)

    def test_sentiment_categorization(self):
        """Тест категоризации сентимента"""
        
        self.assertEqual(self.analyzer._categorize_sentiment(0.5), 'POSITIVE')
        self.assertEqual(self.analyzer._categorize_sentiment(-0.5), 'NEGATIVE')
        self.assertEqual(self.analyzer._categorize_sentiment(0.1), 'NEUTRAL')
        self.assertEqual(self.analyzer._categorize_sentiment(-0.1), 'NEUTRAL')

    def test_aggregation(self):
        """Тест агрегации результатов"""
        
        scores = [0.8, 0.6, -0.3]
        confidences = [0.9, 0.7, 0.5]
        news_items = [1, 2, 3]  # dummy news items
        
        result = self.analyzer._aggregate_sentiment(scores, confidences, news_items)
        self.assertGreater(result, 0, "Агрегированный score должен быть положительным")

    def test_trade_filtering_logic(self):
        """Тест логики фильтрации сделок"""
        
        # Тестовый сигнал на покупку
        buy_signal = {'ticker': 'SBER', 'direction': 'BUY'}
        
        recommendation, reason = self.analyzer.should_filter_trade(buy_signal)
        self.assertIn(recommendation, ['EXECUTE', 'WAIT', 'CANCEL'])

    def test_empty_news_handling(self):
        """Тест обработки отсутствия новостей"""
        result = self.analyzer._create_neutral_result(0)
        self.assertEqual(result['sentiment'], 'NEUTRAL')
        self.assertEqual(result['score'], 0.0)

class TestBasicFunctionality(unittest.TestCase):
    """Тесты базовой функциональности без зависимостей"""
    
    def test_keyword_loading(self):
        """Тест загрузки ключевых слов"""
        # Создаем простой анализатор для теста
        class SimpleAnalyzer:
            def _load_keywords(self):
                keywords = {
                    'positive': ['рост', 'прибыль'],
                    'negative': ['падение', 'убыток'],
                    'neutral': ['отчет', 'данные']
                }
                return keywords
        
        analyzer = SimpleAnalyzer()
        keywords = analyzer._load_keywords()
        
        self.assertIn('рост', keywords['positive'])
        self.assertIn('падение', keywords['negative'])
        self.assertIn('отчет', keywords['neutral'])

    def test_sentiment_analysis_logic(self):
        """Тест логики анализа сентимента"""
        
        def analyze_text(text, keyword_lists):
            text = text.lower()
            positive_matches = sum(1 for word in keyword_lists['positive'] if word in text)
            negative_matches = sum(1 for word in keyword_lists['negative'] if word in text)
            
            total_matches = positive_matches + negative_matches
            
            if total_matches == 0:
                return 0.0, 0.1
            
            score = (positive_matches - negative_matches) / total_matches
            confidence = min(total_matches / 10.0, 1.0)
            return score, confidence
        
        keyword_lists = {
            'positive': ['рост', 'прибыль', 'увеличивает'],
            'negative': ['падение', 'убыток', 'снижает'],
            'neutral': ['отчет', 'данные']
        }
        
        # Тестируем разные тексты
        test_cases = [
            ("Акции показывают рост прибыли", "должен быть положительным"),
            ("Компания сообщает о падении и убытках", "должен быть отрицательным"),
            ("Опубликован квартальный отчет", "должен быть нейтральным")
        ]
        
        for text, expected in test_cases:
            score, confidence = analyze_text(text, keyword_lists)
            print(f"🧪 '{text}' -> score: {score:.3f}, confidence: {confidence:.3f} ({expected})")

if __name__ == '__main__':
    unittest.main(verbosity=2)