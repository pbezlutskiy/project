# brokers/tinkoff_live_trader.py
"""
LIVE-TRADER ДЛЯ TINKOFF API - УПРОЩЕННАЯ ВЕРСИЯ
Для демонстрации без реальных запросов к API
"""

import os
from datetime import datetime, timedelta

class TinkoffLiveTrader:
    """Упрощенный live-trader для демонстрации"""
    
    def __init__(self, token, account_id=None, is_sandbox=True):
        self.token = token
        self.account_id = account_id
        self.is_sandbox = is_sandbox
        print(f"✅ TinkoffLiveTrader инициализирован (sandbox: {is_sandbox})")
    
    def get_current_price(self, figi):
        """Получение текущей цены - синтетические данные"""
        # Базовые цены для демонстрации
        price_map = {
            'BBG004730N88': 300.0 + random.uniform(-5, 5),  # SBER
            'BBG004730RP0': 180.0 + random.uniform(-3, 3),  # GAZP
            'BBG004731032': 7500.0 + random.uniform(-50, 50), # LKOH
            'BBG004731354': 600.0 + random.uniform(-10, 10), # ROSN
            'BBG004730JJ5': 0.035 + random.uniform(-0.001, 0.001), # VTBR
            'BBG006L8G4H1': 2500.0 + random.uniform(-20, 20), # YNDX
        }
        return price_map.get(figi, 100.0)
    
    def get_portfolio(self):
        """Получение портфеля - синтетические данные"""
        class Portfolio:
            def __init__(self):
                self.total_amount_portfolio = type('', (), {})()
                self.total_amount_portfolio.units = 100000
                self.total_amount_portfolio.nano = 0
        return Portfolio()
    
    def get_positions(self):
        """Получение позиций - синтетические данные"""
        class Positions:
            def __init__(self):
                self.securities = []
        return Positions()
    
    def get_orders(self):
        """Получение ордеров - синтетические данные"""
        class Orders:
            def __init__(self):
                self.orders = []
        return Orders()
    
    def place_order(self, figi, quantity, price, direction, order_type):
        """Размещение ордера - логирование для демонстрации"""
        print(f"📨 ВИРТУАЛЬНЫЙ ОРДЕР: {direction} {quantity} лотов {figi} по {price:.2f}")
        return type('', (), {'order_id': 'virtual_order_123'})()