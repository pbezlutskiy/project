import os
import logging
from datetime import datetime
from typing import Dict

from modules.sentiment_analyzer import SentimentAnalyzer
from tinkoff.invest import Client, CandleInterval
from tinkoff.invest.utils import now


def setup_logging() -> logging.Logger:
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    return logging.getLogger('TradingBot')


def get_hourly_close_series(client: Client, figi: str, hours_back: int = 120):
    end = now()
    start = end - (end - end)  # placeholder for typing
    from datetime import timedelta
    start = end - timedelta(hours=hours_back)
    candles = client.get_all_candles(figi=figi, from_=start, to=end, interval=CandleInterval.CANDLE_INTERVAL_HOUR)
    closes = []
    for c in candles:
        price = c.close.units + c.close.nano / 1e9
        closes.append(price)
    return closes


def ema(series, period: int):
    if not series:
        return []
    k = 2 / (period + 1)
    out = []
    ema_prev = series[0]
    for v in series:
        ema_prev = v * k + ema_prev * (1 - k)
        out.append(ema_prev)
    return out


def main():
    logger = setup_logging()
    token = os.getenv('TINKOFF_SANDBOX_TOKEN')
    if not token:
        print('❌ TINKOFF_SANDBOX_TOKEN не задан')
        return

    analyzer = SentimentAnalyzer(token)
    tickers = ['SBER', 'GAZP', 'YDEX']
    positions: Dict[str, int] = {t: 0 for t in tickers}

    with Client(token) as client:
        # Получаем FIGI
        ticker_to_figi: Dict[str, str] = {}
        for t in tickers:
            resp = client.instruments.find_instrument(query=t)
            f = ''
            for inst in resp.instruments:
                if getattr(inst, 'ticker', None) == t:
                    f = inst.figi
                    break
            ticker_to_figi[t] = f

        for t in tickers:
            figi = ticker_to_figi.get(t)
            if not figi:
                logger.warning(f'FIGI не найден для {t}')
                continue
            closes = get_hourly_close_series(client, figi, hours_back=200)
            if len(closes) < 50:
                logger.warning(f'Недостаточно данных для {t}')
                continue
            ema_fast = ema(closes, 12)
            ema_slow = ema(closes, 26)
            if not ema_fast or not ema_slow:
                continue
            last_fast = ema_fast[-1]
            last_slow = ema_slow[-1]

            # Сигналы
            if positions[t] == 0 and last_fast > last_slow:
                ok, reason = analyzer.should_execute_trade(t, 'BUY', hours_back=72)
                if ok:
                    positions[t] = 1
                    logger.info(f"BUY {t} @ {datetime.now().isoformat()} (EMA cross, sentiment OK)")
                else:
                    logger.info(f"FILTERED BUY {t}: {reason}")
            elif positions[t] > 0 and last_fast < last_slow:
                ok, reason = analyzer.should_execute_trade(t, 'SELL', hours_back=72)
                if ok:
                    positions[t] = 0
                    logger.info(f"SELL {t} @ {datetime.now().isoformat()} (EMA cross, sentiment OK)")
                else:
                    logger.info(f"FILTERED SELL {t}: {reason}")

    logger.info(f"Positions: {positions}")


if __name__ == '__main__':
    main()


