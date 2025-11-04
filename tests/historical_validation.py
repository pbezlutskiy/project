"""
Отчетный скрипт для исторической валидации: не юнит-тест, а генератор метрик.
Методика: берем несколько тикеров, считаем рыночный score и сравниваем знак score с
апроксимацией тренда последних часов. Выводим долю совпадений.
"""
import os
from modules.sentiment_analyzer import SentimentAnalyzer


def run_report():
    token = os.getenv('TINKOFF_SANDBOX_TOKEN', '')
    sa = SentimentAnalyzer(token)
    tickers = ['SBER', 'GAZP', 'YDEX', 'LKOH']
    ok = 0
    total = 0
    rows = []
    for t in tickers:
        r = sa.analyze_ticker(t, hours_back=72)
        m = r['market_analysis']
        s = r['combined_score']
        trend = m.get('price_trend')
        aligned = (s > 0 and trend == 'bullish') or (s < 0 and trend == 'bearish') or (abs(s) <= 0.05)
        ok += 1 if aligned else 0
        total += 1
        rows.append((t, s, trend, aligned))
    acc = ok / total if total else 0.0
    print("HISTORICAL VALIDATION REPORT")
    for (t, s, trend, aligned) in rows:
        print(f"{t}: score={s:.3f}, trend={trend}, aligned={aligned}")
    print(f"Accuracy (proxy): {acc*100:.1f}%")


if __name__ == '__main__':
    run_report()


