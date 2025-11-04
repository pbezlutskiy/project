# config/multi_timeframe_config.py
"""
КОНФИГУРАЦИЯ ДЛЯ MULTI-TIMEFRAME ТОРГОВЛИ
"""

import os
from dotenv import load_dotenv

load_dotenv()

# Tinkoff API Configuration
TINKOFF_TOKEN = os.getenv('TINKOFF_SANDBOX_TOKEN')
ACCOUNT_ID = os.getenv('TINKOFF_ACCOUNT_ID', '')

# Instruments for trading
INSTRUMENTS = {
    'SBER': 'BBG004730N88',
    'GAZP': 'BBG004730RP0', 
    'LKOH': 'BBG004731032',
    'ROSN': 'BBG004731354',
    'VTBR': 'BBG004730JJ5',
    'YNDX': 'BBG006L8G4H1'
}

# Strategy parameters by timeframe
STRATEGY_PARAMS_BY_TIMEFRAME = {
    '1min': {
        'st_period': 7,
        'st_multiplier': 2.0,
    },
    '5min': {
        'st_period': 8, 
        'st_multiplier': 2.5,
    },
    '1hour': {
        'st_period': 10,
        'st_multiplier': 3.0,
    },
    '1day': {
        'st_period': 14,
        'st_multiplier': 3.0,
    }
}

# Timeframe configurations
TIMEFRAMES = {
    '1min': {
        'days_back': 3,    # 3 дня данных для минутного таймфрейма
        'compression': 1,
    },
    '5min': {
        'days_back': 7,    # 7 дней данных
        'compression': 5,
    },
    '1hour': {
        'days_back': 30,   # 30 дней данных
        'compression': 60,
    },
    '1day': {
        'days_back': 365,  # 1 год данных
        'compression': 1440,
    }
}

# Общие параметры стратегии
STRATEGY_PARAMS = {
    'st_period': 10,
    'st_multiplier': 3.0,
    'risk_per_trade': 0.02,  # 2% риска на сделку
}