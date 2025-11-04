# brokers/multi_timeframe_feed.py
"""
DATA FEED ДЛЯ MULTI-TIMEFRAME ДАННЫХ
Используем ваш реальный код из tinkoff_data_feed.py
"""

import backtrader as bt
from tinkoff.invest import CandleInterval, Client
from datetime import datetime, timedelta

class MultiTimeframeDataFeed(bt.feeds.DataBase):
    """Data Feed для получения данных из Tinkoff API - РЕАЛЬНЫЕ ДАННЫЕ"""
    
    params = (
        ('figi', None),
        ('timeframe_config', None),
        ('token', None),
    )
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.candles = []
        self.current_candle = 0
        
    def _load(self):
        if self.current_candle >= len(self.candles):
            return False
            
        candle = self.candles[self.current_candle]
        
        # Заполняем строку данных
        self.lines.datetime[0] = bt.date2num(candle.time)
        self.lines.open[0] = candle.open.units + candle.open.nano / 1e9
        self.lines.high[0] = candle.high.units + candle.high.nano / 1e9
        self.lines.low[0] = candle.low.units + candle.low.nano / 1e9
        self.lines.close[0] = candle.close.units + candle.close.nano / 1e9
        self.lines.volume[0] = candle.volume
        self.lines.openinterest[0] = -1
        
        self.current_candle += 1
        return True
    
    def start(self):
        super().start()
        self._fetch_real_data()
    
    def _fetch_real_data(self):
        """Загрузка РЕАЛЬНЫХ данных из Tinkoff API"""
        print(f"📥 Загружаем реальные данные для {self.p.figi}...")
        
        if not self.p.token:
            raise ValueError("Tinkoff token not provided")
        
        # Определяем интервал на основе конфигурации таймфрейма
        timeframe_config = self.p.timeframe_config or {}
        timeframe_name = timeframe_config.get('name', '1hour')
        
        # Маппинг таймфреймов на интервалы Tinkoff API
        interval_map = {
            '1min': CandleInterval.CANDLE_INTERVAL_1_MIN,
            '5min': CandleInterval.CANDLE_INTERVAL_5_MIN,
            '1hour': CandleInterval.CANDLE_INTERVAL_HOUR,
            '1day': CandleInterval.CANDLE_INTERVAL_DAY
        }
        
        interval = interval_map.get(timeframe_name, CandleInterval.CANDLE_INTERVAL_HOUR)
        
        # Получаем данные
        days_back = timeframe_config.get('days_back', 30)
        to_date = datetime.now()
        from_date = to_date - timedelta(days=days_back)
        
        with Client(self.p.token, target="sandbox-invest-public-api.tinkoff.ru:443") as client:
            candles = client.get_all_candles(
                figi=self.p.figi,
                from_=from_date,
                to=to_date,
                interval=interval
            )
            
            self.candles = list(candles)
            print(f"✅ Загружено {len(self.candles)} реальных свечей для {self.p.figi} ({timeframe_name})")