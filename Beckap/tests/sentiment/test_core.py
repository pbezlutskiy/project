# tests/sentiment/test_core.py
"""
ТЕСТЫ ОСНОВНОГО МОДУЛЯ СЕНТИМЕНТ-АНАЛИЗА - УПРОЩЕННАЯ ВЕРСИЯ
Без моков, тестируем только логику
"""

import unittest
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from modules.sentiment_analyzer.core import Sentiment, TradeRecommendation, KeywordAnalyzer

class TestKeywordAnalyzer(unittest.TestCase):
    """Тесты анализатора ключевых слов"""
    
    def setUp(self):
        self.analyzer = KeywordAnalyzer()
    
    def test_positive_news_analysis(self):
        """Тест анализа позитивной новости"""
        news = {
            'title': "Компания показывает рост прибыли и увеличение доходов",
            'content': "Отличные финансовые результаты"
        }
        
        score, confidence = self.analyzer.analyze(news)
        
        # Позитивная новость должна иметь положительный score
        self.assertGreater(score, 0)
        self.assertGreater(confidence, 0)
    
    def test_negative_news_analysis(self):
        """Тест анализа негативной новости"""
        news = {
            'title': "Компания сообщает о падении и убытках",
            'content': "Снижение доходов и проблемы"
        }
        
        score, confidence = self.analyzer.analyze(news)
        
        # Негативная новость должна иметь отрицательный score
        self.assertLess(score, 0)
        self.assertGreater(confidence, 0)
    
    def test_neutral_news_analysis(self):
        """Тест анализа нейтральной новости"""
        news = {
            'title': "Опубликован квартальный отчет",
            'content': "Компания предоставила данные"
        }
        
        score, confidence = self.analyzer.analyze(news)
        
        # Нейтральная новость должна иметь score близкий к 0
        self.assertAlmostEqual(score, 0, delta=0.1)
    
    def test_empty_text_analysis(self):
        """Тест анализа пустого текста"""
        news = {
            'title': "",
            'content': ""
        }
        
        score, confidence = self.analyzer.analyze(news)
        
        # Пустой текст должен возвращать 0 score и низкую confidence
        self.assertEqual(score, 0)
        self.assertEqual(confidence, 0.1)

class TestSentimentCategorization(unittest.TestCase):
    """Тесты категоризации сентимента"""
    
    def test_positive_categorization(self):
        """Тест категоризации позитивного сентимента"""
        from modules.sentiment_analyzer.core import SentimentAnalyzer
        
        analyzer = SentimentAnalyzer("test_token")
        
        # Score > 0.2 должен быть POSITIVE
        sentiment = analyzer._categorize_sentiment(0.5)
        self.assertEqual(sentiment, Sentiment.POSITIVE)
        
        sentiment = analyzer._categorize_sentiment(0.3)
        self.assertEqual(sentiment, Sentiment.POSITIVE)
    
    def test_negative_categorization(self):
        """Тест категоризации негативного сентимента"""
        from modules.sentiment_analyzer.core import SentimentAnalyzer
        
        analyzer = SentimentAnalyzer("test_token")
        
        # Score < -0.2 должен быть NEGATIVE
        sentiment = analyzer._categorize_sentiment(-0.5)
        self.assertEqual(sentiment, Sentiment.NEGATIVE)
        
        sentiment = analyzer._categorize_sentiment(-0.3)
        self.assertEqual(sentiment, Sentiment.NEGATIVE)
    
    def test_neutral_categorization(self):
        """Тест категоризации нейтрального сентимента"""
        from modules.sentiment_analyzer.core import SentimentAnalyzer
        
        analyzer = SentimentAnalyzer("test_token")
        
        # Score между -0.2 и 0.2 должен быть NEUTRAL
        sentiment = analyzer._categorize_sentiment(0.1)
        self.assertEqual(sentiment, Sentiment.NEUTRAL)
        
        sentiment = analyzer._categorize_sentiment(-0.1)
        self.assertEqual(sentiment, Sentiment.NEUTRAL)
        
        sentiment = analyzer._categorize_sentiment(0.0)
        self.assertEqual(sentiment, Sentiment.NEUTRAL)

class TestTradeFilteringLogic(unittest.TestCase):
    """Тесты логики фильтрации сделок"""
    
    def test_buy_signal_filtering(self):
        """Тест фильтрации сигналов на покупку"""
        from modules.sentiment_analyzer.core import SentimentAnalyzer
        
        analyzer = SentimentAnalyzer("test_token")
        
        # Тестовые данные
        negative_sentiment = {'sentiment': 'NEGATIVE', 'score': -0.5, 'confidence': 0.8}
        positive_sentiment = {'sentiment': 'POSITIVE', 'score': 0.5, 'confidence': 0.8}
        neutral_sentiment = {'sentiment': 'NEUTRAL', 'score': 0.0, 'confidence': 0.8}
        
        # BUY с негативным сентиментом и высокой уверенностью = WAIT
        recommendation, reason = analyzer._filter_buy_signal(negative_sentiment, "SBER")
        self.assertEqual(recommendation, TradeRecommendation.WAIT)
        self.assertIn("Negative sentiment", reason)
        
        # BUY с позитивным сентиментом = EXECUTE
        recommendation, reason = analyzer._filter_buy_signal(positive_sentiment, "SBER")
        self.assertEqual(recommendation, TradeRecommendation.EXECUTE)
        
        # BUY с нейтральным сентиментом = EXECUTE
        recommendation, reason = analyzer._filter_buy_signal(neutral_sentiment, "SBER")
        self.assertEqual(recommendation, TradeRecommendation.EXECUTE)
    
    def test_sell_signal_filtering(self):
        """Тест фильтрации сигналов на продажу"""
        from modules.sentiment_analyzer.core import SentimentAnalyzer
        
        analyzer = SentimentAnalyzer("test_token")
        
        # Тестовые данные
        positive_sentiment = {'sentiment': 'POSITIVE', 'score': 0.5, 'confidence': 0.8}
        negative_sentiment = {'sentiment': 'NEGATIVE', 'score': -0.5, 'confidence': 0.8}
        neutral_sentiment = {'sentiment': 'NEUTRAL', 'score': 0.0, 'confidence': 0.8}
        
        # SELL с позитивным сентиментом и высокой уверенностью = WAIT
        recommendation, reason = analyzer._filter_sell_signal(positive_sentiment, "SBER")
        self.assertEqual(recommendation, TradeRecommendation.WAIT)
        self.assertIn("Positive sentiment", reason)
        
        # SELL с негативным сентиментом = EXECUTE
        recommendation, reason = analyzer._filter_sell_signal(negative_sentiment, "SBER")
        self.assertEqual(recommendation, TradeRecommendation.EXECUTE)
        
        # SELL с нейтральным сентиментом = EXECUTE
        recommendation, reason = analyzer._filter_sell_signal(neutral_sentiment, "SBER")
        self.assertEqual(recommendation, TradeRecommendation.EXECUTE)

class TestUtilityFunctions(unittest.TestCase):
    """Тесты вспомогательных функций"""
    
    def test_neutral_result_creation(self):
        """Тест создания нейтрального результата"""
        from modules.sentiment_analyzer.core import SentimentAnalyzer
        
        analyzer = SentimentAnalyzer("test_token")
        
        result = analyzer._create_neutral_result(5)
        
        self.assertEqual(result['sentiment'], 'NEUTRAL')
        self.assertEqual(result['score'], 0.0)
        self.assertEqual(result['confidence'], 0.1)
        self.assertEqual(result['news_count'], 5)
        self.assertIn('timestamp', result)
    
    def test_result_to_dict_conversion(self):
        """Тест конвертации результата в словарь"""
        from modules.sentiment_analyzer.core import SentimentAnalyzer, SentimentResult
        from datetime import datetime
        
        analyzer = SentimentAnalyzer("test_token")
        
        # Создаем тестовый результат
        original_result = SentimentResult(
            sentiment=Sentiment.POSITIVE,
            score=0.75,
            confidence=0.8,
            news_count=10,
            timestamp=datetime(2023, 1, 1, 12, 0, 0)
        )
        
        # Конвертируем в словарь
        dict_result = analyzer._result_to_dict(original_result)
        
        self.assertEqual(dict_result['sentiment'], 'POSITIVE')
        self.assertEqual(dict_result['score'], 0.75)
        self.assertEqual(dict_result['confidence'], 0.8)
        self.assertEqual(dict_result['news_count'], 10)
        self.assertIn('timestamp', dict_result)

if __name__ == '__main__':
    unittest.main(verbosity=2)