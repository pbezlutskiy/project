# sentiment_multi_timeframe_launcher.py
"""
ЛАУНЧЕР ДЛЯ РАЗНЫХ ТАЙМФРЕЙМОВ С ИНТЕГРИРОВАННЫМ SENTIMENT-АНАЛИЗОМ
Использует РЕАЛЬНЫЕ данные Tinkoff API и простые индикаторы
"""

import backtrader as bt
import os
from dotenv import load_dotenv
from datetime import datetime

# Загружаем переменные окружения
load_dotenv()

# Добавляем наши модули в путь
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.sentiment_analyzer import SentimentAnalyzer
from brokers.multi_timeframe_feed import MultiTimeframeDataFeed
from config.multi_timeframe_config import TINKOFF_TOKEN, INSTRUMENTS, STRATEGY_PARAMS_BY_TIMEFRAME, TIMEFRAMES

class SimpleSuperTrend(bt.Indicator):
    """
    Простая реализация SuperTrend индикатора
    """
    lines = ('supertrend', 'direction')
    params = (('period', 10), ('multiplier', 3.0))

    def __init__(self):
        self.atr = bt.indicators.ATR(self.data, period=self.p.period)
        self.hl2 = (self.data.high + self.data.low) / 2
        
        # Basic upper and lower bands
        self.upper_band = self.hl2 + (self.p.multiplier * self.atr)
        self.lower_band = self.hl2 - (self.p.multiplier * self.atr)

    def next(self):
        # Simplified SuperTrend logic
        if len(self) > 1:
            prev_trend = self.supertrend[-1]
            prev_dir = self.direction[-1]
        else:
            prev_trend = self.data.close[0]
            prev_dir = 1

        # Basic trend following logic
        if self.data.close[0] > prev_trend:
            self.direction[0] = 1
            self.supertrend[0] = max(self.lower_band[0], prev_trend)
        else:
            self.direction[0] = -1
            self.supertrend[0] = min(self.upper_band[0], prev_trend)

class SentimentEnhancedStrategy(bt.Strategy):
    """
    Стратегия с фильтрацией по сентименту
    Использует РЕАЛЬНЫЕ данные и простые индикаторы
    """
    
    params = (
        ('ema_fast', 20),
        ('ema_slow', 50),
        ('timeframe', '1hour'),
        ('use_sentiment_filter', True),
        ('sentiment_confidence_threshold', 0.7),
    )
    
    def __init__(self):
        # Простые индикаторы вместо SuperTrend
        self.ema_fast = bt.indicators.EMA(self.data.close, period=self.p.ema_fast)
        self.ema_slow = bt.indicators.EMA(self.data.close, period=self.p.ema_slow)
        self.rsi = bt.indicators.RSI(self.data.close, period=14)
        
        # Инициализация сентимент-анализатора
        self.sentiment_analyzer = SentimentAnalyzer(TINKOFF_TOKEN, is_sandbox=True)
        self.sentiment_cache = {}
        self.last_sentiment_check = None
        
        # Статистика
        self.trades_with_sentiment = 0
        self.trades_filtered = 0
        
        print(f"✅ Стратегия инициализирована с Sentiment-фильтром")

    def next(self):
        current_dt = self.datas[0].datetime.datetime(0)
        
        # Проверяем сентимент каждые 24 часа для реальных данных
        should_check_sentiment = (
            self.last_sentiment_check is None or
            (current_dt - self.last_sentiment_check).total_seconds() >= 24 * 3600
        )
        
        if should_check_sentiment and self.p.use_sentiment_filter:
            self._update_sentiment_analysis()
            self.last_sentiment_check = current_dt
        
        # РЕАЛЬНАЯ логика входа по EMA crossover
        for i, data in enumerate(self.datas):
            ticker = data._name.split('_')[0]  # Убираем timeframe из имени
            
            if not self.getposition(data).size:
                # РЕАЛЬНЫЙ сигнал на покупку: быстрая EMA выше медленной и RSI не перекуплен
                if (self.ema_fast[0] > self.ema_slow[0] and 
                    self.rsi[0] < 70 and 
                    data.close[0] > self.ema_fast[0]):
                    
                    if self._should_execute_trade(ticker, 'BUY'):
                        self.buy(data=data, size=self._calculate_position_size(data))
                        print(f"✅ LONG: {ticker} - Sentiment approved - Цена: {data.close[0]:.2f}")
                        self.trades_with_sentiment += 1
                    else:
                        print(f"⏸️  LONG отложен: {ticker} - Negative sentiment")
                        self.trades_filtered += 1
                        
            else:
                # РЕАЛЬНЫЙ сигнал на продажу: быстрая EMA ниже медленной или RSI перекуплен
                if (self.ema_fast[0] < self.ema_slow[0] or 
                    self.rsi[0] > 70 or 
                    data.close[0] < self.ema_fast[0]):
                    
                    if self._should_execute_trade(ticker, 'SELL'):
                        self.sell(data=data)
                        print(f"✅ CLOSE: {ticker} - Sentiment approved - Цена: {data.close[0]:.2f}")
                    else:
                        print(f"⏸️  CLOSE отложен: {ticker} - Positive sentiment")

    def _should_execute_trade(self, ticker: str, direction: str) -> bool:
        """Проверяет следует ли выполнять сделку на основе сентимента"""
        if not self.p.use_sentiment_filter:
            return True
            
        sentiment_data = self.sentiment_cache.get(ticker)
        if not sentiment_data:
            return True  # Если нет данных о сентименте, выполняем сделку
            
        if direction == 'BUY':
            # Не выполняем BUY при негативном сентименте с высокой уверенностью
            if (sentiment_data['sentiment'] == 'NEGATIVE' and 
                sentiment_data['confidence'] > self.p.sentiment_confidence_threshold):
                return False
                
        elif direction == 'SELL':
            # Не выполняем SELL при позитивном сентименте с высокой уверенностью
            if (sentiment_data['sentiment'] == 'POSITIVE' and 
                sentiment_data['confidence'] > self.p.sentiment_confidence_threshold):
                return False
                
        return True

    def _update_sentiment_analysis(self):
        """Обновляет анализ сентимента для всех тикеров"""
        print(f"\n🔍 Обновление sentiment-анализа...")
        
        for data in self.datas:
            ticker = data._name.split('_')[0]  # Убираем timeframe из имени
            try:
                sentiment_result = self.sentiment_analyzer.analyze_ticker(ticker, days_back=1)
                self.sentiment_cache[ticker] = sentiment_result
                
                print(f"   {ticker}: {sentiment_result['sentiment']} "
                      f"(score: {sentiment_result['score']:.3f}, "
                      f"conf: {sentiment_result['confidence']:.2f})")
                      
            except Exception as e:
                print(f"   ❌ Ошибка анализа {ticker}: {e}")

    def _calculate_position_size(self, data):
        """Расчет размера позиции на основе риска"""
        return 10  # Фиксированный размер для демонстрации

    def stop(self):
        """Завершение работы стратегии"""
        print(f"\n📊 СТАТИСТИКА SENTIMENT-ФИЛЬТРА:")
        print(f"   Всего сделок с учетом sentiment: {self.trades_with_sentiment}")
        print(f"   Сделок отфильтровано: {self.trades_filtered}")
        
        total_considered = self.trades_with_sentiment + self.trades_filtered
        if total_considered > 0:
            filter_rate = (self.trades_filtered / total_considered) * 100
            print(f"   Процент фильтрации: {filter_rate:.1f}%")

def run_sentiment_backtest(timeframe_name):
    """Запуск бэктеста с sentiment-анализом на РЕАЛЬНЫХ данных"""
    print(f"\n🚀 ЗАПУСК SENTIMENT БЭКТЕСТА ДЛЯ {timeframe_name.upper()}")
    print("=" * 60)
    
    cerebro = bt.Cerebro()
    
    # Параметры стратегии
    strategy_params = {
        'ema_fast': 20,
        'ema_slow': 50,
        'timeframe': timeframe_name,
        'use_sentiment_filter': True
    }
    
    cerebro.addstrategy(SentimentEnhancedStrategy, **strategy_params)
    cerebro.broker.setcash(100000)
    cerebro.broker.setcommission(commission=0.0005)
    
    # Добавляем анализаторы
    cerebro.addanalyzer(bt.analyzers.TradeAnalyzer, _name="trades")
    cerebro.addanalyzer(bt.analyzers.SharpeRatio, _name="sharpe")
    cerebro.addanalyzer(bt.analyzers.DrawDown, _name="drawdown")
    
    # Добавляем РЕАЛЬНЫЕ данные (только основные инструменты чтобы избежать ошибок)
    main_instruments = {
        'SBER': INSTRUMENTS['SBER'], 
        'GAZP': INSTRUMENTS['GAZP'],
        'LKOH': INSTRUMENTS['LKOH']
    }
    
    for symbol, figi in main_instruments.items():
        timeframe_config = TIMEFRAMES[timeframe_name].copy()
        timeframe_config['name'] = timeframe_name
        
        print(f"📥 Загрузка {symbol}...")
        data_feed = MultiTimeframeDataFeed(
            figi=figi,
            timeframe_config=timeframe_config,
            token=TINKOFF_TOKEN
        )
        
        cerebro.adddata(data_feed, name=f"{symbol}_{timeframe_name}")
    
    # Запускаем бэктест
    initial_value = cerebro.broker.getvalue()
    print(f"💰 Начальный капитал: {initial_value:,.2f} руб")
    print(f"⚙️  Параметры: {strategy_params}")
    print(f"🎯 Sentiment фильтр: ВКЛЮЧЕН")
    print(f"📊 Инструменты: {list(main_instruments.keys())}")
    print(f"📈 Реальные данные: ДА")
    
    results = cerebro.run()
    final_value = cerebro.broker.getvalue()
    
    # Анализ результатов
    analyze_sentiment_results(results, initial_value, final_value, timeframe_name)
    
    return cerebro, results

def analyze_sentiment_results(results, initial_value, final_value, timeframe_name):
    """Анализ результатов с sentiment-статистикой"""
    print(f"\n📊 РЕЗУЛЬТАТЫ SENTIMENT {timeframe_name.upper()}:")
    print("=" * 50)
    
    strat = results[0]
    total_return = (final_value - initial_value) / initial_value * 100
    
    print(f"💰 Доходность: {total_return:+.2f}%")
    print(f"💵 Конечный капитал: {final_value:,.2f} руб")
    
    # Статистика сделок
    trade_analysis = strat.analyzers.trades.get_analysis()
    if 'total' in trade_analysis:
        total_trades = trade_analysis['total']['total']
        if total_trades > 0:
            won = trade_analysis['won']['total']
            lost = trade_analysis['lost']['total']
            win_rate = (won / total_trades) * 100
            
            print(f"📈 Всего сделок: {total_trades}")
            print(f"✅ Прибыльных: {won} ({win_rate:.1f}%)")
            print(f"❌ Убыточных: {lost}")
            
    # Sentiment статистика
    print(f"🎯 Сделок с sentiment: {strat.trades_with_sentiment}")
    print(f"⏸️  Отфильтровано: {strat.trades_filtered}")

def main():
    """Главное меню sentiment бота"""
    while True:
        print("\n🎯 SENTIMENT ENHANCED TRADING BOT")
        print("=" * 60)
        print("⚡ РЕАЛЬНЫЕ ДАННЫЕ TINKOFF API")
        print("🎯 СТРАТЕГИЯ: EMA Crossover + RSI + Sentiment")
        print("=" * 60)
        print("1. ⏰ 1 Hour    - Среднесрок + Sentiment")
        print("2. 📊 5 Minute  - Краткосрок + Sentiment") 
        print("3. 📅 1 Day     - Долгосрок + Sentiment")
        print("4. 🚫 Без Sentiment фильтра")
        print("0. ❌ Выход")
        print("=" * 60)
        
        choice = input("Выберите опцию: ")
        
        timeframe_map = {
            '1': '1hour',
            '2': '5min', 
            '3': '1day',
            '4': 'no_sentiment'
        }
        
        if choice == '0':
            break
        elif choice == '4':
            run_without_sentiment()
        elif choice in timeframe_map:
            selected_tf = timeframe_map[choice]
            if selected_tf != 'no_sentiment':
                run_sentiment_backtest(selected_tf)
        else:
            print("❌ Неверный выбор")
        
        input("\nНажмите Enter чтобы продолжить...")

def run_without_sentiment():
    """Запуск без sentiment фильтра для сравнения"""
    print("\n🚫 ТЕСТ БЕЗ SENTIMENT ФИЛЬТРА")
    print("=" * 50)
    
    cerebro = bt.Cerebro()
    
    # Стратегия без sentiment фильтра
    cerebro.addstrategy(SentimentEnhancedStrategy, use_sentiment_filter=False)
    cerebro.broker.setcash(100000)
    
    # Добавляем РЕАЛЬНЫЕ данные
    main_instruments = {
        'SBER': INSTRUMENTS['SBER'], 
        'GAZP': INSTRUMENTS['GAZP']
    }
    
    for symbol, figi in main_instruments.items():
        timeframe_config = TIMEFRAMES['1hour'].copy()
        data_feed = MultiTimeframeDataFeed(
            figi=figi,
            timeframe_config=timeframe_config,
            token=TINKOFF_TOKEN
        )
        cerebro.adddata(data_feed, name=symbol)
    
    print("💰 Запуск без sentiment фильтра на реальных данных...")
    results = cerebro.run()
    
    strat = results[0]
    print(f"📊 Сделок выполнено: {strat.trades_with_sentiment}")
    print("✅ Тест завершен. Сравните результаты с версией с sentiment!")

if __name__ == '__main__':
    main()