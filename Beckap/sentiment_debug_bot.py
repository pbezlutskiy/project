# sentiment_debug_bot.py
"""
ОТЛАДОЧНЫЙ БОТ ДЛЯ ТЕСТИРОВАНИЯ SENTIMENT-АНАЛИЗА
"""

import os
import sys
from dotenv import load_dotenv

load_dotenv()

# Добавляем наши модули в путь
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.sentiment_analyzer import SentimentAnalyzer
from config.multi_timeframe_config import TINKOFF_TOKEN, INSTRUMENTS

class SentimentDebugBot:
    """
    Бот для отладки и тестирования sentiment-анализа
    """
    
    def __init__(self):
        self.sentiment_analyzer = SentimentAnalyzer(TINKOFF_TOKEN, is_sandbox=True)
        self.test_results = {}

    def run_comprehensive_test(self):
        """Запуск комплексного тестирования"""
        print("🧪 КОМПЛЕКСНЫЙ ТЕСТ SENTIMENT-АНАЛИЗА")
        print("=" * 60)
        
        # Тест 1: Анализ всех тикеров
        self.test_ticker_analysis()
        
        # Тест 2: Рыночный настрой
        self.test_market_sentiment()
        
        # Тест 3: Фильтрация сделок
        self.test_trade_filtering()
        
        # Тест 4: Производительность
        self.test_performance()
        
        # Вывод результатов
        self.print_test_results()

    def test_ticker_analysis(self):
        """Тест анализа отдельных тикеров"""
        print("\n1. 🔍 ТЕСТ АНАЛИЗА ТИКЕРОВ")
        print("-" * 40)
        
        for symbol, figi in INSTRUMENTS.items():
            try:
                print(f"\n   Анализ {symbol}...")
                result = self.sentiment_analyzer.analyze_ticker(symbol, days_back=1)
                
                self.test_results[symbol] = result
                
                print(f"   ✅ {symbol}: {result['sentiment']}")
                print(f"      Score: {result['score']:.3f}")
                print(f"      Confidence: {result['confidence']:.2f}")
                print(f"      News: {result['news_count']}")
                
            except Exception as e:
                print(f"   ❌ Ошибка {symbol}: {e}")
                self.test_results[symbol] = {'error': str(e)}

    def test_market_sentiment(self):
        """Тест анализа рыночного настроения"""
        print("\n2. 🌐 ТЕСТ РЫНОЧНОГО НАСТРОЕНИЯ")
        print("-" * 40)
        
        try:
            market_sentiment = self.sentiment_analyzer.get_market_sentiment()
            
            print(f"   ✅ Общий настрой: {market_sentiment['sentiment']}")
            print(f"      Score: {market_sentiment['score']:.3f}")
            print(f"      Confidence: {market_sentiment['confidence']:.2f}")
            print(f"      Trend: {market_sentiment['trend']}")
            print(f"      Тикеров: {market_sentiment['analyzed_tickers']}")
            
            self.test_results['market'] = market_sentiment
            
        except Exception as e:
            print(f"   ❌ Ошибка анализа рынка: {e}")
            self.test_results['market'] = {'error': str(e)}

    def test_trade_filtering(self):
        """Тест фильтрации торговых сигналов"""
        print("\n3. 🎯 ТЕСТ ФИЛЬТРАЦИИ СДЕЛОК")
        print("-" * 40)
        
        test_signals = [
            {'ticker': 'SBER', 'direction': 'BUY'},
            {'ticker': 'GAZP', 'direction': 'SELL'},
            {'ticker': 'YNDX', 'direction': 'BUY'},
        ]
        
        for signal in test_signals:
            try:
                recommendation, reason = self.sentiment_analyzer.should_filter_trade(signal)
                
                print(f"   {signal['ticker']} {signal['direction']}:")
                print(f"      Рекомендация: {recommendation.value}")
                print(f"      Причина: {reason}")
                
            except Exception as e:
                print(f"   ❌ Ошибка фильтрации: {e}")

    def test_performance(self):
        """Тест производительности"""
        print("\n4. ⚡ ТЕСТ ПРОИЗВОДИТЕЛЬНОСТИ")
        print("-" * 40)
        
        import time
        
        # Тест скорости анализа одного тикера
        start_time = time.time()
        
        try:
            result = self.sentiment_analyzer.analyze_ticker('SBER', days_back=1)
            end_time = time.time()
            
            execution_time = end_time - start_time
            print(f"   ✅ Анализ SBER: {execution_time:.2f} секунд")
            print(f"      Score: {result['score']:.3f}")
            print(f"      News: {result['news_count']}")
            
        except Exception as e:
            print(f"   ❌ Ошибка теста производительности: {e}")

    def print_test_results(self):
        """Вывод результатов тестирования"""
        print("\n📊 РЕЗУЛЬТАТЫ ТЕСТИРОВАНИЯ")
        print("=" * 60)
        
        successful_tests = 0
        total_tests = len(self.test_results)
        
        for symbol, result in self.test_results.items():
            if 'error' not in result:
                successful_tests += 1
                print(f"✅ {symbol}: {result.get('sentiment', 'N/A')}")
            else:
                print(f"❌ {symbol}: {result['error']}")
        
        success_rate = (successful_tests / total_tests) * 100 if total_tests > 0 else 0
        print(f"\n🎯 УСПЕШНЫХ ТЕСТОВ: {successful_tests}/{total_tests} ({success_rate:.1f}%)")
        
        if success_rate > 80:
            print("🚀 SENTIMENT-АНАЛИЗ РАБОТАЕТ ОТЛИЧНО!")
        elif success_rate > 60:
            print("⚠️  SENTIMENT-АНАЛИЗ РАБОТАЕТ, НУЖНА НАСТРОЙКА")
        else:
            print("❌ SENTIMENT-АНАЛИЗ ТРЕБУЕТ ДОРАБОТКИ")

    def real_time_monitoring(self):
        """Режим реального мониторинга"""
        print("\n📡 РЕЖИМ РЕАЛЬНОГО МОНИТОРИНГА")
        print("=" * 50)
        print("Мониторинг sentiment в реальном времени...")
        print("Для остановки нажмите Ctrl+C")
        print("-" * 50)
        
        import time
        iteration = 0
        
        try:
            while True:
                iteration += 1
                print(f"\n🔄 Итерация {iteration} - {time.strftime('%H:%M:%S')}")
                
                # Быстрый анализ ключевых тикеров
                quick_tickers = ['SBER', 'GAZP', 'YNDX']
                
                for ticker in quick_tickers:
                    try:
                        result = self.sentiment_analyzer.analyze_ticker(ticker, days_back=1)
                        print(f"   {ticker}: {result['sentiment']} (score: {result['score']:.3f})")
                    except Exception as e:
                        print(f"   {ticker}: ❌ {e}")
                
                print("💤 Ожидание 5 минут...")
                time.sleep(300)  # 5 минут
                
        except KeyboardInterrupt:
            print("\n🛑 Мониторинг остановлен")

def main():
    """Главное меню отладочного бота"""
    debug_bot = SentimentDebugBot()
    
    while True:
        print("\n🐛 SENTIMENT DEBUG BOT")
        print("=" * 50)
        print("1. 🧪 Комплексный тест")
        print("2. 📡 Режим мониторинга") 
        print("3. 🔍 Тест одного тикера")
        print("4. 🌐 Только рыночный настрой")
        print("0. ❌ Выход")
        print("=" * 50)
        
        choice = input("Выберите опцию: ")
        
        if choice == '1':
            debug_bot.run_comprehensive_test()
        elif choice == '2':
            debug_bot.real_time_monitoring()
        elif choice == '3':
            ticker = input("Введите тикер (например, SBER): ").upper()
            try:
                result = debug_bot.sentiment_analyzer.analyze_ticker(ticker)
                print(f"📊 {ticker}: {result['sentiment']} (score: {result['score']:.3f})")
            except Exception as e:
                print(f"❌ Ошибка: {e}")
        elif choice == '4':
            try:
                market = debug_bot.sentiment_analyzer.get_market_sentiment()
                print(f"🌐 Рынок: {market['sentiment']} (тренд: {market['trend']})")
            except Exception as e:
                print(f"❌ Ошибка: {e}")
        elif choice == '0':
            break
        else:
            print("❌ Неверный выбор")
        
        input("\nНажмите Enter чтобы продолжить...")

if __name__ == '__main__':
    main()