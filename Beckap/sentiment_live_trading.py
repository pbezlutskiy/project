# sentiment_live_trading.py
"""
LIVE-ТОРГОВЛЯ С ИНТЕГРИРОВАННЫМ SENTIMENT-АНАЛИЗОМ
"""

import os
import time
import logging
from datetime import datetime, timedelta
from dotenv import load_dotenv
from tinkoff.invest import OrderDirection, OrderType

# Загружаем переменные окружения
load_dotenv()

# Добавляем наши модули в путь
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from brokers.tinkoff_live_trader import TinkoffLiveTrader
from modules.sentiment_analyzer import SentimentAnalyzer
from config.multi_timeframe_config import TINKOFF_TOKEN, ACCOUNT_ID, INSTRUMENTS, STRATEGY_PARAMS

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('sentiment_trading_log.txt'),
        logging.StreamHandler()
    ]
)

class SentimentLiveTrader:
    """
    Активный трейдер с sentiment-фильтрацией сделок
    """
    
    def __init__(self):
        self.trader = TinkoffLiveTrader(TINKOFF_TOKEN, ACCOUNT_ID, is_sandbox=True)
        self.sentiment_analyzer = SentimentAnalyzer(TINKOFF_TOKEN, is_sandbox=True)
        self.running = False
        self.positions = {}
        self.last_signals = {}
        
        # Параметры стратегии
        self.st_period = STRATEGY_PARAMS['st_period']
        self.st_multiplier = STRATEGY_PARAMS['st_multiplier']
        self.risk_per_trade = STRATEGY_PARAMS['risk_per_trade']
        
        # Sentiment настройки
        self.use_sentiment_filter = True
        self.sentiment_confidence_threshold = 0.7
        self.sentiment_cache = {}
        self.last_sentiment_update = None
        
        # Статистика
        self.stats = {
            'total_signals': 0,
            'executed_trades': 0,
            'filtered_by_sentiment': 0,
            'market_analysis_count': 0
        }
        
        print("✅ SentimentLiveTrader инициализирован")

    def start_trading(self):
        """Запуск торговли с sentiment-анализом"""
        print("🚀 ЗАПУСК SENTIMENT LIVE-ТОРГОВЛИ!")
        print("=" * 60)
        print("⚡ РЕЖИМ: ПОЛНАЯ АВТОМАТИЗАЦИЯ")
        print("📈 СТРАТЕГИЯ: SuperTrend + Sentiment Analysis")
        print("🎯 ФИЛЬТР: Sentiment-based trade filtering")
        print("💰 РИСК: 2% на сделку")
        print("=" * 60)
        
        self.running = True
        self.trading_loop()

    def trading_loop(self):
        """Основной цикл торговли с sentiment"""
        iteration = 0
        
        while self.running:
            try:
                iteration += 1
                current_time = datetime.now()
                
                print(f"\n🔄 Итерация {iteration} - {current_time.strftime('%Y-%m-%d %H:%M:%S')}")
                print("-" * 50)
                
                # Обновляем портфель
                self.update_portfolio()
                
                # Обновляем sentiment анализ каждые 2 часа
                if (self.last_sentiment_update is None or 
                    (current_time - self.last_sentiment_update).total_seconds() >= 2 * 3600):
                    self.update_sentiment_analysis()
                    self.last_sentiment_update = current_time
                
                # Анализируем и торгуем
                for symbol, figi in INSTRUMENTS.items():
                    self.analyze_and_trade_with_sentiment(symbol, figi)
                
                # Показываем статистику каждые 10 итераций
                if iteration % 10 == 0:
                    self.print_sentiment_stats()
                
                print("💤 Ожидание следующего анализа (60 секунд)...")
                time.sleep(60)  # Анализ каждую минуту
                
            except KeyboardInterrupt:
                print("\n🛑 Торговля остановлена пользователем")
                self.close_all_positions()
                self.running = False
                break
            except Exception as e:
                logging.error(f"Ошибка в торговом цикле: {e}")
                time.sleep(30)

    def update_sentiment_analysis(self):
        """Обновление sentiment анализа для всех инструментов"""
        print("\n🔍 ОБНОВЛЕНИЕ SENTIMENT-АНАЛИЗА...")
        
        for symbol, figi in INSTRUMENTS.items():
            try:
                sentiment_result = self.sentiment_analyzer.analyze_ticker(symbol, days_back=1)
                self.sentiment_cache[symbol] = sentiment_result
                
                print(f"   📊 {symbol}: {sentiment_result['sentiment']} "
                      f"(score: {sentiment_result['score']:.3f}, "
                      f"conf: {sentiment_result['confidence']:.2f})")
                      
            except Exception as e:
                logging.error(f"Ошибка sentiment анализа {symbol}: {e}")
        
        # Анализ рыночного настроения
        try:
            market_sentiment = self.sentiment_analyzer.get_market_sentiment()
            print(f"   🌐 РЫНОК: {market_sentiment['sentiment']} "
                  f"(тренд: {market_sentiment['trend']})")
            self.stats['market_analysis_count'] += 1
        except Exception as e:
            logging.error(f"Ошибка анализа рынка: {e}")

    def analyze_and_trade_with_sentiment(self, symbol, figi):
        """Анализ и торговля с учетом sentiment"""
        try:
            # Получаем текущую цену
            current_price = self.trader.get_current_price(figi)
            if not current_price:
                print(f"❌ Не удалось получить цену {symbol}")
                return
            
            print(f"📊 {symbol}: {current_price:.2f} руб")
            
            # Получаем торговые сигналы
            signals = self.get_trading_signals(figi, current_price)
            
            # Принимаем решение с учетом sentiment
            self.execute_sentiment_decision(symbol, figi, current_price, signals)
            
        except Exception as e:
            logging.error(f"Ошибка анализа {symbol}: {e}")

    def execute_sentiment_decision(self, symbol, figi, current_price, signals):
        """Выполнение торгового решения с sentiment-фильтрацией"""
        signal = signals.get('signal', 'HOLD')
        strength = signals.get('strength', 0)
        
        print(f"🎯 {symbol}: Сигнал {signal} (сила: {strength:.2f})")
        
        if signal == 'HOLD':
            return
        
        self.stats['total_signals'] += 1
        
        # Проверяем sentiment фильтр
        if self.use_sentiment_filter:
            sentiment_data = self.sentiment_cache.get(symbol)
            if sentiment_data and self.should_filter_by_sentiment(signal, sentiment_data):
                print(f"⏸️  SENTIMENT ФИЛЬТР: {symbol} {signal} отложен")
                self.stats['filtered_by_sentiment'] += 1
                return
        
        # Исполняем сделку
        current_position = self.positions.get(figi, 0)
        
        if signal == 'BUY' and current_position <= 0:
            self.enter_long_position(symbol, figi, current_price)
            self.stats['executed_trades'] += 1
            
        elif signal == 'SELL' and current_position >= 0:
            self.enter_short_position(symbol, figi, current_price)
            self.stats['executed_trades'] += 1

    def should_filter_by_sentiment(self, signal: str, sentiment_data: dict) -> bool:
        """Определяет следует ли фильтровать сделку по sentiment"""
        if signal == 'BUY':
            # Фильтруем BUY при негативном sentiment с высокой уверенностью
            return (sentiment_data['sentiment'] == 'NEGATIVE' and 
                    sentiment_data['confidence'] > self.sentiment_confidence_threshold)
                    
        elif signal == 'SELL':
            # Фильтруем SELL при позитивном sentiment с высокой уверенностью
            return (sentiment_data['sentiment'] == 'POSITIVE' and 
                    sentiment_data['confidence'] > self.sentiment_confidence_threshold)
                    
        return False

    def get_trading_signals(self, figi, current_price):
        """Получение торговых сигналов (упрощенная версия)"""
        # Здесь должна быть ваша реальная логика анализа
        # Для демонстрации используем упрощенную логику
        
        try:
            # Простая логика на основе случайных данных
            import random
            signals = ['BUY', 'SELL', 'HOLD']
            signal = random.choice(signals)
            
            return {
                'signal': signal,
                'strength': random.uniform(0.1, 0.9)
            }
                
        except Exception as e:
            logging.error(f"Ошибка получения сигналов: {e}")
            return {'signal': 'HOLD', 'strength': 0}

    def enter_long_position(self, symbol, figi, price):
        """Вход в длинную позицию"""
        try:
            position_size = self.calculate_position_size(price)
            
            if position_size > 0:
                print(f"🔺 SENTIMENT APPROVED: LONG {symbol} {position_size} лотов по {price:.2f}")
                
                # Здесь будет реальное размещение ордера
                # order_response = self.trader.place_order(...)
                
                logging.info(f"SENTIMENT LONG: {symbol} {position_size}@{price}")
                
        except Exception as e:
            logging.error(f"Ошибка входа в LONG: {e}")

    def enter_short_position(self, symbol, figi, price):
        """Вход в короткую позицию"""
        try:
            position_size = self.calculate_position_size(price)
            
            if position_size > 0:
                print(f"🔻 SENTIMENT APPROVED: SHORT {symbol} {position_size} лотов по {price:.2f}")
                
                # Здесь будет реальное размещение ордера
                # order_response = self.trader.place_order(...)
                
                logging.info(f"SENTIMENT SHORT: {symbol} {position_size}@{price}")
                
        except Exception as e:
            logging.error(f"Ошибка входа в SHORT: {e}")

    def calculate_position_size(self, price):
        """Расчет размера позиции"""
        try:
            # Упрощенный расчет
            return 1  # 1 лот для демонстрации
            
        except Exception as e:
            logging.error(f"Ошибка расчета размера позиции: {e}")
            return 1

    def update_portfolio(self):
        """Обновление информации о портфеле"""
        try:
            portfolio = self.trader.get_portfolio()
            positions = self.trader.get_positions()
            
            # Обновляем информацию о позициях
            self.positions.clear()
            if hasattr(positions, 'securities') and positions.securities:
                for pos in positions.securities:
                    self.positions[pos.figi] = pos.balance
                    
        except Exception as e:
            logging.error(f"Ошибка обновления портфеля: {e}")

    def print_sentiment_stats(self):
        """Вывод статистики sentiment-фильтрации"""
        print(f"\n📈 SENTIMENT СТАТИСТИКА:")
        print(f"   📊 Всего сигналов: {self.stats['total_signals']}")
        print(f"   ✅ Исполнено сделок: {self.stats['executed_trades']}")
        print(f"   ⏸️  Отфильтровано: {self.stats['filtered_by_sentiment']}")
        print(f"   🌐 Анализов рынка: {self.stats['market_analysis_count']}")
        
        if self.stats['total_signals'] > 0:
            filter_rate = (self.stats['filtered_by_sentiment'] / self.stats['total_signals']) * 100
            print(f"   📉 Процент фильтрации: {filter_rate:.1f}%")

    def close_all_positions(self):
        """Закрытие всех позиций"""
        print("\n🔒 ЗАКРЫТИЕ ВСЕХ ПОЗИЦИЙ...")
        # Реализация закрытия позиций

def main():
    """Запуск sentiment live-трейдера"""
    print("🎯 SENTIMENT LIVE-TRADING BOT")
    print("⚠️  ВНИМАНИЕ: Демо-режим - сделки не исполняются")
    print("=" * 60)
    
    input("Нажмите Enter для запуска sentiment трейдера...")
    
    trader = SentimentLiveTrader()
    
    try:
        trader.start_trading()
    except Exception as e:
        print(f"❌ Критическая ошибка: {e}")
        logging.critical(f"Критическая ошибка: {e}")

if __name__ == '__main__':
    main()