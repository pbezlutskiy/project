# integration_example.py
"""
ПРИМЕР ИНТЕГРАЦИИ СЕНТИМЕНТ-АНАЛИЗА С ВАШИМ СУЩЕСТВУЮЩИМ БОТОМ
"""

import os
import sys
from dotenv import load_dotenv

load_dotenv()

# Добавляем пути для импорта
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.sentiment_analyzer import SentimentAnalyzer

class SentimentEnhancedTrader:
    """
    Класс для расширения вашего торгового бота сентимент-анализом
    """
    
    def __init__(self, tinkoff_token: str):
        self.sentiment_analyzer = SentimentAnalyzer(tinkoff_token, is_sandbox=True)
        self.stats = {
            'total_trades': 0,
            'filtered_trades': 0,
            'executed_trades': 0
        }
    
    def enhance_trade_signal(self, trade_signal: dict) -> dict:
        """
        Улучшает торговый сигнал анализом сентимента
        
        Args:
            trade_signal: Словарь с торговым сигналом в формате вашего бота
            
        Returns:
            Улучшенный сигнал с рекомендацией
        """
        self.stats['total_trades'] += 1
        
        ticker = trade_signal.get('ticker')
        direction = trade_signal.get('direction', '').upper()
        
        print(f"\n🎯 ОБРАБОТКА СИГНАЛА: {ticker} {direction}")
        
        # Анализ сентимента
        sentiment_result = self.sentiment_analyzer.analyze_ticker(ticker)
        recommendation, reason = self.sentiment_analyzer.should_filter_trade(trade_signal)
        
        # Добавляем информацию о сентименте в сигнал
        enhanced_signal = trade_signal.copy()
        enhanced_signal.update({
            'sentiment_analysis': {
                'sentiment': sentiment_result['sentiment'],
                'score': sentiment_result['score'],
                'confidence': sentiment_result['confidence'],
                'news_count': sentiment_result['news_count'],
                'recommendation': recommendation.value,
                'reason': reason
            },
            'should_execute': recommendation.value == 'EXECUTE'
        })
        
        # Логируем решение
        if enhanced_signal['should_execute']:
            self.stats['executed_trades'] += 1
            print(f"✅ ОДОБРЕНО: {reason}")
        else:
            self.stats['filtered_trades'] += 1
            print(f"⏸️  ОТЛОЖЕНО: {reason}")
        
        return enhanced_signal
    
    def get_market_insights(self) -> dict:
        """
        Получить инсайты рыночного настроения
        """
        print("\n🌐 ПОЛУЧЕНИЕ РЫНОЧНЫХ ИНСАЙТОВ...")
        return self.sentiment_analyzer.get_market_sentiment()
    
    def print_stats(self):
        """Вывод статистики"""
        print(f"\n📈 СТАТИСТИКА SENTIMENT-ФИЛЬТРА:")
        print(f"   📊 Всего сигналов: {self.stats['total_trades']}")
        print(f"   ✅ Выполнено: {self.stats['executed_trades']}")
        print(f"   ⏸️  Отфильтровано: {self.stats['filtered_trades']}")
        
        if self.stats['total_trades'] > 0:
            filter_rate = (self.stats['filtered_trades'] / self.stats['total_trades']) * 100
            print(f"   📉 Процент фильтрации: {filter_rate:.1f}%")

def main():
    """Демонстрация интеграции"""
    
    TINKOFF_TOKEN = os.getenv('TINKOFF_SANDBOX_TOKEN')
    
    if not TINKOFF_TOKEN:
        print("❌ Токен не найден")
        return
    
    print("🚀 ИНТЕГРАЦИЯ SENTIMENT-АНАЛИЗА С ТОРГОВЫМ БОТОМ")
    print("=" * 60)
    
    # Создаем расширенного трейдера
    enhanced_trader = SentimentEnhancedTrader(TINKOFF_TOKEN)
    
    # Тестовые торговые сигналы в формате вашего бота
    test_signals = [
        {'ticker': 'SBER', 'direction': 'BUY', 'price': 300.0, 'volume': 10},
        {'ticker': 'GAZP', 'direction': 'SELL', 'price': 180.0, 'volume': 5},
        {'ticker': 'YNDX', 'direction': 'BUY', 'price': 2500.0, 'volume': 2},
    ]
    
    print("\n🧪 ТЕСТИРОВАНИЕ ИНТЕГРАЦИИ:")
    print("-" * 50)
    
    # Обрабатываем сигналы
    for signal in test_signals:
        enhanced_signal = enhanced_trader.enhance_trade_signal(signal)
        
        # Ваша логика исполнения сделки
        if enhanced_signal['should_execute']:
            print(f"   🎯 ВЫПОЛНЯЕМ СДЕЛКУ: {signal['ticker']} {signal['direction']}")
            # Здесь вызывается ваш оригинальный код исполнения сделки
        else:
            print(f"   💤 ПРОПУСКАЕМ СДЕЛКУ")
        
        print(f"   📊 Sentiment: {enhanced_signal['sentiment_analysis']['sentiment']}")
        print(f"   💯 Score: {enhanced_signal['sentiment_analysis']['score']:.3f}")
        print("   " + "-" * 30)
    
    # Показываем рыночные инсайты
    print("\n📊 РЫНОЧНЫЕ ИНСАЙТЫ:")
    market_insights = enhanced_trader.get_market_insights()
    print(f"   🌐 Общий настрой: {market_insights['sentiment']}")
    print(f"   📈 Тренд: {market_insights['trend']}")
    print(f"   🎯 Confidence: {market_insights['confidence']:.2f}")
    
    # Статистика
    enhanced_trader.print_stats()
    
    print(f"\n✅ ИНТЕГРАЦИЯ ГОТОВА К ИСПОЛЬЗОВАНИЮ!")
    print("💡 Добавьте SentimentEnhancedTrader в ваш основной бот")

if __name__ == '__main__':
    main()